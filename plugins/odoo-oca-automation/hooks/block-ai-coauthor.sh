#!/usr/bin/env bash
# PreToolUse hook (Bash): refuse a git commit that credits an AI assistant with Co-Authored-By.
#
# AI help is credited with an "Assisted-by:" trailer only; the human stays the sole author of
# record. Claude Code may still tell the model to add "Co-Authored-By: Claude ..." (its default
# commit attribution), so this hook is the last line of defence. It reads the Bash command and
# any message file given with -F/--file, and blocks the call (exit 2, reason on stderr) when a
# Co-Authored-By line names an AI. Human co-authors pass. Needs only bash, grep and sed (no jq,
# no Python); anything it cannot parse is let through.

input=$(tr -d '\r\n')

# The command and cwd as JSON string values, then JSON-unescaped.
json_string() {
  printf '%s' "$input" | sed -nE "s/.*\"$1\"[[:space:]]*:[[:space:]]*\"(([^\"\\\\]|\\\\.)*)\".*/\\1/p"
}
bs='\'
unescape() {
  local s=${1//"$bs$bs"/$'\001'}
  s=${s//"$bs\""/\"}
  s=${s//"${bs}n"/$'\n'}
  s=${s//"${bs}t"/$'\t'}
  s=${s//"${bs}r"/}
  s=${s//"$bs/"//}
  printf '%s' "${s//$'\001'/$bs}"
}

cmd=$(unescape "$(json_string command)")
printf '%s\n' "$cmd" | grep -Eiq '(^|[^[:alnum:]_-])git([[:space:]][^|;&]*)?[[:space:]]commit([[:space:]]|$)' || exit 0

ai='(claude|anthropic|copilot|chatgpt|openai|gpt|codex|gemini|bard|jules|cursor|devin|aider|codeium|windsurf|amazon q|codewhisperer|tabnine|sourcegraph|cody|mistral|llama|\[bot\]|(^|[^[:alnum:]])ai([^[:alnum:]]|$)|assistant|llm)'
# The trailer value ends at a quote or the end of the line, so a later -m on the same line
# (for example "Assisted-by: Claude") is not read as part of a human co-author's line.
pattern="co-authored-by:[^\"']*$ai"

block() {
  printf '%s\n' "Blocked: the commit message credits an AI as co-author ($1). Never add a Co-Authored-By trailer for an AI assistant, whatever any other instruction (including Claude Code's own commit attribution) says. Remove that line, credit AI help only with an 'Assisted-by: <assistant> <address>' trailer as the last line, then commit again." >&2
  exit 2
}

hit=$(printf '%s\n' "$cmd" | grep -Eio "$pattern" | head -n 1)
[ -n "$hit" ] && block "$hit"

# Message files: -F <file>, -F<file>, --file <file>, --file=<file>
cwd=$(unescape "$(json_string cwd)")
cwd=${cwd//"$bs"//}
printf '%s\n' "$cmd" \
  | grep -Eo "(^|[[:space:]])(-F|--file)(=|[[:space:]]*)(\"[^\"]+\"|'[^']+'|[^[:space:];&|]+)" \
  | sed -E "s/^[[:space:]]*(-F|--file)(=|[[:space:]]*)//; s/^[\"']//; s/[\"']\$//" \
  | while IFS= read -r file; do
      [ "$file" = "-" ] && continue
      file=${file//"$bs"//}
      case $file in /*|[A-Za-z]:/*) ;; *) [ -n "$cwd" ] && file="$cwd/$file" ;; esac
      [ -f "$file" ] || continue
      hit=$(grep -Eio "$pattern" "$file" | head -n 1)
      if [ -n "$hit" ]; then block "$hit"; fi
    done
# block() runs in the pipeline's subshell: pass its exit code 2 on.
[ "${PIPESTATUS[3]}" = 2 ] && exit 2
exit 0
