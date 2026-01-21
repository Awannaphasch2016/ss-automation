# Task Manager Index

**Last Updated**: 2026-01-17

## Project: Agency Fulfillment Automation

**Scope**: Post-Deal → Initial Fulfillment (Modular Architecture)

**Architecture**: 5 chained automations, each with clear responsibility, producing deterministic outputs and emitting events to trigger the next automation.

---

## Quick Stats

| Status | Count | P1 | P2 |
|--------|-------|----|----|
| Ready | 29 | 27 | 2 |
| In Progress | 0 | 0 | 0 |
| Blocked | 0 | 0 | 0 |
| **Total Active** | **29** | **27** | **2** |

---

## Task Organization by Automation

### Automation 1: Deal Won → Core Project Setup
**Trigger**: CRM deal stage changes to Won
**Event**: PROJECT_CORE_SETUP_DONE
**Estimated**: 1-2 days
**Project**: `fulfillment-auto1-setup`

| ID | Task | Status |
|----|------|--------|
| 001 | Fetch and validate deal data from CRM | ready |
| 002 | Normalize service type to internal config | ready |
| 003 | Resolve internal project owner | ready |
| 004 | Create project in PM tool from template | ready |
| 005 | Create client folder structure in cloud storage | ready |
| 006 | Instantiate tracking sheet and populate config | ready |
| 007 | Create onboarding call task and booking link | ready |
| 008 | Draft and send onboarding welcome email | ready |

---

### Automation 2: Onboarding Call → Structured Client Brief
**Trigger**: Onboarding call completed (recording URL available)
**Event**: CLIENT_BRIEF_READY
**Estimated**: 1-2 days
**Project**: `fulfillment-auto2-brief`

| ID | Task | Status |
|----|------|--------|
| 009 | Fetch meeting metadata and download recording | ready |
| 010 | Transcribe recording (Whisper or equivalent) | ready |
| 011 | LLM extraction → structured client brief JSON | ready |
| 012 | Validate brief completeness and handle missing data | ready |

---

### Automation 3: Client Brief → Copy & Messaging Package
**Trigger**: CLIENT_BRIEF_READY
**Event**: COPY_PACKAGE_READY
**Estimated**: 2-3 days
**Project**: `fulfillment-auto3-copy`

| ID | Task | Status |
|----|------|--------|
| 013 | Generate messaging foundation from brief | ready |
| 014 | Generate landing page copy (section-based) | ready |
| 015 | Generate ad copy packages (Meta + Google) | ready |
| 016 | Store copy assets and create review tasks | ready |

---

### Automation 4: Designer Agent → Page Spec → Website Draft
**Trigger**: COPY_PACKAGE_READY
**Event**: PAGE_DRAFT_READY
**Estimated**: 3-5 days (most complex)
**Project**: `fulfillment-auto4-page`

| ID | Task | Status |
|----|------|--------|
| 017 | Designer Agent generates Page Spec JSON | ready |
| 018 | Validate Page Spec and store | ready |
| 019 | Call website builder API (Webflow) to generate draft | ready |
| 020 | Attach preview URL, create review task, run QA | ready |

---

### Automation 5: Copy & Page → Ads & Tracking Bootstrap
**Trigger**: COPY_PACKAGE_READY or PAGE_DRAFT_READY
**Event**: FOUNDATION_READY
**Estimated**: 2-3 days
**Project**: `fulfillment-auto5-ads`

| ID | Task | Status |
|----|------|--------|
| 021 | Generate campaign structure JSON | ready |
| 022 | Populate tracking sheet config | ready |
| 023 | Create paused campaigns via ad platform API (optional) | ready |
| 024 | Create PM tasks and emit FOUNDATION_READY | ready |

---

### Supporting Tasks: Schemas, Prompts, Blueprints

| ID | Task | Project | Status |
|----|------|---------|--------|
| 025 | Define Page Spec JSON schema | fulfillment-schemas | ready |
| 026 | Design Designer Agent system prompt | fulfillment-schemas | ready |
| 027 | Design Client Brief extraction prompt | fulfillment-schemas | ready |
| 028 | Create n8n node-by-node blueprint (all 5 automations) | fulfillment-blueprints | ready |
| 029 | Define error handling and validation strategy | fulfillment-architecture | ready |

---

## Dependency Flow

```
Auto1: Deal Won → Core Project Setup
  ├─ 001 → 002 → 003 → 004 → 007 → 008
  └─ 003 → 005 → 006

  Emits: PROJECT_CORE_SETUP_DONE
         ↓
Auto2: Onboarding Call → Structured Client Brief
  └─ 009 → 010 → 011 → 012

  Emits: CLIENT_BRIEF_READY
         ↓
Auto3: Client Brief → Copy & Messaging Package
  └─ 013 → 014 ─┬→ 016
         └→ 015 ─┘

  Emits: COPY_PACKAGE_READY
         ↓
Auto4: Designer Agent → Page Spec → Website Draft
  └─ 017 → 018 → 019 → 020

  Emits: PAGE_DRAFT_READY
         ↓
Auto5: Copy & Page → Ads & Tracking Bootstrap
  └─ 021 → 022 → 024
         └→ 023 (optional)

  Emits: FOUNDATION_READY
```

---

## Biggest Complexity Areas

1. **LLM Prompt Quality** (tasks 011, 017, 026, 027)
   - Client Brief extraction from transcript
   - Designer Agent Page Spec generation

2. **Page Spec → Builder Mapping** (task 019)
   - Mapping components to Webflow API
   - Injecting copy and design tokens

3. **Validation & Error Handling** (task 029)
   - Error surfacing across automations
   - Retry logic vs. fail-fast decisions

---

## Estimated Development Time

| Module | Tasks | Est. Time |
|--------|-------|-----------|
| Core Project Setup (Auto1) | 8 | 1-2 days |
| Onboarding → Brief (Auto2) | 4 | 1-2 days |
| Copy Generation (Auto3) | 4 | 2-3 days |
| Designer Agent + Page Draft (Auto4) | 4 | 3-5 days |
| Ads & Tracking Bootstrap (Auto5) | 4 | 2-3 days |
| Supporting (Schemas, Prompts, Blueprints) | 5 | 2-3 days |
| **Total** | **29** | **~11-18 days** |

---

## Usage

```bash
# Load all tasks at session start
/task-manager "load my tasks"

# Query by automation
/task-manager "tasks for auto1 setup"
/task-manager "tasks for auto4 page"

# Query by project
/task-manager "tasks for fulfillment-schemas"

# Start working on a task
/task-manager "start task 001"

# Mark complete
/task-manager "done with task 001"

# Get next recommendation
/task-manager "what should I work on next?"
```

---

*Auto-generated by `/task-manager`. Edit `.claude/tasks/tasks.yaml` directly for manual changes.*
