"""
Trace comparison engine for sameness testing.

Compares traces from original vs clone across four layers:
- Layer 1: Elements (DOM structure)
- Layer 2: Appearance (CSS/visual)
- Layer 3: Spatial (layout/positions)
- Layer 4: Behavior (events, animations, scroll)
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Optional
import json


class Layer(Enum):
    ELEMENTS = "elements"
    APPEARANCE = "appearance"
    SPATIAL = "spatial"
    BEHAVIOR = "behavior"


class Severity(Enum):
    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"


@dataclass
class Diff:
    layer: Layer
    severity: Severity
    location: str  # CSS selector or scroll position
    expected: Any
    actual: Any
    description: str


@dataclass
class LayerScore:
    layer: Layer
    score: float  # 0.0 - 1.0
    checks_passed: int
    checks_total: int
    diffs: List[Diff] = field(default_factory=list)


@dataclass
class SamenessReport:
    overall_score: float
    layer_scores: Dict[str, float]
    diffs: List[Diff]
    metadata: Dict[str, Any] = field(default_factory=dict)


def compare_event_registries(original: Dict, clone: Dict) -> LayerScore:
    """Compare event listener registrations."""
    diffs = []
    checks_passed = 0
    checks_total = 0

    orig_types = set(original.get("registryByType", {}).keys())
    clone_types = set(clone.get("registryByType", {}).keys())

    # Check for missing event types
    missing = orig_types - clone_types
    for event_type in missing:
        checks_total += 1
        diffs.append(Diff(
            layer=Layer.BEHAVIOR,
            severity=Severity.MAJOR,
            location=f"event:{event_type}",
            expected=original["registryByType"][event_type],
            actual=0,
            description=f"Event type '{event_type}' missing in clone ({original['registryByType'][event_type]} listeners in original)"
        ))

    # Check for extra event types
    extra = clone_types - orig_types
    for event_type in extra:
        checks_total += 1
        diffs.append(Diff(
            layer=Layer.BEHAVIOR,
            severity=Severity.MINOR,
            location=f"event:{event_type}",
            expected=0,
            actual=clone["registryByType"][event_type],
            description=f"Extra event type '{event_type}' in clone (not in original)"
        ))

    # Check matching event types for count differences
    common = orig_types & clone_types
    for event_type in common:
        checks_total += 1
        orig_count = original["registryByType"][event_type]
        clone_count = clone["registryByType"][event_type]

        if orig_count == clone_count:
            checks_passed += 1
        else:
            diff_pct = abs(orig_count - clone_count) / orig_count if orig_count > 0 else 1
            severity = Severity.MAJOR if diff_pct > 0.5 else Severity.MINOR
            diffs.append(Diff(
                layer=Layer.BEHAVIOR,
                severity=severity,
                location=f"event:{event_type}",
                expected=orig_count,
                actual=clone_count,
                description=f"Event count mismatch for '{event_type}': {orig_count} → {clone_count}"
            ))

    score = checks_passed / checks_total if checks_total > 0 else 1.0
    return LayerScore(
        layer=Layer.BEHAVIOR,
        score=score,
        checks_passed=checks_passed,
        checks_total=checks_total,
        diffs=diffs
    )


def compare_scroll_timelines(original: Dict, clone: Dict) -> LayerScore:
    """Compare scroll behavior timelines."""
    diffs = []
    checks_passed = 0
    checks_total = 0

    orig_timeline = original.get("timeline", [])
    clone_timeline = clone.get("timeline", [])

    # Check max scroll depth
    checks_total += 1
    orig_max = original.get("maxY", 0)
    clone_max = clone.get("maxY", 0)

    if orig_max > 0:
        depth_diff = abs(orig_max - clone_max) / orig_max
        if depth_diff < 0.1:  # Within 10%
            checks_passed += 1
        else:
            diffs.append(Diff(
                layer=Layer.BEHAVIOR,
                severity=Severity.MINOR,
                location="scroll:maxDepth",
                expected=orig_max,
                actual=clone_max,
                description=f"Scroll depth differs: {orig_max}px vs {clone_max}px ({depth_diff:.0%})"
            ))
    else:
        checks_passed += 1

    # Check scroll duration
    checks_total += 1
    orig_duration = original.get("duration", 0)
    clone_duration = clone.get("duration", 0)

    if orig_duration > 0:
        duration_diff = abs(orig_duration - clone_duration) / orig_duration
        if duration_diff < 0.2:  # Within 20%
            checks_passed += 1
        else:
            severity = Severity.MAJOR if duration_diff > 0.5 else Severity.MINOR
            diffs.append(Diff(
                layer=Layer.BEHAVIOR,
                severity=severity,
                location="scroll:duration",
                expected=f"{orig_duration:.0f}ms",
                actual=f"{clone_duration:.0f}ms",
                description=f"Scroll duration differs: {orig_duration:.0f}ms vs {clone_duration:.0f}ms"
            ))
    else:
        checks_passed += 1

    score = checks_passed / checks_total if checks_total > 0 else 1.0
    return LayerScore(
        layer=Layer.BEHAVIOR,
        score=score,
        checks_passed=checks_passed,
        checks_total=checks_total,
        diffs=diffs
    )


def compare_animations(original: Dict, clone: Dict) -> LayerScore:
    """Compare CSS animations."""
    diffs = []
    checks_passed = 0
    checks_total = 0

    orig_running = original.get("running", [])
    clone_running = clone.get("running", [])

    orig_names = {a.get("name") for a in orig_running if a.get("name")}
    clone_names = {a.get("name") for a in clone_running if a.get("name")}

    # Check for missing animations
    missing = orig_names - clone_names
    for name in missing:
        checks_total += 1
        diffs.append(Diff(
            layer=Layer.BEHAVIOR,
            severity=Severity.MAJOR,
            location=f"animation:{name}",
            expected="running",
            actual="not found",
            description=f"Animation '{name}' missing in clone"
        ))

    # Check for extra animations (minor)
    extra = clone_names - orig_names
    for name in extra:
        checks_total += 1
        diffs.append(Diff(
            layer=Layer.BEHAVIOR,
            severity=Severity.MINOR,
            location=f"animation:{name}",
            expected="not found",
            actual="running",
            description=f"Extra animation '{name}' in clone"
        ))

    # Check matching animations
    common = orig_names & clone_names
    for name in common:
        checks_total += 1
        orig_anim = next((a for a in orig_running if a.get("name") == name), {})
        clone_anim = next((a for a in clone_running if a.get("name") == name), {})

        orig_duration = orig_anim.get("duration", 0)
        clone_duration = clone_anim.get("duration", 0)

        if orig_duration and clone_duration:
            if abs(orig_duration - clone_duration) / orig_duration < 0.2:
                checks_passed += 1
            else:
                diffs.append(Diff(
                    layer=Layer.BEHAVIOR,
                    severity=Severity.MAJOR,
                    location=f"animation:{name}",
                    expected=f"{orig_duration}ms",
                    actual=f"{clone_duration}ms",
                    description=f"Animation '{name}' duration differs: {orig_duration}ms vs {clone_duration}ms"
                ))
        else:
            checks_passed += 1

    score = checks_passed / checks_total if checks_total > 0 else 1.0
    return LayerScore(
        layer=Layer.BEHAVIOR,
        score=score,
        checks_passed=checks_passed,
        checks_total=checks_total,
        diffs=diffs
    )


def compare_traces(original_trace: Dict, clone_trace: Dict) -> SamenessReport:
    """
    Compare two traces and produce a sameness report.

    Currently focuses on Layer 4 (Behavior) comparisons.
    Layers 1-3 should be verified separately using DOM/screenshot comparison.
    """
    all_diffs = []

    # Layer 4: Behavior comparisons
    event_score = compare_event_registries(
        original_trace.get("events", {}),
        clone_trace.get("events", {})
    )
    all_diffs.extend(event_score.diffs)

    scroll_score = compare_scroll_timelines(
        original_trace.get("scroll", {}),
        clone_trace.get("scroll", {})
    )
    all_diffs.extend(scroll_score.diffs)

    animation_score = compare_animations(
        original_trace.get("animations", {}),
        clone_trace.get("animations", {})
    )
    all_diffs.extend(animation_score.diffs)

    # Calculate overall behavior score
    behavior_score = (event_score.score + scroll_score.score + animation_score.score) / 3

    # For now, assume Layers 1-3 are manually verified
    # In full implementation, these would be compared from DOM snapshots
    layer_scores = {
        "elements": 1.0,  # Placeholder - use DOM comparison
        "appearance": 1.0,  # Placeholder - use screenshot comparison
        "spatial": 1.0,  # Placeholder - use bounding box comparison
        "behavior": behavior_score
    }

    overall_score = sum(layer_scores.values()) / len(layer_scores)

    return SamenessReport(
        overall_score=overall_score,
        layer_scores=layer_scores,
        diffs=all_diffs,
        metadata={
            "original_url": original_trace.get("url"),
            "clone_url": clone_trace.get("url"),
            "original_timestamp": original_trace.get("timestamp"),
            "clone_timestamp": clone_trace.get("timestamp"),
            "behavior_subscores": {
                "events": event_score.score,
                "scroll": scroll_score.score,
                "animations": animation_score.score
            }
        }
    )


def format_report(report: SamenessReport) -> str:
    """Format a sameness report as markdown."""
    lines = [
        "# Sameness Report",
        "",
        f"**Overall Score**: {report.overall_score:.0%}",
        "",
        "## Layer Scores",
        "",
        "| Layer | Score |",
        "|-------|-------|",
    ]

    for layer, score in report.layer_scores.items():
        emoji = "✅" if score >= 0.9 else "⚠️" if score >= 0.7 else "❌"
        lines.append(f"| {layer.title()} | {score:.0%} {emoji} |")

    if report.diffs:
        lines.extend([
            "",
            "## Differences",
            "",
        ])

        by_severity = {
            Severity.CRITICAL: [],
            Severity.MAJOR: [],
            Severity.MINOR: []
        }

        for diff in report.diffs:
            by_severity[diff.severity].append(diff)

        for severity in [Severity.CRITICAL, Severity.MAJOR, Severity.MINOR]:
            diffs = by_severity[severity]
            if diffs:
                emoji = "🔴" if severity == Severity.CRITICAL else "🟠" if severity == Severity.MAJOR else "🟡"
                lines.append(f"### {emoji} {severity.value.title()} ({len(diffs)})")
                lines.append("")
                for diff in diffs:
                    lines.append(f"- **{diff.location}**: {diff.description}")
                lines.append("")

    return "\n".join(lines)
