"""
Scenario definitions for sameness testing.

Each scenario is a sequence of actions that can be run on a page
to capture behavior traces for comparison.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Optional


class ActionType(Enum):
    SCROLL = "scroll"
    HOVER = "hover"
    CLICK = "click"
    RESIZE = "resize"
    WAIT = "wait"
    SCREENSHOT = "screenshot"
    FIND = "find"
    FOREACH = "foreach"


@dataclass
class Action:
    type: ActionType
    params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Scenario:
    name: str
    description: str
    viewport: Dict[str, int]
    actions: List[Action]
    capture: List[str]


# ============================================
# SCENARIO LIBRARY
# ============================================

FULL_SCROLL_DESKTOP = Scenario(
    name="full_scroll_desktop",
    description="Scroll entire page at desktop resolution, capturing timeline and animations",
    viewport={"width": 1920, "height": 1080},
    actions=[
        Action(ActionType.SCROLL, {"delta": 500, "pause_ms": 100, "until": "bottom"}),
    ],
    capture=["scroll_timeline", "screenshots", "animations", "intersections"]
)

FULL_SCROLL_MOBILE = Scenario(
    name="full_scroll_mobile",
    description="Scroll entire page at mobile resolution",
    viewport={"width": 390, "height": 844},
    actions=[
        Action(ActionType.SCROLL, {"delta": 300, "pause_ms": 100, "until": "bottom"}),
    ],
    capture=["scroll_timeline", "screenshots"]
)

HOVER_ALL_BUTTONS = Scenario(
    name="hover_all_buttons",
    description="Find and hover over all interactive elements",
    viewport={"width": 1920, "height": 1080},
    actions=[
        Action(ActionType.FIND, {"selector": "button, [role='button'], a.btn, .cta"}),
        Action(ActionType.FOREACH, {"do": ["scrollIntoView", "hover", "wait:200"]}),
    ],
    capture=["event_registry", "dom_mutations", "animations"]
)

CLICK_ALL_CTAS = Scenario(
    name="click_all_ctas",
    description="Find and click all CTA buttons",
    viewport={"width": 1920, "height": 1080},
    actions=[
        Action(ActionType.FIND, {"selector": "[data-cta], .cta, button.primary, a.btn-primary"}),
        Action(ActionType.FOREACH, {"do": ["scrollIntoView", "click", "wait:500", "screenshot"]}),
    ],
    capture=["event_registry", "navigation", "screenshots"]
)

RESIZE_DURING_SCROLL = Scenario(
    name="resize_during_scroll",
    description="Scroll while resizing viewport to test responsive behavior",
    viewport={"width": 1920, "height": 1080},
    actions=[
        Action(ActionType.SCROLL, {"delta": 2000}),
        Action(ActionType.RESIZE, {"width": 768, "height": 1024}),
        Action(ActionType.WAIT, {"ms": 500}),
        Action(ActionType.SCROLL, {"delta": 1000}),
        Action(ActionType.RESIZE, {"width": 390, "height": 844}),
        Action(ActionType.WAIT, {"ms": 500}),
        Action(ActionType.SCROLL, {"delta": 500}),
    ],
    capture=["scroll_timeline", "layout_shifts", "screenshots"]
)

RANDOM_WALK = Scenario(
    name="random_walk",
    description="Random combination of scroll and hover for fuzzing",
    viewport={"width": 1920, "height": 1080},
    actions=[
        # Will be expanded at runtime with random actions
        Action(ActionType.SCROLL, {"delta": 500, "random": True}),
    ],
    capture=["all"]
)


# ============================================
# SCENARIO REGISTRY
# ============================================

SCENARIOS = {
    "full_scroll_desktop": FULL_SCROLL_DESKTOP,
    "full_scroll_mobile": FULL_SCROLL_MOBILE,
    "hover_all_buttons": HOVER_ALL_BUTTONS,
    "click_all_ctas": CLICK_ALL_CTAS,
    "resize_during_scroll": RESIZE_DURING_SCROLL,
    "random_walk": RANDOM_WALK,
}


def get_scenario(name: str) -> Optional[Scenario]:
    """Get a scenario by name."""
    return SCENARIOS.get(name)


def list_scenarios() -> List[str]:
    """List all available scenario names."""
    return list(SCENARIOS.keys())
