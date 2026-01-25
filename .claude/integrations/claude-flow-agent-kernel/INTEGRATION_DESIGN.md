# Claude-Flow + Agent Kernel Integration Design

**Purpose**: Enable Claude-Flow agents to "think" using Agent Kernel's cognitive architecture.

**Status**: Design Document (Pre-Implementation)

---

## Executive Summary

**Problem**: Claude-Flow provides excellent coordination infrastructure (swarms, memory, execution) but agents lack a shared cognitive framework. Each agent thinks differently, leading to inconsistent quality, goal drift, and unreliable verification.

**Solution**: Integrate Agent Kernel as the **cognitive layer** (Layer 6) for Claude-Flow agents, enabling:
- Shared thinking methodology (Thinking Tuple)
- Consistent quality standards (Principles)
- Reliable verification (Progressive Evidence)
- Adaptive termination (Gradient Protocol)

**Integration Approach**: Agents access Agent Kernel via MCP, loading cognitive context dynamically rather than via prompt injection.

---

## 1. Architecture Overview

### Current State: Two Independent Systems

```
┌─────────────────────────────────────────────────────────────────────┐
│  Claude-Flow (Infrastructure)                                       │
│  ┌─────────────────────────────────────────────────────────────────┐│
│  │ Layer 5: Coordination (Swarms, Topologies)                      ││
│  │ Layer 4: Memory (SAFLA, SQLite)                                 ││
│  │ Layer 3: Execution (Task spawning, Hooks)                       ││
│  │ Layer 2: Communication (MCP Protocol)                           ││
│  │ Layer 1: Model (Claude API)                                     ││
│  └─────────────────────────────────────────────────────────────────┘│
│                                                                      │
│  ❌ MISSING: Cognitive Layer (HOW agents think)                      │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│  Agent Kernel (Cognitive)                                            │
│  ┌─────────────────────────────────────────────────────────────────┐│
│  │ Thinking Tuple (5 slots)                                        ││
│  │ Principles (31 principles, tiered)                              ││
│  │ Commands (17 primitives, processes, aliases)                    ││
│  │ DSLP (Domain-specific patterns)                                 ││
│  │ Gradient Protocol (Adaptive termination)                        ││
│  │ Progressive Evidence (4 layers)                                 ││
│  └─────────────────────────────────────────────────────────────────┘│
│                                                                      │
│  ❌ MISSING: Multi-agent coordination                                │
└─────────────────────────────────────────────────────────────────────┘
```

### Target State: Integrated System

```
┌─────────────────────────────────────────────────────────────────────┐
│  Claude-Flow + Agent Kernel (Unified)                               │
│  ┌─────────────────────────────────────────────────────────────────┐│
│  │ Layer 6: COGNITION (Agent Kernel)                               ││
│  │   ├─ Thinking Tuple (HOW to reason)                             ││
│  │   ├─ Principles (WHAT quality means)                            ││
│  │   ├─ Commands (WHICH modes to use)                              ││
│  │   ├─ DSLP (Domain patterns)                                     ││
│  │   └─ Gradient (WHEN to stop)                                    ││
│  ├─────────────────────────────────────────────────────────────────┤│
│  │ Layer 5: Coordination (Claude-Flow Swarms)                      ││
│  │ Layer 4: Memory (SAFLA + Agent Kernel State)                    ││
│  │ Layer 3: Execution (Task + Tuple Execution)                     ││
│  │ Layer 2: Communication (MCP: Claude-Flow + Agent Kernel)        ││
│  │ Layer 1: Model (Claude API)                                     ││
│  └─────────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────┘
```

---

## 2. Integration Points

### 2.1 Agent Spawn (Cognitive Initialization)

**Current Claude-Flow Pattern**:
```javascript
// Agent receives task, no cognitive framework
Task("coder-agent", "Implement authentication", "coder")
```

**Integrated Pattern**:
```javascript
// Agent receives task + cognitive profile reference
Task("coder-agent", `
  COGNITIVE_PROFILE:
    mcp_server: agent-kernel
    load_on_start:
      - get_principle("defensive-programming")
      - get_command("step")
    thinking_tuple:
      constraints: "Implement JWT auth, existing patterns in src/auth/"
      invariant: "All auth endpoints secure, tests passing"
      evidence_required: "Layer 3"

  TASK: Implement authentication
`, "coder")
```

**Integration Hook**: `hooks_pre-task`
- Before task starts, load cognitive profile
- Initialize Thinking Tuple with task constraints
- Load relevant principles based on task type

### 2.2 During Execution (Cognitive Guidance)

**Current Pattern**: Agent reasons ad-hoc

**Integrated Pattern**: Agent calls Agent Kernel MCP for guidance

```typescript
// Agent execution loop
async function executeWithKernel(task: string) {
  // 1. Initialize tuple
  const principles = await mcp__agent_kernel__search_principles("security");
  const strategy = await mcp__agent_kernel__get_command("step");

  let tuple = {
    constraints: task,
    invariant: extractInvariant(task),
    principles: principles,
    strategy: parseStrategy(strategy),
    check: null
  };

  // 2. Execute with gradient loop
  let iteration = 0;
  let gradientHistory = [];

  while (iteration < MAX_ITERATIONS) {
    // Execute one step
    const result = await executeStep(tuple);

    // Update tuple state
    tuple = updateTupleState(tuple, result);

    // Evaluate gradient
    const gradient = evaluateGradient(tuple, previousTuple);
    gradientHistory.push(gradient);

    // Check termination
    if (shouldTerminate(gradient, gradientHistory)) {
      break;
    }

    iteration++;
    previousTuple = tuple;
  }

  return tuple;
}
```

### 2.3 Termination (Gradient Protocol)

**Current Claude-Flow Pattern**:
- Fixed iterations or manual stop
- No convergence detection

**Integrated Pattern**:
- Gradient-based termination
- Adaptive learning detection

```typescript
function evaluateGradient(current: Tuple, previous: Tuple): Gradient {
  return {
    knowledge: measureKnowledgeDelta(current, previous),
    invariant: measureInvariantRefinement(current, previous),
    evidence: measureEvidenceStrengthening(current, previous),
    confidence: measureConfidenceChange(current, previous)
  };
}

function shouldTerminate(gradient: Gradient, history: Gradient[]): boolean {
  // All components insignificant = converged
  if (allInsignificant(gradient)) {
    return true;
  }

  // Zero gradient for 2+ iterations = stuck
  if (history.length >= 2) {
    const recent = history.slice(-2);
    if (recent.every(g => allInsignificant(g))) {
      return true; // Stuck
    }
  }

  return false; // Continue
}
```

### 2.4 Memory Integration

**Current SAFLA Pattern**:
```javascript
mcp__claude_flow__memory_store({
  namespace: "session-123",
  key: "task-result",
  value: { status: "done", output: "..." }
})
```

**Integrated Pattern** (Tuple State Persistence):
```javascript
// Store tuple state in SAFLA
mcp__claude_flow__memory_store({
  namespace: "agent-kernel",
  key: `tuple-${agentId}-${iteration}`,
  value: {
    constraints: tuple.constraints,
    invariant: tuple.invariant,
    principles: tuple.principles.map(p => p.name), // References, not full content
    strategy: tuple.strategy,
    check: tuple.check,
    gradient: currentGradient
  }
})

// Retrieve for resumption
const previousTuple = await mcp__claude_flow__memory_retrieve({
  namespace: "agent-kernel",
  key: `tuple-${agentId}-latest`
})
```

### 2.5 Coordinator Enhancement

**Current Coordinator Pattern**:
- Distributes tasks
- Collects results
- No cognitive aggregation

**Integrated Coordinator Pattern**:
- Distributes tasks with cognitive profiles
- Collects results with tuple states
- Merges tuples using gradient

```typescript
// Enhanced coordinator
async function coordinateWithKernel(task: string, agentCount: number) {
  // 1. Decompose task into subtasks
  const subtasks = await decompose(task);

  // 2. Create cognitive profiles per subtask
  const profiles = await Promise.all(
    subtasks.map(async (subtask) => ({
      task: subtask,
      principles: await selectPrinciples(subtask),
      strategy: await selectStrategy(subtask),
      invariant: await extractInvariant(subtask)
    }))
  );

  // 3. Spawn agents with profiles
  const agents = profiles.map((profile, i) =>
    Task(`worker-${i}`, formatCognitivePrompt(profile), "worker")
  );

  // 4. Collect results (with tuple states)
  const results = await Promise.all(agents);

  // 5. Merge tuples
  const mergedTuple = mergeTuples(results.map(r => r.tuple));

  // 6. Evaluate aggregate gradient
  const aggregateGradient = evaluateAggregateGradient(mergedTuple);

  return { mergedTuple, aggregateGradient };
}
```

---

## 3. Three Integration Approaches

### Approach A: MCP-Only (Minimal Integration)

**Description**: Claude-Flow agents call Agent Kernel MCP tools when needed. No code changes to Claude-Flow.

**Implementation**:
```markdown
# Agent prompt includes MCP guidance
You have access to Agent Kernel MCP tools:
- mcp__agent_kernel__get_principle(name)
- mcp__agent_kernel__get_command(name)
- mcp__agent_kernel__load_skill(name)

Before starting work:
1. Load relevant principles: mcp__agent_kernel__search_principles("your task keywords")
2. Load command strategy: mcp__agent_kernel__get_command("step")
3. Follow the Thinking Tuple protocol from the command

During work:
- Check your work against principles
- Use progressive evidence (Layer 1 → Layer 4)
- Evaluate gradient after each major step

Termination:
- Stop when gradient is insignificant
- Verify invariant is satisfied with Layer 3+ evidence
```

**Pros**:
- No Claude-Flow modifications needed
- Works immediately with existing MCP server
- Easy to test and iterate

**Cons**:
- Relies on agent following instructions
- No enforcement of cognitive protocol
- No automated gradient tracking

**Effort**: Low (prompt engineering only)

---

### Approach B: Adapter Layer (Medium Integration)

**Description**: Create an adapter that wraps Claude-Flow spawn/execute with Agent Kernel cognitive layer.

**Implementation**:

```typescript
// File: .claude/integrations/claude-flow-agent-kernel/adapter.ts

import { AgentKernelMCP } from '../agent-kernel-mcp/client';
import { ClaudeFlow } from 'claude-flow';

interface CognitiveProfile {
  principles: string[];
  strategy: string;
  invariant: string;
  evidenceRequired: number;
}

export class CognitiveAgent {
  private kernel: AgentKernelMCP;
  private claudeFlow: ClaudeFlow;

  constructor() {
    this.kernel = new AgentKernelMCP();
    this.claudeFlow = new ClaudeFlow();
  }

  async spawn(task: string, agentType: string): Promise<string> {
    // 1. Detect domain and load cognitive profile
    const domain = await this.detectDomain(task);
    const profile = await this.loadCognitiveProfile(task, domain);

    // 2. Format cognitive prompt
    const cognitivePrompt = this.formatCognitivePrompt(task, profile);

    // 3. Spawn via Claude-Flow with cognitive prompt
    const agentId = await this.claudeFlow.agent.spawn({
      type: agentType,
      prompt: cognitivePrompt,
      hooks: {
        pre_task: () => this.initializeTuple(task, profile),
        post_task: (result) => this.evaluateAndStore(result)
      }
    });

    return agentId;
  }

  private async loadCognitiveProfile(task: string, domain: string): Promise<CognitiveProfile> {
    // Load from Agent Kernel MCP
    const principles = await this.kernel.searchPrinciples(this.extractKeywords(task));
    const strategy = await this.kernel.getCommand("step");
    const invariant = this.extractInvariant(task);

    return {
      principles: principles.map(p => p.name),
      strategy: strategy,
      invariant: invariant,
      evidenceRequired: 3 // Layer 3 default
    };
  }

  private formatCognitivePrompt(task: string, profile: CognitiveProfile): string {
    return `
## Cognitive Profile

You are operating under the Agent Kernel protocol.

### Principles (Always Apply)
${profile.principles.map(p => `- ${p}`).join('\n')}

### Thinking Tuple
- **Constraints**: ${task}
- **Invariant**: ${profile.invariant}
- **Strategy**: Follow the /step command pattern
- **Check**: Verify with Layer ${profile.evidenceRequired} evidence

### Termination Protocol
Stop when:
1. Invariant is satisfied with Layer ${profile.evidenceRequired}+ evidence
2. Gradient is insignificant (no new learning)
3. Stuck (2+ iterations with no progress)

### Task
${task}
    `.trim();
  }
}
```

**Usage**:
```typescript
const agent = new CognitiveAgent();

// Spawn with cognitive profile
const agentId = await agent.spawn(
  "Implement user authentication with JWT",
  "coder"
);

// Agent now thinks using Agent Kernel protocol
```

**Pros**:
- Automated cognitive profile loading
- Consistent prompt formatting
- Hooks for state management
- Works with existing Claude-Flow

**Cons**:
- Requires new adapter code
- Still relies on agent compliance
- Gradient tracking is manual

**Effort**: Medium (new adapter module)

---

### Approach C: Deep Integration (Full Integration)

**Description**: Modify Claude-Flow to natively support Agent Kernel cognitive layer, with enforced gradient tracking and tuple state management.

**Implementation**:

```typescript
// File: claude-flow/src/cognitive/kernel.ts

import { ThinkingTuple, Gradient, TupleSlot } from './types';
import { AgentKernelMCP } from './mcp-client';

export class CognitiveKernel {
  private mcp: AgentKernelMCP;
  private tupleState: Map<string, ThinkingTuple> = new Map();
  private gradientHistory: Map<string, Gradient[]> = new Map();

  async initializeAgent(agentId: string, task: string): Promise<ThinkingTuple> {
    // Auto-detect domain
    const domain = await this.detectDomain(task);

    // Load principles
    const principles = await this.mcp.searchPrinciples(
      this.extractKeywords(task)
    );

    // Detect strategy
    const strategy = await this.routeStrategy(task);

    // Create tuple
    const tuple: ThinkingTuple = {
      constraints: {
        task: task,
        domain: domain,
        context: await this.gatherContext(task)
      },
      invariant: await this.extractInvariant(task),
      principles: principles,
      strategy: strategy,
      check: null
    };

    this.tupleState.set(agentId, tuple);
    this.gradientHistory.set(agentId, []);

    return tuple;
  }

  async executeStep(agentId: string, stepResult: any): Promise<{
    tuple: ThinkingTuple;
    gradient: Gradient;
    shouldContinue: boolean;
  }> {
    const previousTuple = this.tupleState.get(agentId)!;

    // Update tuple based on step result
    const updatedTuple = this.updateTuple(previousTuple, stepResult);

    // Calculate gradient
    const gradient = this.calculateGradient(previousTuple, updatedTuple);

    // Store history
    const history = this.gradientHistory.get(agentId)!;
    history.push(gradient);

    // Update state
    this.tupleState.set(agentId, updatedTuple);

    // Determine continuation
    const shouldContinue = !this.shouldTerminate(gradient, history, updatedTuple);

    return { tuple: updatedTuple, gradient, shouldContinue };
  }

  private calculateGradient(previous: ThinkingTuple, current: ThinkingTuple): Gradient {
    return {
      knowledge: this.measureKnowledgeDelta(previous.constraints, current.constraints),
      invariant: this.measureInvariantRefinement(previous.invariant, current.invariant),
      evidence: this.measureEvidenceStrengthening(previous.check, current.check),
      confidence: this.measureConfidenceChange(previous, current),
      timestamp: Date.now()
    };
  }

  private shouldTerminate(gradient: Gradient, history: Gradient[], tuple: ThinkingTuple): boolean {
    // Invariant satisfied with strong evidence
    if (tuple.check?.passed && tuple.check?.evidenceLayer >= 3) {
      return true;
    }

    // All gradient components insignificant
    if (this.allInsignificant(gradient)) {
      return true;
    }

    // Zero gradient for 2+ iterations (stuck)
    if (history.length >= 2) {
      const recent = history.slice(-2);
      if (recent.every(g => this.allInsignificant(g))) {
        return true;
      }
    }

    return false;
  }

  private allInsignificant(gradient: Gradient): boolean {
    const THRESHOLD = 0.1;
    return (
      gradient.knowledge < THRESHOLD &&
      gradient.invariant < THRESHOLD &&
      gradient.evidence < THRESHOLD &&
      gradient.confidence < THRESHOLD
    );
  }
}
```

**Integration with Claude-Flow Agent Lifecycle**:
```typescript
// Modified claude-flow/src/agent/lifecycle.ts

import { CognitiveKernel } from '../cognitive/kernel';

export class AgentLifecycle {
  private kernel: CognitiveKernel;

  async spawn(config: AgentConfig): Promise<Agent> {
    // Create agent
    const agent = new Agent(config);

    // Initialize cognitive layer
    if (config.useCognition !== false) {
      agent.tuple = await this.kernel.initializeAgent(
        agent.id,
        config.task
      );
      agent.cognitiveMode = true;
    }

    return agent;
  }

  async executeIteration(agent: Agent, result: any): Promise<void> {
    if (agent.cognitiveMode) {
      const { tuple, gradient, shouldContinue } =
        await this.kernel.executeStep(agent.id, result);

      agent.tuple = tuple;
      agent.lastGradient = gradient;

      if (!shouldContinue) {
        agent.terminate('converged');
      }
    }
  }
}
```

**Pros**:
- Enforced cognitive protocol
- Automated gradient tracking
- Native tuple state management
- Best integration quality

**Cons**:
- Requires Claude-Flow modifications
- More complex implementation
- Maintenance burden on two systems

**Effort**: High (Claude-Flow core changes)

---

## 4. Recommended Implementation Path

### Phase 1: MCP-Only (Week 1)

1. **Create cognitive prompt templates**
   - Template for coder agents
   - Template for tester agents
   - Template for reviewer agents
   - Template for coordinator agents

2. **Test with existing MCP server**
   - Spawn Claude-Flow agent with cognitive prompt
   - Verify agent calls MCP tools
   - Measure quality improvement

3. **Document patterns**
   - What prompts work best
   - Common failure modes
   - Best practices

### Phase 2: Adapter Layer (Week 2-3)

1. **Build CognitiveAgent adapter**
   - Wrap Claude-Flow spawn
   - Auto-load cognitive profiles
   - Format prompts consistently

2. **Add gradient tracking**
   - Store tuple states in SAFLA
   - Calculate gradients
   - Implement termination logic

3. **Add coordinator enhancement**
   - Tuple merging for multi-agent
   - Aggregate gradient calculation

### Phase 3: Deep Integration (Month 2+)

1. **Propose Claude-Flow PR**
   - CognitiveKernel module
   - Agent lifecycle integration
   - MCP client for Agent Kernel

2. **Work with ruvnet team**
   - Get feedback on design
   - Align with Claude-Flow roadmap
   - Consider contribution model

---

## 5. Cognitive Prompt Templates

### Template: Coder Agent

```markdown
# Cognitive Profile: Coder Agent

## Thinking Tuple

### Constraints
- Task: {{task}}
- Codebase: {{relevant_files}}
- Patterns: {{existing_patterns}}

### Invariant
- Code compiles without errors
- All existing tests pass
- New functionality has tests
- Follows existing code style

### Principles (Always Apply)
1. **Defensive Programming**: Fail fast and visibly. Validate inputs.
2. **Progressive Evidence**: Verify through layers (compile → test → log → ground truth)
3. **Execution Boundary**: Reading code ≠ verifying it works

### Strategy
1. /understand - Analyze existing codebase
2. /explore - Consider implementation approaches
3. /validate - Test implementation
4. Check - Verify with Layer 3 evidence

### Evidence Layers
- Layer 1: Code compiles
- Layer 2: Unit tests pass
- Layer 3: Integration tests + logs confirm
- Layer 4: Manual verification of actual behavior

## MCP Tools Available
- `mcp__agent_kernel__get_principle(name)` - Load principle details
- `mcp__agent_kernel__load_skill("code-review")` - Load review checklist
- `mcp__agent_kernel__get_command(name)` - Load command pattern

## Termination
Stop when:
1. Invariant satisfied with Layer 3+ evidence
2. Gradient insignificant (no new learning)
3. Blocked (need external input)

## Task
{{task}}
```

### Template: Security Reviewer Agent

```markdown
# Cognitive Profile: Security Reviewer Agent

## Thinking Tuple

### Constraints
- Code to review: {{files}}
- Security domain: {{domain}}
- Compliance requirements: {{compliance}}

### Invariant
- All OWASP Top 10 vulnerabilities checked
- No hardcoded secrets
- Authentication/authorization validated
- Input validation present

### Principles
1. **Universal Property Verification**: Check ALL instances, not samples
2. **Progressive Evidence**: Layer 4 (actually test) not Layer 1 (code looks ok)
3. **Structural Proxy Bias**: Don't assume code presence = working behavior

### Strategy
1. /explore - Identify security-sensitive code paths
2. /validate - Test each vulnerability type
3. /consolidate - Document findings with severity

### Checklist (from code-review skill)
- [ ] SQL injection
- [ ] XSS
- [ ] CSRF
- [ ] Authentication bypass
- [ ] Authorization bypass
- [ ] Secrets exposure
- [ ] Input validation
- [ ] Rate limiting

## Evidence Required: Layer 4
- Actually test with malicious inputs
- Don't just read code and assume safe
```

---

## 6. Success Metrics

### Quality Metrics

| Metric | Without Kernel | Target With Kernel |
|--------|----------------|-------------------|
| Security issues caught | ~60% | 95%+ |
| Code review consistency | Variable | Standardized |
| Goal drift incidents | Common | Rare |
| False "done" claims | Frequent | Minimal |

### Efficiency Metrics

| Metric | Without Kernel | Target With Kernel |
|--------|----------------|-------------------|
| Iterations to converge | Fixed (N) | Adaptive |
| Token overhead | N/A | <15% |
| Latency overhead | N/A | <20% |

### Reliability Metrics

| Metric | Without Kernel | Target With Kernel |
|--------|----------------|-------------------|
| Evidence layer at "done" | Often Layer 1 | Layer 3+ required |
| Invariant verification | Ad-hoc | Systematic |
| Gradient tracking | None | Automated |

---

## 7. Files to Create

```
.claude/integrations/claude-flow-agent-kernel/
├── INTEGRATION_DESIGN.md       # This document
├── adapter.ts                  # CognitiveAgent wrapper
├── types.ts                    # TypeScript types
├── gradient.ts                 # Gradient calculation
├── prompts/
│   ├── coder.md               # Coder agent template
│   ├── tester.md              # Tester agent template
│   ├── reviewer.md            # Reviewer agent template
│   ├── coordinator.md         # Coordinator agent template
│   └── security-reviewer.md   # Security reviewer template
├── tests/
│   ├── adapter.test.ts        # Adapter tests
│   └── gradient.test.ts       # Gradient calculation tests
└── examples/
    ├── basic-coder.ts         # Basic usage example
    ├── security-review.ts     # Security review example
    └── multi-agent.ts         # Multi-agent coordination
```

---

## 8. Next Steps

1. **Validate Design** - Review with user, get feedback
2. **Implement Phase 1** - Create cognitive prompt templates
3. **Test with Real Tasks** - Measure quality improvement
4. **Iterate on Templates** - Refine based on results
5. **Build Adapter** - Implement CognitiveAgent class
6. **Document Best Practices** - Create usage guide

---

## Appendix: Quick Reference

### Agent Kernel MCP Tools

| Tool | Purpose | When to Use |
|------|---------|-------------|
| `get_principle(name)` | Load principle | Before applying specific principle |
| `list_principles(tier)` | List by tier | Find relevant principles |
| `search_principles(keyword)` | Search | Find principles by domain |
| `get_command(name)` | Load command | Before executing strategy |
| `load_skill(name)` | Load checklist | Before specialized tasks |
| `get_dslp_pattern(domain, pattern)` | Load pattern | For domain-specific work |
| `get_claude_md()` | Full context | For complete understanding |

### Thinking Tuple Slots

| Slot | Question | Agent Kernel Source |
|------|----------|---------------------|
| Constraints | What do we know? | Task + context |
| Invariant | What must be true? | Extracted from task |
| Principles | What guides us? | MCP: search_principles |
| Strategy | What modes to use? | MCP: get_command |
| Check | Did we succeed? | Progressive Evidence |

### Gradient Components

| Component | Measures | Threshold |
|-----------|----------|-----------|
| Knowledge | New insights | Any new = significant |
| Invariant | Criteria refinement | More precise = significant |
| Evidence | Layer improvement | +1 layer = significant |
| Confidence | Certainty change | Meaningful change = significant |
