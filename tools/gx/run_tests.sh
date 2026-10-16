#!/bin/bash
# Runs the GX scripted tests, 4 at a time, one log per test, then a summary.
# usage: tools/gx/run_tests.sh [test.py ...]     (default: every tools/gx/tests/*/*.py)
# env:   GX_PYTHON (python with pyboy, pillow, numpy), GX_WORKDIR (scratch dir for the
#        ROM copies, never the repo), GX_LOGS (default: $GX_WORKDIR/logs)
set -u
cd "$(dirname "$0")/../.."
: "${GX_PYTHON:?set GX_PYTHON to a python with pyboy, pillow and numpy}"
: "${GX_WORKDIR:?set GX_WORKDIR to a scratch directory}"
LOGS=${GX_LOGS:-$GX_WORKDIR/logs}
mkdir -p "$LOGS" && rm -f "$LOGS/_status.txt"
tests=("$@")
[ ${#tests[@]} -eq 0 ] && tests=(tools/gx/tests/*/*.py)
export GX_PYTHON GX_WORKDIR LOGS
printf '%s\n' "${tests[@]}" | xargs -P 4 -I{} sh -c \
    'n=$(basename {} .py); timeout 1800 "$GX_PYTHON" {} > "$LOGS/$n.log" 2>&1; echo "$n exit=$?" >> "$LOGS/_status.txt"'
fail=0
for t in "${tests[@]}"; do
    n=$(basename "$t" .py)
    st=$(grep "^$n exit=" "$LOGS/_status.txt" | cut -d= -f2)
    fails=$(grep -c '^FAIL' "$LOGS/$n.log")
    printf '%-28s exit %s, %s FAIL\n' "$n" "$st" "$fails"
    [ "$st" != 0 ] || [ "$fails" != 0 ] && fail=1
done
exit $fail
