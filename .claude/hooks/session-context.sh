#!/bin/bash
# SessionStart hook: a short status (at most 6 lines) printed as context. Fails open: any error prints nothing.
root=${CLAUDE_PROJECT_DIR:-$PWD}
git -C "$root" rev-parse --git-dir >/dev/null 2>&1 || exit 0

echo "GX: $(git -C "$root" rev-parse --abbrev-ref HEAD 2>/dev/null)@$(git -C "$root" rev-parse --short HEAD 2>/dev/null)"

ints=$(git -C "$root" for-each-ref --format='%(refname:short)@%(objectname:short)' 'refs/heads/*-int' 2>/dev/null | head -4 | tr '\n' ' ')
[ -n "$ints" ] && echo "Integration branches: $ints"

tag=$(git -C "$root" tag --list 'gx-*' --sort=-v:refname 2>/dev/null | head -1)
[ -n "$tag" ] && echo "Latest release tag: $tag"

wt="$root/.claude/worktrees"
if [ -d "$wt" ]; then
    total=0 dirty=0 removable=0
    for d in "$wt"/*/; do
        [ -e "$d/.git" ] || continue
        total=$((total + 1))
        if [ -n "$(git -C "$d" status --porcelain 2>/dev/null | head -1)" ]; then
            dirty=$((dirty + 1))
        elif git -C "$root" merge-base --is-ancestor "$(git -C "$d" rev-parse HEAD 2>/dev/null)" HEAD 2>/dev/null; then
            removable=$((removable + 1))
        fi
    done
    [ "$total" -gt 0 ] && echo "Agent worktrees: $total ($dirty dirty, $removable merged into HEAD and removable)"
fi
echo "Rules: .claude/rules; skills: gx-test, gx-brief, gx-integrate, gx-release, gx-map, gx-ideas."
exit 0
