# DSLP Core Skill - Implementation Instructions

## Overview

The DSLP Core skill implements the universal L0→L1→L2→L3→L4 pipeline for converting natural language intent into domain-specific artifacts. This skill is **domain-agnostic** and requires composition with domain packs and domain skills.

## Skill Invocation

**When to Use:**
- Converting natural language descriptions to structured implementations
- Pattern-based code generation
- Domain-specific artifact creation

**Composition Pattern:**
```
User Intent → DSLP Core (pipeline) + Domain Pack (knowledge) + Domain Skill (implementation) → Artifacts
```

## Pipeline Stages

### Stage 1: Parse Intent (L0 → L1)

**Input:** Natural language description
**Output:** Semantic specification (domain-shaped)

**Process:**
1. Load domain pack schema from `.claude/domain_packs/{domain}/schema.yaml`
2. Extract key semantic elements from natural language:
   - Scene type (what kind of behavior)
   - Driver (what controls the behavior)
   - Trigger (when it happens)
   - Targets (what elements affected)
   - Constraints (behavioral rules)
3. Map natural language to schema vocabulary
4. Produce structured semantic spec

**Example (web_motion domain):**

Input:
> "When a card enters the viewport, slide it upward 40px, fade it in from opacity 0 to 1 over 500ms, ease-out, only once."

Output (Semantic Spec):
```yaml
scene_type: element_enter
driver:
  type: time
  duration_ms: 500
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

### Stage 2: Match Patterns (L1 → L2)

**Input:** Semantic specification + Domain pack patterns
**Output:** Pattern plan (list of patterns with parameters)

**Process:**
1. Load pattern library from `.claude/domain_packs/{domain}/patterns.yaml`
2. Match semantic spec against pattern triggers:
   - Check natural language similarity
   - Match semantic template structure
   - Score pattern applicability
3. Select best matching pattern(s)
4. Extract parameters from semantic spec
5. Produce pattern plan

**Matching Algorithm:**
```
For each pattern in library:
  score = 0
  if pattern.scene_type == spec.scene_type: score += 3
  if pattern.driver.type == spec.driver.type: score += 2
  if pattern.trigger.type == spec.trigger.type: score += 2
  if nl_similarity(pattern.triggers, user_intent) > 0.7: score += 3

Select pattern with highest score
```

**Example:**

Input: Semantic spec (from Stage 1)

Output (Pattern Plan):
```yaml
patterns:
  - id: scroll_reveal
    parameters:
      slide_distance: 40
      fade_from: 0
      fade_to: 1
      duration_ms: 500
      threshold: 0.5
    target_selector: ".card"
```

### Stage 3: Select Backend (L2 → L3)

**Input:** Pattern plan + Available backends
**Output:** Implementation plan (technology-specific)

**Process:**
1. Load backend mappings from `.claude/domain_packs/{domain}/backends.yaml`
2. Detect project technology stack:
   - Read package.json for framework/library detection
   - Check existing dependencies
3. Apply selection criteria:
   - Pattern complexity
   - Dependency tolerance
   - Framework compatibility
4. Select best backend for each pattern
5. Produce implementation plan with file generation instructions

**Backend Selection Logic:**
```
detected_stack = detect_stack()  # React, Vue, vanilla JS, etc.
pattern_complexity = assess_complexity(pattern)

if detected_stack.has("react"):
  if pattern_complexity == "simple":
    backend = "react_css"
  else if detected_stack.has("framer-motion"):
    backend = "framer_motion"
  else:
    backend = "react_css"  # fallback
else if pattern.requires_scroll_linked:
  if detected_stack.has("gsap"):
    backend = "gsap"
  else:
    backend = "waapi"  # fallback
else:
  backend = "css_only"
```

**Example:**

Input: Pattern plan (from Stage 2)
Context: React project with no animation libraries

Output (Implementation Plan):
```yaml
backend: react_css
implementation:
  strategy: "CSS keyframes + IntersectionObserver + React state"
  files:
    - path: "src/components/Card.tsx"
      generator: "react_css_scroll_reveal"
    - path: "src/components/Card.css"
      generator: "css_keyframes"
  dependencies:
    required: []
    optional: []
```

### Stage 4: Generate Artifacts (L3 → L4)

**Input:** Implementation plan + Pattern parameters
**Output:** Code files, configs, documentation

**Process:**
1. Load generator scripts from `.claude/domain_packs/{domain}/generators/`
2. For each file in implementation plan:
   - Execute generator with pattern parameters
   - Produce code string
   - Format/lint code
3. Write files or return code snippets
4. Generate integration instructions

**Generator Interface:**
```python
def generate(semantic_spec, pattern, parameters):
    """
    Generate code artifact from semantic specification.

    Args:
        semantic_spec: L1 semantic specification dict
        pattern: L2 pattern selection dict
        parameters: Pattern-specific parameters dict

    Returns:
        str: Generated code artifact
    """
    # Template rendering logic here
    return code_string
```

**Example:**

Input: Implementation plan (from Stage 3)

Output (Artifacts):

**File: src/components/Card.tsx**
```typescript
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

**File: src/components/Card.css**
```css
.card {
  opacity: 0;
  transform: translateY(40px);
  transition: opacity 500ms ease-out, transform 500ms ease-out;
}

.card--visible {
  opacity: 1;
  transform: translateY(0);
}
```

## Integration with Thinking Tuple

DSLP Core operates within the Thinking Tuple framework:

**Tuple Structure:**
```
Constraints:
  - User intent (L0)
  - Domain pack loaded
  - Target project context

Invariant:
  - Artifacts must match semantic intent
  - Code must be syntactically valid
  - Implementation must follow project conventions

Principles:
  - #2 Progressive Evidence (verify through layers)
  - Domain separation (pipeline vs knowledge vs implementation)

Strategy:
  [
    {skill: "dslp-core", stage: "parse_intent"},
    {skill: "dslp-core", stage: "match_patterns"},
    {skill: "dslp-core", stage: "select_backend"},
    {skill: "domain-web-animation", stage: "generate_code"},  # Domain skill
    {skill: "dslp-core", stage: "integrate_artifacts"}
  ]

Check:
  - Layer 1: Syntax valid
  - Layer 2: Semantic spec matches intent
  - Layer 3: Pattern correctly selected
  - Layer 4: Visual/behavioral verification (Playwright)
```

## Composition with Domain Skills

DSLP Core provides the pipeline; domain skills provide implementation expertise.

**Division of Responsibility:**

| Component | Responsibility | Knowledge Type |
|-----------|----------------|----------------|
| **DSLP Core** | Pipeline orchestration (L0→L4) | Procedural (how to transform) |
| **Domain Pack** | Semantic schemas, patterns, backends | Declarative (what exists) |
| **Domain Skill** | Code generation, debugging, optimization | Procedural (how to implement) |

**Composition Example:**
```
/animate "scroll reveal on cards"

→ Thinking Tuple Strategy:
  1. dslp-core.parse_intent(domain=web_motion)
  2. dslp-core.match_patterns(domain=web_motion)
  3. dslp-core.select_backend(domain=web_motion)
  4. domain-web-animation.generate_code()  # Domain expertise
  5. domain-web-animation.optimize()       # Domain expertise
  6. dslp-core.integrate_artifacts()

→ Artifacts produced
```

## Error Handling

**Stage 1 Failures:**
- Intent too vague → Ask clarifying questions
- Domain vocabulary mismatch → Suggest closest matches

**Stage 2 Failures:**
- No pattern match → Suggest creating custom pattern
- Multiple patterns match → Ask user to choose

**Stage 3 Failures:**
- No suitable backend → Recommend installing library
- Backend not available → Fallback to simpler backend

**Stage 4 Failures:**
- Generator missing → Use generic template
- Syntax errors → Invoke domain skill for fixing

## Extension: Adding New Domains

To add a new domain (e.g., "data_visualization"):

1. Create domain pack directory:
   ```
   .claude/domain_packs/data_visualization/
   ├── schema.yaml       # L1 semantic structure
   ├── patterns.yaml     # L2 pattern library
   ├── backends.yaml     # L3 backend mappings
   └── generators/       # L4 code generators
   ```

2. Define semantic schema (L1)
3. Curate pattern library (L2)
4. Map patterns to backends (L3)
5. Create generators (L4)
6. Create domain skill for implementation expertise
7. Create slash command wrapper (optional)

DSLP Core requires **no modifications** - it's domain-agnostic.

## Notes

- DSLP Core is stateless - all context passed through Thinking Tuple
- Domain packs are versioned (schema changes require migration)
- Generators are Python scripts (could be extended to other languages)
- Pattern libraries grow over time (curated as new patterns discovered)
- User can override any stage (e.g., "use GSAP backend specifically")
