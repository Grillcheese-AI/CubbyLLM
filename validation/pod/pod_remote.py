"""pod_remote -- where a run's truth lives between pods (order 0045): the inputs, the newest checkpoint slot, the
metrics, the state file. Three remotes with one face:

- ``FolderRemote``: a local folder (the smoke test, or a mounted volume);
- ``S3Remote``: ``s3://<bucket>/<prefix>`` (order 0144), credentials from boto3's chain (the instance's role);
- ``HfRemote``: a private Hugging Face dataset repo named by ``CB_POD_REPO``, the token from ``HF_TOKEN`` (never
  written anywhere; redacted from what this module prints).

``put`` uploads one file (a background ``Uploader`` runs them off the training thread), ``get`` downloads one,
checked by sha256 when the manifest knows it; both resume (a partial download is resumed by huggingface_hub, a
retried upload is a retry). The state file ``pod_state.json`` is small JSON: ``read_state`` / ``write_state``.

**A write is whole or not there:** a file goes to ``<name>.part`` (``.tmp`` locally) and is renamed over its name, so
a kill leaves the old file or the new one (an S3 object is put whole). Windows refuses a rename over a file another
process has open: ``_replace`` retries it for about 4 s. A process writes its state one writer at a time, and the
watcher changes the state only under ``STATE_LOCK``; the dump is retried past a change from outside the lock.

Wired: WIRED (``run_pod.py``, ``pod_phases.py``).
"""
from __future__ import annotations

import hashlib
import json
import os
import queue
import shutil
import threading
import time

__wiring__ = "WIRED"

STATE = "pod_state.json"


def sha256(path: str, chunk: int = 1 << 22) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def redact(text: str) -> str:
    """A token never reaches a log: anything that looks like one is replaced."""
    tok = os.environ.get("HF_TOKEN", "")
    out = text.replace(tok, "<HF_TOKEN>") if tok else text
    import re
    return re.sub(r"hf_[A-Za-z0-9]{20,}", "<HF_TOKEN>", out)


def _retried(fn, exc, tries: int, wait: float):
    """``fn()``, retried while it raises ``exc``, ``wait * k`` seconds before the k-th retry."""
    for k in range(tries):
        try:
            return fn()
        except exc:
            if k == tries - 1:
                raise
            time.sleep(wait * (k + 1))


def _replace(src: str, dst: str, tries: int = 20) -> None:
    """``os.replace``, retried while Windows refuses it (``dst`` open in another process: a reader of the state)."""
    _retried(lambda: os.replace(src, dst), PermissionError, tries, 0.02)


class FolderRemote:
    """A folder standing in for the repo."""
    kind = "folder"

    def __init__(self, root: str) -> None:
        self.root = root
        os.makedirs(root, exist_ok=True)

    def name(self) -> str:
        return self.root

    def exists(self, rel: str) -> bool:
        return os.path.exists(os.path.join(self.root, rel))

    def put(self, local: str, rel: str) -> None:
        dst = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
        shutil.copyfile(local, dst + ".part")
        _replace(dst + ".part", dst)

    def get(self, rel: str, local: str) -> str:
        src = os.path.join(self.root, rel)
        if not os.path.exists(src):
            raise FileNotFoundError(rel)
        os.makedirs(os.path.dirname(local) or ".", exist_ok=True)
        shutil.copyfile(src, local + ".part")
        _replace(local + ".part", local)
        return local

    def listing(self) -> list[str]:
        out = []
        for d, _ds, fs in os.walk(self.root):
            for f in fs:
                out.append(os.path.relpath(os.path.join(d, f), self.root).replace(os.sep, "/"))
        return sorted(out)


class HfRemote:
    """A private dataset repo. The token comes from the environment and goes nowhere else."""
    kind = "hf"

    def __init__(self, repo: str, token: str | None = None) -> None:
        from huggingface_hub import HfApi
        self.repo = repo
        self.api = HfApi(token=token or os.environ.get("HF_TOKEN") or None)
        self._files: set | None = None

    def name(self) -> str:
        return self.repo

    def ensure(self) -> None:
        self.api.create_repo(self.repo, repo_type="dataset", private=True, exist_ok=True)

    def listing(self) -> list[str]:
        self._files = set(self.api.list_repo_files(self.repo, repo_type="dataset"))
        return sorted(self._files)

    def exists(self, rel: str) -> bool:
        if self._files is None:
            self.listing()
        return rel in (self._files or set())

    def put(self, local: str, rel: str) -> None:
        for attempt in range(3):
            try:
                self.api.upload_file(path_or_fileobj=local, path_in_repo=rel, repo_id=self.repo, repo_type="dataset")
                if self._files is not None:
                    self._files.add(rel)
                return
            except Exception as e:                   # noqa: BLE001 -- a retry, then the error, redacted
                if attempt == 2:
                    raise RuntimeError(redact(f"upload of {rel} failed: {e}")) from None
                time.sleep(5 * (attempt + 1))

    def get(self, rel: str, local: str) -> str:
        from huggingface_hub import hf_hub_download
        d = os.path.dirname(local) or "."
        os.makedirs(d, exist_ok=True)
        got = hf_hub_download(self.repo, rel, repo_type="dataset", local_dir=d + "/_hf", token=self.api.token)
        shutil.move(got, local)
        return local


class S3Remote:
    """``s3://<bucket>/<prefix>`` (order 0144's rented box). Credentials come from boto3's own chain -- on EC2 the
    instance's role -- and are never read, passed or printed here. ``client`` is for the tests (a fake)."""
    kind = "s3"

    def __init__(self, url: str, client=None) -> None:
        bucket, _, prefix = url[len("s3://"):].partition("/")
        if not bucket:
            raise SystemExit(f"not an S3 location: {url!r} (s3://<bucket>/<prefix>)")
        self.bucket, self.prefix = bucket, prefix.strip("/")
        if client is None:
            import boto3
            client = boto3.client("s3")
        self.s3 = client

    def _key(self, rel: str) -> str:
        return f"{self.prefix}/{rel}" if self.prefix else rel

    def name(self) -> str:
        return f"s3://{self.bucket}/{self.prefix}"

    def listing(self) -> list[str]:
        out, token, head = [], None, (self.prefix + "/") if self.prefix else ""
        while True:
            kw = dict(Bucket=self.bucket, Prefix=head, **({"ContinuationToken": token} if token else {}))
            page = self.s3.list_objects_v2(**kw)
            out += [o["Key"][len(head):] for o in page.get("Contents", [])]
            if not page.get("IsTruncated"):
                return sorted(out)
            token = page.get("NextContinuationToken")

    def exists(self, rel: str) -> bool:
        key = self._key(rel)
        page = self.s3.list_objects_v2(Bucket=self.bucket, Prefix=key, MaxKeys=1)
        return any(o["Key"] == key for o in page.get("Contents", []))

    def put(self, local: str, rel: str) -> None:
        for attempt in range(3):
            try:
                self.s3.upload_file(local, self.bucket, self._key(rel))   # multipart past 8 MB, by boto3's transfer
                return
            except Exception as e:                   # noqa: BLE001 -- a retry, then the error
                if attempt == 2:
                    raise RuntimeError(f"upload of {rel} to {self.name()} failed: {e}") from None
                time.sleep(5 * (attempt + 1))

    def get(self, rel: str, local: str) -> str:
        os.makedirs(os.path.dirname(local) or ".", exist_ok=True)
        try:
            self.s3.download_file(self.bucket, self._key(rel), local + ".part")
        except Exception as e:                       # noqa: BLE001 -- a missing key reads as one
            if "404" in str(e) or "Not Found" in str(e) or "NoSuchKey" in str(e):
                raise FileNotFoundError(rel) from None
            raise
        _replace(local + ".part", local)
        return local


def open_remote(spec: str | None):
    """``folder:<path>`` or a bare path -> FolderRemote; ``hf:<repo>`` or ``CB_POD_REPO`` -> HfRemote;
    ``s3://<bucket>/<prefix>`` -> S3Remote (order 0144)."""
    spec = spec or (f"hf:{os.environ['CB_POD_REPO']}" if os.environ.get("CB_POD_REPO") else None)
    if not spec:
        raise SystemExit("no remote: set CB_POD_REPO (a private dataset repo) or pass --remote folder:<dir>")
    if spec.startswith("s3://"):
        return S3Remote(spec)
    if spec.startswith("hf:"):
        return HfRemote(spec[3:])
    return FolderRemote(spec[7:] if spec.startswith("folder:") else spec)


def fetch(remote, rel: str, local: str, want_sha: str | None = None) -> str:
    """`rel` into `local`, skipped when a file of the right hash is already there; checked after."""
    if os.path.exists(local) and (want_sha is None or sha256(local) == want_sha):
        return local
    remote.get(rel, local)
    if want_sha is not None and sha256(local) != want_sha:
        os.remove(local)
        raise RuntimeError(f"{rel}: sha256 mismatch after download")
    return local


def read_state(remote, local_dir: str) -> dict:
    """The state file: the remote's copy wins over a local one (a new pod starts from the remote)."""
    local = os.path.join(local_dir, STATE)
    if remote.exists(STATE):
        try:
            remote.get(STATE, local)
        except Exception:                             # noqa: BLE001 -- the local copy, then
            pass
    if os.path.exists(local):
        try:
            return json.load(open(local, encoding="utf-8"))
        except ValueError:
            pass
    return {"phase": None, "done": [], "arm": None, "last_step_uploaded": {}, "preemptions": 0, "card": None}


STATE_LOCK = threading.RLock()                       # every change to the state from the watcher's thread, and the write


def write_state(remote, local_dir: str, state: dict) -> None:
    local = os.path.join(local_dir, STATE)
    os.makedirs(local_dir, exist_ok=True)
    with STATE_LOCK:                                # two writers would share the .tmp: one renames the other's half
        state["updated"] = time.strftime("%F %T")
        # a dict that changes size during the dump raises: the main thread, past a timed-out join, changes it unlocked
        text = _retried(lambda: json.dumps(state, indent=1), RuntimeError, 50, 0.001)
        with open(local + ".tmp", "w", encoding="utf-8") as f:
            f.write(text)
        _replace(local + ".tmp", local)
        remote.put(local, STATE)


class Uploader:
    """Uploads queued off the training thread, in order; ``wait`` drains the queue (a phase's end, the final)."""

    def __init__(self, remote) -> None:
        self.remote, self.q, self.errors = remote, queue.Queue(), []
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()

    def _run(self) -> None:
        while True:
            item = self.q.get()
            if item is None:
                return
            local, rel = item
            try:
                self.remote.put(local, rel)
            except Exception as e:                   # noqa: BLE001 -- kept, reported by `wait`; the run goes on
                self.errors.append(redact(f"{rel}: {e}"))
            finally:
                self.q.task_done()

    def put(self, local: str, rel: str) -> None:
        self.q.put((local, rel))

    def wait(self) -> list[str]:
        self.q.join()
        return list(self.errors)

    def close(self) -> None:
        self.q.put(None)
        self._t.join(timeout=60)


__all__ = ["FolderRemote", "HfRemote", "S3Remote", "Uploader", "fetch", "open_remote", "read_state", "redact", "sha256",
           "STATE_LOCK", "write_state"]
