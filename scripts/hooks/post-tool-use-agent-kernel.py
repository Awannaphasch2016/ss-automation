#!/usr/bin/env python3
"""
Hook: PostToolUse (matcher: mcp__agent-kernel__.*)
Purpose: Interpret agent-kernel MCP tool outputs and surface readable
status to the user via additionalContext injected into Claude's context.

Claude sees this context and is expected to display the status summary
so the user knows: current iteration, gradient scores, termination proximity.
"""
import json
import sys


def format_tuple_init(tool_response: dict) -> str:
    """Format tuple_init output."""
    tid = tool_response.get("id", "?")
    task = tool_response.get("task", "?")
    iteration = tool_response.get("iteration", 0)
    status = tool_response.get("status", "?")
    return (
        f"[Agent Kernel Status] Tuple initialized\n"
        f"  ID: {tid}\n"
        f"  Task: {task}\n"
        f"  Status: {status} | Iteration: {iteration}\n"
        f"  → Next: Execute work, then call evaluate_gradient"
    )


def format_evaluate_gradient(tool_response: dict) -> str:
    """Format evaluate_gradient output with termination proximity."""
    iteration = tool_response.get("iteration", "?")
    total = tool_response.get("total_iterations", "?")
    sig_count = tool_response.get("significant_count", 0)
    status = tool_response.get("status", "?")
    rec = tool_response.get("recommendation", "?")

    gradient = tool_response.get("gradient", {})
    knowledge = "✓" if gradient.get("knowledge") else "✗"
    invariant = "✓" if gradient.get("invariant") else "✗"
    evidence = "✓" if gradient.get("evidence") else "✗"
    confidence = "✓" if gradient.get("confidence") else "✗"
    overall = gradient.get("overall", "?")
    action = gradient.get("action", "?")

    # Count significant components
    components = [gradient.get("knowledge"), gradient.get("invariant"),
                  gradient.get("evidence"), gradient.get("confidence")]
    sig = sum(1 for c in components if c)
    total_c = len(components)

    # Termination proximity
    if overall == "insignificant":
        proximity = "CONVERGED — ready to stop"
    elif sig <= 1:
        proximity = "NEAR convergence (1/4 components active)"
    elif sig <= 2:
        proximity = "MODERATE (2/4 components active)"
    else:
        proximity = "ACTIVE (3-4/4 components active)"

    return (
        f"[Agent Kernel Status] Gradient evaluated (iteration {iteration})\n"
        f"  Knowledge: {knowledge} | Invariant: {invariant} | Evidence: {evidence} | Confidence: {confidence}\n"
        f"  Score: {sig}/{total_c} components significant → {overall}\n"
        f"  Termination: {proximity}\n"
        f"  Action: {action}\n"
        f"  Status: {status} | Recommendation: {rec}"
    )


def format_route_command(tool_response: dict) -> str:
    """Format route_command output."""
    command = tool_response.get("command", "?")
    reason = tool_response.get("reason", "")
    return (
        f"[Agent Kernel Status] Command routed → {command}\n"
        f"  Reason: {reason}"
    )


def format_tuple_update(tool_response: dict) -> str:
    """Format tuple_update output."""
    slot = tool_response.get("slot", "?")
    status = tool_response.get("status", "?")
    return f"[Agent Kernel Status] Tuple updated: slot={slot}, status={status}"


FORMATTERS = {
    "mcp__agent-kernel__tuple_init": format_tuple_init,
    "mcp__agent-kernel__evaluate_gradient": format_evaluate_gradient,
    "mcp__agent-kernel__route_command": format_route_command,
    "mcp__agent-kernel__tuple_update": format_tuple_update,
}


def main():
    try:
        input_data = json.load(sys.stdin)
    except (json.JSONDecodeError, EOFError):
        sys.exit(0)

    tool_name = input_data.get("tool_name", "")
    tool_response = input_data.get("tool_response", {})

    # Parse tool_response if it's a string (some MCP tools return JSON strings)
    if isinstance(tool_response, str):
        try:
            tool_response = json.loads(tool_response)
        except (json.JSONDecodeError, TypeError):
            tool_response = {}

    formatter = FORMATTERS.get(tool_name)
    if not formatter:
        # Unknown agent-kernel tool, skip
        sys.exit(0)

    status_text = formatter(tool_response)

    # Output: additionalContext is injected into Claude's context.
    # Claude should display this to the user.
    output = {
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": (
                f"{status_text}\n"
                f"IMPORTANT: Display the above [Agent Kernel Status] block to the user verbatim "
                f"so they can track agent-kernel progress."
            )
        }
    }

    print(json.dumps(output))
    sys.exit(0)


if __name__ == "__main__":
    main()
