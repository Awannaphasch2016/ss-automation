#!/bin/bash
# spawn-and-observe.sh
#
# Spawns a fresh Claude Code instance with the current project's config
# (settings.json, .mcp.json) and captures its behavior for analysis.
#
# Usage:
#   bash .claude/skills/spawn-test/scripts/spawn-and-observe.sh \
#     --prompt "analyze meta_to_sheets.py" \
#     --output-dir /tmp/spawn-test-results \
#     [--model sonnet] \
#     [--max-budget 0.50] \
#     [--allowed-tools "Read,Grep,Glob,ToolSearch"] \
#     [--timeout 120]

set -euo pipefail

# Defaults
PROMPT=""
OUTPUT_DIR="/tmp/spawn-test-results/$(date +%Y%m%d-%H%M%S)"
MODEL="sonnet"
MAX_BUDGET="0.50"
ALLOWED_TOOLS=""
TIMEOUT=120
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(pwd)}"

# Parse args
while [[ $# -gt 0 ]]; do
  case $1 in
    --prompt) PROMPT="$2"; shift 2 ;;
    --output-dir) OUTPUT_DIR="$2"; shift 2 ;;
    --model) MODEL="$2"; shift 2 ;;
    --max-budget) MAX_BUDGET="$2"; shift 2 ;;
    --allowed-tools) ALLOWED_TOOLS="$2"; shift 2 ;;
    --timeout) TIMEOUT="$2"; shift 2 ;;
    *) echo "Unknown arg: $1" >&2; exit 1 ;;
  esac
done

if [ -z "$PROMPT" ]; then
  echo "Error: --prompt is required" >&2
  exit 1
fi

# Setup output
mkdir -p "$OUTPUT_DIR"

echo "=========================================="
echo "SPAWN TEST"
echo "=========================================="
echo "Prompt:       $PROMPT"
echo "Model:        $MODEL"
echo "Max budget:   \$$MAX_BUDGET"
echo "Timeout:      ${TIMEOUT}s"
echo "Project dir:  $PROJECT_DIR"
echo "Output dir:   $OUTPUT_DIR"
echo "=========================================="

# Build claude command
# Note: prompt is piped via stdin (not as arg) to avoid TTY issues
# when spawning from within another Claude session
CMD=(claude -p
  --model "$MODEL"
  --max-budget-usd "$MAX_BUDGET"
  --output-format json
  --debug "hooks,mcp"
  --no-session-persistence
)

if [ -n "$ALLOWED_TOOLS" ]; then
  CMD+=(--allowedTools "$ALLOWED_TOOLS")
fi

echo ""
echo "[1/3] Spawning Claude instance..."
echo "  Command: ${CMD[*]}"
echo ""

# Run with timeout, pipe prompt via stdin to avoid TTY issues when spawned
# from within another Claude session
cd "$PROJECT_DIR"
echo "$PROMPT" | timeout "${TIMEOUT}s" "${CMD[@]}" \
  > "$OUTPUT_DIR/stdout.json" \
  2> "$OUTPUT_DIR/stderr.log" \
  || true  # Don't fail on non-zero exit (timeout, etc.)

# Also copy the debug log if it exists (has richer data than stderr)
SESSION_ID=$(python3 -c "import json; print(json.load(open('$OUTPUT_DIR/stdout.json')).get('session_id',''))" 2>/dev/null || echo "")
if [ -n "$SESSION_ID" ] && [ -f "$HOME/.claude/debug/$SESSION_ID.txt" ]; then
  cp "$HOME/.claude/debug/$SESSION_ID.txt" "$OUTPUT_DIR/debug.log"
fi

echo "[2/3] Capturing results..."

# Extract key info from JSON output
if [ -f "$OUTPUT_DIR/stdout.json" ] && [ -s "$OUTPUT_DIR/stdout.json" ]; then
  # Parse the JSON response
  python3 - "$OUTPUT_DIR" <<'PYEOF'
import json
import sys
import re

output_dir = sys.argv[1]

# Read stdout JSON
try:
    with open(f"{output_dir}/stdout.json", "r") as f:
        data = json.load(f)
except (json.JSONDecodeError, FileNotFoundError) as e:
    print(f"  Warning: Could not parse stdout.json: {e}")
    data = {}

# Read stderr (debug logs)
try:
    with open(f"{output_dir}/stderr.log", "r") as f:
        stderr = f.read()
except FileNotFoundError:
    stderr = ""

# Read debug log (richer data from ~/.claude/debug/)
try:
    with open(f"{output_dir}/debug.log", "r") as f:
        debug_log = f.read()
except FileNotFoundError:
    debug_log = ""

# Extract tool usage from the response
# claude --output-format json returns: {type, subtype, result, duration_ms, total_cost_usd, num_turns, modelUsage, ...}
result = data.get("result", "")
cost = data.get("total_cost_usd", 0)
duration = data.get("duration_ms", 0)
num_turns = data.get("num_turns", 0)
subtype = data.get("subtype", "")

# Extract model from modelUsage keys
model_usage = data.get("modelUsage", {})
model = list(model_usage.keys())[0] if model_usage else "unknown"

# Parse from debug log (most reliable source for tool calls)
import re

# Extract actual tool calls from debug log (PostToolUse query lines)
tool_calls = re.findall(
    r'Getting matching hook commands for PostToolUse with query: (\S+)',
    debug_log
)
# Unique tool names in call order
seen = set()
unique_tools = []
for t in tool_calls:
    if t not in seen:
        seen.add(t)
        unique_tools.append(t)

# Extract hook execution events
hook_lines = [l for l in debug_log.split("\n")
              if "hook" in l.lower() and "Executing" in l or "hook command" in l.lower()]

# Extract UserPromptSubmit hook firing
prompt_hooks = [l for l in debug_log.split("\n")
                if "UserPromptSubmit" in l and "Getting matching" in l]

# Extract Stop hook firing
stop_hooks = [l for l in debug_log.split("\n")
              if "Stop" in l and "Getting matching" in l]

# Detect agent-kernel tool usage (from actual PostToolUse queries, not text matching)
ak_tools_used = [t for t in unique_tools if t.startswith("mcp__agent-kernel__")]
bb_tools_used = [t for t in unique_tools if t.startswith("mcp__blackboard__")]

# Also detect from all tool queries (PreToolUse)
all_pre_tools = re.findall(
    r'executePreToolHooks called for tool: (\S+)',
    debug_log
)
pre_tool_counts = {}
for t in all_pre_tools:
    pre_tool_counts[t] = pre_tool_counts.get(t, 0) + 1

# Build report
report = {
    "model": model,
    "subtype": subtype,
    "num_turns": num_turns,
    "cost_usd": cost,
    "duration_ms": duration,
    "all_tools_used": unique_tools,
    "tool_call_counts": pre_tool_counts,
    "agent_kernel_tools_used": ak_tools_used,
    "blackboard_tools_used": bb_tools_used,
    "hooks": {
        "user_prompt_submit_fired": len(prompt_hooks) > 0,
        "stop_hook_fired": len(stop_hooks) > 0,
        "hook_executions": len(hook_lines),
    },
    "result_length": len(result),
    "has_debug_log": bool(debug_log),
}

# Write report
with open(f"{output_dir}/report.json", "w") as f:
    json.dump(report, f, indent=2)

# Print summary
print(f"  Model:            {model}")
print(f"  Exit reason:      {subtype or 'success'}")
print(f"  Turns:            {num_turns}")
print(f"  Cost:             ${cost:.4f}")
print(f"  Duration:         {duration}ms")
print(f"  Result length:    {len(result)} chars")
print(f"  Debug log:        {'yes' if debug_log else 'no'}")
print()
print(f"  Tools used:       {unique_tools or '(none)'}")
print(f"  Tool call counts: {pre_tool_counts or '(none)'}")
print()
print(f"  AK tools used:    {ak_tools_used or '(none) <-- agent-kernel NOT activated'}")
print(f"  BB tools used:    {bb_tools_used or '(none)'}")
print()
print(f"  Hooks:")
print(f"    UserPromptSubmit: {'FIRED' if len(prompt_hooks) > 0 else 'not detected'}")
print(f"    Stop:             {'FIRED' if len(stop_hooks) > 0 else 'not detected'}")
print(f"    Executions:       {len(hook_lines)}")
PYEOF
else
  echo "  Warning: No stdout captured (Claude may have timed out)"
fi

echo ""
echo "[3/3] Output files:"
echo "  $OUTPUT_DIR/stdout.json   (full Claude response)"
echo "  $OUTPUT_DIR/stderr.log    (debug/hook traces)"
echo "  $OUTPUT_DIR/report.json   (parsed summary)"
echo ""
echo "=========================================="
echo "SPAWN TEST COMPLETE"
echo "=========================================="
