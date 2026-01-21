# Behavior Invariants

Layer 4 (Behavior) invariants for sameness verification.

---

## Overview

When claiming two websites are "the same", Layer 4 (Behavior) must be verified in addition to Elements, Appearance, and Spatial layers.

```
Layer 1 (Elements): ✓ What components exist
Layer 2 (Appearance): ✓ How each element looks
Layer 3 (Spatial): ✓ How elements relate spatially
Layer 4 (Behavior): ✓ How elements respond ← THIS FILE
```

---

## Behavior Categories

### 1. Scroll-Triggered Behaviors

**Invariant**: Elements that animate on scroll in original must animate identically in clone.

**Verification**:
```
- [ ] Scroll trigger point matches (±50px)
- [ ] Animation name matches
- [ ] Animation duration matches (±50ms)
- [ ] Animation easing matches
- [ ] Stagger timing matches (if applicable)
```

**Common patterns**:
- Fade in on scroll
- Slide up on scroll
- Parallax effects
- Progress indicators
- Sticky headers

---

### 2. Hover Effects

**Invariant**: Elements that respond to hover in original must respond identically in clone.

**Verification**:
```
- [ ] Hover state CSS changes match
- [ ] Hover animation matches
- [ ] Hover transition timing matches
- [ ] Cursor style matches
- [ ] Child element hover propagation matches
```

**Common patterns**:
- Button hover states
- Card lift effects
- Image overlays
- Link underlines
- Icon animations

---

### 3. Click/Tap Behaviors

**Invariant**: Clickable elements must trigger identical behaviors.

**Verification**:
```
- [ ] Click triggers same DOM changes
- [ ] Click animations match
- [ ] Navigation behavior matches
- [ ] Form submission behavior matches
- [ ] Modal/popup behavior matches
```

**Common patterns**:
- Accordion expand/collapse
- Tab switching
- Modal triggers
- Navigation links
- Form buttons

---

### 4. Animation Timing

**Invariant**: CSS and JS animations must have matching timing.

**Verification**:
```
- [ ] Animation duration matches (±10%)
- [ ] Animation delay matches (±50ms)
- [ ] Animation easing function matches
- [ ] Keyframe percentages match
- [ ] Animation iteration count matches
```

**Common patterns**:
- Loading spinners
- Pulse effects
- Fade transitions
- Slide animations
- Scale transforms

---

### 5. Event Listener Registration

**Invariant**: Event listener patterns should be similar (not necessarily identical count).

**Verification**:
```
- [ ] Critical event types present (scroll, click, hover)
- [ ] No missing event handlers for interactive elements
- [ ] No excessive event listeners (performance)
- [ ] Event delegation patterns match
```

---

### 6. Responsive Breakpoints

**Invariant**: Behavior changes at same breakpoints.

**Verification**:
```
- [ ] Mobile menu triggers at same width
- [ ] Layout shifts occur at same breakpoints
- [ ] Touch vs mouse behavior matches device
- [ ] Responsive animations match
```

---

## Verification Protocol

### Before Claiming "Same"

```bash
# 1. Run full sameness test
/sameness "https://original.com" "https://clone.com"

# 2. If behavior score < 90%, investigate
/compare-behavior "{specific element}"

# 3. Fix and re-test
# ... fix code ...
/sameness "https://original.com" "https://clone.com"
```

### Behavior Checklist

```markdown
## Layer 4 (Behavior) Verification

### Scroll Behaviors
- [ ] Hero section scroll animation
- [ ] Section fade-in animations
- [ ] Parallax effects
- [ ] Sticky navigation
- [ ] Scroll progress indicator

### Hover Effects
- [ ] Button hover states
- [ ] Card hover effects
- [ ] Link hover styles
- [ ] Image hover overlays

### Click Behaviors
- [ ] Navigation links
- [ ] CTA buttons
- [ ] Accordion/FAQ items
- [ ] Modal triggers
- [ ] Form submissions

### Animations
- [ ] Loading animations
- [ ] Transition timings
- [ ] Keyframe animations
- [ ] CSS transforms
```

---

## Tolerance Thresholds

| Metric | Threshold | Severity if Exceeded |
|--------|-----------|---------------------|
| Animation duration | ±50ms | Minor |
| Animation delay | ±50ms | Minor |
| Scroll trigger | ±50px | Minor |
| Event count | ±20% | Minor |
| Missing animation | 0 | Major |
| Missing event type | 0 | Major |
| Wrong easing | N/A | Minor |

---

## Common Violations

### Missing Scroll Animation

```
Original: Section fades in at scroll position 800px
Clone: Section is always visible (no animation)

Fix: Add IntersectionObserver or scroll listener
```

### Wrong Animation Duration

```
Original: fadeIn 400ms ease-out
Clone: fadeIn 600ms ease

Fix: Update CSS animation-duration and animation-timing-function
```

### Missing Hover Effect

```
Original: Button scales 1.05 on hover
Clone: No hover effect

Fix: Add :hover CSS rule with transform
```

### Extra Event Listeners

```
Original: 15 scroll listeners
Clone: 150 scroll listeners (10x more!)

Fix: Implement event delegation, debounce scroll handlers
```

---

## Tools

| Command | Purpose |
|---------|---------|
| `/sameness` | Full 4-layer comparison |
| `/squeeze` | Discover hidden behaviors |
| `/compare-behavior` | Compare specific behavior |

---

## See Also

- [CLAUDE.md - Principle #25](../CLAUDE.md) - Four-layer verification
- [sameness-testing skill](../skills/sameness-testing/) - Implementation
- [meta-principles.md](../principles/meta-principles.md) - Visual sameness checklist
