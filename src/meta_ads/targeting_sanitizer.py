"""
Meta Ads Targeting Sanitizer.

Bug fix: 2026-02-03 - Step 4's LLM generates interest names like "Entrepreneurship"
but Meta API requires numeric interest IDs like 6003139626421.

This module sanitizes targeting objects before sending to Meta Ads API.
"""

from typing import Any


def sanitize_targeting(targeting: dict[str, Any] | None) -> dict[str, Any]:
    """
    Sanitize targeting object for Meta Ads API compatibility.

    Removes or fixes invalid fields:
    - interests: Remove if they contain string names (not numeric IDs)
    - genders: Remove if ["all"] or contains strings (Meta expects numeric 1/2)
    - custom_audiences: Remove if empty or contains strings (not objects with id)
    - geo_locations: Add default if missing

    Args:
        targeting: Raw targeting dict from LLM or upstream

    Returns:
        Sanitized targeting dict safe for Meta API
    """
    if targeting is None:
        return {"geo_locations": {"countries": ["US"]}}

    result = targeting.copy()

    # Remove interests if they contain string names (not numeric IDs or objects with id)
    if "interests" in result and isinstance(result["interests"], list):
        has_invalid_interests = any(
            isinstance(i, str) and not i.isdigit()
            for i in result["interests"]
        )
        if has_invalid_interests:
            del result["interests"]

    # Remove genders if invalid - Meta expects numeric [1] (male) or [2] (female), not strings
    if "genders" in result and isinstance(result["genders"], list):
        if len(result["genders"]) == 0:
            del result["genders"]
        elif "all" in result["genders"]:
            del result["genders"]
        else:
            # Genders must be numeric (1 or 2), not strings like "male"/"female"
            has_invalid_genders = any(
                isinstance(g, str) for g in result["genders"]
            )
            if has_invalid_genders:
                del result["genders"]

    # Remove custom_audiences if empty or contains invalid values (strings instead of objects with id)
    if "custom_audiences" in result and isinstance(result["custom_audiences"], list):
        if len(result["custom_audiences"]) == 0:
            del result["custom_audiences"]
        else:
            # Custom audiences must be objects with id field, not strings
            has_invalid_audiences = any(
                isinstance(a, str) or (isinstance(a, dict) and "id" not in a)
                for a in result["custom_audiences"]
            )
            if has_invalid_audiences:
                del result["custom_audiences"]

    # Ensure geo_locations exists
    if "geo_locations" not in result:
        result["geo_locations"] = {"countries": ["US"]}

    return result


def validate_wf10_input(data: dict[str, Any]) -> dict[str, Any]:
    """
    Validate and sanitize WF-10 input payload.

    This is the full validation logic that should match WF-10's Validate Input node.

    Args:
        data: Raw webhook body from WF-07 Step 7

    Returns:
        Validated and sanitized payload ready for Meta API calls

    Raises:
        ValueError: If required fields are missing
    """
    PAGE_ID = "109909195416368"

    # Check required fields
    required = {
        "campaign": ["name", "objective"],
        "adset": ["name", "daily_budget", "optimization_goal"],
        "ad": ["name"],
    }

    errors = []
    for section, fields in required.items():
        if section not in data:
            errors.append(f"Missing section: {section}")
        else:
            for field in fields:
                if field not in data[section] or not data[section][field]:
                    errors.append(f"Missing {section}.{field}")

    if errors:
        raise ValueError(f"Validation failed: {', '.join(errors)}")

    # Build validated payload
    campaign = {
        "name": data["campaign"]["name"],
        "objective": data["campaign"].get("objective", "OUTCOME_TRAFFIC"),
        "status": data["campaign"].get("status", "PAUSED"),
        "special_ad_categories": data["campaign"].get("special_ad_categories", []),
    }

    # Sanitize targeting
    raw_targeting = data["adset"].get("targeting", {"geo_locations": {"countries": ["US"]}})
    targeting = sanitize_targeting(raw_targeting)

    adset = {
        "name": data["adset"]["name"],
        "daily_budget": str(int(float(data["adset"]["daily_budget"]) * 100)),  # Convert to cents
        "billing_event": data["adset"].get("billing_event", "IMPRESSIONS"),
        "optimization_goal": data["adset"]["optimization_goal"],
        "targeting": targeting,
        "status": data["adset"].get("status", "PAUSED"),
    }

    ad = {
        "name": data["ad"]["name"],
        "creative": data["ad"].get("creative", {}),
        "status": data["ad"].get("status", "PAUSED"),
    }

    # Inject page_id if not provided
    if "page_id" not in ad["creative"]:
        ad["creative"]["page_id"] = PAGE_ID

    return {
        "campaign": campaign,
        "adset": adset,
        "ad": ad,
        "page_id": PAGE_ID,
        "landing_page_url": data.get("landing_page_url"),
        "image_url": data.get("image_url"),
    }
