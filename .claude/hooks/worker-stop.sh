#!/bin/bash
# SubagentStop hook for gx-worker: blocks the stop while the agent's worktree has uncommitted changes.
# Fails open (missing jq, unknown worktree, repeated stop).
command -v jq >/dev/null 2>&1 || exit 0
input=$(cat) || exit 0
[ "$(printf '%s' "$input" | jq -r '.stop_hook_active // false' 2>/dev/null)" = "true" ] && exit 0
id=$(printf '%s' "$input" | jq -r '.agent_id // empty' 2>/dev/null)
[ -n "$id" ] || exit 0
root=${CLAUDE_PROJECT_DIR:-$(printf '%s' "$input" | jq -r '.cwd // empty' 2>/dev/null)}
wt="$root/.claude/worktrees/agent-$id"
[ -d "$wt" ] || exit 0
status=$(git -C "$wt" status --porcelain 2>/dev/null) || exit 0
[ -n "$status" ] || exit 0
paths=$(printf '%s\n' "$status" | head -5 | cut -c4- | tr '\n' ' ')
jq -n --arg r "uncommitted: ${paths}- commit the coherent part, or explain in the report why it stays uncommitted" '{decision: "block", reason: $r}'
exit 0
