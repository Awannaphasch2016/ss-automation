"""
Copy Resolution Utility for WF-07 Pipeline

Resolves ID references in campaign structures to actual text from copy packages.

Problem:
- Step 2 generates copy package with IDs: {"id": "h_1", "text": "Transform Your Lawn"}
- Step 4 references IDs: {"headline_id": "h_1"}
- Step 7 needs actual text: {"headline": "Transform Your Lawn"}

Solution:
- This module resolves ID references to actual text
- Preserves original ID in _*_id field for audit trail
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


def resolve_headline_id(headline_id: str, copy_package: dict) -> Optional[str]:
    """
    Resolve headline ID to actual text from copy_package.

    Args:
        headline_id: ID like "h_1", "h_2", etc.
        copy_package: Copy package with headlines array

    Returns:
        Headline text or None if not found
    """
    headlines = copy_package.get("headlines", [])
    if not headlines:
        # Try nested locations (different key names from different sources)
        meta_copy = copy_package.get("meta_ad_copy") or copy_package.get("ad_copy_meta", {})
        headlines = meta_copy.get("headlines", [])

    for headline in headlines:
        if headline.get("id") == headline_id:
            return headline.get("text")

    logger.warning(f"Headline ID '{headline_id}' not found in copy package")
    return None


def resolve_primary_text_id(pt_id: str, copy_package: dict) -> Optional[str]:
    """
    Resolve primary text ID to actual text.

    Args:
        pt_id: ID like "pt_1", "pt_2", etc.
        copy_package: Copy package with primary_text_variations array

    Returns:
        Primary text or None if not found
    """
    variations = copy_package.get("primary_text_variations", [])
    if not variations:
        # Try nested locations (different key names from different sources)
        meta_copy = copy_package.get("meta_ad_copy") or copy_package.get("ad_copy_meta", {})
        variations = meta_copy.get("primary_text_variations", [])

    for variation in variations:
        if variation.get("id") == pt_id:
            return variation.get("text")

    logger.warning(f"Primary text ID '{pt_id}' not found in copy package")
    return None


def resolve_description_id(desc_id: str, copy_package: dict) -> Optional[str]:
    """
    Resolve description ID to actual text.

    Args:
        desc_id: ID like "d_1", "d_2", etc.
        copy_package: Copy package with descriptions array

    Returns:
        Description text or None if not found
    """
    descriptions = copy_package.get("descriptions", [])
    if not descriptions:
        # Try nested locations (different key names from different sources)
        meta_copy = copy_package.get("meta_ad_copy") or copy_package.get("ad_copy_meta", {})
        descriptions = meta_copy.get("descriptions", [])

    for desc in descriptions:
        if desc.get("id") == desc_id:
            return desc.get("text")

    logger.warning(f"Description ID '{desc_id}' not found in copy package")
    return None


def resolve_campaign_copy(campaign_package: dict, copy_package: dict) -> dict:
    """
    Main entry point. Resolves all ID references in campaign_package.

    Transforms:
    - `headline_id: "h_1"` → `headline: "Transform Your Lawn"`
    - Preserves original ID in `_headline_id` for audit trail

    Args:
        campaign_package: Campaign structure with ID references (from Step 4)
        copy_package: Copy package with actual text (from Step 2)

    Returns:
        Campaign package with resolved text
    """
    if not campaign_package:
        return campaign_package

    resolved = _deep_copy(campaign_package)

    # Navigate to meta_ads structure
    meta_ads = resolved.get("meta_ads", {})
    if not meta_ads:
        # Campaign package might be the meta_ads directly
        meta_ads = resolved

    # Resolve ads (nested inside ad_sets in parent-child structure)
    ad_sets = meta_ads.get("ad_sets", [])
    for ad_set in ad_sets:
        ads = ad_set.get("ads", [])
        for ad in ads:
            creative = ad.get("creative", {})
            if not creative:
                continue

            # Resolve headline
            headline_id = creative.get("headline_id")
            if headline_id:
                text = resolve_headline_id(headline_id, copy_package)
                if text:
                    creative["headline"] = text
                    creative["_headline_id"] = headline_id  # Audit trail
                    del creative["headline_id"]
                    logger.debug(f"Resolved headline_id '{headline_id}' → '{text[:50]}...'")

            # Resolve primary text
            primary_text_id = creative.get("primary_text_id")
            if primary_text_id:
                text = resolve_primary_text_id(primary_text_id, copy_package)
                if text:
                    creative["primary_text"] = text
                    creative["_primary_text_id"] = primary_text_id  # Audit trail
                    del creative["primary_text_id"]
                    logger.debug(f"Resolved primary_text_id '{primary_text_id}' → '{text[:50]}...'")

            # Resolve description
            description_id = creative.get("description_id")
            if description_id:
                text = resolve_description_id(description_id, copy_package)
                if text:
                    creative["description"] = text
                    creative["_description_id"] = description_id  # Audit trail
                    del creative["description_id"]
                    logger.debug(f"Resolved description_id '{description_id}' → '{text[:50]}...'")

    return resolved


def _deep_copy(obj):
    """Deep copy a dict/list structure without importing copy module."""
    if isinstance(obj, dict):
        return {k: _deep_copy(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_deep_copy(item) for item in obj]
    else:
        return obj


def validate_copy_resolution(campaign_package: dict) -> tuple[bool, list[str]]:
    """
    Validate that all ID references have been resolved.

    Args:
        campaign_package: Campaign structure to validate

    Returns:
        (is_valid, list of unresolved references)
    """
    unresolved = []

    meta_ads = campaign_package.get("meta_ads", campaign_package)
    ad_sets = meta_ads.get("ad_sets", [])

    for i, ad_set in enumerate(ad_sets):
        ads = ad_set.get("ads", [])
        for j, ad in enumerate(ads):
            creative = ad.get("creative", {})

            # Check for unresolved IDs
            if creative.get("headline_id"):
                unresolved.append(f"ad_sets[{i}].ads[{j}].creative.headline_id")
            if creative.get("primary_text_id"):
                unresolved.append(f"ad_sets[{i}].ads[{j}].creative.primary_text_id")
            if creative.get("description_id"):
                unresolved.append(f"ad_sets[{i}].ads[{j}].creative.description_id")

            # Check for missing required text
            if not creative.get("headline") and not creative.get("headline_id"):
                unresolved.append(f"ad_sets[{i}].ads[{j}].creative.headline (missing)")
            if not creative.get("primary_text") and not creative.get("primary_text_id"):
                unresolved.append(f"ad_sets[{i}].ads[{j}].creative.primary_text (missing)")

    is_valid = len(unresolved) == 0
    return is_valid, unresolved
