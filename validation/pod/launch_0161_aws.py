"""launch_0161_aws -- the launcher's few AWS calls (order 0161), through the ``aws`` command with a named profile.

The profile's sign-in is ``aws login`` (or SSO): this module reads, passes and prints no key. It shells out to the
CLI and not to boto3 so that the sign-in the CLI holds is the one used, whatever boto3 the home machine has.
``Aws`` is the whole surface ``launch_0161.py`` uses; the tests give it a fake with the same methods.

Wired: WIRED (``launch_0161.py``, ``launch_0161_setup.py``).
"""
from __future__ import annotations

import calendar
import json
import os
import re
import subprocess
import tempfile
import time

__wiring__ = "WIRED"

UP_STATES = ("pending", "running", "stopping", "stopped", "shutting-down")


class AwsError(RuntimeError):
    """An ``aws`` call that failed: its own words, so a refusal by IAM or an expired sign-in reads as one."""


ENCODED = re.compile(r"Encoded authorization failure message: \S+")


def words(text: str) -> str:
    """An ``aws`` failure in its own words, the last 600 characters, with EC2's encoded authorization message left
    out: it runs to thousands of characters, so it pushed the error's code (``UnauthorizedOperation``) out of the
    600, and it is decodable into the account's names (found by 0161's dry run, 2026-12-31)."""
    return ENCODED.sub("Encoded authorization failure message: (not kept)", text.strip())[-600:]


def epoch(iso: str) -> float:
    """EC2's times (``2026-12-25T19:31:00+00:00`` or ``...000Z``) as seconds."""
    return calendar.timegm(time.strptime(iso[:19], "%Y-%m-%dT%H:%M:%S"))


def tags_of(item: dict) -> dict:
    return {t["Key"]: t["Value"] for t in item.get("Tags") or item.get("TagSet") or []}


class Aws:
    def __init__(self, profile: str, region: str, run=subprocess.run) -> None:
        self.profile, self.region, self._run = profile, region, run

    def call(self, *args: str, parse: bool = True):
        cmd = ["aws", "--profile", self.profile, "--region", self.region, "--output", "json", *args]
        p = self._run(cmd, capture_output=True, text=True, timeout=300)
        if p.returncode != 0:
            raise AwsError(f"aws {' '.join(args[:2])} failed: {words(p.stderr or p.stdout)}")
        return json.loads(p.stdout) if parse and p.stdout.strip() else {}

    # -- what is up ---------------------------------------------------------------------------------------------------
    def instances(self, tag: dict) -> list[dict]:
        """Every instance carrying the tag that still exists or bills: id, type, state, launched, tags."""
        out = self.call("ec2", "describe-instances", "--filters", *_filters(tag))
        return [{"id": i["InstanceId"], "type": i["InstanceType"], "state": i["State"]["Name"],
                 "launched": epoch(i["LaunchTime"]), "tags": tags_of(i)}
                for r in out.get("Reservations", []) for i in r["Instances"] if i["State"]["Name"] != "terminated"]

    def volumes(self, tag: dict) -> list[dict]:
        out = self.call("ec2", "describe-volumes", "--filters", *_filters(tag))
        return [{"id": v["VolumeId"], "state": v["State"], "created": epoch(v["CreateTime"]), "tags": tags_of(v),
                 "attached": [a["InstanceId"] for a in v.get("Attachments", [])]} for v in out.get("Volumes", [])]

    def interfaces(self, tag: dict) -> list[dict]:
        out = self.call("ec2", "describe-network-interfaces", "--filters", *_filters(tag))
        return [{"id": n["NetworkInterfaceId"], "state": n["Status"], "tags": tags_of(n),
                 "attached": [n["Attachment"]["InstanceId"]] if (n.get("Attachment") or {}).get("InstanceId") else []}
                for n in out.get("NetworkInterfaces", [])]

    def template(self, name: str) -> dict:
        """The default version's data of a launch template, or {} when there is none by that name."""
        try:
            out = self.call("ec2", "describe-launch-template-versions", "--launch-template-name", name,
                            "--versions", "$Default")
        except AwsError as e:
            if "NotFound" in str(e) or "does not exist" in str(e):
                return {}
            raise
        v = (out.get("LaunchTemplateVersions") or [{}])[0]
        return dict(v.get("LaunchTemplateData") or {}, _version=v.get("VersionNumber"))

    # -- what changes -------------------------------------------------------------------------------------------------
    def launch(self, template: str, tags: dict, token: str, zone: str | None = None, dry_run: bool = False) -> dict:
        """One on-demand instance from the template's default version, tagged, in ``zone`` if one is named (its
        default subnet); nothing else is passed, so the type, the image, the role, the group and the shutdown
        behaviour are the template's. ``dry_run``: EC2's own check of the permission, which starts nothing."""
        spec = ",".join(f"{{Key={k},Value={v}}}" for k, v in sorted(tags.items()))
        out = self.call("ec2", "run-instances", "--launch-template", f"LaunchTemplateName={template},Version=$Default",
                        "--count", "1", "--client-token", token, "--tag-specifications",
                        f"ResourceType=instance,Tags=[{spec}]", f"ResourceType=volume,Tags=[{spec}]",
                        f"ResourceType=network-interface,Tags=[{spec}]",
                        *(["--placement", f"AvailabilityZone={zone}"] if zone else []),
                        *(["--dry-run"] if dry_run else []))
        i = out["Instances"][0]
        return {"id": i["InstanceId"], "type": i["InstanceType"], "state": i["State"]["Name"],
                "launched": epoch(i["LaunchTime"]), "az": (i.get("Placement") or {}).get("AvailabilityZone")}

    def terminate(self, ids: list[str]) -> None:
        self.call("ec2", "terminate-instances", "--instance-ids", *ids)

    def delete_volume(self, vid: str) -> None:
        self.call("ec2", "delete-volume", "--volume-id", vid, parse=False)

    def delete_interface(self, nid: str) -> None:
        self.call("ec2", "delete-network-interface", "--network-interface-id", nid, parse=False)

    # -- the session's prefix, read only --------------------------------------------------------------------------------
    def keys(self, bucket: str, prefix: str) -> list[str]:
        out = self.call("s3api", "list-objects-v2", "--bucket", bucket, "--prefix", prefix)
        return sorted(o["Key"] for o in out.get("Contents") or [])

    def text(self, bucket: str, key: str) -> str | None:
        """An object's text, or None when it is not there."""
        d = tempfile.mkdtemp(prefix="launch_0161_")
        path = os.path.join(d, "object")
        try:
            self.call("s3api", "get-object", "--bucket", bucket, "--key", key, path)
            return open(path, encoding="utf-8", errors="replace").read()
        except AwsError as e:
            if "NoSuchKey" in str(e) or "Not Found" in str(e) or "404" in str(e):
                return None
            raise
        finally:
            if os.path.exists(path):
                os.remove(path)
            os.rmdir(d)

    def state(self, bucket: str, prefix: str) -> dict | None:
        text = self.text(bucket, f"{prefix}/pod_state.json")
        try:
            return json.loads(text) if text else None
        except ValueError:
            return None


def _filters(tag: dict) -> list[str]:
    return [f"Name=tag:{k},Values={v}" for k, v in sorted(tag.items())]




def code_commits(keys: list[str], prefix: str) -> list[str]:
    """The 12-digit commits of the prefix's code archives that have their .sha256 beside them, sorted."""
    names = {k[len(prefix) + 6:] for k in keys if k.startswith(f"{prefix}/code/")}
    return sorted(n[5:17] for n in names if n.startswith("code-") and n.endswith(".tar.gz") and n + ".sha256" in names)


def code_commit(keys: list[str], prefix: str, wanted: str | None = None) -> str | None:
    """The commit a box runs: ``wanted`` if its archive is in the prefix, else the prefix's only archive, else
    ``None``. A commit's name says nothing of its age (on 2026-12-31 the last by name was the older archive)."""
    found = code_commits(keys, prefix)
    return (wanted[:12] if wanted[:12] in found else None) if wanted else (found[0] if len(found) == 1 else None)


__all__ = ["Aws", "AwsError", "UP_STATES", "code_commit", "code_commits", "epoch", "tags_of"]
