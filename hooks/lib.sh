# shellcheck shell=bash
# Shared helpers for the jellison hooks. Sourced by the hook scripts, never run
# on its own.
#
# A feature is a slug with an intent at docs/sdlc/<slug>/intent.md, usually in
# a worktree at .worktrees/<slug> on branch feat/<slug>. Its review state lives
# next to the intent in review.md, whose YAML front matter holds status,
# blocked-reason, round, round-start, and reviewed. Hooks find a feature from
# those files and the repository's worktrees, so a worktree made by hand works.

# Path spec that leaves feature docs out of a diff.
NOT_DOCS=(-- . ':(exclude)docs/sdlc')

json_field() { jq -r "$1 // \"\"" <<<"$INPUT"; }

# Top level of the work tree that contains $1, or nothing.
toplevel() { git -C "$1" rev-parse --show-toplevel 2>/dev/null || true; }

# The repository the hook acts on: the one around the hook's cwd, else the one
# the session started in.
hook_repo() {
  local cwd top
  cwd=$(json_field .cwd)
  top=""
  [ -n "$cwd" ] && [ -d "$cwd" ] && top=$(toplevel "$cwd")
  if [ -z "$top" ] && [ -n "${CLAUDE_PROJECT_DIR:-}" ] && [ -d "$CLAUDE_PROJECT_DIR" ]; then
    top=$(toplevel "$CLAUDE_PROJECT_DIR")
  fi
  printf '%s' "$top"
}

common_dir() { git -C "$1" rev-parse --path-format=absolute --git-common-dir 2>/dev/null; }

# The default branch's name: origin/HEAD, else the first of main, master, and
# trunk that exists locally or on origin.
default_branch() {
  local b
  if b=$(git -C "$1" symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null); then
    printf '%s' "${b#origin/}"
    return 0
  fi
  for b in main master trunk; do
    if git -C "$1" show-ref --verify --quiet "refs/heads/$b" ||
      git -C "$1" show-ref --verify --quiet "refs/remotes/origin/$b"; then
      printf '%s' "$b"
      return 0
    fi
  done
  return 1
}

# A ref for the default branch to diff against: the local branch when it
# exists, else its origin copy.
base_ref() {
  local b
  b=$(default_branch "$1") || return 1
  if git -C "$1" show-ref --verify --quiet "refs/heads/$b"; then
    printf '%s' "$b"
  else
    printf 'origin/%s' "$b"
  fi
}

# One "<path>\t<branch>" line per worktree; branch is empty when detached.
worktrees() {
  git -C "$1" worktree list --porcelain 2>/dev/null | awk '
    /^worktree / { if (p != "") print p "\t" b; p = substr($0, 10); b = ""; next }
    /^branch / { b = substr($0, 8); sub(/^refs\/heads\//, "", b) }
    END { if (p != "") print p "\t" b }'
}

# The worktree holding feature $2: the one on feat/<slug>, else any worktree
# whose checkout has docs/sdlc/<slug>/intent.md. Pass the output of worktrees
# as $3 to look it up without listing the worktrees again.
feature_worktree() {
  local slug=$2 list path branch
  if [ $# -ge 3 ]; then list=$3; else list=$(worktrees "$1"); fi
  while IFS=$'\t' read -r path branch; do
    [ "$branch" = "feat/$slug" ] && [ -d "$path" ] && { printf '%s' "$path"; return 0; }
  done <<<"$list"
  while IFS=$'\t' read -r path branch; do
    [ -n "$path" ] && [ -f "$path/docs/sdlc/$slug/intent.md" ] && { printf '%s' "$path"; return 0; }
  done <<<"$list"
  return 1
}

# Every feature in the repository, one "<slug>\t<worktree>\t<branch>" line each.
# Pass the output of worktrees as $2 to skip listing them again.
features() {
  local list path branch f slug
  if [ $# -ge 2 ]; then list=$2; else list=$(worktrees "$1"); fi
  while IFS=$'\t' read -r path branch; do
    [ -n "$path" ] && [ -d "$path/docs/sdlc" ] || continue
    for f in "$path"/docs/sdlc/*/intent.md; do
      [ -f "$f" ] || continue
      slug=$(basename "$(dirname "$f")")
      printf '%s\t%s\t%s\n' "$slug" "$path" "$branch"
    done
  done <<<"$list"
}

# The slug of the feature branch checked out in $1, if it is feat/<slug>.
branch_slug() {
  local b
  b=$(git -C "$1" symbolic-ref --quiet --short HEAD 2>/dev/null) || return 1
  case $b in feat/?*) printf '%s' "${b#feat/}" ;; *) return 1 ;; esac
}

# Field $2 from the YAML front matter of review file $1; empty when missing.
review_field() {
  [ -f "$1" ] || return 0
  awk -v k="$2" '
    NR == 1 { if ($0 != "---") exit; next }
    $0 == "---" { exit }
    index($0, k ":") == 1 {
      v = substr($0, length(k) + 2)
      gsub(/^[[:space:]]+|[[:space:]]+$/, "", v)
      gsub(/^["'\'']|["'\'']$/, "", v)
      print v
      exit
    }' "$1"
}

# Standard input as one line of at most $1 characters, with control characters
# turned into spaces, for repository text that goes into session context.
clean_text() {
  local s
  s=$(tr '[:cntrl:]' ' ' | tr -s ' ')
  s=${s# }
  s=${s% }
  if [ "${#s}" -gt "$1" ]; then s="${s:0:$1}..."; fi
  printf '%s' "$s"
}

# Counts for the acceptance criteria in intent file $1, printed as
# "<total> <checked> <open> <checked-without-evidence>". A criterion starts at
# a "- [ ]" or "- [x]" item and runs until the next list item, a blank line, or
# a heading, so a criterion wrapped over several lines counts once and its
# "(verified:" may sit on any of its lines.
criteria_stats() {
  [ -f "$1" ] || { echo "0 0 0 0"; return 0; }
  awk '
    function flush() {
      if (state == "") return
      total++
      if (state == "open") open++
      else { done++; if (index(text, "(verified:") == 0) bare++ }
      state = ""; text = ""
    }
    /^[[:space:]]*[-*+] \[[ xX]\]/ {
      flush()
      state = ($0 ~ /^[[:space:]]*[-*+] \[ \]/) ? "open" : "done"
      text = $0
      next
    }
    /^[[:space:]]*$/ || /^#/ || /^[[:space:]]*([-*+]|[0-9]+[.)])[[:space:]]/ { flush(); next }
    state != "" { text = text " " $0 }
    END { flush(); printf "%d %d %d %d\n", total, done, open, bare }' "$1"
}

# True when review.md in worktree $1 for slug $2 records a review that still
# covers HEAD: the reviewed commit is an ancestor and no code outside docs/sdlc
# changed since. Commits that only touch docs/sdlc leave a review current.
review_current() {
  local wt=$1 slug=$2 reviewed
  reviewed=$(review_field "$wt/docs/sdlc/$slug/review.md" reviewed)
  [ -n "$reviewed" ] || return 1
  git -C "$wt" merge-base --is-ancestor "$reviewed" HEAD 2>/dev/null || return 1
  git -C "$wt" diff --quiet "$reviewed" HEAD "${NOT_DOCS[@]}"
}

# The next review round's range and floor, as a sentence. The round policy
# here must match the one stated in skills/build/SKILL.md, which Claude follows
# before each round; this echoes it when the Stop hook holds the session. $3
# is the default branch ref, or empty when it is unknown.
next_round() {
  local wt=$1 slug=$2 base=$3 file round start floor
  file="$wt/docs/sdlc/$slug/review.md"
  round=$(review_field "$file" round)
  start=$(review_field "$file" round-start)
  case $round in '' | *[!0-9]*) round=1 ;; esac
  if [ "$round" -ge 2 ] && [ -n "$start" ] && git -C "$wt" merge-base --is-ancestor "$start" HEAD 2>/dev/null; then
    floor=critical
    [ "$round" -ne 2 ] || floor=nice-to-have
    printf 'Round %s reviews %s..HEAD with --min %s.' "$round" "${start:0:12}" "$floor"
  else
    printf 'Round 1 reviews %s...HEAD (the whole branch) with no floor, and every finding gets fixed.' "${base:-<default-branch>}"
  fi
}

# One line per unmet condition of the build gate; nothing when it passes. $3
# is the default branch ref; when it is empty the change check is skipped
# (never diff against HEAD, which would always look empty), and the caller
# says so.
gate_failures() {
  local wt=$1 slug=$2 base=$3 intent open bare head
  intent="$wt/docs/sdlc/$slug/intent.md"
  if [ ! -f "$intent" ]; then
    echo "docs/sdlc/$slug/intent.md is missing"
  else
    read -r _ _ open bare <<<"$(criteria_stats "$intent")"
    [ "$open" -eq 0 ] || echo "$open acceptance criteria in intent.md are not checked off"
    [ "$bare" -eq 0 ] || echo "$bare checked criteria have no evidence: end each with '(verified: <how>)'"
  fi
  [ -z "$(git -C "$wt" status --porcelain)" ] || echo "the worktree has uncommitted changes"
  if [ -n "$base" ] && git -C "$wt" diff --quiet "$base...HEAD" "${NOT_DOCS[@]}"; then
    echo "the branch has no change outside docs/sdlc yet"
  fi
  if ! review_current "$wt" "$slug"; then
    head=$(git -C "$wt" rev-parse --short=12 HEAD)
    echo "no passing review covers HEAD $head: finish the review rounds, then record 'reviewed' in docs/sdlc/$slug/review.md. $(next_round "$wt" "$slug" "$base")"
  fi
}

# Where a build session records which feature it holds: a file named for the
# session, outside any repository, so a session that later works in another
# repository still finds it. Line 1 is the repository's git common dir, line 2
# the slug. Keyed by session, so parallel sessions don't hold each other, and
# kept in a per-user directory. Prints nothing and fails when the session id
# is unusable or the directory can't be made ours.
session_marker() {
  local id dir
  id=$(printf '%s' "$1" | tr -c 'A-Za-z0-9._-' '_')
  case $id in '' | . | ..) return 1 ;; esac
  dir=$(marker_dir) || return 1
  printf '%s/%s' "$dir" "$id"
}

# The path of the per-user directory for session markers.
marker_dir_path() {
  local tmp="${TMPDIR:-/tmp}"
  printf '%s/jellison-build-%s' "${tmp%/}" "$(id -u)"
}

# The per-user directory for session markers, created mode 700 if missing.
# Fails when it exists but isn't ours, is a symlink, or can't be locked down.
marker_dir() {
  local dir
  dir=$(marker_dir_path)
  if [ ! -d "$dir" ]; then
    (umask 077 && mkdir -p "$dir") 2>/dev/null || return 1
  fi
  [ -O "$dir" ] && [ ! -L "$dir" ] || return 1
  chmod 700 "$dir" 2>/dev/null || return 1
  printf '%s' "$dir"
}

# The message for a refused default-branch lookup.
# shellcheck disable=SC2034 # used by the hooks that source this file
NO_DEFAULT_BRANCH="can't determine the default branch; set origin/HEAD (git remote set-head origin -a) or create main"

# Entry gate parsing shared by build-gate and land-gate. Reads the hook input
# into INPUT and sets event, args, and the refuse function for skill $1
# (such as jellison:build), whose refusals start with "$2 refused: ". Returns
# 1 when the hook is not about that skill, so the caller exits.
# shellcheck disable=SC2034 # event and args are for the calling hook
skill_gate() {
  local name
  INPUT=$(cat)
  event=$(json_field .hook_event_name)
  case $event in
    UserPromptExpansion)
      name=$(json_field .command_name)
      args=$(json_field .command_args)
      ;;
    PreToolUse)
      name=$(json_field .tool_input.skill)
      args=$(json_field .tool_input.args)
      ;;
    *) return 1 ;;
  esac
  name=${name#/}
  [ "$name" = "$1" ] || return 1
  GATE_LABEL=$2
}

# Refuse the gated skill with message $1 and end the hook.
refuse() {
  local msg="$GATE_LABEL refused: $1"
  if [ "$event" = PreToolUse ]; then emit_deny "$msg"; else emit_block "$msg"; fi
  exit 0
}

emit_block() { jq -n --arg r "$1" '{decision: "block", reason: $r}'; }

emit_deny() {
  jq -n --arg r "$1" '{hookSpecificOutput: {hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: $r}}'
}
