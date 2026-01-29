#!/bin/bash
# Hook: UserPromptSubmit
# Purpose: Bootstrap agent-kernel awareness on every user prompt.
# Must output valid JSON with hookEventName + additionalContext.

cat <<'EOF'
{
  "hookEventName": "UserPromptSubmit",
  "additionalContext": "<agent-kernel-bootstrap>\nYou have agent-kernel MCP tools available for structured reasoning:\n\nFOR COMPLEX TASKS (multi-step, implementation, debugging):\n1. Use tuple_init to structure your approach (task, constraints, invariant)\n2. Use route_command to decide which primitive to execute next\n3. Use evaluate_gradient to assess whether you should continue or stop\n\nFOR MULTI-AGENT WORK:\n- Use blackboard MCP (contribute_fact, try_claim) to coordinate with sub-agents\n\nFOR SIMPLE TASKS (quick questions, small edits):\n- Skip the above and respond directly\n\nDecision heuristic: If the task has 3+ steps or requires verification, use tuple_init.\n</agent-kernel-bootstrap>"
}
EOF
