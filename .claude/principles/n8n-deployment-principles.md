# n8n Deployment Principles (N9-N12)

**Load when**: Deploying to n8n Cloud, configuring webhook URLs, calling sub-workflows, deploying landing pages via Vercel.

**Keywords**: webhook URL, subdomain, cloud, Execute Workflow, sub-workflow, trigger, Vercel, landing page, visual verification

---

## Quick Index

| # | Principle | One-Line Summary |
|---|-----------|------------------|
| N9 | Cloud Webhook URL Discovery | Discover subdomain via health_check |
| N10 | Sub-Workflow Invocation | Match invocation method to trigger type |
| N11 | Landing Page Deployment Format | WF-06b expects landing_page_package wrapper |
| N12 | Vercel Deployment Verification | Layer 4 visual verification required |

---

## N9: n8n Cloud Webhook URL Discovery

n8n Cloud subdomains may not be obvious. Wrong subdomain causes 404 even with correct path.

**Rule**: ALWAYS discover subdomain via `n8n_health_check(mode="diagnostic")` before hardcoding webhook URLs.

**See**: [patterns.md](../skills/n8n-workflow-development/docs/patterns.md) for URL discovery pattern.

---

## N10: Sub-Workflow Invocation Methods

n8n has two invocation methods: Execute Workflow node (for Execute Workflow Trigger) and HTTP Request (for Webhook trigger). Wrong method causes "workflow not found" or 404.

**Rule**: Check sub-workflow's trigger type BEFORE choosing invocation method. Match method to trigger.

**Decision Table**:

| Sub-Workflow Trigger | Invocation Method | Common Error |
|----------------------|-------------------|--------------|
| Execute Workflow Trigger | Execute Workflow node | "Workflow not found" |
| Webhook Trigger | HTTP Request node | 404 if webhook not registered |

**See**: [SKILL.md](../skills/n8n-workflow-development/SKILL.md) for invocation decision tree.

---

## N11: React/Tailwind Landing Page Deployment Format

WF-06b expects specific input format with `landing_page_package` containing content. Missing wrapper causes extraction failure.

**Rule**: Wrap content in `landing_page_package` key when calling WF-06b. Include `client_name` at top level.

**Expected Schema**:
```json
{
  "client_name": "greenleaf-landscaping",
  "landing_page_package": {
    "html": "...",
    "css": "...",
    "sections": [...]
  }
}
```

**See**: [patterns.md](../skills/n8n-workflow-development/docs/patterns.md) for landing page package schema.

---

## N12: Vercel Deployment Visual Verification

Deployment "success" (HTTP 200, deployment ID) does not equal visual correctness. Blank pages result from unstripped React imports, unconverted JSX attributes.

**Rule**: Always verify at Layer 4 (visual rendering) after deployment.

**Verification Checklist**:
1. Layer 1: HTTP 200 from Vercel API
2. Layer 2: Deployment ID returned
3. Layer 3: Deployment logs show no errors
4. **Layer 4**: Browser renders expected content (screenshots)

**Derived from**: Core Principle #2 (Progressive Evidence Strengthening).

**See**: [troubleshooting.md](../skills/n8n-workflow-development/docs/troubleshooting.md) for deployment error mapping.

---

## Derivation Chain

```
Core Principles
├── #2 (Progressive Evidence)
│   └── N12 (Visual Verification) — verify rendering, not just deployment
├── #20 (Execution Boundary)
│   └── N9 (URL Discovery) — verify actual endpoint
└── #35 (Principle Instantiation)
    └── N10 (Invocation Methods) — abstract "verify before use" → n8n-specific trigger matching

n8n-Specific Derivations
├── N9 (URL Discovery)
│   └── N4 (Webhook Lifecycle) — from n8n-core, webhook state matters
└── N11 (Package Format)
    └── Workflow-specific contract learned from WF-06b debugging
```

---

## Related Clusters

- **Core**: [n8n-core-principles.md](n8n-core-principles.md) (N1-N8) - webhook basics
- **Architecture**: [n8n-architecture-principles.md](n8n-architecture-principles.md) (N13-N17) - Two-Layer pattern
- **Testing**: [n8n-testing-principles.md](n8n-testing-principles.md) (N18-N20, N25) - verification strategies
- **Organization**: [n8n-organization-principles.md](n8n-organization-principles.md) (N21-N24) - folder/tag management
