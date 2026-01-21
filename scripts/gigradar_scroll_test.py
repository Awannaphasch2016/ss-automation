#!/usr/bin/env python3
"""
Observe scroll-triggered animations on gigradar.io
Captures screenshots at different scroll positions to document animation behavior.
"""

from playwright.sync_api import sync_playwright
import time


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1920, "height": 1080})

        print("Navigating to gigradar.io...")
        page.goto("https://gigradar.io/", wait_until="networkidle")
        print("Page loaded.")

        # Wait for any initial animations to settle
        page.wait_for_timeout(2000)

        # Take initial screenshot at top
        page.screenshot(path="/tmp/gigradar-initial.png")
        print("Captured initial screenshot.")

        # Find the "How It Works" section
        how_it_works = page.locator("text=How It Works").first

        # Scroll slowly toward the section, stopping before timeline is visible
        print("Scrolling toward 'How It Works' section...")

        # First, scroll to bring "How It Works" heading into view but timeline below viewport
        how_it_works.scroll_into_view_if_needed()
        page.wait_for_timeout(500)

        # Scroll up a bit so we can capture "before timeline visible" state
        page.evaluate("window.scrollBy(0, -300)")
        page.wait_for_timeout(1000)

        # Screenshot BEFORE timeline step 01 is fully visible
        page.screenshot(path="/tmp/gigradar-before-timeline.png")
        print("Captured: /tmp/gigradar-before-timeline.png (before timeline visible)")

        # Now slowly scroll to reveal step 01
        print("Scrolling to reveal Step 01...")
        for _ in range(6):
            page.evaluate("window.scrollBy(0, 100)")
            page.wait_for_timeout(300)

        page.wait_for_timeout(1000)  # Let animations play
        page.screenshot(path="/tmp/gigradar-step01-visible.png")
        print("Captured: /tmp/gigradar-step01-visible.png")

        # Continue scrolling to step 02
        print("Scrolling to reveal Step 02...")
        for _ in range(6):
            page.evaluate("window.scrollBy(0, 100)")
            page.wait_for_timeout(300)

        page.wait_for_timeout(1000)  # Let animations play
        page.screenshot(path="/tmp/gigradar-step02-visible.png")
        print("Captured: /tmp/gigradar-step02-visible.png")

        # Get some DOM information about the timeline elements
        print("\n--- Analyzing Timeline Elements ---")

        # Check for animation-related classes or styles
        timeline_info = page.evaluate("""
            () => {
                const results = [];

                // Look for step elements
                const steps = document.querySelectorAll('[class*="step"], [class*="timeline"], [class*="how-it-works"]');
                steps.forEach((el, i) => {
                    if (i < 10) {  // Limit output
                        const computed = window.getComputedStyle(el);
                        results.push({
                            tag: el.tagName,
                            class: el.className.substring(0, 100),
                            opacity: computed.opacity,
                            transform: computed.transform,
                            transition: computed.transition.substring(0, 100)
                        });
                    }
                });

                // Also look for elements with animation/transition classes
                const animated = document.querySelectorAll('[class*="animate"], [class*="fade"], [class*="slide"], [class*="aos"]');
                animated.forEach((el, i) => {
                    if (i < 10) {
                        const computed = window.getComputedStyle(el);
                        results.push({
                            tag: el.tagName,
                            class: el.className.substring(0, 100),
                            opacity: computed.opacity,
                            transform: computed.transform,
                            transition: computed.transition.substring(0, 100)
                        });
                    }
                });

                return results;
            }
        """)

        for item in timeline_info:
            print(f"Element: {item['tag']} | Class: {item['class'][:50]}...")
            print(f"  Opacity: {item['opacity']} | Transform: {item['transform']}")
            print(f"  Transition: {item['transition']}")
            print()

        # Take a full-page screenshot for reference
        page.screenshot(path="/tmp/gigradar-full-page.png", full_page=True)
        print("Captured full page screenshot: /tmp/gigradar-full-page.png")

        # Also get the page HTML around the timeline for analysis
        timeline_html = page.evaluate("""
            () => {
                const section = document.querySelector('[class*="how"], [id*="how"]');
                if (section) {
                    return section.outerHTML.substring(0, 3000);
                }
                return "Section not found by class/id";
            }
        """)
        print("\n--- Timeline Section HTML (excerpt) ---")
        print(timeline_html[:1500] if timeline_html else "Not found")

        browser.close()
        print("\nDone! Screenshots saved to /tmp/")


if __name__ == "__main__":
    main()
