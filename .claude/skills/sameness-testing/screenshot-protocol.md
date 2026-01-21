# Animation-Aware Screenshot Capture Protocol

**Discovered**: 2026-01-20
**Context**: DSLP sameness verification of GigRadar.io clone
**Problem**: Screenshots had "empty areas" - elements invisible despite existing in DOM

## The Problem

Full-page screenshots capture **DOM state**, not **visual state**.

Elements using `IntersectionObserver` (scroll-triggered animations) remain at their **initial state** (`opacity: 0`, `translateY: 30px`) until scrolled into viewport.

```
┌─────────────────────────────────────────────────────────────┐
│           ANIMATION STATE MACHINE                           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐    scroll into    ┌──────────────┐       │
│  │   INITIAL    │ ──────────────────▶│  ANIMATING   │       │
│  │  opacity: 0  │      viewport      │  0 < op < 1  │       │
│  │ translateY:  │                    │  transition  │       │
│  │    30px      │                    │   running    │       │
│  └──────────────┘                    └──────┬───────┘       │
│         ▲                                   │               │
│         │                          animation│complete       │
│         │                                   ▼               │
│         │                            ┌──────────────┐       │
│         │                            │    FINAL     │       │
│    never scrolled                    │  opacity: 1  │       │
│    into view                         │ translateY:  │       │
│         │                            │     0        │       │
│         │                            └──────────────┘       │
│         ▼                                                   │
│  ┌──────────────┐                                           │
│  │  INVISIBLE   │  ← Screenshot captures THIS state        │
│  │  (empty area)│    if element never entered viewport      │
│  └──────────────┘                                           │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## Visual Evidence

**Symptoms of bad screenshot timing**:
- Large empty areas with only gradient/background visible
- Content visible only at hero (top) and footer (bottom)
- File size significantly smaller than expected
- Faint "ghost" outlines where content should be

## The Solution: Scroll-Wait-Capture Protocol

**Key Insight**: Waiting longer at one position does NOT help. You must scroll EACH section into the viewport to trigger its `IntersectionObserver`.

### Correct Protocol

```javascript
async function captureAnimationAwareScreenshot(page, outputPath) {
  // 1. Initial page load
  await page.goto(url, { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(2000); // Wait for JS initialization

  // 2. Scroll through ENTIRE page in viewport-sized steps
  const scrollHeight = await page.evaluate(() => document.body.scrollHeight);
  const viewportHeight = 1080;
  const stepSize = viewportHeight * 0.7; // 70% overlap ensures all triggers fire
  const steps = Math.ceil(scrollHeight / stepSize);

  for (let i = 0; i <= steps; i++) {
    const scrollY = i * stepSize;
    await page.evaluate((y) => window.scrollTo(0, y), scrollY);

    // 3. Wait at EACH step for:
    //    - IntersectionObserver callback (~50ms)
    //    - CSS transition/animation (300-800ms typical)
    //    - Extra buffer for complex animations
    await page.waitForTimeout(600);
  }

  // 4. Scroll back to top
  await page.evaluate(() => window.scrollTo(0, 0));

  // 5. Wait for final settling (return animations, etc.)
  await page.waitForTimeout(500);

  // 6. Verify animations settled (optional but recommended)
  const allSettled = await page.evaluate(() => {
    const elements = document.querySelectorAll('*');
    for (const el of elements) {
      const animations = el.getAnimations();
      if (animations.some(a => a.playState === 'running')) {
        return false;
      }
    }
    return true;
  });

  if (!allSettled) {
    await page.waitForTimeout(1000); // Extra wait if still animating
  }

  // 7. NOW take the screenshot
  await page.screenshot({ path: outputPath, fullPage: true });
}
```

### Why Each Step Matters

| Step | Purpose | Skip = Problem |
|------|---------|----------------|
| Initial wait | JS frameworks initialize | React/Vue not mounted |
| Viewport-step scroll | Triggers IntersectionObserver | Elements stay at opacity: 0 |
| Wait at each step | Animation completes | Capture mid-animation |
| 70% overlap | Handles threshold variations | Some triggers missed |
| Scroll to top | Final position for screenshot | Screenshot starts mid-page |
| Final settle | Return-to-top animations | Hero partially animated |
| Verify settled | Confidence check | Random animation state |

## Anti-Patterns

### WRONG: Fast scroll to bottom
```javascript
// This does NOT work!
await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
await page.waitForTimeout(2000);
await page.screenshot({ path: 'bad.png', fullPage: true });

// Problem: Elements above current viewport never entered viewport
// Their IntersectionObserver callbacks never fired
```

### WRONG: Wait longer at one position
```javascript
// This does NOT work!
await page.goto(url);
await page.waitForTimeout(10000); // Waiting 10 seconds won't help
await page.screenshot({ path: 'still-bad.png', fullPage: true });

// Problem: Off-screen elements never scrolled into view
// No amount of waiting triggers their animations
```

### WRONG: Single smooth scroll
```javascript
// This does NOT work reliably!
await page.evaluate(() => {
  window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' });
});
await page.waitForTimeout(3000);

// Problem: Smooth scroll may move too fast
// IntersectionObserver may not fire for elements that flash through viewport
```

## Quality Heuristics

### File Size Heuristic
```javascript
// Quick sanity check for screenshot completeness
const expectedMinSize = pageHeight * 500; // ~500 bytes per vertical pixel
const actualSize = fs.statSync(screenshotPath).size;

if (actualSize < expectedMinSize * 0.5) {
  console.warn('WARNING: Screenshot may have missing content');
  console.warn(`Expected: ~${expectedMinSize} bytes, Got: ${actualSize} bytes`);
}
```

### Visual Verification
```javascript
// Check that key sections are visible (opacity > threshold)
const sectionsVisible = await page.evaluate(() => {
  const sections = document.querySelectorAll('section, [class*="section"]');
  const results = [];

  sections.forEach((section, i) => {
    const style = window.getComputedStyle(section);
    const opacity = parseFloat(style.opacity);
    const children = section.querySelectorAll('h1, h2, h3, p, img');
    const visibleChildren = Array.from(children).filter(c =>
      parseFloat(window.getComputedStyle(c).opacity) > 0.5
    ).length;

    results.push({
      index: i,
      opacity,
      visibleChildren: visibleChildren,
      totalChildren: children.length
    });
  });

  return results;
});

// Flag sections with low visibility
const problematic = sectionsVisible.filter(s =>
  s.opacity < 0.5 || (s.totalChildren > 0 && s.visibleChildren === 0)
);

if (problematic.length > 0) {
  console.warn('WARNING: Some sections may not be fully visible:', problematic);
}
```

## Integration with DSLP Layer 4

This protocol is required for accurate **Layer 4 (Behavior)** verification:

```yaml
layer_4_verification:
  checks:
    - name: transition_count
      requires: animation_aware_capture
    - name: hover_effects
      requires: standard_capture
    - name: scroll_triggers
      requires: animation_aware_capture
    - name: animation_settlement  # NEW CHECK
      description: "Verify all elements reached final animation state"
      verification: |
        All elements must have:
        - opacity >= 0.99 (not still fading in)
        - No running animations (getAnimations().playState !== 'running')
        - Transform at final position (not mid-translateY)
```

## Related Files

- `instrumentation.js` - Event tracking (injected before page load)
- `scenarios.py` - Scroll scenario definitions
- `comparison.py` - Trace comparison engine

## See Also

- [CLAUDE.md - Principle #25](../../CLAUDE.md) - Universal Property Verification
- [web_motion schema](../../domain_packs/web-motion/schema.yaml) - Animation semantics
- [behavior-invariants.md](../../invariants/behavior-invariants.md) - Behavioral verification
