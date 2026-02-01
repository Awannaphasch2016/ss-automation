# Claude Code Skills

**Auto-discovered capabilities for specialized assistance.**

This directory contains 17 Claude Code skills that provide focused expertise for common development tasks in your project. Skills are automatically discovered and invoked by Claude when relevant to the user's request.

---

## What are Claude Code Skills?

**Skills are model-invoked capabilities** that Claude can automatically use to provide specialized assistance. Each skill:
- Has a YAML frontmatter with `name` and `description` for auto-discovery
- Contains focused documentation on a specific domain (testing, deployment, code review, etc.)
- Uses progressive disclosure (SKILL.md entry point + detailed supporting docs)
- Is automatically triggered when Claude detects a relevant task

**Example auto-discovery:**
```
User: "Review this PR for performance issues"
Claude: [Detects "review" + "performance" keywords]
      → Invokes code-review skill
      → References PERFORMANCE.md checklist
      → Provides focused review
```

---

## Available Skills

### 1. testing-workflow
**Focus**: Test patterns, anti-patterns, and defensive testing strategies

**When Claude uses this**:
- Writing or reviewing tests
- Debugging test failures
- Improving test quality
- Avoiding testing anti-patterns

**Files**:
- `SKILL.md` - Testing principles and decision tree
- `PATTERNS.md` - FIRST principles, behavior-driven testing
- `ANTI-PATTERNS.md` - The Liar, Happy Path Only, Mock Overload
- `DEFENSIVE.md` - Defensive testing patterns

**Example trigger**: "How should I test this database function?"

---

### 2. refacter
**Focus**: Code complexity analysis, hotspot detection, refactoring patterns

**When Claude uses this**:
- Code smells and refactoring requests
- Complexity analysis
- Identifying technical debt hotspots
- Improving code maintainability

**Files**:
- `SKILL.md` - Refactoring decision tree and workflow
- `CODE-COMPLEXITY.md` - Complexity metrics (cyclomatic, cognitive, MI)
- `HOTSPOT-ANALYSIS.md` - Code churn + complexity analysis
- `REFACTORING-PATTERNS.md` - Extract Method, Replace Conditional, connascence-based refactoring
- `scripts/analyze_complexity.py` - Radon complexity analyzer
- `scripts/analyze_hotspots.py` - Git churn + complexity tool

**Example trigger**: "This function is too complex, help me refactor it"

---

### 4. deployment
**Focus**: Zero-downtime deployments, multi-environment strategy, artifact promotion

**When Claude uses this**:
- Deployment planning and execution
- CI/CD pipeline questions
- Environment configuration
- Smoke testing and validation

**Files**:
- `SKILL.md` - Deployment philosophy and patterns
- `ZERO_DOWNTIME.md` - Lambda versioning, alias promotion
- `MULTI_ENV.md` - Branch-based deployment, artifact promotion
- `MONITORING.md` - Multi-layer verification, smoke testing
- `scripts/validate_deployment_ready.sh` - Pre-deployment validation

**Example trigger**: "How do I deploy to production with zero downtime?"

---

### 5. research
**Focus**: Investigation methodology, when to research vs iterate

**When Claude uses this**:
- Complex bug investigation
- Understanding unfamiliar code
- Deciding between research and iteration
- Systematic exploration

**Files**:
- `SKILL.md` - Research vs iteration decision framework
- `WORKFLOW.md` - Step-by-step research process
- `INVESTIGATION-CHECKLIST.md` - Systematic debugging checklist

**Example trigger**: "Same bug after 2 fix attempts - what's the root cause?"

---

### 6. error-investigation
**Focus**: Multi-layer verification, CloudWatch analysis, Lambda logging

**When Claude uses this**:
- AWS service debugging
- Lambda logging issues
- CloudWatch log analysis
- Infrastructure smoke testing

**Files**:
- `SKILL.md` - Multi-layer verification principles
- `AWS-DIAGNOSTICS.md` - Layer-by-layer AWS debugging
- `LAMBDA-LOGGING.md` - Lambda logging configuration patterns

**Example trigger**: "Lambda returns 200 but no data in database - why?"

---

### 7. code-review
**Focus**: Security, performance, defensive programming review

**When Claude uses this**:
- PR reviews
- Code quality audits
- Security review
- Performance optimization review

**Files**:
- `SKILL.md` - Code review principles and checklist
- `SECURITY.md` - SQL injection, XSS, secrets management
- `PERFORMANCE.md` - Lambda optimization, N+1 queries, caching
- `DEFENSIVE.md` - Validation gates, silent failure detection

**Example trigger**: "Review this PR for security issues"

---

### 9. database-migration
**Focus**: Schema migrations, reconciliation patterns, MySQL gotchas

**When Claude uses this**:
- Creating database migrations
- Fixing broken migrations
- Schema drift reconciliation
- MySQL-specific issues

**Files**:
- `SKILL.md` - Migration principles and patterns
- `RECONCILIATION-MIGRATIONS.md` - Idempotent migration patterns
- `MYSQL-GOTCHAS.md` - MySQL-specific issues and solutions
- `scripts/verify_schema.py` - Schema verification tool

**Example trigger**: "Migration failed mid-execution - how do I fix the schema?"

---

### 10. python-env
**Focus**: Python environment variable management using .env files

**When Claude uses this**:
- Setting up new Python project configuration
- Managing local development environment
- Simple projects without enterprise secret management
- Open-source projects where contributors need their own config

**Files**:
- `SKILL.md` - .env patterns, validation, type conversion

**Example trigger**: "How do I set up environment variables for this project?"

---

### 11. google-sheets
**Focus**: Google Sheets automation with Python gspread library

**When Claude uses this**:
- Automating data export to Google Sheets
- Building dashboards from external API data
- Setting up Service Account authentication
- Writing formatted data to Sheets

**Files**:
- `SKILL.md` - Core patterns and operations
- `SETUP.md` - Service Account setup guide

**Example trigger**: "How do I write data to Google Sheets from Python?"

---

### 12. template-cloning
**Focus**: Clone and customize existing templates (landing pages, dashboards)

**When Claude uses this**:
- Building landing pages from templates
- Cloning design styles from reference sites
- Creating config-driven content architecture
- Extracting design tokens from websites

**Files**:
- `SKILL.md` - Overview and decision tree
- `WORKFLOW.md` - Step-by-step cloning process
- `STYLE-EXTRACTION.md` - How to extract design tokens
- `CONFIG-PATTERN.md` - Config-driven content pattern

**Example trigger**: "Build a landing page like jousefmurad.com using Shadcn template"

---

### 13. sales-landing-page
**Focus**: High-converting B2B landing pages using psychological section sequencing

**When Claude uses this**:
- Building landing pages for services, agencies, consultants
- Creating pages optimized for conversion (not just aesthetics)
- Structuring content for B2B or high-ticket offers
- Applying copywriting psychology to page design

**Files**:
- `SKILL.md` - Overview, decision tree, section summary
- `SECTION-FRAMEWORK.md` - 14-section structure with psychology rationale
- `COPYWRITING-PRINCIPLES.md` - Tone, framing, psychological tactics
- `CHECKLIST.md` - Pre-launch conversion verification

**Example trigger**: "Create a landing page structure optimized for conversion"

**Complements**:
- `template-cloning` - Technical implementation
- `frontend-design` - Visual aesthetics

---

### 14. speculative-pruning
**Focus**: Detect and remove stale, unused, and legacy files through chaos engineering techniques

**When Claude uses this**:
- Codebase cleanup and dead code removal
- Post-migration or post-refactor cleanup
- Technical debt sprints
- Quarterly codebase hygiene checks
- After team members depart (orphaned code)

**Files**:
- `SKILL.md` - Overview, 4-phase workflow, priority scoring
- `TOOLS.md` - Tool reference (Knip, Vulture, git analysis)
- `TOMBSTONE-PATTERN.md` - Runtime verification pattern
- `WORKFLOW.md` - Step-by-step cleanup workflow

**Example trigger**: "Clean up unused files in this codebase"

**Command**: `/prune`

**Complements**:
- `refacter` - Complexity analysis pairs with pruning
- `code-review` - Review before deletion

---

### 15. social-media-scraping
**Focus**: Authenticated social media profile scraping with rate limiting, bot detection avoidance, and platform-specific patterns

**When Claude uses this**:
- Validating social media profile URLs (dead link detection)
- Bulk checking if accounts exist/are accessible
- Scraping profile data with proper authentication
- Understanding platform-specific rate limits
- Setting up CDP connection to logged-in browser

**Files**:
- `SKILL.md` - Overview, authentication methods, core patterns
- `RATE-LIMITS.md` - Platform-specific limits (Facebook, LinkedIn, Instagram)

**Example trigger**: "Check if these Facebook profiles are dead links"

**Complements**:
- `google-sheets` - Write results to Sheets
- `python-env` - Credential management

---

### 16. n8n-workflow-development
**Focus**: Build, debug, and maintain n8n workflows using n8n MCP tools

**When Claude uses this**:
- Creating or updating n8n workflows
- Debugging webhook issues (404, timeouts)
- Implementing async patterns for long-running workflows
- Understanding n8n MCP tool parameter schemas

**Files**:
- `index.md` - Complete skill with checklists, anti-patterns, async webhook pattern

**Example triggers**:
- "Update this n8n workflow"
- "Webhook returning 404"
- "Workflow times out after 100 seconds"

**Anti-patterns documented**:
- `sourceNode`/`targetNode` → use `source`/`target`
- Numeric indices → use string `"0"`
- Missing `updates` wrapper in node updates
- Path parameters in webhooks → use query parameters

**Complements**:
- `error-investigation` - Debugging workflow failures

---

### 17. batch-processing-pipeline
**Focus**: Patterns for robust batch data processing with Google Sheets, rate limiting, LLM APIs, and multi-tier orchestration

**When Claude uses this**:
- Processing hundreds/thousands of records through pipelines
- Building multi-tier processing (T1 → T2 → T3 → Scoring)
- Integrating Google Sheets as data source/sink
- Handling rate limits with exponential backoff
- LLM API timeout handling and graceful degradation

**Files**:
- `SKILL.md` - Anti-patterns, core patterns, scoring, verification levels

**Example triggers**:
- "Process these leads through multiple stages"
- "Batch update Google Sheets"
- "Handle rate limits in processing"
- "Multi-tier data enrichment"

**Anti-patterns documented**:
- Sheet name doubling in A1 notation (`'Sheet'!'Sheet'!A1`)
- Column name assumptions without validation
- Fixed retry delays instead of exponential backoff
- Silent LLM timeout failures

**Source**: SS-85 Lead Enrichment & Qualification System (SS-86 → SS-90)

**Complements**:
- `google-sheets` - Sheets operations
- `social-media-scraping` - Rate limiting patterns
- `error-investigation` - Debugging failures

---

### 18. google-docs-access
**Focus**: Access Google Docs content via WebFetch using export URL pattern

**When Claude uses this**:
- Reading credentials or config from Google Docs
- Extracting data from shared documents
- Fetching content from publicly shared Docs

**Files**:
- `SKILL.md` - Export URL pattern, redirect handling, format options

**Example triggers**:
- "Read this Google Doc"
- "Get credentials from docs.google.com/..."
- "Extract content from Google Doc"

**Key Pattern**:
1. Convert edit URL to export URL: `/edit` → `/export?format=txt`
2. Follow redirect to `googleusercontent.com`
3. Fetch accessible content

**Complements**:
- `google-sheets` - For Sheets access (use gspread instead)

---

### 19. url-semantic-transformation
**Focus**: Transform protected URLs to accessible endpoints using semantic URL patterns

**When Claude uses this**:
- WebFetch fails due to authentication
- Need raw/downloadable version of web content
- Accessing content from cloud services (Google, GitHub, Dropbox)
- Following redirects to final content

**Files**:
- `SKILL.md` - Transformation taxonomy, decision tree, examples

**Example triggers**:
- "Can't access this URL"
- "WebFetch returns redirect"
- "Need raw GitHub file"
- "Download Dropbox link"

**Transformation Types**:
1. **Export**: `docs.google.com/.../edit` → `.../export?format=txt`
2. **Raw**: `github.com/.../blob/...` → `raw.githubusercontent.com/...`
3. **Query**: `dropbox.com/s/...?dl=0` → `...?dl=1`
4. **API**: UI URL → API endpoint with configured auth
5. **Redirect**: Follow redirects to accessible final URL

**Specializations**:
- `google-docs-access` - Google Docs/Sheets/Slides export pattern

---

## How Skills Work

### Auto-Discovery Process

1. **User makes request** with keywords (e.g., "review performance", "test database", "deploy to prod")
2. **Claude analyzes request** against skill descriptions in YAML frontmatter
3. **Claude invokes relevant skill** by reading SKILL.md
4. **Claude provides specialized help** using patterns from skill documentation

### Skill Anatomy

Every skill follows this structure:

```
.claude/skills/<skill-name>/
├── SKILL.md                 # Entry point with YAML frontmatter
├── <SUPPORTING-DOC-1>.md    # Detailed patterns
├── <SUPPORTING-DOC-2>.md    # Checklists, examples
└── scripts/                 # Optional automation scripts
    └── <tool>.py
```

**SKILL.md frontmatter**:
```yaml
---
name: skill-name
description: Brief description of what this skill helps with (1-2 sentences)
depends_on:          # Skills this skill requires (loaded first)
  - base-skill
complements:         # Skills that work well with this one (optional)
  - related-skill
---
```

### Skill Dependencies

Skills can declare dependencies and complementary skills:

- **depends_on**: Skills that MUST be available (loaded before this skill)
- **complements**: Skills that WORK WELL together (suggested, not required)

**Example** (sales-landing-page):
```yaml
depends_on:
  - template-cloning  # Technical implementation
complements:
  - frontend-design   # Visual polish
```

This creates a **skill graph** where Claude can:
1. Load dependencies first when invoking a skill
2. Suggest complementary skills for complete workflows
3. Chain skills in optimal order

### Progressive Disclosure

Skills use **progressive disclosure** to balance detail and navigability:

1. **SKILL.md**: Quick decision trees, when to use, core principles
2. **Supporting docs**: Detailed patterns, examples, checklists
3. **Scripts**: Automation tools (optional)

**Example** (refactor skill):
- SKILL.md → "Is code complex? Check CODE-COMPLEXITY.md"
- CODE-COMPLEXITY.md → Cyclomatic complexity > 10? Use these patterns...
- analyze_complexity.py → Run tool to measure complexity

---

## When Claude Uses Which Skill

| User Intent | Triggered Skill(s) | Why |
|-------------|-------------------|-----|
| "Test this function" | testing-workflow | Writing/reviewing tests |
| "Review this PR" | code-review | Code quality, security, performance |
| "Deploy to production" | deployment | Deployment patterns, validation |
| "This code is complex" | refacter | Complexity analysis, refactoring |
| "Lambda not logging" | error-investigation | Lambda logging config |
| "Migration failed" | database-migration | Schema reconciliation |
| "Investigate root cause" | research | Investigation methodology |
| "Set up environment variables" | python-env | .env configuration |
| "Write to Google Sheets" | google-sheets | Sheets automation |
| "Clone this design" | template-cloning, frontend-design | Design replication |
| "Build landing page" | template-cloning | Template workflow |
| "Optimize for conversion" | sales-landing-page | Psychological sequencing |
| "Landing page structure" | sales-landing-page | 14-section framework |
| "Clean up dead code" | speculative-pruning | Stale file detection, safe removal |
| "Remove unused files" | speculative-pruning | Multi-signal dead code analysis |
| "Codebase hygiene" | speculative-pruning | Chaos engineering cleanup |
| "Scrape Facebook profiles" | social-media-scraping | Authenticated scraping, rate limits |
| "Check dead links" | social-media-scraping | Profile validation, batch processing |
| "Social media automation" | social-media-scraping | Platform limits, detection avoidance |
| "Update n8n workflow" | n8n-workflow-development | Workflow CRUD operations |
| "Webhook 404 error" | n8n-workflow-development | Webhook troubleshooting |
| "n8n timeout issue" | n8n-workflow-development | Async webhook patterns |
| "Read Google Doc" | google-docs-access | Export URL pattern |
| "Get data from docs.google.com" | google-docs-access | Redirect handling |
| "WebFetch auth failed" | url-semantic-transformation | URL transformation |
| "Access raw GitHub file" | url-semantic-transformation | Raw transformation |
| "Download Dropbox link" | url-semantic-transformation | Query transformation |

---

## Creating New Skills

### When to Create a Skill

Create a skill when:
- ✅ Topic requires specialized knowledge (deployment, testing, migrations)
- ✅ Repeated questions in similar domain (indicates need for focused guidance)
- ✅ Multiple patterns/checklists that should be centralized
- ✅ Would benefit from auto-discovery (Claude invokes when relevant)

Don't create a skill for:
- ❌ One-time tasks (use commit message or ADR)
- ❌ Project-specific file paths (those change frequently)
- ❌ Pure implementation without reusable patterns

### Skill Creation Template

```bash
# 1. Create skill directory
mkdir -p .claude/skills/my-skill

# 2. Create SKILL.md with frontmatter
cat > .claude/skills/my-skill/SKILL.md <<'EOF'
---
name: my-skill
description: Brief description of what this skill helps with
---

# My Skill

**Focus**: What this skill specializes in

**Source**: Where knowledge came from (CLAUDE.md, real debugging, etc.)

---

## When to Use This Skill

Use my-skill when:
- ✓ Scenario 1
- ✓ Scenario 2

**DO NOT use for:**
- ✗ Scenario 3
- ✗ Scenario 4

---

## Core Principles

[Principles go here]

---

## Quick Decision Tree

[Decision tree for when to use different parts of skill]

---

## File Organization

```
.claude/skills/my-skill/
├── SKILL.md          # This file
├── PATTERNS.md       # Detailed patterns
└── CHECKLIST.md      # Step-by-step checklist
```

---

## References

[External references]
EOF

# 3. Create supporting documentation
# [Add PATTERNS.md, CHECKLIST.md, etc.]

# 4. Update this README with new skill
```

### Skill Quality Checklist

Before publishing a skill, verify:

- [ ] YAML frontmatter with `name` and `description`
- [ ] Clear "When to Use This Skill" section
- [ ] Decision tree or quick reference
- [ ] Concrete examples (not just theory)
- [ ] References to existing code/docs
- [ ] File organization section
- [ ] Listed in this README

---

## Skill Usage Statistics

Want to know which skills are most useful? Check CLAUDE.md references:

| Skill | References in CLAUDE.md | Primary Trigger |
|-------|-------------------------|-----------------|
| code-review | Defensive Programming, Testing | "review", "quality" |
| error-investigation | Error Investigation, Lambda Logging | "debug", "logs", "errors" |
| testing-workflow | Testing Anti-Patterns, Testing Principles | "test", "pytest" |
| deployment | Deployment Section | "deploy", "production" |
| database-migration | Database Migration Principles | "migration", "schema" |
| refacter | (Implicit via code quality) | "refactor", "complexity" |
| research | (Implicit via investigation) | "investigate", "root cause" |

---

## Maintenance

### Keeping Skills Updated

Skills should evolve with the project. Update when:
- ✅ New patterns emerge from real work
- ✅ Anti-patterns discovered (add to skill with examples)
- ✅ Tools/scripts created (add to skill's scripts/)
- ✅ Documentation becomes outdated

### Skill Deprecation

Mark skills as legacy when:
- Technology is deprecated (e.g., legacy technology → new platform)
- Patterns no longer apply
- Merged into another skill

**Pattern**: Add `**Status:** Legacy - Maintenance only` at top of SKILL.md.

---

## FAQ

### Q: Why skills instead of just docs/?

**A:** Skills are **auto-discovered and invoked by Claude**. Regular docs require user to know they exist and navigate to them. Skills are triggered automatically when relevant.

### Q: Can skills reference each other?

**A:** Yes! Example: code-review skill references testing-workflow for test review patterns. Cross-references create a knowledge graph.

### Q: How do I know if Claude used a skill?

**A:** Claude will mention the skill explicitly when it's particularly relevant (e.g., "According to the code-review skill..."). Otherwise, Claude integrates skill knowledge seamlessly into responses.

### Q: What's the difference between a skill and CLAUDE.md?

**A:**
- **CLAUDE.md**: High-level principles (the WHY) - "Goldilocks Zone" of abstraction
- **Skills**: Detailed patterns (the HOW) - concrete examples and checklists

CLAUDE.md says "fail fast and visibly." The code-review skill shows you 5 specific patterns for how to do that.

---

## Quick Reference

### All Skills at a Glance

1. **testing-workflow** - Test patterns, anti-patterns, defensive testing
2. **refacter** - Complexity analysis, hotspot detection, refactoring
3. **deployment** - Zero-downtime deployments, multi-environment
4. **research** - Investigation methodology, research vs iteration
5. **error-investigation** - Multi-layer verification, CloudWatch, Lambda logging
6. **code-review** - Security, performance, defensive programming
7. **database-migration** - Schema migrations, reconciliation, database patterns
8. **python-env** - Environment variable management with .env files
9. **google-sheets** - Google Sheets automation with gspread
10. **template-cloning** - Clone templates, extract styles, config-driven content
11. **sales-landing-page** - High-converting B2B pages, 14-section framework
12. **speculative-pruning** - Dead code detection, stale file removal, chaos engineering
13. **social-media-scraping** - Authenticated scraping, rate limiting, bot detection avoidance
14. **n8n-workflow-development** - n8n MCP tools, webhook patterns, async workflows
15. **batch-processing-pipeline** - Multi-tier processing, rate limiting, LLM integration
16. **google-docs-access** - Access Google Docs via WebFetch using export URL pattern
17. **url-semantic-transformation** - Transform protected URLs to accessible endpoints (export, raw, download, API)

### Commands

```bash
# List all skills
ls -1 .claude/skills/

# Find skills with specific content
grep -r "performance" .claude/skills/*/SKILL.md

# Verify all skills have frontmatter
for dir in .claude/skills/*/; do
  echo "Checking $dir"
  head -5 "$dir/SKILL.md" | grep -q "^name:" || echo "  ⚠️ Missing frontmatter"
done
```

---

## Contributing

When adding knowledge to skills:

1. **Extract from real work**: Best patterns come from actual debugging, not theory
2. **Show before/after**: Concrete examples beat abstract principles
3. **Explain the WHY**: Helps people adapt to new situations
4. **Cross-reference**: Link related skills (creates knowledge graph)
5. **Update this README**: Keep skill catalog current

**Remember**: Skills are living documentation. Update them as you learn!
