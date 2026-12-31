"""Order 0161's setup (``validation/pod/launch_0161_setup.py``), offline: it runs on Nick's own sign-in
(``admin_profile``) with no launcher's ``profile`` in the local file yet (Cowork, 2026-12-30 23:22 and 23:43), and it
refuses a root sign-in before any other call."""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation" / "pod"))

import launch_0161 as L  # noqa: E402
import launch_0161_setup as S  # noqa: E402


class FakeAws:
    made = []

    def __init__(self, profile, region, run=None):
        self.profile, self.calls = profile, []
        FakeAws.made.append(self)

    def call(self, *args, parse=True):
        self.calls.append(args[:2])
        return {"Arn": FakeAws.arn, "Account": "9" * 12}


@pytest.fixture
def local(tmp_path, monkeypatch):
    path = tmp_path / "launch_0161.local.json"
    path.write_text(json.dumps({"admin_profile": "made-admin", "region": "us-east-1", "bucket": "made-bucket"}),
                    encoding="utf-8")
    monkeypatch.setattr(L, "LOCAL", str(path))
    monkeypatch.setattr(S, "Aws", FakeAws)
    FakeAws.made = []
    return path


def test_the_setup_loads_the_local_file_with_no_launcher_profile(local, monkeypatch):
    seen = []
    monkeypatch.setattr(S, "account", lambda aws, cfg, blocks, a: seen.append((aws.profile, cfg.get("profile"))))
    FakeAws.arn = "arn:aws:iam::999999999999:user/nick"
    assert S.main(["account"]) == 0 and seen == [("made-admin", None)]
    with pytest.raises(SystemExit):
        L.load_local(str(local))                   # the launcher's own commands still need its profile


def test_a_root_sign_in_is_refused_before_any_other_call(local, monkeypatch):
    monkeypatch.setattr(S, "identity", lambda *a: (_ for _ in ()).throw(AssertionError("ran as root")))
    FakeAws.arn = "arn:aws:iam::999999999999:root"
    assert S.main(["identity", "--aws", "C:/Program Files/made/aws.exe"]) == 2      # --aws after the command
    assert FakeAws.made[0].calls == [("sts", "get-caller-identity")]
