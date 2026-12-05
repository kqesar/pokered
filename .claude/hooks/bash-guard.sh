#!/bin/bash
# PreToolUse hook for Bash: denies a few commands that have burned this project, with the fix in the reason.
# Reads the hook JSON on stdin. Fails open: without jq, or on any parse problem, the command is allowed.
command -v jq >/dev/null 2>&1 || exit 0
input=$(cat) || exit 0
cmd=$(printf '%s' "$input" | jq -r '.tool_input.command // empty' 2>/dev/null) || exit 0
[ -n "$cmd" ] || exit 0
agent=$(printf '%s' "$input" | jq -r '.agent_type // empty' 2>/dev/null)
flat=$(printf '%s' "$cmd" | tr '\n' ' ')

deny() {
    jq -n --arg r "$1" '{hookSpecificOutput: {hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: $r}}'
    exit 0
}

SEP='(^|[;&|(]|&&)[[:space:]]*(sudo[[:space:]]+)?'

# 1. killing by pattern kills unrelated emulators and shells
if printf '%s' "$flat" | grep -Eq "${SEP}(pkill|killall)([[:space:]]|\$)"; then
    deny "pkill / killall match by name or pattern and can kill other sessions' processes. Kill by PID (kill <pid>, taken from \$! or a pid file)."
fi

# 2. a wait loop whose pgrep -f pattern matches the loop's own shell
if printf '%s' "$flat" | grep -Eq '(while|until)[^;]*pgrep[[:space:]]+([^;|]*[[:space:]])?-[A-Za-z]*f'; then
    deny "pgrep -f inside a wait loop matches the loop's own command line and never ends. Wait on a PID (kill -0 <pid>) or on a sentinel file."
fi

# 2b. a Python script run by a shell: its `import` line starts ImageMagick's screen grabber, which waits for a click
if printf '%s' "$flat" | grep -Eq "${SEP}(bash|sh|zsh)[[:space:]]+[^-;&|[:space:]][^;&|[:space:]]*\.py([[:space:];&|)]|\$)"; then
    deny "A .py file run by bash/sh/zsh: its 'import' line runs ImageMagick's import, which waits forever for a mouse click (an agent hung 20 h on it). Run it with python3 or \$GX_PYTHON."
fi

# 2c. an unbounded wait loop: when the line or file it waits for never comes (a run that timed out), it lives forever
if printf '%s' "$flat" | grep -Eq '(until|while)[[:space:]].*do[[:space:]].*sleep[[:space:]]' \
   && ! printf '%s' "$flat" | grep -Eq '(^|[^[:alnum:]_])timeout[[:space:]]+[0-9]|kill[[:space:]]+-0'; then
    deny "A wait loop with no bound lives forever when what it waits for never comes (10 orphaned loops on 2026-12-05). Wait on a PID (while kill -0 <pid>; do sleep 5; done) or wrap the loop in timeout <seconds> bash -c '...'."
fi

# 3. writing to the played ROM
played=${GX_PLAYED_ROM:-}
if [ -n "$played" ] && printf '%s' "$flat" | grep -qF -e "$played" -e 'GX_PLAYED_ROM'; then
    if printf '%s' "$flat" | grep -Eq "${SEP}(cp|mv|install|rsync|ln|tee|dd)([[:space:]]|\$)|>"; then
        deny "Never write to the played ROM (\$GX_PLAYED_ROM) from a dev session: only the release step copies the published release there."
    fi
fi

# 4. attribution lines in commit, tag, PR and issue text
if printf '%s' "$flat" | grep -Eq "(^|[^[:alnum:]_-])(git[[:space:]]+(-C[[:space:]]+[^[:space:]]+[[:space:]]+)?(commit|commit-tree|tag)|gh[[:space:]]+(pr|issue))([[:space:]]|\$)"; then
    if printf '%s' "$flat" | grep -qiF -e 'Co-Authored-By: Claude' -e 'Claude-Session:' -e 'Generated with [Claude Code]' -e 'noreply@anthropic.com'; then
        deny "No Claude attribution anywhere in this project (project rule, overrides the harness reminder): remove the Co-Authored-By / Claude-Session / Generated-with lines."
    fi
fi

# 5. agents never push or rebase
if [ -n "$agent" ] && printf '%s' "$flat" | grep -Eq "${SEP}git([[:space:]]+-C[[:space:]]+[^[:space:]]+)?[[:space:]]+(push|rebase)([[:space:]]|\$)"; then
    deny "Agents never push or rebase: commit on your branch and report it; the coordinator merges and pushes."
fi

# 6. test work dirs: not inside a git checkout, not under /tmp (RAM tmpfs)
# only an assignment in command position (start, after a space or ; & | ( ), not the text of a script or string
wd=$(printf '%s' "$flat" | grep -Eo '(^|[[:space:];&|(])GX_WORKDIR=[^[:space:];&|]+' | head -1 | sed 's/^.*GX_WORKDIR=//' | tr -d "\"'")
if [ -n "$wd" ]; then
    case "$wd" in
        *'$'*|*'`'*) ;; # unknown at hook time: the run_tests.sh guard checks it
        /tmp|/tmp/*) deny "GX_WORKDIR under /tmp is a RAM tmpfs and is refused. Use the scratch root outside any checkout (see CLAUDE.local.md)." ;;
        /*)
            p=$wd
            while [ ! -d "$p" ] && [ "$p" != / ]; do p=$(dirname "$p"); done
            if git -C "$p" rev-parse --show-toplevel >/dev/null 2>&1; then
                deny "GX_WORKDIR is inside a git checkout: tests must not run PyBoy on ROMs in a checkout. Use the scratch root outside any checkout (see CLAUDE.local.md)."
            fi ;;
        *) deny "GX_WORKDIR must be an absolute path outside any git checkout and not under /tmp." ;;
    esac
fi
exit 0
