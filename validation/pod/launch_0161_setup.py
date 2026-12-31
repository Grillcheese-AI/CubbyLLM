"""launch_0161_setup -- the account side of order 0161, once, with Nick's sign-in (not the launcher's).

    python validation/pod/launch_0161_setup.py account     # the bucket, the instance role, the lifecycle rule
    python validation/pod/launch_0161_setup.py templates   # the security group and the launch templates
    python validation/pod/launch_0161_setup.py templates --only gpu_g6e --like gpu   # one, a copy with its own type
    python validation/pod/launch_0161_setup.py identity    # the launcher's user and its policy (no password, no key)
    python validation/pod/launch_0161_setup.py budget --amount <usd>   # the budget, its alarms, the action at 100%
    python validation/pod/launch_0161_setup.py stage --block <name> [--commit <rev>]   # the code archive to the prefix

Every step reads what is there first and makes only what is missing, saying which. The account id is read from the
sign-in at run time and written nowhere. The bucket's name, the profile and the alarms' address live in
``launch_0161.local.json`` (git-ignored); the names below are resource names, not secrets.

Wired: STANDALONE (run by hand, once; ``launch_0161.py`` is what runs every time).
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import secrets
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import kit_0144_checks as K  # noqa: E402
import launch_0161 as L  # noqa: E402
from launch_0161_aws import Aws, AwsError  # noqa: E402

__wiring__ = "STANDALONE"

FILES = os.path.join(HERE, "launch_0161")
NAMES = {"instance_role": "cubby-box-0161", "group": "cubby-box-0161", "launcher": "cubby-launcher",
         "launcher_policy": "cubby-launcher-0161", "deny_policy": "cubby-budget-deny-0161",
         "budget_role": "cubby-budget-action-0161", "budget": "cubby-0144"}
IMAGE = "/aws/service/deeplearning/ami/x86_64/base-oss-nvidia-driver-gpu-ubuntu-24.04/latest/ami-id"
SESSION_PREFIX = "0144-s1"


def filled(name: str, values: dict) -> str:
    """A policy file with its ``<placeholders>`` filled in, as a JSON string."""
    text = open(os.path.join(FILES, name), encoding="utf-8").read()
    for k, v in values.items():
        text = text.replace(f"<{k}>", v)
    json.loads(text)
    if "<" in text:
        raise SystemExit(f"{name}: a placeholder is left unfilled")
    return text


def has(aws, *args) -> dict | None:
    """A read that answers None when the thing is not there."""
    try:
        return aws.call(*args)
    except AwsError as e:
        if any(w in str(e) for w in ("NoSuchEntity", "NotFound", "NoSuch", "does not exist", "404")):
            return None
        raise


def values(aws, cfg: dict, blocks: dict) -> dict:
    v = dict(NAMES, account=aws.call("sts", "get-caller-identity")["Account"], region=cfg["region"], bucket=cfg["bucket"])
    for kind, tpl in blocks["templates"].items():                 # cpu, gpu, gpu_g6e (0161's ruling 7)
        v[f"type_{kind}"] = tpl["type"]
        out = has(aws, "ec2", "describe-launch-templates", "--launch-template-names", tpl["name"])
        v[f"lt_{kind}"] = out["LaunchTemplates"][0]["LaunchTemplateId"] if out else ""
    return v


def account(aws, cfg, blocks, a, say=print) -> None:
    b = cfg["bucket"]
    if has(aws, "s3api", "head-bucket", "--bucket", b) is None:
        aws.call("s3api", "create-bucket", "--bucket", b)
        say("the bucket: created")
    else:
        say("the bucket: already there")
    aws.call("s3api", "put-public-access-block", "--bucket", b, "--public-access-block-configuration",
             "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true", parse=False)
    say("the bucket: every public access blocked; versioning left off")
    role = NAMES["instance_role"]
    if has(aws, "iam", "get-role", "--role-name", role) is None:
        aws.call("iam", "create-role", "--role-name", role, "--assume-role-policy-document",
                 open(os.path.join(FILES, "trust_ec2.json"), encoding="utf-8").read(), "--tags", "Key=project,Value=cubby")
        say(f"the instance role {role}: created")
    aws.call("iam", "put-role-policy", "--role-name", role, "--policy-name", "session-prefixes", "--policy-document",
             filled("policy_instance_role.json", {"bucket": b}), parse=False)
    if has(aws, "iam", "get-instance-profile", "--instance-profile-name", role) is None:
        aws.call("iam", "create-instance-profile", "--instance-profile-name", role)
        aws.call("iam", "add-role-to-instance-profile", "--instance-profile-name", role, "--role-name", role, parse=False)
    say(f"the instance role {role}: its policy reads and writes the 0144-* and 0161-* prefixes only; its profile is there")
    with tempfile.TemporaryDirectory() as d:
        new = K.lifecycle_files(SESSION_PREFIX, d)["rules"]["Rules"]
    old = (has(aws, "s3api", "get-bucket-lifecycle-configuration", "--bucket", b) or {}).get("Rules") or []
    rules = [r for r in old if r.get("ID") not in {n["ID"] for n in new}] + new
    aws.call("s3api", "put-bucket-lifecycle-configuration", "--bucket", b, "--lifecycle-configuration",
             json.dumps({"Rules": rules}), parse=False)
    say(f"the lifecycle: {[r['ID'] for r in new]} set; {len(rules) - len(new)} rule(s) already there were kept")


def like(aws, blocks, kind: str, src: str, say=print) -> None:
    """One template made from another's default version with its type alone changed (0161's ruling 7: "like the first
    in every line but its type"): nothing else of the account is read or changed."""
    tpl, base = blocks["templates"][kind], blocks["templates"][src]
    own = lambda d: {k: v for k, v in (d or {}).items() if not k.startswith("_")}   # noqa: E731 (Aws.template's _version)
    data = own(aws.template(base["name"]))
    if not data:
        raise SystemExit(f"no template {base['name']} to copy")
    data = dict(data, InstanceType=tpl["type"])
    now = own(aws.template(tpl["name"])) if has(aws, "ec2", "describe-launch-templates", "--launch-template-names",
                                                tpl["name"]) else None
    if now is None:
        aws.call("ec2", "create-launch-template", "--launch-template-name", tpl["name"], "--launch-template-data",
                 json.dumps(data), "--tag-specifications", "ResourceType=launch-template,Tags=[{Key=project,Value=cubby}]")
        say(f"the template {tpl['name']} ({tpl['type']}): created from {base['name']}, its type alone changed")
    elif now != data:
        n = aws.call("ec2", "create-launch-template-version", "--launch-template-name", tpl["name"],
                     "--launch-template-data", json.dumps(data))["LaunchTemplateVersion"]["VersionNumber"]
        aws.call("ec2", "modify-launch-template", "--launch-template-name", tpl["name"], "--default-version", str(n))
        say(f"the template {tpl['name']} ({tpl['type']}): version {n}, {base['name']}'s with its type, is now its default")
    else:
        say(f"the template {tpl['name']} ({tpl['type']}): already {base['name']}'s with its type; nothing changed")
    bad = L.template_faults(tpl["type"], aws.template(tpl["name"]), blocks["tag"])
    say(f"  the launcher's own check of it: {'passes' if not bad else bad}")


def templates(aws, cfg, blocks, a, say=print) -> None:
    if getattr(a, "only", None):                     # one template copied from --like's, the others untouched
        return like(aws, blocks, a.only, a.like, say)
    vpc = aws.call("ec2", "describe-vpcs", "--filters", "Name=is-default,Values=true")["Vpcs"][0]["VpcId"]
    found = aws.call("ec2", "describe-security-groups", "--filters", f"Name=group-name,Values={NAMES['group']}",
                     f"Name=vpc-id,Values={vpc}")["SecurityGroups"]
    if found:
        sg = found[0]
        if sg["IpPermissions"]:
            raise SystemExit(f"the group {NAMES['group']} has an inbound rule; it must have none")
    else:
        sg = aws.call("ec2", "create-security-group", "--group-name", NAMES["group"], "--vpc-id", vpc, "--description",
                      "order 0161: no inbound rule; the box reaches S3 outbound", "--tag-specifications",
                      "ResourceType=security-group,Tags=[{Key=project,Value=cubby}]")
        say(f"the security group {NAMES['group']}: created, no inbound rule")
    image = aws.call("ssm", "get-parameter", "--name", IMAGE)["Parameter"]["Value"]
    img = aws.call("ec2", "describe-images", "--image-ids", image)["Images"][0]
    say(f"the image: {img['Name']} ({image})")
    script = open(os.path.join(FILES, "user_data.sh"), encoding="utf-8").read()
    for k, v in (("@BUCKET@", cfg["bucket"]), ("@REGION@", cfg["region"]), ("@BOOT_STOP_MIN@", str(blocks["boot_stop_min"]))):
        script = script.replace(k, v)
    tags = [{"ResourceType": r, "Tags": [{"Key": k, "Value": v} for k, v in blocks["tag"].items()]}
            for r in ("instance", "volume", "network-interface")]
    for kind in ("cpu", "gpu"):                      # gpu_g6e is made by --only, a copy of gpu's (ruling 7)
        tpl = blocks["templates"][kind]
        data = {"ImageId": image, "InstanceType": tpl["type"], "IamInstanceProfile": {"Name": NAMES["instance_role"]},
                "InstanceInitiatedShutdownBehavior": "terminate", "SecurityGroupIds": [sg["GroupId"]],
                "MetadataOptions": {"HttpTokens": "required", "HttpEndpoint": "enabled", "HttpPutResponseHopLimit": 1,
                                    "InstanceMetadataTags": "enabled"},
                "BlockDeviceMappings": [{"DeviceName": img["RootDeviceName"],
                                         "Ebs": {"DeleteOnTermination": True, "Encrypted": True, "VolumeType": "gp3"}}],
                "UserData": base64.b64encode(script.encode("utf-8")).decode("ascii"), "TagSpecifications": tags}
        if has(aws, "ec2", "describe-launch-templates", "--launch-template-names", tpl["name"]) is None:
            aws.call("ec2", "create-launch-template", "--launch-template-name", tpl["name"], "--launch-template-data",
                     json.dumps(data), "--tag-specifications", "ResourceType=launch-template,Tags=[{Key=project,Value=cubby}]")
            say(f"the template {tpl['name']} ({tpl['type']}): created")
        else:
            n = aws.call("ec2", "create-launch-template-version", "--launch-template-name", tpl["name"],
                         "--launch-template-data", json.dumps(data))["LaunchTemplateVersion"]["VersionNumber"]
            aws.call("ec2", "modify-launch-template", "--launch-template-name", tpl["name"], "--default-version", str(n))
            say(f"the template {tpl['name']} ({tpl['type']}): version {n} is now its default")
        bad = L.template_faults(tpl["type"], aws.template(tpl["name"]), blocks["tag"])
        say(f"  the launcher's own check of it: {'passes' if not bad else bad}")


def managed(aws, v: dict, name: str, file: str, say) -> str:
    """A customer-managed policy made or brought up to the file; its ARN."""
    arn = f"arn:aws:iam::{v['account']}:policy/{name}"
    doc = filled(file, v)
    if has(aws, "iam", "get-policy", "--policy-arn", arn) is None:
        aws.call("iam", "create-policy", "--policy-name", name, "--policy-document", doc, "--tags", "Key=project,Value=cubby")
        say(f"the policy {name}: created")
    else:
        kept = aws.call("iam", "list-policy-versions", "--policy-arn", arn)["Versions"]
        if len(kept) >= 5:                               # IAM's cap: only then the oldest non-default one goes
            old = min((x for x in kept if not x["IsDefaultVersion"]), key=lambda x: int(x["VersionId"].lstrip("v")))
            aws.call("iam", "delete-policy-version", "--policy-arn", arn, "--version-id", old["VersionId"], parse=False)
        aws.call("iam", "create-policy-version", "--policy-arn", arn, "--policy-document", doc, "--set-as-default")
        say(f"the policy {name}: a new default version from {file}")
    return arn


def identity(aws, cfg, blocks, a, say=print) -> None:
    v = values(aws, cfg, blocks)
    if not all(v[f"lt_{k}"] for k in blocks["templates"]):
        raise SystemExit("the launcher's policy names every template by id: run `templates` first")
    arn = managed(aws, v, NAMES["launcher_policy"], "policy_launcher.json", say)
    user = NAMES["launcher"]
    if has(aws, "iam", "get-user", "--user-name", user) is None:
        aws.call("iam", "create-user", "--user-name", user, "--tags", "Key=project,Value=cubby")
        say(f"the user {user}: created, with no password and no access key (Nick sets its console sign-in)")
    aws.call("iam", "attach-user-policy", "--user-name", user, "--policy-arn", arn, parse=False)
    say(f"the user {user}: holds {NAMES['launcher_policy']} and nothing else of ours")


def budget(aws, cfg, blocks, a, say=print) -> None:
    if not cfg.get("alarm_address"):
        raise SystemExit("launch_0161.local.json has no alarm_address: the alarms' address is Nick's")
    v = values(aws, cfg, blocks)
    with tempfile.TemporaryDirectory() as d:
        paths = K.budget_files(a.amount, d, NAMES["budget"])
        alarms = json.load(open(paths["alarms"], encoding="utf-8"))
        for al in alarms:
            al["Subscribers"][0]["Address"] = cfg["alarm_address"]
        body = open(paths["budget"], encoding="utf-8").read()
    if has(aws, "budgets", "describe-budget", "--account-id", v["account"], "--budget-name", NAMES["budget"]) is None:
        aws.call("budgets", "create-budget", "--account-id", v["account"], "--budget", body,
                 "--notifications-with-subscribers", json.dumps(alarms), parse=False)
        say(f"the budget {NAMES['budget']}: ${a.amount:.2f} a month, alarms at {list(K.ALARMS)}%")
    else:
        say(f"the budget {NAMES['budget']}: already there, left as it is")
    deny = managed(aws, v, NAMES["deny_policy"], "policy_budget_deny.json", say)
    role = NAMES["budget_role"]
    if has(aws, "iam", "get-role", "--role-name", role) is None:
        aws.call("iam", "create-role", "--role-name", role, "--assume-role-policy-document",
                 filled("trust_budgets.json", v), "--tags", "Key=project,Value=cubby")
    aws.call("iam", "put-role-policy", "--role-name", role, "--policy-name", "attach-the-deny", "--policy-document",
             filled("policy_budget_role.json", v), parse=False)
    acts = aws.call("budgets", "describe-budget-actions-for-budget", "--account-id", v["account"], "--budget-name",
                    NAMES["budget"]).get("Actions") or []
    if acts:
        say(f"the budget action: already there ({acts[0]['ActionType']}, {acts[0]['Status']})")
        return
    aws.call("budgets", "create-budget-action", "--account-id", v["account"], "--budget-name", NAMES["budget"],
             "--notification-type", "ACTUAL", "--action-type", "APPLY_IAM_POLICY", "--action-threshold",
             "ActionThresholdValue=100,ActionThresholdType=PERCENTAGE", "--definition",
             json.dumps({"IamActionDefinition": {"PolicyArn": deny, "Users": [NAMES["launcher"]]}}),
             "--execution-role-arn", f"arn:aws:iam::{v['account']}:role/{role}", "--approval-model", "AUTOMATIC",
             "--subscribers", f"SubscriptionType=EMAIL,Address={cfg['alarm_address']}")
    say(f"the budget action: at 100% of actual spend, {NAMES['deny_policy']} is attached to {NAMES['launcher']} "
        "(APPLY_IAM_POLICY, automatic)")


def stage(aws, cfg, blocks, a, say=print) -> None:
    block = blocks["blocks"][a.block]
    dest = f"s3://{cfg['bucket']}/{block['prefix']}"
    with tempfile.TemporaryDirectory() as d:
        c = K.code_files(a.commit, d)
        for path in (c["archive"], c["archive"] + ".sha256"):
            aws.call("s3", "cp", path, f"{dest}/code/", "--only-show-errors", parse=False)
        say(f"{a.block}: the code of {c['commit'][:12]} ({c['bytes'] / 1e6:.1f} MB) is under {block['prefix']}/code/")
        if block["order"] == "0161" and not aws.keys(cfg["bucket"], f"{block['prefix']}/inputs/pod_inputs.json"):
            m = os.path.join(d, "pod_inputs.json")           # the kit reads a manifest before its first phase
            json.dump({"commit": c["commit"], "files": {}, "named": {}}, open(m, "w", encoding="utf-8"))
            aws.call("s3", "cp", m, f"{dest}/inputs/pod_inputs.json", "--only-show-errors", parse=False)
            say(f"{a.block}: an empty manifest is under {block['prefix']}/inputs/ (a test block has no inputs)")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    common = argparse.ArgumentParser(add_help=False)      # after the command, as the commands are written
    common.add_argument("--aws", default="aws", help="the aws command, where it is not on the PATH")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("account", "identity"):
        sub.add_parser(name, parents=[common])
    tp = sub.add_parser("templates", parents=[common])
    tp.add_argument("--only", help="make this template alone, a copy of --like's with its own type (ruling 7)")
    tp.add_argument("--like", default="gpu", help="the template --only copies (default: gpu)")
    sub.add_parser("budget", parents=[common]).add_argument("--amount", type=float, required=True)
    st = sub.add_parser("stage", parents=[common])
    st.add_argument("--block", required=True)
    st.add_argument("--commit", default="HEAD")
    a = ap.parse_args(argv)
    if not os.path.exists(L.LOCAL):                      # the first run: a private bucket name, kept at home only
        json.dump({"admin_profile": "", "region": "us-east-1",           # Nick's own IAM sign-in, never root
                   "bucket": f"cubby-{secrets.token_hex(6)}", "alarm_address": ""}, open(L.LOCAL, "w", encoding="utf-8"), indent=1)
        print(f"wrote {os.path.basename(L.LOCAL)} (git-ignored): check it, then run this again")
        return 1
    cfg, blocks = L.load_local(need=("admin_profile", "region", "bucket")), L.load_blocks()   # Nick's own sign-in
    aws = Aws(cfg["admin_profile"], cfg["region"], run=lambda cmd, **k: subprocess.run([a.aws, *cmd[1:]], **k))
    if str(aws.call("sts", "get-caller-identity").get("Arn", "")).endswith(":root"):
        print("refused: admin_profile signs in as the account's root; the setup runs with Nick's own IAM sign-in")
        return 2
    {"account": account, "templates": templates, "identity": identity, "budget": budget, "stage": stage}[a.cmd](aws, cfg, blocks, a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
