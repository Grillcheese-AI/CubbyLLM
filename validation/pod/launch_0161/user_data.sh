#!/bin/bash
# user_data.sh -- order 0161: what a box does at its first boot, with no one at a console. It is the launch
# template's user data; launch_0161_setup.py fills in @BUCKET@, @REGION@ and @BOOT_STOP_MIN@. Nothing secret is here
# and no key reaches the box: S3 is read through the instance role.
#
# The launcher names the work in the instance's tags (read through IMDSv2): prefix, block, until, commit.
#   1. the box's own stop, first: `shutdown -h +@BOOT_STOP_MIN@`. The kit replaces it with the ceiling's stop.
#   2. the code archive from s3://<bucket>/<prefix>/code/, its sha256 checked, its commit checked against the tag.
#   3. the instance's NVMe as the work folder (the image's mount, else made here; a CPU box has none).
#   4. a Python with boto3 (and, on a box with a card and no torch, the block list's gpu_pip).
#   5. the kit, as the image's own user, with the block's plan and --until.
# Any failure before the kit: why goes to s3://<bucket>/<prefix>/boot/<instance>.log and the box stops in 2 minutes.
set -u
shutdown -h +@BOOT_STOP_MIN@
BUCKET='@BUCKET@'
REGION='@REGION@'
LOG=/var/log/cubby_boot.log
exec > >(tee -a "$LOG") 2>&1
echo "boot: $(date -u '+%F %T') UTC; the first stop is in @BOOT_STOP_MIN@ minutes"
PREFIX=''
IID='unknown'

send_log() {
  [ -n "$PREFIX" ] && aws s3 cp "$LOG" "s3://$BUCKET/$PREFIX/boot/$IID.log" --region "$REGION" --only-show-errors
}
fail() {
  echo "boot failed: $*"
  send_log
  shutdown -h +2
  exit 1
}

IMDS=http://169.254.169.254/latest
TOKEN=$(curl -sf -X PUT "$IMDS/api/token" -H 'X-aws-ec2-metadata-token-ttl-seconds: 300') || fail "no IMDSv2 token"
meta() { curl -sf -H "X-aws-ec2-metadata-token: $TOKEN" "$IMDS/meta-data/$1"; }
IID=$(meta instance-id) || fail "no instance id"
PREFIX=$(meta tags/instance/prefix) || { PREFIX=''; fail "no prefix tag (the template must turn instance tags on in the metadata)"; }
BLOCK=$(meta tags/instance/block) || fail "no block tag"
UNTIL=$(meta tags/instance/until) || fail "no until tag"
COMMIT=$(meta tags/instance/commit) || fail "no commit tag"
[[ "$PREFIX" =~ ^[0-9]{4}-[a-z0-9-]{1,40}$ ]] || { PREFIX=''; fail "the prefix tag is not a session prefix"; }
[[ "$BLOCK" =~ ^[a-z0-9_]{1,40}$ ]] || fail "the block tag is not a block's name"
[[ "$UNTIL" =~ ^[a-z]{1,12}$ ]] || fail "the until tag is not a phase"
[[ "$COMMIT" =~ ^[0-9a-f]{12}$ ]] || fail "the commit tag is not 12 hex digits"
echo "box $IID: block $BLOCK, until $UNTIL, prefix $PREFIX, commit $COMMIT, type $(meta instance-type)"
# order 0182's tunnel needs the image to run the Session Manager agent: the log says whether it does (nothing is started)
SSM='no unit on this image'
for unit in amazon-ssm-agent snap.amazon-ssm-agent.amazon-ssm-agent; do
  systemctl cat "$unit.service" >/dev/null 2>&1 && { SSM="$unit, $(systemctl is-active "$unit.service" 2>/dev/null)"; break; }
done
echo "session manager agent: $SSM"

RUNAS=root
for u in ubuntu ec2-user; do id "$u" >/dev/null 2>&1 && { RUNAS=$u; break; }; done

# the work folder: the image's own mount of the instance store, else an unused NVMe instance store, else the root disk
WORK=''
if mountpoint -q /opt/dlami/nvme; then
  WORK=/opt/dlami/nvme/kit
else
  DISK=$(lsblk -dno NAME,MODEL | awk '/Instance Storage/ {print $1; exit}')
  if [ -n "$DISK" ] && [ -z "$(lsblk -no MOUNTPOINT "/dev/$DISK" | tr -d '[:space:]')" ]; then
    mkfs.ext4 -q -F "/dev/$DISK" && mkdir -p /mnt/nvme && mount "/dev/$DISK" /mnt/nvme || fail "the NVMe /dev/$DISK could not be mounted"
    WORK=/mnt/nvme/kit
  fi
fi
[ -n "$WORK" ] || { WORK=/var/tmp/cubby/kit; echo "no instance store on this box: the work folder is on the root disk"; }
SRC=$(dirname "$WORK")/CubbyLLM
mkdir -p "$WORK" "$SRC" && chown -R "$RUNAS" "$(dirname "$WORK")" || fail "the work folder $WORK could not be made"
echo "work $WORK; code $SRC; the kit runs as $RUNAS"

cd "$SRC" || fail "no $SRC"
aws s3 cp "s3://$BUCKET/$PREFIX/code/" . --recursive --region "$REGION" --only-show-errors || fail "the code archive could not be fetched from the prefix"
ARCHIVE="code-$COMMIT.tar.gz"
[ -f "$ARCHIVE" ] && [ -f "$ARCHIVE.sha256" ] || fail "no $ARCHIVE and its .sha256 under code/"
sha256sum -c "$ARCHIVE.sha256" || fail "the archive's sha256 does not match"
GOT=$(gzip -dc "$ARCHIVE" | git get-tar-commit-id) || fail "the archive names no commit"
[ "${GOT:0:12}" = "$COMMIT" ] || fail "the archive is commit ${GOT:0:12}, the launcher asked for $COMMIT"
tar xzf "$ARCHIVE" || fail "the archive could not be unpacked"
chown -R "$RUNAS" "$SRC"
PLAN=$(python3 - "$BLOCK" <<'EOF'
import json, sys
print(json.load(open("validation/pod/launch_0161/blocks.json"))["blocks"][sys.argv[1]]["plan"])
EOF
) || fail "the block $BLOCK is not in this commit's blocks.json"
[ -f "$PLAN" ] || fail "the block's plan $PLAN is not in this commit"

# a Python with boto3; on a box with a card, torch too when the image has none
VENV=$(dirname "$WORK")/venv
PY=''
for cand in /opt/pytorch/bin/python python3; do
  command -v "$cand" >/dev/null 2>&1 && "$cand" -c 'import boto3' 2>/dev/null && { PY=$(command -v "$cand"); break; }
done
if [ -z "$PY" ]; then
  python3 -m venv --system-site-packages "$VENV" 2>/dev/null || { apt-get update -qq && apt-get install -y -qq python3-venv >/dev/null && python3 -m venv --system-site-packages "$VENV"; } || fail "no venv could be made"
  "$VENV/bin/pip" install -q boto3 || fail "boto3 could not be installed"
  PY="$VENV/bin/python"
fi
if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi >/dev/null 2>&1 && ! "$PY" -c 'import torch' 2>/dev/null; then
  [ -x "$VENV/bin/pip" ] || python3 -m venv --system-site-packages "$VENV" || fail "no venv could be made for torch"
  python3 - <<'EOF' | while read -r line; do "$VENV/bin/pip" install -q $line || exit 1; done || fail "the GPU packages could not be installed"
import json
print("\n".join(["boto3"] + json.load(open("validation/pod/launch_0161/blocks.json"))["gpu_pip"]))
EOF
  PY="$VENV/bin/python"
fi
chown -R "$RUNAS" "$(dirname "$WORK")"
echo "python $PY: $("$PY" -c 'import sys, boto3; print(sys.version.split()[0], "boto3", boto3.__version__)')"

# the kit, outside cloud-init, as the image's user; its output goes up when it exits, whatever its end
cat > "$(dirname "$WORK")/run_kit.sh" <<EOF
#!/bin/bash
cd "$SRC"
export AWS_DEFAULT_REGION="$REGION"
"$PY" -u validation/pod/kit_0144.py --plan "$PLAN" --work "$WORK" --remote "s3://$BUCKET/$PREFIX" --until "$UNTIL" >> "$WORK/kit.out" 2>&1
echo "the kit exited \$? at \$(date -u '+%F %T') UTC" >> "$WORK/kit.out"
aws s3 cp "$WORK/kit.out" "s3://$BUCKET/$PREFIX/boot/$IID.kit.out" --region "$REGION" --only-show-errors
EOF
chmod +x "$(dirname "$WORK")/run_kit.sh"
echo "starting the kit: --plan $PLAN --until $UNTIL"
send_log
systemd-run --unit=cubby-kit --uid="$RUNAS" --working-directory="$SRC" "$(dirname "$WORK")/run_kit.sh" || fail "the kit could not be started"
