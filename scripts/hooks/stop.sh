#!/bin/bash
# Hook: Stop
# Purpose: Gradient check before Claude stops.
# Uses stop_hook_active from stdin to prevent infinite loops (built-in safety).
# Uses "decision": "block" with "reason" per official schema.

# Read stdin JSON
INPUT=$(cat)

# Check if stop hook is already active (prevents infinite loop)
STOP_HOOK_ACTIVE=$(echo "$INPUT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('stop_hook_active', False))" 2>/dev/null)

if [ "$STOP_HOOK_ACTIVE" = "True" ]; then
  # Already in a stop-hook continuation — allow stopping
  echo '{}'
  exit 0
fi

# First time stopping — ask Claude to evaluate gradient
cat <<'EOF'
{
  "decision": "block",
  "reason": "Before stopping: If you used agent-kernel tools (tuple_init), call evaluate_gradient to check if significant learning remains. If gradient is significant, continue working. If insignificant or you didn't use agent-kernel tools, you're done."
}
EOF
