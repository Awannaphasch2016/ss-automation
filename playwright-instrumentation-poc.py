#!/usr/bin/env python3
"""
Playwright Instrumentation Proof-of-Concept

Demonstrates:
1. Injecting instrumentation BEFORE page load using page.addInitScript()
2. Capturing scroll timeline - track scroll position over time
3. Capturing event registry - intercept addEventListener calls
4. Capturing animations - get CSS animation keyframes
5. Running a scenario - scroll the page and collect data
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path

from playwright.async_api import async_playwright


# JavaScript instrumentation to inject BEFORE page load
INSTRUMENTATION_SCRIPT = """
// Override addEventListener to track registrations
window.__eventRegistry = [];
const originalAddEventListener = EventTarget.prototype.addEventListener;
EventTarget.prototype.addEventListener = function(type, listener, options) {
  // Safely get target identifier
  let targetId = 'unknown';
  if (this === window) {
    targetId = 'window';
  } else if (this === document) {
    targetId = 'document';
  } else if (this.tagName) {
    targetId = this.tagName;
    if (this.id) targetId += '#' + this.id;
    if (this.className && typeof this.className === 'string') {
      targetId += '.' + this.className.split(' ')[0];
    }
  }

  window.__eventRegistry.push({
    target: targetId,
    type: type,
    options: typeof options === 'object' ? JSON.stringify(options) : String(options),
    timestamp: performance.now()
  });
  return originalAddEventListener.call(this, type, listener, options);
};

// Track scroll timeline
window.__scrollTimeline = [];
let scrollThrottleTimer = null;
window.addEventListener('scroll', () => {
  // Throttle to avoid too many entries
  if (scrollThrottleTimer) return;
  scrollThrottleTimer = setTimeout(() => {
    scrollThrottleTimer = null;
  }, 50); // Capture at most every 50ms

  window.__scrollTimeline.push({
    t: performance.now(),
    y: window.scrollY,
    maxY: document.documentElement.scrollHeight - window.innerHeight
  });
}, { passive: true });

// Function to get animations
window.__getAnimations = () => {
  try {
    const animations = document.getAnimations();
    return animations.map(a => {
      let result = {
        name: a.animationName || a.id || 'unnamed',
        playState: a.playState,
        currentTime: a.currentTime,
        duration: null,
        target: null,
        targetSelector: null
      };

      if (a.effect && a.effect.getTiming) {
        const timing = a.effect.getTiming();
        result.duration = timing.duration;
        result.iterations = timing.iterations;
        result.easing = timing.easing;
      }

      if (a.effect && a.effect.target) {
        const target = a.effect.target;
        result.target = target.tagName;
        if (target.id) result.targetSelector = '#' + target.id;
        else if (target.className && typeof target.className === 'string') {
          result.targetSelector = '.' + target.className.split(' ')[0];
        }
      }

      return result;
    });
  } catch (e) {
    return [{ error: e.message }];
  }
};

// Function to get computed animation keyframes from stylesheets
window.__getAnimationKeyframes = () => {
  const keyframes = {};
  try {
    for (const sheet of document.styleSheets) {
      try {
        const rules = sheet.cssRules || sheet.rules;
        for (const rule of rules) {
          if (rule.type === CSSRule.KEYFRAMES_RULE) {
            const name = rule.name;
            const frames = [];
            for (const keyframe of rule.cssRules) {
              frames.push({
                keyText: keyframe.keyText,
                style: keyframe.style.cssText
              });
            }
            keyframes[name] = frames;
          }
        }
      } catch (e) {
        // Cross-origin stylesheet, skip
      }
    }
  } catch (e) {
    return { error: e.message };
  }
  return keyframes;
};

// Mark that instrumentation is loaded
window.__instrumentationLoaded = true;
window.__instrumentationLoadTime = performance.now();
console.log('[Instrumentation] Loaded at', window.__instrumentationLoadTime);
"""


async def run_instrumentation_poc():
    """Run the Playwright instrumentation proof-of-concept."""

    results = {
        "metadata": {
            "url": "https://www.leadflow-marketing.de/",
            "timestamp": datetime.now().isoformat(),
            "script_version": "1.0.0"
        },
        "instrumentation": {
            "loaded": False,
            "load_time_ms": None
        },
        "event_registry": {
            "total_count": 0,
            "by_type": {},
            "by_target": {},
            "sample": []
        },
        "scroll_timeline": {
            "total_entries": 0,
            "duration_ms": None,
            "max_scroll_y": None,
            "samples": []
        },
        "animations": {
            "active_count": 0,
            "animations": [],
            "keyframes": {}
        },
        "errors": []
    }

    async with async_playwright() as p:
        print("[POC] Launching browser...")
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080}
        )

        page = await context.new_page()

        # CRITICAL: Add instrumentation script BEFORE page loads
        print("[POC] Injecting instrumentation script via addInitScript...")
        await page.add_init_script(INSTRUMENTATION_SCRIPT)

        # Navigate to target page
        print("[POC] Navigating to target URL...")
        try:
            await page.goto(
                "https://www.leadflow-marketing.de/",
                wait_until="networkidle",
                timeout=60000
            )
            print("[POC] Page loaded successfully")
        except Exception as e:
            results["errors"].append(f"Navigation error: {str(e)}")
            print(f"[POC] Navigation warning: {e}")

        # Wait for page to stabilize
        await asyncio.sleep(2)

        # Verify instrumentation loaded
        instrumentation_loaded = await page.evaluate("window.__instrumentationLoaded")
        instrumentation_time = await page.evaluate("window.__instrumentationLoadTime")
        results["instrumentation"]["loaded"] = bool(instrumentation_loaded)
        results["instrumentation"]["load_time_ms"] = instrumentation_time
        print(f"[POC] Instrumentation loaded: {instrumentation_loaded}, at {instrumentation_time}ms")

        # Get initial event registry
        initial_events = await page.evaluate("window.__eventRegistry.length")
        print(f"[POC] Events registered before scroll: {initial_events}")

        # Run scroll scenario
        print("[POC] Starting scroll scenario...")

        # Get page height
        page_height = await page.evaluate("document.documentElement.scrollHeight")
        viewport_height = await page.evaluate("window.innerHeight")
        print(f"[POC] Page height: {page_height}px, Viewport: {viewport_height}px")

        # Scroll down the page in steps
        scroll_steps = 10
        scroll_increment = (page_height - viewport_height) // scroll_steps

        for i in range(scroll_steps):
            target_y = min((i + 1) * scroll_increment, page_height - viewport_height)
            await page.evaluate(f"window.scrollTo(0, {target_y})")
            await asyncio.sleep(0.3)  # Wait between scrolls
            print(f"[POC] Scrolled to {target_y}px ({(i+1)*10}%)")

        # Scroll back to top
        await page.evaluate("window.scrollTo(0, 0)")
        await asyncio.sleep(1)

        print("[POC] Scroll scenario complete. Collecting data...")

        # Collect event registry data
        event_registry = await page.evaluate("window.__eventRegistry")
        results["event_registry"]["total_count"] = len(event_registry)

        # Count by type
        type_counts = {}
        target_counts = {}
        for event in event_registry:
            event_type = event.get("type", "unknown")
            target = event.get("target", "unknown")
            type_counts[event_type] = type_counts.get(event_type, 0) + 1
            target_counts[target] = target_counts.get(target, 0) + 1

        results["event_registry"]["by_type"] = dict(sorted(type_counts.items(), key=lambda x: -x[1]))
        results["event_registry"]["by_target"] = dict(sorted(target_counts.items(), key=lambda x: -x[1])[:20])  # Top 20
        results["event_registry"]["sample"] = event_registry[:10]  # First 10 events

        print(f"[POC] Total events registered: {len(event_registry)}")
        print(f"[POC] Event types: {list(type_counts.keys())}")

        # Collect scroll timeline
        scroll_timeline = await page.evaluate("window.__scrollTimeline")
        results["scroll_timeline"]["total_entries"] = len(scroll_timeline)

        if scroll_timeline:
            results["scroll_timeline"]["duration_ms"] = scroll_timeline[-1]["t"] - scroll_timeline[0]["t"]
            results["scroll_timeline"]["max_scroll_y"] = max(s["y"] for s in scroll_timeline)

            # Sample the timeline (every 5th entry, max 50)
            sample_interval = max(1, len(scroll_timeline) // 50)
            results["scroll_timeline"]["samples"] = scroll_timeline[::sample_interval][:50]

        print(f"[POC] Scroll timeline entries: {len(scroll_timeline)}")

        # Collect animations
        animations = await page.evaluate("window.__getAnimations()")
        results["animations"]["active_count"] = len(animations)
        results["animations"]["animations"] = animations

        # Get keyframes from stylesheets
        keyframes = await page.evaluate("window.__getAnimationKeyframes()")
        results["animations"]["keyframes"] = keyframes

        print(f"[POC] Active animations: {len(animations)}")
        print(f"[POC] Keyframe definitions found: {len(keyframes)}")

        # Close browser
        await browser.close()

    # Save results to file
    output_path = Path("/tmp/instrumentation-poc.json")
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2, default=str)

    print(f"\n[POC] Results saved to {output_path}")

    return results


def print_summary(results: dict):
    """Print a human-readable summary of the results."""
    print("\n" + "=" * 60)
    print("INSTRUMENTATION POC RESULTS SUMMARY")
    print("=" * 60)

    print(f"\nTarget URL: {results['metadata']['url']}")
    print(f"Timestamp: {results['metadata']['timestamp']}")

    print(f"\nInstrumentation Status:")
    print(f"  - Loaded: {results['instrumentation']['loaded']}")
    print(f"  - Load time: {results['instrumentation']['load_time_ms']:.2f}ms" if results['instrumentation']['load_time_ms'] else "  - Load time: N/A")

    print(f"\nEvent Registry:")
    print(f"  - Total events registered: {results['event_registry']['total_count']}")
    print(f"  - Top event types:")
    for event_type, count in list(results['event_registry']['by_type'].items())[:10]:
        print(f"      {event_type}: {count}")

    print(f"\nScroll Timeline:")
    print(f"  - Total entries: {results['scroll_timeline']['total_entries']}")
    if results['scroll_timeline']['duration_ms']:
        print(f"  - Duration: {results['scroll_timeline']['duration_ms']:.0f}ms")
        print(f"  - Max scroll Y: {results['scroll_timeline']['max_scroll_y']}px")

    print(f"\nAnimations:")
    print(f"  - Active animations: {results['animations']['active_count']}")
    print(f"  - Keyframe definitions: {len(results['animations']['keyframes'])}")
    if results['animations']['animations']:
        print(f"  - Animation details:")
        for anim in results['animations']['animations'][:5]:
            print(f"      - {anim.get('name', 'unnamed')}: {anim.get('target', 'unknown')} ({anim.get('playState', 'unknown')})")

    if results['errors']:
        print(f"\nErrors encountered:")
        for error in results['errors']:
            print(f"  - {error}")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    results = asyncio.run(run_instrumentation_poc())
    print_summary(results)
