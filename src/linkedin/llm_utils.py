"""
LLM response utilities.

Handles common LLM output quirks like markdown-wrapped JSON.
"""

import re


def strip_llm_json(text: str) -> str:
    """Strip markdown code fences from LLM JSON responses.

    OpenRouter models frequently wrap JSON in markdown fences:
        ```json\n{...}\n```  or  ```\n{...}\n```

    This strips those fences so json.loads() succeeds.
    Raw JSON (no fences) passes through unchanged.

    Args:
        text: Raw LLM output that may contain markdown fences.

    Returns:
        Cleaned string suitable for json.loads().
    """
    stripped = text.strip()
    # Match ```json ... ``` or ``` ... ```
    match = re.match(r"^```(?:json)?\s*\n?(.*?)\n?\s*```$", stripped, re.DOTALL)
    if match:
        return match.group(1).strip()
    return stripped
