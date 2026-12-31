"""Order 0161's launcher, offline (``validation/pod/launch_0161.py``; AWS stubbed).

- ``up`` refuses, and starts nothing, while the plan has no ceiling, while a tagged box is up, for a type outside the
  template, for a template that is not what the order asks, for a phase outside the block, with no code staged. The
  GPU block's refusal while its plan has no ceiling is in ``test_launch_0161_ceiling.py``, on a made plan (the
  repo's holds the first session's $40 since ruling 2).
- ``sweep`` ends a box past its ceiling's hours, a stopped one, and one whose state on S3 says its work is over since
  it was launched; it leaves a young box, and one whose prefix holds an older box's end; it deletes tagged leftovers.
- The launch passes the template and tags only. The committed files hold placeholders, no account id.
"""
from __future__ import annotations

import json
import pathlib
import re
import shutil
import subprocess
import sys
import time
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
POD = ROOT / "validation" / "pod"
sys.path.insert(0, str(POD))

import launch_0161 as L  # noqa: E402
import launch_0161_aws as LA  # noqa: E402

BLOCKS = L.load_blocks()
NOW = 1_800_000_000.0
PLAN = {"session_ceiling_usd": 0.06, "usd_per_hour": 0.0832}


def template(**change):
    t = {"InstanceType": "t3.large", "InstanceInitiatedShutdownBehavior": "terminate", "UserData": "IyEv",
         "MetadataOptions": {"HttpTokens": "required", "InstanceMetadataTags": "enabled"},
         "IamInstanceProfile": {"Name": "cubby-box"},
         "TagSpecifications": [{"ResourceType": r, "Tags": [{"Key": "project", "Value": "cubby"}]}
                               for r in ("instance", "volume", "network-interface")]}
    t.update(change)
    return {k: v for k, v in t.items() if v is not None}


def box(id_="i-1", state="running", age_h=0.1, **tags):
    return {"id": id_, "type": "t3.large", "state": state, "launched": NOW - 3600 * age_h,
            "tags": dict({"project": "cubby", "prefix": "0161-selfcheck", "until": "self", "ceiling_h": "0.72"}, **tags)}


def stamp(t):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(t))


def refused(name="selfcheck", until="self", itype=None, plan=PLAN, tpl=None, up=(), code="abcdef012345"):
    return L.refusals(name, until, itype, BLOCKS, plan, template() if tpl is None else tpl, list(up), code)


# -- up's refusals ----------------------------------------------------------------------------------------------------
def test_up_may_start_when_nothing_is_wrong():
    assert refused() == []


@pytest.mark.parametrize("kw, said", [
    (dict(plan={"session_ceiling_usd": None, "usd_per_hour": 3.36}), "no session_ceiling_usd"),
    (dict(plan=None), "no session_ceiling_usd"),
    (dict(up=[box()]), "a tagged box is up: i-1"),
    (dict(itype="g7e.2xlarge"), "the type g7e.2xlarge is outside the template cubby-0161-cpu (t3.large)"),
    (dict(until="rate"), "--until rate is not one of this block's phases"),
    (dict(code=None), "no code archive under 0161-selfcheck/code/"),
    (dict(name="nope"), "no block named 'nope'"),
    (dict(tpl={}), "the launch template does not exist"),
    (dict(tpl=template(InstanceType="m7i.large")), "its type is m7i.large, not t3.large"),
    (dict(tpl=template(InstanceInitiatedShutdownBehavior="stop")), "shutdown behaviour is not `terminate`"),
    (dict(tpl=template(MetadataOptions={"HttpTokens": "optional", "InstanceMetadataTags": "enabled"})), "IMDSv2 is not required"),
    (dict(tpl=template(MetadataOptions={"HttpTokens": "required"})), "instance tags are not readable"),
    (dict(tpl=template(KeyName="nick")), "it names an SSH key (nick)"),
    (dict(tpl=template(InstanceMarketOptions={"MarketType": "spot"})), "on demand only"),
    (dict(tpl=template(IamInstanceProfile=None)), "it names no instance role"),
    (dict(tpl=template(UserData=None)), "it has no start-up script"),
    (dict(tpl=template(TagSpecifications=[])), "it does not tag the instance"),
])
def test_up_refuses(kw, said):
    bad = refused(**kw)
    assert any(said in b for b in bad), bad


def test_the_cpu_test_plans_stay_far_under_a_dollar():
    for name in ("selfcheck", "selfcheck_hold"):
        block = BLOCKS["blocks"][name]
        plan = L.load_plan(block)
        assert BLOCKS["templates"][block["template"]]["type"] == "t3.large" and block["until"] == ["self"]
        assert plan["session_ceiling_usd"] <= 0.10 and L.ceiling_hours(plan) < 1.0
        assert L.ceiling_hours(plan) - plan["reserve_h"] > 0.25      # the kit's clock leaves the self-check room


# -- sweep's choices --------------------------------------------------------------------------------------------------
def choices(boxes, states=None, volumes=(), interfaces=()):
    return L.sweep_choices(list(boxes), list(volumes), list(interfaces), states or {}, NOW)


def test_sweep_leaves_a_young_box_with_no_end_on_s3():
    assert choices([box()]) == []
    assert choices([box()], {"0161-selfcheck": {"phase": "self", "done": []}}) == []


def test_sweep_ends_a_box_past_its_ceilings_hours():
    assert choices([box(age_h=0.72 + 0.05)]) == []                  # inside the grace
    got = choices([box(age_h=0.9)])
    assert [c["id"] for c in got] == ["i-1"] and "past its ceiling's 0.72 h" in got[0]["why"]
    assert "past its ceiling's 1.00 h" in choices([box(age_h=1.2, ceiling_h="")])[0]["why"]   # no tag: an hour


def test_sweep_ends_a_box_whose_state_says_its_work_is_over():
    b = box(age_h=0.2)
    since = stamp(b["launched"] + 300)
    for state, said in (({"ended": {"phase": "self", "at": since}}, "ended in phase self"),
                        ({"finished": since}, "finished at"),
                        ({"waiting": {"after": "self", "since": since}}, "waited after self")):
        got = choices([b], {"0161-selfcheck": state})
        assert [c["id"] for c in got] == ["i-1"] and said in got[0]["why"], (state, got)


def test_sweep_ignores_an_older_boxs_end_on_the_same_prefix():
    b = box(age_h=0.2)
    before = stamp(b["launched"] - 3600)
    for state in ({"ended": {"phase": "self", "at": before}}, {"finished": before},
                  {"waiting": {"after": "self", "since": before}},
                  {"waiting": {"after": "build", "since": stamp(b["launched"] + 60)}}):   # not its --until: still working
        assert choices([b], {"0161-selfcheck": state}) == [], state


def test_sweep_ends_a_stopped_box_and_skips_one_already_going():
    got = choices([box("i-stopped", state="stopped"), box("i-going", state="shutting-down", age_h=5)])
    assert [c["id"] for c in got] == ["i-stopped"]


def test_sweep_deletes_tagged_leftovers_and_keeps_what_a_box_holds():
    vols = [{"id": "vol-free", "state": "available", "attached": []}, {"id": "vol-used", "state": "in-use", "attached": ["i-1"]}]
    nics = [{"id": "eni-free", "state": "available", "attached": []}, {"id": "eni-used", "state": "in-use", "attached": ["i-1"]}]
    got = choices([box()], volumes=vols, interfaces=nics)
    assert [(c["kind"], c["id"]) for c in got] == [("volume", "vol-free"), ("interface", "eni-free")]


# -- the commands, AWS stubbed ----------------------------------------------------------------------------------------
class FakeAws:
    def __init__(self, boxes=(), tpl=None, keys=None, states=None):
        self.boxes, self.tpl, self.states, self.calls = list(boxes), template() if tpl is None else tpl, states or {}, []
        self._keys = ["0161-selfcheck/code/code-abcdef012345.tar.gz", "0161-selfcheck/code/code-abcdef012345.tar.gz.sha256"] if keys is None else keys

    def instances(self, tag):
        self.calls.append(("instances", tag))
        return list(self.boxes)

    def volumes(self, tag):
        return []

    def interfaces(self, tag):
        return []

    def template(self, name):
        self.calls.append(("template", name))
        return self.tpl

    def keys(self, bucket, prefix):
        return self._keys

    def state(self, bucket, prefix):
        return self.states.get(prefix)

    def launch(self, tpl, tags, token, zone=None):
        self.calls.append(("launch", tpl, tags, zone))
        return {"id": "i-new", "type": "t3.large", "state": "pending", "launched": time.time(), "az": "us-east-1b"}

    def terminate(self, ids):
        self.calls.append(("terminate", ids))
        self.boxes = [b for b in self.boxes if b["id"] not in ids]

    def delete_volume(self, vid):
        self.calls.append(("delete_volume", vid))

    def delete_interface(self, nid):
        self.calls.append(("delete_interface", nid))


CFG = {"profile": "p", "region": "us-east-1", "bucket": "b"}


def up(aws, blocks=None, **kw):
    a = types.SimpleNamespace(**dict(dict(block="selfcheck", until="self", type=None, commit=None, zone=None, dry=False,
                                          watch=False), **kw))
    said = []
    return L.cmd_up(a, aws, CFG, blocks or BLOCKS, say=said.append), "\n".join(said)


def test_ec2_s_refusal_is_a_line_and_nothing_is_started():
    class NoCapacity(FakeAws):                                   # 2026-12-31's g7e: InsufficientInstanceCapacity
        def launch(self, tpl, tags, token, zone=None):
            raise L.AwsError("aws ec2 run-instances failed: An error occurred (InsufficientInstanceCapacity)")
    code, said = up(NoCapacity())
    assert code == 3 and "up: EC2 refused, nothing is started: " in said and "InsufficientInstanceCapacity" in said


def test_a_zone_is_one_of_the_template_s_zones_and_goes_to_ec2_as_the_placement():
    zoned = dict(BLOCKS, templates={**BLOCKS["templates"], "cpu": dict(BLOCKS["templates"]["cpu"], zones=["us-east-1b"])})
    for zone, want in (("us-east-1d", 2), ("us-east-1b", 0), (None, 0)):
        aws = FakeAws()
        code, said = up(aws, blocks=zoned, zone=zone)
        launches = [c for c in aws.calls if c[0] == "launch"]
        assert code == want and len(launches) == (want == 0), said
        assert "is not offered in us-east-1d (the template's zones: us-east-1b)" in said if want else launches[0][3] == zone
    code, said = up(FakeAws(), zone="us-east-1b")                 # a template that lists no zones takes none
    assert code == 2 and "is not offered in us-east-1b" in said
    cmd = []
    L.Aws("p", "r", run=lambda c, **k: cmd.append(c) or types.SimpleNamespace(
        returncode=0, stdout='{"Instances": [{"InstanceId": "i-1", "InstanceType": "g", "State": {"Name": "pending"}, '
                             '"LaunchTime": "2026-12-31T07:00:00+00:00"}]}', stderr="")).launch(
        "t", {"project": "cubby"}, "tok", zone="us-east-1c", dry_run=True)
    assert cmd[0][-3:] == ["--placement", "AvailabilityZone=us-east-1c", "--dry-run"]


def test_up_starts_one_box_from_the_template_with_the_tags():
    aws = FakeAws()
    code, said = up(aws)
    launches = [c for c in aws.calls if c[0] == "launch"]
    assert code == 0 and len(launches) == 1 and launches[0][1] == "cubby-0161-cpu"
    assert launches[0][2] == {"project": "cubby", "order": "0161", "block": "selfcheck", "until": "self",
                              "prefix": "0161-selfcheck", "commit": "abcdef012345", "ceiling_h": "0.7212"}
    assert "i-new" in said and "its hard stop is by" in said and "0.72 h" in said
    assert aws.calls[0][0] == "instances"                           # the sweep comes first


@pytest.mark.parametrize("kw, aws", [
    (dict(type="g7e.2xlarge"), FakeAws()),
    (dict(), FakeAws(boxes=[dict(box(), launched=time.time())])),
    (dict(), FakeAws(keys=[])),
    (dict(), FakeAws(tpl={})),
    (dict(dry=True), FakeAws()),
])
def test_up_starts_nothing_when_refused_or_dry(kw, aws):
    code, said = up(aws, **kw)
    assert not [c for c in aws.calls if c[0] == "launch"], said
    assert (code, "would start" in said) == (0, True) if kw.get("dry") else code == 2 and "refused, nothing is started" in said


def test_up_sweeps_a_finished_box_before_it_refuses_for_a_box_that_is_up():
    old = dict(box("i-old"), launched=time.time() - 600)
    aws = FakeAws(boxes=[old], states={"0161-selfcheck": {"waiting": {"after": "self", "since": stamp(time.time() - 60)}}})
    code, said = up(aws)
    assert ("terminate", ["i-old"]) in aws.calls and code == 0 and [c for c in aws.calls if c[0] == "launch"], said


def test_down_terminates_every_tagged_box_that_is_up():
    aws = FakeAws(boxes=[box("i-a"), box("i-b", state="stopped"), box("i-c", state="shutting-down")])
    assert L.cmd_down(None, aws, CFG, BLOCKS, say=lambda s: None) == 0
    assert ("terminate", ["i-a", "i-b"]) in aws.calls


def test_watch_ends_when_no_tagged_box_is_up():
    aws, said = FakeAws(boxes=[box()], states={"0161-selfcheck": {"phase": "self", "done": []}}), []

    def sleep(_s):
        aws.boxes = []
    a = types.SimpleNamespace(every=0, timeout=1, prefix=None)
    assert L.cmd_watch(a, aws, CFG, BLOCKS, say=said.append, sleep=sleep) == 0
    assert '"phase": "self"' in said[0] and said[-1] == "watch: no tagged box is up"


def test_the_launch_passes_the_template_and_tags_only():
    seen = {}

    def run(cmd, **kw):
        seen["cmd"] = cmd
        out = {"Instances": [{"InstanceId": "i-1", "InstanceType": "t3.large", "State": {"Name": "pending"},
                              "LaunchTime": "2026-12-25T19:31:00+00:00", "Placement": {"AvailabilityZone": "us-east-1b"}}]}
        return types.SimpleNamespace(returncode=0, stdout=json.dumps(out), stderr="")
    b = LA.Aws("prof", "us-east-1", run=run).launch("cubby-0161-cpu", {"project": "cubby", "block": "selfcheck"}, "tok")
    cmd = seen["cmd"]
    assert cmd[:7] == ["aws", "--profile", "prof", "--region", "us-east-1", "--output", "json"]
    assert "LaunchTemplateName=cubby-0161-cpu,Version=$Default" in cmd and b["id"] == "i-1"
    for flag in ("--instance-type", "--image-id", "--key-name", "--subnet-id", "--user-data", "--instance-market-options",
                 "--iam-instance-profile", "--security-group-ids"):
        assert flag not in cmd
    assert "ResourceType=instance,Tags=[{Key=block,Value=selfcheck},{Key=project,Value=cubby}]" in cmd
    assert not any("KEY" in c.upper() and "SECRET" in c.upper() for c in cmd)


def test_the_code_commit_needs_the_archive_and_its_sha256():
    p = "0161-selfcheck"
    assert L.code_commit([f"{p}/code/code-abcdef012345.tar.gz"], p) is None
    assert L.code_commit([f"{p}/code/code-abcdef012345.tar.gz", f"{p}/code/code-abcdef012345.tar.gz.sha256"], p) == "abcdef012345"


def test_two_archives_and_no_commit_named_start_nothing_and_a_name_picks_one():
    p, two = "0161-selfcheck", []
    for c in ("bed4b2c1f664", "cab4a371757b"):                   # the night of 2026-12-31: the staged one sorts first
        two += [f"{p}/code/code-{c}.tar.gz", f"{p}/code/code-{c}.tar.gz.sha256"]
    assert L.code_commit(two, p) is None and L.code_commits(two, p) == ["bed4b2c1f664", "cab4a371757b"]
    assert L.code_commit(two, p, "bed4b2c1f664") == "bed4b2c1f664" and L.code_commit(two, p, "0123456789ab") is None


# -- the committed files ----------------------------------------------------------------------------------------------
def test_the_committed_files_hold_placeholders_and_no_account():
    for f in sorted((POD / "launch_0161").iterdir()) + [POD / "launch_0161.py", POD / "launch_0161_aws.py", POD / "launch_0161_setup.py"]:
        text = f.read_text(encoding="utf-8")
        assert not re.search(r"(?<!\d)\d{12}(?!\d)", text), f"{f.name}: a 12-digit number (an account id?)"
        assert not re.search(r"AKIA|ASIA|aws_secret|@[a-z0-9-]+\.(com|ca|org)", text), f.name
        if f.suffix == ".json":
            json.loads(text)
    launcher = json.loads((POD / "launch_0161" / "policy_launcher.json").read_text(encoding="utf-8"))
    for s in launcher["Statement"]:
        actions = [s["Action"]] if isinstance(s["Action"], str) else s["Action"]
        if s["Resource"] == "*":
            assert all(a.startswith("ec2:Describe") for a in actions), s["Sid"]      # only reads are unbounded
        else:
            line = actions == ["s3:PutObject"] and all(r.endswith("/next/line.json") for r in s["Resource"])
            assert "Condition" in s or line or all(a in ("s3:GetObject", "budgets:ViewBudget") for a in actions), s["Sid"]
            # the one write: a held box's next line, one key name under the session prefixes (Cowork, 2026-12-31 05:21)


def test_the_start_up_scripts_first_act_is_the_boxs_own_stop():
    text = (POD / "launch_0161" / "user_data.sh").read_text(encoding="utf-8")
    acts = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
    assert acts[0] == "set -u" and acts[1] == "shutdown -h +@BOOT_STOP_MIN@"
    assert "--instance-id" not in text and "AWS_SECRET" not in text and "git clone" not in text
    assert 'echo "session manager agent: $SSM"' in text          # 0182's tunnel: the boot log says it
    if shutil.which("bash"):
        assert subprocess.run(["bash", "-n", str(POD / "launch_0161" / "user_data.sh")], capture_output=True).returncode == 0


def test_sweep_keeps_a_held_box_whose_state_says_it_ended_or_waits_and_ends_it_past_its_ceiling():
    """Nick, 2026-12-31: a session whose plan has ``hold`` keeps its box to the ceiling: an end or a wait on S3 is not
    over for it. The ceiling's hours still end it, and a plan without the key is as before."""
    b = box(age_h=0.2)
    since = stamp(b["launched"] + 300)
    for state in ({"ended": {"phase": "rate", "at": since}}, {"waiting": {"after": "self", "since": since}}):
        assert choices([b], {"0161-selfcheck": dict(state, plan={"hold": True})}) == [], state
        assert [c["id"] for c in choices([b], {"0161-selfcheck": dict(state, plan={})})] == ["i-1"], state
    old = box(age_h=0.9)
    held = {"plan": {"hold": True}, "ended": {"phase": "rate", "at": stamp(old["launched"] + 300)}}
    assert "past its ceiling's 0.72 h" in choices([old], {"0161-selfcheck": held})[0]["why"]
