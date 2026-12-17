#!/bin/sh
# Certus SessionStart hook: report missing tools in one short line. Never blocks, prints nothing
# when everything is there. Silence it with CERTUS_QUIET_PREREQS=1.
[ "${CERTUS_QUIET_PREREQS:-}" = "1" ] && exit 0

have() { command -v "$1" >/dev/null 2>&1; }
missing=""
add() { missing="${missing:+$missing, }$1"; }

have python3 || add "python3 (Certus tools and Stop hook)"
{ have lean && have lake; } || have elan || add "lean/lake via elan (lean-bridge, lean-lsp MCP)"
have uvx || add "uvx from uv (Certus MCP servers)"
have cadical || [ -n "${CADICAL:-}" ] || add "cadical (sat-certificate)"
have drat-trim || [ -n "${DRATTRIM:-}" ] || add "drat-trim (sat-certificate)"

[ -z "$missing" ] && exit 0
msg="Certus: not found on PATH: $missing. Related skills/MCP servers will not work until installed (see the Certus README, Prerequisites). CERTUS_QUIET_PREREQS=1 hides this."
# The message contains no double quotes or backslashes, so it is valid inside a JSON string.
printf '{"systemMessage": "%s", "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "%s"}}\n' "$msg" "$msg"
exit 0
