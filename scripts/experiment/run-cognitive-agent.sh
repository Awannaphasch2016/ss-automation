#!/bin/bash
# =============================================================================
# Cognitive Agent Validation Script
# Uses claude-flow to spawn a coder agent with cognitive-coder prompt
# =============================================================================

set -e

cd /home/anak/dev/ss-automation

PROMPT_FILE=".claude/integrations/claude-flow-agent-kernel/prompts/cognitive-coder.md"
TASK="Implement a Python retry decorator with exponential backoff in scripts/experiment/retry_v3.py:
- max_retries parameter
- base_delay with exponential increase
- jitter to prevent thundering herd
- configurable exceptions to catch
- logging of retry attempts

Create tests in scripts/experiment/test_retry_v3.py and RUN them with pytest.

CRITICAL: Follow the dynamic knowledge loading protocol:
1. PHASE 1: Call mcp__agent-kernel__search_principles('core defensive progressive-evidence')
2. Show Knowledge Cache with Tier-0 principles
3. PHASE 3: Before tests, call mcp__agent-kernel__search_principles('testing')
4. Show updated Knowledge Cache with testing principles added
5. PHASE 6: Show Knowledge Acquisition table with +N loaded in Principles row"

# Create temp prompt with task substituted
TEMP_PROMPT=$(mktemp)
sed "s|{{TASK}}|$TASK|g" "$PROMPT_FILE" > "$TEMP_PROMPT"

echo "=== Spawning cognitive-coder agent via claude-flow ==="
echo "Prompt file: $PROMPT_FILE"
echo "Task: $TASK"
echo ""

# Spawn the agent
AGENT_OUTPUT=$(claude-flow agent spawn -t coder --prompt-file "$TEMP_PROMPT" 2>&1)
echo "$AGENT_OUTPUT"

# Extract agent ID
AGENT_ID=$(echo "$AGENT_OUTPUT" | grep -oP 'agent-\d+-\w+' | head -1)

if [ -z "$AGENT_ID" ]; then
    echo "[ERROR] Failed to extract agent ID"
    rm "$TEMP_PROMPT"
    exit 1
fi

echo ""
echo "=== Agent spawned: $AGENT_ID ==="
echo ""

# Create and assign task
echo "=== Creating task ==="
TASK_OUTPUT=$(claude-flow task create -t implementation -d "$TASK" 2>&1)
echo "$TASK_OUTPUT"

TASK_ID=$(echo "$TASK_OUTPUT" | grep -oP 'task-\w+' | head -1)

if [ -n "$TASK_ID" ]; then
    echo ""
    echo "=== Assigning task $TASK_ID to agent $AGENT_ID ==="
    claude-flow task assign "$TASK_ID" --agent "$AGENT_ID"
fi

# Cleanup
rm "$TEMP_PROMPT"

echo ""
echo "=== Monitor with: ==="
echo "  claude-flow agent status $AGENT_ID"
echo "  claude-flow agent logs $AGENT_ID"
echo "  claude-flow task status $TASK_ID"
