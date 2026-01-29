# Prompt at Each Stage - Visual Flow

## Stage-by-Stage Prompt Evolution

```
╔═══════════════════════════════════════════════════════════════════════════════╗
║  STAGE 0: User Input                                                           ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║                                                                                ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │  "Write a Python function that validates email"                          │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                                                                ║
║  Token count: ~10 tokens                                                       ║
╚═══════════════════════════════════════════════════════════════════════════════╝
                                        │
                                        ▼
╔═══════════════════════════════════════════════════════════════════════════════╗
║  STAGE 1: Claude Code Main Process Receives Request                            ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║                                                                                ║
║  Claude Code has its own system context:                                       ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │  [Claude Code System Prompt]                                             │  ║
║  │  - Tool definitions (Read, Write, Edit, Task, etc.)                      │  ║
║  │  - Behavioral guidelines                                                 │  ║
║  │  - Project CLAUDE.md content (loaded at session start)                   │  ║
║  │                                                                          │  ║
║  │  [CLAUDE.md - ~15,000 tokens]                                            │  ║
║  │  # ss-automation - Development Guide                                     │  ║
║  │  ## Tier-0: Core Principles (ALWAYS Apply)                              │  ║
║  │  ### 1. Defensive Programming                                            │  ║
║  │  ### 2. Progressive Evidence Strengthening                               │  ║
║  │  ...                                                                     │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │  [User Message]                                                          │  ║
║  │  "Write a Python function that validates email"                          │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                                                                ║
║  Claude Code decides: "I'll use Task tool with subagent_type='coder'"         ║
╚═══════════════════════════════════════════════════════════════════════════════╝
                                        │
                                        ▼
╔═══════════════════════════════════════════════════════════════════════════════╗
║  STAGE 2: Task Tool Invoked                                                    ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║                                                                                ║
║  Claude Code generates tool call:                                              ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │  Task({                                                                  │  ║
║  │    subagent_type: "coder",                                               │  ║
║  │    description: "Write email validator",                                 │  ║
║  │    prompt: "Write a Python function that validates email",               │  ║
║  │    model: "haiku"  // optional override                                  │  ║
║  │  })                                                                      │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                                                                ║
╚═══════════════════════════════════════════════════════════════════════════════╝
                                        │
                                        ▼
╔═══════════════════════════════════════════════════════════════════════════════╗
║  STAGE 3: ⭐ INJECTION POINT - Claude Code Reads Custom Agent File ⭐          ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║                                                                                ║
║  Claude Code checks: .claude/agents/coder.md                                   ║
║                                                                                ║
║  File contents:                                                                ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │  ---                                                                     │  ║
║  │  name: coder                                                             │  ║
║  │  description: Implementation specialist for writing clean code           │  ║
║  │  model: sonnet                                           ← Used for agent│  ║
║  │  tools:                                                  ← Allowed tools │  ║
║  │    - Read                                                                │  ║
║  │    - Write                                                               │  ║
║  │    - Edit                                                                │  ║
║  │    - Glob                                                                │  ║
║  │    - Grep                                                                │  ║
║  │    - Bash                                                                │  ║
║  │  ---                                                                     │  ║
║  │                                                                          │  ║
║  │  # Code Implementation Agent                             ← SYSTEM PROMPT │  ║
║  │                                                              STARTS HERE │  ║
║  │  You are a senior software engineer specialized in                       │  ║
║  │  writing clean, maintainable, and efficient code...                      │  ║
║  │                                                                          │  ║
║  │  ## Core Responsibilities                                                │  ║
║  │  1. Code Implementation                                                  │  ║
║  │  2. API Design                                                           │  ║
║  │  3. Refactoring                                                          │  ║
║  │  4. Optimization                                                         │  ║
║  │  5. Error Handling                                                       │  ║
║  │                                                                          │  ║
║  │  ## Design Patterns                                                      │  ║
║  │  - SOLID Principles                                                      │  ║
║  │  - DRY                                                                   │  ║
║  │  - KISS                                                                  │  ║
║  │  - YAGNI                                                                 │  ║
║  │                                                                          │  ║
║  │  ... (more content) ...                                                  │  ║
║  │                                                                          │  ║
║  │  "Good code is written for humans to read, and only                      │  ║
║  │   incidentally for machines to execute."                                 │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                                                                ║
║  Claude Code extracts:                                                         ║
║  - Frontmatter (name, model, tools) → Agent configuration                     ║
║  - Markdown body → Custom system prompt                                        ║
║                                                                                ║
╚═══════════════════════════════════════════════════════════════════════════════╝
                                        │
                                        ▼
╔═══════════════════════════════════════════════════════════════════════════════╗
║  STAGE 4: Subagent Spawned with Combined Context                               ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║                                                                                ║
║  The CODER SUBAGENT receives this combined prompt:                             ║
║                                                                                ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │  ╔═════════════════════════════════════════════════════════════════╗    │  ║
║  │  ║  PART A: CLAUDE.md Project Context (~15,000 tokens)             ║    │  ║
║  │  ╠═════════════════════════════════════════════════════════════════╣    │  ║
║  │  ║  # ss-automation - Development Guide                            ║    │  ║
║  │  ║                                                                 ║    │  ║
║  │  ║  ## Tier-0: Core Principles (ALWAYS Apply)                     ║    │  ║
║  │  ║                                                                 ║    │  ║
║  │  ║  ### 1. Defensive Programming                                   ║    │  ║
║  │  ║  Fail fast and visibly when something is wrong...               ║    │  ║
║  │  ║                                                                 ║    │  ║
║  │  ║  ### 2. Progressive Evidence Strengthening                      ║    │  ║
║  │  ║  Execution completion ≠ Operational success...                  ║    │  ║
║  │  ║                                                                 ║    │  ║
║  │  ║  ... (all 11 Tier-0 principles) ...                            ║    │  ║
║  │  ╚═════════════════════════════════════════════════════════════════╝    │  ║
║  │                                                                          │  ║
║  │  ╔═════════════════════════════════════════════════════════════════╗    │  ║
║  │  ║  PART B: Custom Agent Prompt (~2,500 tokens) ← INJECTED!        ║    │  ║
║  │  ╠═════════════════════════════════════════════════════════════════╣    │  ║
║  │  ║  # Code Implementation Agent                                    ║    │  ║
║  │  ║                                                                 ║    │  ║
║  │  ║  You are a senior software engineer specialized in              ║    │  ║
║  │  ║  writing clean, maintainable, and efficient code...             ║    │  ║
║  │  ║                                                                 ║    │  ║
║  │  ║  ## Core Responsibilities                                       ║    │  ║
║  │  ║  1. Code Implementation                                         ║    │  ║
║  │  ║  2. API Design                                                  ║    │  ║
║  │  ║  3. Refactoring                                                 ║    │  ║
║  │  ║  ...                                                            ║    │  ║
║  │  ║                                                                 ║    │  ║
║  │  ║  ## Design Patterns                                             ║    │  ║
║  │  ║  - SOLID Principles: Always apply when designing classes        ║    │  ║
║  │  ║  - DRY: Eliminate duplication through abstraction               ║    │  ║
║  │  ║  - KISS: Keep implementations simple and focused                ║    │  ║
║  │  ║  - YAGNI: Don't add functionality until needed                  ║    │  ║
║  │  ║                                                                 ║    │  ║
║  │  ║  "Good code is written for humans to read, and only             ║    │  ║
║  │  ║   incidentally for machines to execute."                        ║    │  ║
║  │  ╚═════════════════════════════════════════════════════════════════╝    │  ║
║  │                                                                          │  ║
║  │  ╔═════════════════════════════════════════════════════════════════╗    │  ║
║  │  ║  PART C: User Task (~10 tokens)                                 ║    │  ║
║  │  ╠═════════════════════════════════════════════════════════════════╣    │  ║
║  │  ║  Write a Python function that validates email                   ║    │  ║
║  │  ╚═════════════════════════════════════════════════════════════════╝    │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                                                                ║
║  Total context: ~17,500 tokens                                                 ║
║  - CLAUDE.md: ~15,000                                                          ║
║  - coder.md body: ~2,500                                                       ║
║  - Task prompt: ~10                                                            ║
║                                                                                ║
╚═══════════════════════════════════════════════════════════════════════════════╝
                                        │
                                        ▼
╔═══════════════════════════════════════════════════════════════════════════════╗
║  STAGE 5: Subagent Produces Output                                             ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║                                                                                ║
║  Agent response reflects BOTH injected contexts:                               ║
║                                                                                ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │  ```python                                                               │  ║
║  │  def validate_email(email: str) -> bool:                                 │  ║
║  │      """Validate an email address using regex."""                        │  ║
║  │      if not isinstance(email, str):                                      │  ║
║  │          raise TypeError(f"Expected string, got {type(email).__name__}")│  ║
║  │      ...                                                                 │  ║
║  │  ```                                                                     │  ║
║  │                                                                          │  ║
║  │  **Design Patterns Applied:**                                            │  ║
║  │                                                                          │  ║
║  │  1. **Defensive Programming** (Principle #1) ← FROM CLAUDE.md            │  ║
║  │     - Explicit type checking                                             │  ║
║  │     - Clear error messages                                               │  ║
║  │                                                                          │  ║
║  │  2. **SOLID, DRY, KISS** ← FROM coder.md                                 │  ║
║  │     - Single responsibility function                                     │  ║
║  │     - No unnecessary complexity                                          │  ║
║  │                                                                          │  ║
║  │  "Good code is written for humans to read..." ← FROM coder.md            │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                                                                ║
║  ✅ Custom prompt injection VERIFIED by agent citing both sources             ║
╚═══════════════════════════════════════════════════════════════════════════════╝
```

---

## Visual: Where Injection Happens in the Stack

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            Claude Code Process                               │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │  User Input                                                            │  │
│  │  "Write email validator"                                               │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                      │                                       │
│                                      ▼                                       │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │  Tool Router                                                           │  │
│  │  Decides: Task tool with subagent_type="coder"                        │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                      │                                       │
│                                      ▼                                       │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │  ⭐ Agent Loader (INJECTION HAPPENS HERE) ⭐                           │  │
│  │                                                                        │  │
│  │  1. subagent_type = "coder"                                           │  │
│  │  2. Check: .claude/agents/coder.md exists?                            │  │
│  │     └── YES                                                           │  │
│  │  3. Load file, parse YAML frontmatter                                 │  │
│  │  4. Extract markdown body as system prompt                            │  │
│  │  5. Combine:                                                          │  │
│  │     ┌─────────────────────────────────────────────────────────────┐   │  │
│  │     │  context = {                                                │   │  │
│  │     │    project_context: load("CLAUDE.md"),                      │   │  │
│  │     │    agent_prompt: load(".claude/agents/coder.md").body,  ←──│───│──│─ INJECTED
│  │     │    task_prompt: "Write email validator",                    │   │  │
│  │     │    model: frontmatter.model || "sonnet",                    │   │  │
│  │     │    tools: frontmatter.tools || ALL_TOOLS                    │   │  │
│  │     │  }                                                          │   │  │
│  │     └─────────────────────────────────────────────────────────────┘   │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                      │                                       │
│                                      ▼                                       │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │  Subagent Process                                                      │  │
│  │                                                                        │  │
│  │  Receives full combined context                                       │  │
│  │  Executes with injected knowledge                                     │  │
│  │  Returns response referencing both CLAUDE.md AND coder.md content     │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                      │                                       │
│                                      ▼                                       │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │  Response returned to main process                                     │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Key Takeaway

The injection happens at **Stage 3** inside Claude Code's Task tool implementation:

```
┌─────────────────────────────────────────────────────────────┐
│  Task tool receives: subagent_type = "coder"                │
│                          ↓                                  │
│  Claude Code checks: .claude/agents/coder.md                │
│                          ↓                                  │
│  If exists: Parse YAML + extract markdown body              │
│                          ↓                                  │
│  ⭐ INJECT markdown body into subagent's system prompt ⭐   │
│                          ↓                                  │
│  Spawn subagent with combined context                       │
└─────────────────────────────────────────────────────────────┘
```

This is **Claude Code's built-in behavior**, not something we implemented. We just needed to:
1. Create the file in the correct location: `.claude/agents/coder.md` (not subdirectories)
2. Use the correct schema: `name`, `description`, `model`, `tools` (not Claude-Flow's schema)
3. Put our custom prompt in the markdown body
