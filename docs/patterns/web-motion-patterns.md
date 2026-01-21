# Web Motion Pattern Catalog

## Overview

This catalog documents curated animation patterns for web applications. Patterns are implementation-neutral and can be generated using the `/animate` command.

**Domain**: web_motion
**Version**: 1.0.0
**Last Updated**: 2026-01-19

## Pattern Index

| Pattern ID | Name | Category | Complexity | Common Use Cases |
|------------|------|----------|------------|------------------|
| `scroll_reveal` | Scroll Reveal | element_enter | Simple | Cards, sections, content blocks |
| `parallax` | Parallax Scroll | scroll_linked | Medium | Hero backgrounds, layered content |
| `stagger_animation` | Stagger Animation | element_enter | Medium | Lists, grids, navigation items |
| `hover_lift` | Hover Lift | user_interaction | Simple | Cards, buttons, interactive elements |
| `number_counter` | Number Counter | timed_sequence | Medium | Stats, metrics, counters |
| `fade_slide_sequence` | Fade Slide Sequence | timed_sequence | Medium | Hero sections, page load animations |

---

## Pattern: scroll_reveal

**ID**: `scroll_reveal`
**Category**: element_enter
**Complexity**: Simple
**Backends**: React+CSS, GSAP, Framer Motion, WAAPI

### Description

Element fades and slides into view when scrolling into viewport. This is the most common animation pattern for revealing content progressively as users scroll.

### Visual Behavior

```
Before:
  [      ]  ← Element invisible (opacity: 0)
   ↑ 40px   ← Element positioned below final location

After (enters viewport):
  [Content]  ← Element visible (opacity: 1)
             ← Element at final position

Transition: 500-600ms, ease-out
```

### Natural Language Triggers

- "fade in on scroll"
- "slide up when visible"
- "reveal on viewport entry"
- "appear when scrolling"
- "animate in when user scrolls"

### Parameters

| Parameter | Type | Default | Range | Description |
|-----------|------|---------|-------|-------------|
| `slide_distance` | number | 40 | 20-100 | How far element slides from initial position (px) |
| `fade_from` | number | 0 | 0-1 | Starting opacity |
| `fade_to` | number | 1 | 0-1 | Ending opacity |
| `duration_ms` | number | 600 | 300-1000 | Animation duration |
| `threshold` | number | 0.5 | 0-1 | % of element visible before trigger (IntersectionObserver) |
| `easing` | string | "easeOutQuad" | - | Timing function |

### Variants

#### scroll_reveal_from_left
Element slides in from left instead of bottom.
```yaml
changes:
  y: null
  x: {from: -40, to: 0}
```

#### scroll_reveal_from_right
Element slides in from right instead of bottom.
```yaml
changes:
  y: null
  x: {from: 40, to: 0}
```

#### scroll_reveal_scale
Element fades in with subtle scale effect.
```yaml
changes:
  y: {from: 20, to: 0}
  scale: {from: 0.95, to: 1}
```

### Usage Examples

**Command**:
```
/animate "fade and slide up cards when they enter viewport"
```

**Semantic Spec (L1)**:
```yaml
scene_type: element_enter
driver: {type: time, duration_ms: 600}
easing: easeOutQuad
trigger:
  type: on_enter_viewport
  threshold: 0.5
target_elements:
  - selector: ".card"
    tracks:
      y: {from: 40, to: 0}
      opacity: {from: 0, to: 1}
constraints:
  play_once: true
  prefer_css: true
```

**Generated Code (React+CSS)**:
```typescript
// Card.tsx
import { useEffect, useRef, useState } from "react";
import "./Card.css";

export const Card = ({ children }) => {
  const [isVisible, setIsVisible] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setIsVisible(true);
        }
      },
      { threshold: 0.5 }
    );

    if (ref.current) observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);

  return (
    <div ref={ref} className={`card ${isVisible ? "card--visible" : ""}`}>
      {children}
    </div>
  );
};
```

```css
/* Card.css */
.card {
  opacity: 0;
  transform: translateY(40px);
  transition: opacity 600ms cubic-bezier(0.25, 0.46, 0.45, 0.94),
              transform 600ms cubic-bezier(0.25, 0.46, 0.45, 0.94);
}

.card--visible {
  opacity: 1;
  transform: translateY(0);
}

@media (prefers-reduced-motion: reduce) {
  .card {
    transition: none;
    opacity: 1;
    transform: none;
  }
}
```

### Best Practices

1. **Threshold**: Use 0.5 (50% visibility) for most cases. Lower values (0.2-0.3) for tall elements.
2. **Duration**: 500-600ms feels natural. Avoid > 800ms (too slow).
3. **Slide Distance**: 30-50px is subtle. Avoid > 80px (too dramatic).
4. **Play Once**: Set `play_once: true` to avoid re-triggering on scroll up.
5. **Accessibility**: Always include `prefers-reduced-motion` fallback.

### Performance Notes

- GPU-accelerated (uses `transform` and `opacity`)
- No layout reflow
- IntersectionObserver is efficient (passive observation)
- Memory cleanup: Always disconnect observer on unmount

### Real-World Examples

- GigRadar.io: Stats cards, timeline steps
- Stripe.com: Feature sections
- Airbnb.com: Listing cards

---

## Pattern: parallax

**ID**: `parallax`
**Category**: scroll_linked
**Complexity**: Medium
**Backends**: GSAP (recommended), WAAPI, React+JS

### Description

Element moves at different speed than scroll to create depth illusion. Background moves slower than foreground, creating 3D effect.

### Visual Behavior

```
Scroll Position 0:
  [Background]  ← Position Y = 0
  [Foreground]  ← Position Y = 0

Scroll Position 100px:
  [Background]  ← Position Y = -50px (speed × 0.5)
  [Foreground]  ← Position Y = -100px (normal scroll)

Result: Background appears "deeper" in z-space
```

### Natural Language Triggers

- "parallax effect"
- "scroll at different speed"
- "depth scrolling"
- "background moves slower"
- "layered scroll"

### Parameters

| Parameter | Type | Default | Range | Description |
|-----------|------|---------|-------|-------------|
| `speed_multiplier` | number | 0.5 | 0.1-2.0 | Relative speed (0.5 = half speed, 2.0 = double speed) |
| `direction` | string | "vertical" | [vertical, horizontal] | Scroll direction |
| `scroll_range_px` | number | viewport_height | - | Distance over which effect applies |

### Usage Examples

**Command**:
```
/animate "background image parallax at half speed"
```

**Generated Code (GSAP)**:
```typescript
import { useEffect, useRef } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

export const ParallaxBackground = ({ children }) => {
  const bgRef = useRef(null);

  useEffect(() => {
    gsap.to(bgRef.current, {
      y: -100,
      ease: "none",
      scrollTrigger: {
        trigger: bgRef.current,
        start: "top bottom",
        end: "bottom top",
        scrub: true,  // Links animation directly to scroll
      },
    });
  }, []);

  return (
    <div ref={bgRef} className="parallax-bg">
      {children}
    </div>
  );
};
```

### Best Practices

1. **Speed Multiplier**: 0.3-0.7 for backgrounds, 1.2-1.5 for foregrounds
2. **Requires JS**: Pure CSS parallax not widely supported
3. **Performance**: Use `will-change: transform` for smoother animation
4. **Mobile**: Consider disabling on mobile (performance concerns)

### Performance Notes

- Runs on scroll events (can cause jank if not optimized)
- GSAP's ScrollTrigger uses requestAnimationFrame internally
- Use `scrub: true` for smooth scroll-linked animation
- Avoid animating > 3 layers simultaneously

### Real-World Examples

- Apple.com: Product pages
- Firewatch game website
- Many hero sections with background images

---

## Pattern: stagger_animation

**ID**: `stagger_animation`
**Category**: element_enter
**Complexity**: Medium
**Backends**: React+CSS, GSAP (recommended), Framer Motion

### Description

Sequential animation of multiple elements with delay. Creates "wave" or "cascade" effect as elements animate one after another.

### Visual Behavior

```
Element 1: Animates at t=0ms
Element 2: Animates at t=100ms
Element 3: Animates at t=200ms
Element 4: Animates at t=300ms
...

Total time = base_duration + (n-1) × stagger_delay
```

### Natural Language Triggers

- "animate one by one"
- "sequential reveal"
- "cascade animation"
- "stagger children"
- "wave effect"

### Parameters

| Parameter | Type | Default | Range | Description |
|-----------|------|---------|-------|-------------|
| `stagger_delay_ms` | number | 100 | 50-300 | Delay between each element |
| `base_duration_ms` | number | 500 | 300-800 | Duration for each element's animation |
| `threshold` | number | 0.3 | 0-1 | Viewport visibility trigger |

### Usage Examples

**Command**:
```
/animate "grid items fade in with stagger effect"
```

**Generated Code (CSS)**:
```css
.grid-item {
  opacity: 0;
  transform: translateY(20px);
  transition: opacity 500ms ease-out, transform 500ms ease-out;
}

.grid-item:nth-child(1) { transition-delay: 0ms; }
.grid-item:nth-child(2) { transition-delay: 100ms; }
.grid-item:nth-child(3) { transition-delay: 200ms; }
.grid-item:nth-child(4) { transition-delay: 300ms; }
.grid-item:nth-child(5) { transition-delay: 400ms; }
/* ... */

.grid-item.is-visible {
  opacity: 1;
  transform: translateY(0);
}
```

**Generated Code (GSAP - cleaner)**:
```typescript
import { useEffect, useRef } from "react";
import gsap from "gsap";

export const StaggerGrid = ({ children }) => {
  const gridRef = useRef(null);

  useEffect(() => {
    gsap.fromTo(
      gridRef.current.children,
      { y: 20, opacity: 0 },
      {
        y: 0,
        opacity: 1,
        duration: 0.5,
        stagger: 0.1,  // 100ms delay between elements
        ease: "power2.out",
      }
    );
  }, []);

  return <div ref={gridRef} className="grid">{children}</div>;
};
```

### Best Practices

1. **Delay**: 80-120ms feels smooth. < 50ms too fast, > 200ms too slow.
2. **Max Elements**: Limit stagger to 10-15 elements (avoid long wait times).
3. **Direction**: Consider staggering from center outward or in reading order.
4. **Mobile**: Reduce or disable stagger on mobile (faster load perception).

### Variants

- **stagger_from_center**: Start from middle, animate outward
- **stagger_random**: Randomize order (avoid for UX reasons)
- **stagger_grid**: Stagger both horizontally and vertically

### Real-World Examples

- GigRadar.io: Stats cards grid
- Portfolio sites: Project thumbnails
- E-commerce: Product grids

---

## Pattern: hover_lift

**ID**: `hover_lift`
**Category**: user_interaction
**Complexity**: Simple
**Backends**: CSS-only (recommended), React+CSS, Framer Motion

### Description

Element lifts with shadow on hover, creating interactive feedback. Common for cards, buttons, and clickable elements.

### Visual Behavior

```
Normal State:
  [Card]
  ─────────  ← Ground level
  Shadow: subtle

Hover State:
  [Card]  ↑ 8px lifted
  ─────────  ← Ground level
  Shadow: stronger, larger
```

### Natural Language Triggers

- "lift on hover"
- "float on mouse over"
- "card hover effect"
- "elevate on hover"

### Parameters

| Parameter | Type | Default | Range | Description |
|-----------|------|---------|-------|-------------|
| `lift_distance` | number | 8 | 4-16 | How far element lifts (px) |
| `scale_amount` | number | 1.02 | 1.0-1.1 | Optional scale increase |
| `duration_ms` | number | 200 | 150-300 | Transition duration |
| `shadow_intensity` | number | 0.15 | 0.1-0.3 | Shadow opacity increase |

### Usage Examples

**Command**:
```
/animate "cards lift on hover"
```

**Generated Code (CSS - Pure)**:
```css
.card {
  transition: transform 200ms ease-out, box-shadow 200ms ease-out;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.card:hover {
  transform: translateY(-8px) scale(1.02);
  box-shadow: 0 12px 24px rgba(0, 0, 0, 0.15);
}

@media (prefers-reduced-motion: reduce) {
  .card {
    transition: none;
  }
  .card:hover {
    transform: none;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
  }
}
```

### Best Practices

1. **Lift Distance**: 6-10px is optimal. Avoid > 16px (too dramatic).
2. **Shadow**: Increase shadow blur and opacity on hover (enhances depth).
3. **Scale**: Optional 1.01-1.03 scale adds polish (avoid > 1.05).
4. **Cursor**: Add `cursor: pointer` for clickable elements.
5. **Performance**: Pure CSS is most performant (GPU-accelerated transform).

### Performance Notes

- Pure CSS transition (no JS overhead)
- GPU-accelerated (transform)
- No layout reflow
- Works on touch devices (use `:active` pseudo-class)

### Real-World Examples

- Material Design: Elevated cards
- Most SaaS landing pages
- E-commerce product cards

---

## Pattern: number_counter

**ID**: `number_counter`
**Category**: timed_sequence
**Complexity**: Medium
**Backends**: GSAP (recommended), React+JS, vanilla JS

### Description

Animated counting from start to end number. Common for stats, metrics, and counters.

### Visual Behavior

```
Start (on enter viewport):
  0

During animation (500ms):
  0 → 156 → 478 → 852 → ...

End (after 2000ms):
  1,247
```

### Natural Language Triggers

- "count up animation"
- "number animation"
- "animated counter"
- "incrementing number"
- "stats animation"

### Parameters

| Parameter | Type | Default | Range | Description |
|-----------|------|---------|-------|-------------|
| `start_value` | number | 0 | - | Starting number |
| `end_value` | number | **required** | - | Target number |
| `duration_ms` | number | 2000 | 1000-3000 | Animation duration |
| `format` | string | "integer" | [integer, decimal, currency, percentage] | Number formatting |
| `easing` | string | "easeOutQuart" | - | Slower at end feels more natural |

### Usage Examples

**Command**:
```
/animate "count up to 1247 for reviews stat"
```

**Generated Code (GSAP)**:
```typescript
import { useEffect, useRef } from "react";
import gsap from "gsap";

export const NumberCounter = ({ endValue, format = "integer" }) => {
  const counterRef = useRef(null);
  const valueRef = useRef({ value: 0 });

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          gsap.to(valueRef.current, {
            value: endValue,
            duration: 2,
            ease: "power4.out",
            onUpdate: () => {
              const formatted = format === "integer"
                ? Math.round(valueRef.current.value).toLocaleString()
                : valueRef.current.value.toFixed(2);
              if (counterRef.current) {
                counterRef.current.textContent = formatted;
              }
            },
          });
          observer.disconnect();
        }
      },
      { threshold: 0.8 }
    );

    if (counterRef.current) observer.observe(counterRef.current);
    return () => observer.disconnect();
  }, [endValue, format]);

  return <span ref={counterRef}>0</span>;
};
```

### Best Practices

1. **Duration**: 1.5-2.5s feels right. < 1s too fast, > 3s too slow.
2. **Easing**: Use easeOutQuart or easeOutQuint (slows at end, easier to read).
3. **Format**: Always format large numbers (1,247 not 1247).
4. **Trigger**: Use high threshold (0.8) to ensure user sees full animation.
5. **Play Once**: Counter should not re-trigger on scroll up.

### Formatting Options

```typescript
// Integer: 1,247
Math.round(value).toLocaleString()

// Decimal: 4.89
value.toFixed(2)

// Currency: $15,000
new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(value)

// Percentage: 96%
`${Math.round(value)}%`
```

### Real-World Examples

- GigRadar.io: Stats section (800+ agencies, $15M+ connects)
- Landing pages: Social proof metrics
- Dashboards: Key metrics

---

## Pattern: fade_slide_sequence

**ID**: `fade_slide_sequence`
**Category**: timed_sequence
**Complexity**: Medium
**Backends**: React+CSS, GSAP, Framer Motion

### Description

Multiple elements fade/slide in sequence on page load. Common for hero sections and entrance animations.

### Visual Behavior

```
t=0ms: Page loads, all elements invisible

t=300ms: Element 1 fades + slides in

t=500ms: Element 2 fades + slides in

t=700ms: Element 3 fades + slides in

Total sequence: 700ms + element_duration
```

### Natural Language Triggers

- "hero animation sequence"
- "load animation"
- "entrance sequence"
- "sequential page load"

### Parameters

| Parameter | Type | Default | Range | Description |
|-----------|------|---------|-------|-------------|
| `initial_delay_ms` | number | 300 | 0-500 | Delay before first element |
| `stagger_delay_ms` | number | 200 | 100-400 | Delay between elements |
| `element_duration_ms` | number | 800 | 500-1000 | Duration for each element |

### Usage Examples

**Command**:
```
/animate "hero title, subtitle, and CTA fade in sequence"
```

**Generated Code (CSS)**:
```css
.hero-title,
.hero-subtitle,
.hero-cta {
  opacity: 0;
  transform: translateY(30px);
  animation: fade-slide-up 800ms cubic-bezier(0.16, 1, 0.3, 1) forwards;
}

.hero-title {
  animation-delay: 300ms;
}

.hero-subtitle {
  animation-delay: 500ms;
}

.hero-cta {
  animation-delay: 700ms;
}

@keyframes fade-slide-up {
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
```

### Best Practices

1. **Limit Elements**: 3-5 elements max (avoid long load perception).
2. **Initial Delay**: 200-400ms gives page time to settle.
3. **Stagger**: 150-250ms between elements feels smooth.
4. **Mobile**: Reduce delays by 30-50% on mobile.

### Real-World Examples

- Most SaaS landing pages
- GigRadar.io: Hero section
- Product launch pages

---

## Pattern Composition

Patterns can be combined for complex animations:

### Example: Card Grid with Scroll Reveal + Stagger

**Command**:
```
/animate "cards in grid fade up with stagger when scrolling in"
```

**Combines**:
- `scroll_reveal` (viewport trigger, fade + slide)
- `stagger_animation` (sequential delay)

**Result**: Cards animate one by one as grid enters viewport.

### Example: Hero with Sequence + Parallax

**Command**:
```
/animate "hero content fades in sequence, background has parallax"
```

**Combines**:
- `fade_slide_sequence` (title, subtitle, CTA)
- `parallax` (background image)

**Result**: Content animates on load while background has depth effect on scroll.

---

## Backend Recommendations

| Pattern | Recommended Backend | Reasoning |
|---------|---------------------|-----------|
| `scroll_reveal` | React+CSS | Simple, no dependencies, performant |
| `parallax` | GSAP | Smooth scroll-linked animation (ScrollTrigger) |
| `stagger_animation` | GSAP | Clean stagger syntax, fewer CSS rules |
| `hover_lift` | CSS-only | Pure CSS most performant |
| `number_counter` | GSAP | Easiest number tweening |
| `fade_slide_sequence` | React+CSS | No dependencies for simple sequences |

**General Rule**: Prefer CSS for simple patterns, GSAP for complex/scroll-linked patterns.

---

## Creating Custom Patterns

Found a new pattern not in this catalog? Here's how to add it:

### Step 1: Document Pattern

Create entry in `.claude/domain_packs/web-motion/patterns.yaml`:

```yaml
- id: my_pattern
  name: "My Pattern Name"
  category: [element_enter|scroll_linked|user_interaction|timed_sequence]
  description: "Clear description of visual behavior"
  triggers:
    natural_language:
      - "natural language phrase 1"
      - "natural language phrase 2"
  semantic_template:
    scene_type: ...
    driver: ...
    # ... full L1 spec
  parameters:
    - name: param1
      type: number
      default: value
```

### Step 2: Create Generator

Write Python script in `.claude/domain_packs/web-motion/generators/`:

```python
def generate(semantic_spec, pattern, parameters):
    # Template rendering logic
    return code_string
```

### Step 3: Test Pattern

```
/animate "my pattern description"
```

Verify generated code matches expected behavior.

### Step 4: Document Here

Add pattern entry to this catalog with:
- Description
- Visual behavior diagram
- Parameters
- Usage examples
- Best practices

---

## Related Documentation

- [DSLP Architecture Guide](../dslp-architecture.md)
- [/animate Command](./../.claude/commands/animate.md)
- [DSLP Core Skill](./../.claude/skills/dslp-core/)
- [Domain-Web-Animation Skill](./../.claude/skills/domain-web-animation/)
- [Web Motion Domain Pack](./../.claude/domain_packs/web-motion/)

---

## Pattern Request

Missing a pattern you need? Submit a request:

1. Describe visual behavior
2. Provide reference URL (if available)
3. Specify use case
4. Tag: pattern-request

Community-contributed patterns are reviewed and added to the catalog.
