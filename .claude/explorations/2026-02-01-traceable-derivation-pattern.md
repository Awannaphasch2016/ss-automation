# Exploration: Traceable Derivation Pattern

**Date**: 2026-02-01
**Focus**: Meta-pattern extraction from principles.yaml implementation
**Status**: In Progress
**Trigger**: User intuition that something valuable is embedded in the structure

---

## Context

We built a Principle Derivation Graph (`.claude/kernel/principles.yaml`) that traces how higher-level principles derive from primitive axioms. During implementation, the user sensed "a way to structure things that allows for free-form dependencies growth" and asked if there are principles/patterns we could distill.

This exploration investigates that intuition.

---

## Observation: What Did We Build?

### Structure Analysis

```yaml
# The Principle Derivation Graph has 4 distinct sections:

1. AXIOMS (grounding layer)
   - Self-evident truths (8 defined)
   - No derivation needed
   - Complete on their own

2. DERIVATIONS (composed layer)
   - Each principle lists: derives_from + reasoning + anti_patterns + instantiation_domains
   - derives_from is an ARRAY (multiple axioms can combine)
   - reasoning explains the LOGIC, not just the link

3. DERIVATION_CHAINS (usage patterns)
   - Named sequences of principles for common tasks
   - e.g., "verification_chain" = P1 → P2 → P20 → P25

4. USAGE_INDEX (inverted index for discovery)
   - triggers: situation → relevant principles
   - keywords: word → relevant principles
```

### Key Structural Properties

| Property | Description | Why It Matters |
|----------|-------------|----------------|
| **Grounded** | All derivations trace to axioms | Prevents infinite regress |
| **Multi-parent** | A derivation can have multiple axioms | Captures composition, not just hierarchy |
| **Reasoned** | Each link includes WHY | Self-documenting, auditable |
| **Indexed** | Can navigate derivation→axiom AND situation→derivation | Bidirectional discovery |
| **Unbounded growth** | New principles can derive from ANY existing axiom(s) | Organic evolution |
| **Non-tree** | DAG structure, not strict hierarchy | Reflects reality of knowledge |

---

## Hypothesis: The Traceable Derivation Pattern

### Pattern Name
**"Traceable Derivation with Self-Documenting Reasoning"**

Or shorter: **"Reasoned Derivation Graph"**

### Pattern Definition

A knowledge organization structure where:

1. **Primitives (Axioms)**: A finite set of foundational truths that don't require justification
2. **Derivations**: Higher-level concepts that explicitly link to primitives with reasoning
3. **Reasoning**: First-class data (not comments) explaining the derivation logic
4. **Bidirectional Index**: Navigation from concept→foundations AND context→concepts

### Formal Structure

```
ReasonedDerivationGraph := {
  Axioms: Set<Axiom>
  Derivations: Map<ConceptID, Derivation>
  Chains: Map<ChainID, [ConceptID]>
  Index: {
    forward: ConceptID → [AxiomID]
    reverse: Keyword/Trigger → [ConceptID]
  }
}

Axiom := {
  id: string
  statement: string
  justification: string  # Why this is self-evident
  domain: "universal" | DomainID
}

Derivation := {
  id: ConceptID
  statement: string
  derives_from: [{axiom: AxiomID, contribution: string}]
  reasoning: string  # GIVEN...AND...THEREFORE (the BECAUSE)
  anti_patterns: [{name, description, why_bad}]
  instantiation_domains: [{domain, examples[]}]
}
```

### Key Insight: "The BECAUSE is Data"

In most systems, reasoning is captured in comments or docs:
```yaml
# P1 derives from A1 because failures must be visible
derives_from: A1
```

In the Reasoned Derivation Graph, reasoning is structured:
```yaml
derives_from:
  - axiom: A1
    contribution: "Core insight that failures must be visible"
reasoning: |
  GIVEN: Failures must be visible (A1)
  AND: Explicit is better than implicit (A3)
  THEREFORE: Fail explicitly and immediately
```

This makes the reasoning:
- **Queryable** (find all derivations that use A1)
- **Auditable** (does the reasoning actually follow?)
- **Transferable** (Claude can explain WHY, not just WHAT)

---

## Comparison to Existing Patterns

### vs. Taxonomy/Hierarchy

| Taxonomy | Reasoned Derivation |
|----------|---------------------|
| Single parent (tree) | Multiple parents (DAG) |
| Classification | Composition |
| "X is a Y" | "X derives from Y, Z because..." |
| Implicit reasoning | Explicit reasoning |

### vs. Dependency Graph (code)

| Code Dependencies | Reasoned Derivation |
|-------------------|---------------------|
| "A imports B" | "A derives from B because..." |
| Structural link | Semantic link with reasoning |
| No justification | Justification is first-class |
| Forward navigation only | Bidirectional with index |

### vs. Ontology (OWL)

| Ontology | Reasoned Derivation |
|----------|---------------------|
| "A subClassOf B" | "A derives from B because..." |
| Formal logic only | Formal + natural language reasoning |
| Complex inference | Simple trace + human understanding |
| General knowledge | Domain knowledge with instantiation |

---

## Where This Pattern Could Apply

### 1. Agent Kernel (current application)
- Principles derive from axioms
- Commands derive from primitives
- Skills derive from patterns

### 2. Decision Documentation (ADRs)
- Decisions derive from constraints + goals + context
- Each ADR could have explicit `derives_from: [CONSTRAINT_X, GOAL_Y]`
- Reasoning captures the "GIVEN...THEREFORE"

### 3. Feature Specifications
- Features derive from user needs + business goals
- Explicit tracing: "This feature exists because of USER_NEED_3 + BUSINESS_GOAL_2"

### 4. Test Cases
- Tests derive from requirements
- `derives_from: [REQ_005]` with reasoning about why this test validates that requirement

### 5. Code Architecture
- Architectural decisions derive from constraints
- Could make ARCHITECTURE.md a Reasoned Derivation Graph

---

## Should This Become a Principle?

### Candidate Principle Statement

> **"Traceable Derivation"**: When organizing knowledge that compounds (principles, decisions, requirements), structure it as a Reasoned Derivation Graph where each concept explicitly traces to foundations with first-class reasoning, not just links.

### Derivation (Meta!)

```yaml
P_traceable_derivation:
  derives_from:
    - axiom: A4_locality_of_reasoning
      contribution: "Each derivation should be understandable locally"
    - axiom: A3_explicit_over_implicit
      contribution: "Reasoning should be explicit, not hidden in comments"
    - axiom: A7_abstractions_have_levels
      contribution: "Axioms vs derivations vs instantiations are distinct levels"

  reasoning: |
    GIVEN: Understanding should be local (A4)
    AND: Explicit is better than implicit (A3)
    AND: Knowledge has levels (A7)
    THEREFORE: Structure knowledge as explicit derivations from foundations,
    with reasoning as first-class data at each derivation.
```

---

## Research Validation

The pattern we discovered aligns with emerging research:

> "A bottom-up learning paradigm grounds models in axiomatic facts and then composes these fundamentals into sophisticated domain knowledge. Knowledge graphs provide a natural and promising scaffold for this grounding; they encode entities and relations in a structured, interpretable fashion that can represent the building blocks of domain knowledge at scale."
> — [Knowledge Graphs are Implicit Reward Models (2025)](https://arxiv.org/html/2601.15160v1)

> "Through entity recognition and relationship reasoning, systems can perform multi-hop reasoning, exploring relevant information along relationship paths in knowledge graphs, significantly improving retrieval precision... The structured representation provided by knowledge graphs effectively mitigates LLM hallucination problems, providing traceable knowledge sources for generated answers."
> — [CoT-RAG: Chain of Thought with Retrieval (2025)](https://aclanthology.org/2025.findings-emnlp.168.pdf)

**Key insight**: What we built is a **grounded reasoning graph** - not just a knowledge graph, but one where:
1. Axioms provide **grounding** (prevents hallucination)
2. Derivation chains provide **traceability** (explains reasoning)
3. Bidirectional index provides **retrievability** (context → relevant knowledge)

This is the "KG+RAG+LLM" paradigm applied to Claude's own reasoning protocols.

---

## Questions to Resolve

1. **Is this too abstract?** Does this principle guide concrete action, or is it just "nice to know"?
   - **Answer emerging**: It guides how to structure ANY compounding knowledge

2. **When does it apply?** What triggers Claude to use this pattern?
   - Candidate: "When organizing knowledge that COMPOUNDS (builds on itself)"
   - vs. "When organizing knowledge that's FLAT (just a list)"
   - **Trigger refinement**: When you can ask "WHY does X exist?" and the answer references other concepts

3. **What's the anti-pattern?** What does violating this look like?
   - Implicit hierarchies without reasoning
   - "Principles" that are actually axioms (no derivation)
   - Derivations without reasoning (just "A depends on B")
   - **Key anti-pattern**: "Ungrounded derivation" - concepts that derive from other concepts indefinitely without axioms

4. **Does existing Agent Kernel already have this implicitly?**
   - Semantic Inheritance (Principle #30) is related but different
   - This is about knowledge structure, not behavior inheritance
   - **Distinction**: Semantic Inheritance is for BEHAVIOR composition; Reasoned Derivation is for KNOWLEDGE organization

---

## Gradient Evaluation

| Component | Status |
|-----------|--------|
| **Knowledge** | SIGNIFICANT - Identified pattern + research validation |
| **Invariant** | Refined - "Compound knowledge should use Grounded Derivation Graph" |
| **Evidence** | L3 - Implementation + external research alignment |
| **Confidence** | HIGH - Pattern is real and has theoretical backing |

**Recommendation**: Crystallize as a new pattern/principle.

---

## Crystallization: The Principle

### Principle Statement (Candidate for CLAUDE.md)

**"Grounded Derivation"**: When organizing knowledge that compounds (each concept builds on others), structure it as a derivation graph where:
1. **Axioms** ground the graph in self-evident truths (finite, non-derived)
2. **Derivations** trace to axioms with explicit reasoning (not just links)
3. **Index** enables bidirectional navigation (concept→axioms AND context→concepts)

### Full Derivation (for principles.yaml)

```yaml
P_grounded_derivation:
  tier: 0  # Candidate tier - affects all knowledge organization
  statement: |
    Compound knowledge should be structured as a Grounded Derivation Graph
    where concepts trace to axioms with explicit reasoning.

  derives_from:
    - axiom: A4_locality_of_reasoning
      contribution: "Each derivation should be understandable locally without needing the whole graph"
    - axiom: A3_explicit_over_implicit
      contribution: "Reasoning should be explicit data, not hidden comments"
    - axiom: A7_abstractions_have_levels
      contribution: "Axioms (self-evident) are distinct from derivations (composed)"
    - axiom: A1_fail_visibly
      contribution: "Ungrounded derivations (no axiom trail) should be visible as gaps"

  reasoning: |
    GIVEN: Understanding should be local (A4)
    AND: Explicit > implicit (A3)
    AND: Knowledge has levels (A7)
    AND: Gaps should be visible (A1)
    THEREFORE: Structure compound knowledge as derivations grounded in axioms,
    with reasoning as first-class data, indexed for bidirectional discovery.

  anti_patterns:
    - name: "Ungrounded derivation"
      description: "Concepts that derive from other concepts without axiom grounding"
      why_bad: "Allows infinite regress; no foundation for validation"
      example: "P1 derives from P2 derives from P3 derives from... (no axiom)"

    - name: "Implicit reasoning"
      description: "Links without explanation of WHY the derivation holds"
      why_bad: "Can't audit; can't transfer; reasoning is lost"
      example: "derives_from: [A1] # (no reasoning provided)"

    - name: "Forward-only index"
      description: "Can trace concept→axiom but not context→concept"
      why_bad: "Discovery requires knowing what you're looking for"
      example: "No usage_index or keyword triggers"

    - name: "Axiom proliferation"
      description: "Everything is an axiom; nothing derives"
      why_bad: "No composition; no reasoning chains; just a list"
      example: "50 'axioms' with no derivations between them"

  instantiation_domains:
    - domain: principles
      examples:
        - "principles.yaml with axioms → derivations → chains → index"
    - domain: adr
      examples:
        - "ADRs derive from constraints + goals with explicit reasoning"
    - domain: requirements
      examples:
        - "Features derive from user_needs + business_goals"
    - domain: architecture
      examples:
        - "Design decisions derive from constraints + quality attributes"

  meta_property: |
    This principle is self-exemplifying:
    - It derives from axioms A1, A3, A4, A7
    - The reasoning is explicit (GIVEN...THEREFORE)
    - It's indexed under "knowledge organization" trigger
```

### Usage Index Entry (for principles.yaml)

```yaml
usage_index:
  triggers:
    organizing_knowledge:
      principles: [P_grounded_derivation]
      reason: "When structuring knowledge that references other knowledge"

    writing_documentation:
      principles: [P_grounded_derivation, P1_defensive_programming]
      reason: "Docs that build on concepts need grounding"

    designing_protocols:
      principles: [P_grounded_derivation, P25_universal_property]
      reason: "Protocols are derived knowledge"

  keywords:
    derives: [P_grounded_derivation]
    traces: [P_grounded_derivation]
    why: [P_grounded_derivation]
    because: [P_grounded_derivation]
    foundation: [P_grounded_derivation]
    axiom: [P_grounded_derivation]
    grounded: [P_grounded_derivation]
```

---

## Relationship to Existing Principles

| Principle | Relationship |
|-----------|--------------|
| **#30 Semantic Inheritance** | Complementary - #30 is for BEHAVIOR composition (how components inherit), this is for KNOWLEDGE organization |
| **#26 Thinking Tuple** | Contains - Thinking Tuple uses derivation for its slot definitions |
| **#27 Commands as Strategy** | Uses - Command taxonomy should be grounded derivation |
| **#7 Abstraction Levels** | Enabled by - Axiom/derivation distinction is an abstraction level pattern |

---

## Final Assessment

**Should this become a principle?**

**YES**, because:
1. It guides CONCRETE action (how to structure knowledge)
2. It has ANTI-PATTERNS (testable violations)
3. It DERIVES from existing axioms (consistent with the system)
4. It has RESEARCH backing (not just our intuition)
5. It's SELF-EXEMPLIFYING (the principle can be structured using itself)

**Tier recommendation**: Tier 0 (Core) - because it affects how ALL compounding knowledge is organized, including CLAUDE.md itself.

---

## Sources

- [Knowledge Graphs are Implicit Reward Models](https://arxiv.org/html/2601.15160v1) - Bottom-up grounding paradigm
- [CoT-RAG: Chain of Thought with Retrieval](https://aclanthology.org/2025.findings-emnlp.168.pdf) - Traceability for LLM reasoning
- [Knowledge Graph Use Cases 2025](https://www.pingcap.com/article/knowledge-graph-use-cases-2025/) - Enterprise patterns
