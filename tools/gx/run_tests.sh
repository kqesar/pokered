#!/bin/bash
# Runs the GX scripted tests, GX_JOBS at a time, one log per test, then a summary
# with the time of each test. Exit status 1 if a test failed (the CI relies on it).
# usage: tools/gx/run_tests.sh [test.py ...]     (default: every tools/gx/tests/*/*.py)
# env:   GX_PYTHON (python with pyboy, pillow, numpy: tools/gx/requirements.txt),
#        GX_WORKDIR (scratch dir for the ROM copies: refused inside a git checkout or under /tmp),
#        GX_LOGS (default: $GX_WORKDIR/logs), GX_JOBS (default: 4),
#        GX_OUT (screenshots and videos, default: ~/Images/pokemon-gx-tests)
set -u
cd "$(dirname "$0")/../.." || exit 1
: "${GX_PYTHON:?set GX_PYTHON to a python with pyboy, pillow and numpy}"
: "${GX_WORKDIR:?set GX_WORKDIR to a scratch directory}"
# the workdir holds ROM copies that PyBoy writes saves next to: never in a git checkout, never in /tmp (a RAM tmpfs)
wd=$(realpath -m "$GX_WORKDIR")
case "$wd" in
    /tmp|/tmp/*) echo "run_tests.sh: GX_WORKDIR=$GX_WORKDIR is under /tmp (RAM tmpfs); use a scratch directory such as /var/tmp/gx/<step>" >&2; exit 2 ;;
esac
p=$wd
while [ ! -d "$p" ] && [ "$p" != / ]; do p=$(dirname "$p"); done
if git -C "$p" rev-parse --show-toplevel >/dev/null 2>&1; then
    echo "run_tests.sh: GX_WORKDIR=$GX_WORKDIR is inside a git checkout; use a scratch directory outside any checkout (e.g. /var/tmp/gx/<step>)" >&2
    exit 2
fi
LOGS=${GX_LOGS:-$GX_WORKDIR/logs}
mkdir -p "$LOGS" && rm -f "$LOGS/_status.txt"
tests=("$@")
[ ${#tests[@]} -eq 0 ] && tests=(tools/gx/tests/*/*.py)
export GX_PYTHON GX_WORKDIR LOGS
# shellcheck disable=SC2016 # the single-quoted script is expanded by sh -c
printf '%s\n' "${tests[@]}" | xargs -P "${GX_JOBS:-4}" -I{} sh -c \
    'n=$(basename {} .py); s=$(date +%s); timeout 1800 "$GX_PYTHON" {} > "$LOGS/$n.log" 2>&1; rc=$?
     echo "$n exit=$rc time=$(( $(date +%s) - s ))" >> "$LOGS/_status.txt"'
fail=0
for t in "${tests[@]}"; do
    n=$(basename "$t" .py)
    line=$(grep "^$n exit=" "$LOGS/_status.txt")
    st=${line#*exit=}; st=${st%% *}
    secs=${line#*time=}
    fails=$(grep -c '^FAIL' "$LOGS/$n.log")
    printf '%-28s exit %s, %s FAIL, %4ss\n' "$n" "$st" "$fails" "$secs"
    [ "$st" != 0 ] || [ "$fails" != 0 ] && fail=1
done
exit $fail
