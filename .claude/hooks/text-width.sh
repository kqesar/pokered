#!/bin/bash
# PostToolUse hook for Edit|Write: after an .asm file is written, run the text-width linter on it.
# A too-wide line prints at most 5 lines on stderr and exits 2, which shows Claude the problem. Fails open.
command -v jq >/dev/null 2>&1 || exit 0
input=$(cat) || exit 0
file=$(printf '%s' "$input" | jq -r '.tool_input.file_path // empty' 2>/dev/null) || exit 0
case "$file" in
    *.asm) ;;
    *) exit 0 ;;
esac
[ -f "$file" ] || exit 0
top=$(git -C "$(dirname "$file")" rev-parse --show-toplevel 2>/dev/null) || exit 0
checker="$top/tools/gx/check_text.py"
[ -f "$checker" ] || exit 0
out=$(python3 "$checker" "$file" 2>&1)
rc=$?
issues=$(printf '%s\n' "$out" | grep -E '^[^ ]+:[0-9]+: ' | head -5)
if [ "$rc" -eq 1 ] && [ -n "$issues" ]; then
    printf '%s\n' "$issues" >&2
    echo "Text line too wide (max 18 tiles, 17 before a button wait): shorten it, then rerun tools/gx/check_text.py." >&2
    exit 2
fi
exit 0
