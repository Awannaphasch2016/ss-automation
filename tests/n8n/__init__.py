"""
n8n Workflow Contract Tests

This package contains contract tests for n8n workflows to ensure:
1. Workflow structure remains stable during modifications
2. Data flows correctly through the pipeline
3. Output meets expected schema (including 14-section marketing framework)
4. Anti-patterns are detected (generic content, missing sections)

Test Tiers:
- Tier 1: Schema validation (fast, local only)
- Tier 2: Live workflow structure validation (requires n8n MCP)
- Tier 3: End-to-end execution tests (requires n8n Cloud)

Run tests:
    pytest tests/n8n/ -v                    # All tests
    pytest tests/n8n/ -v -k "Tier1"         # Fast tests only
    pytest tests/n8n/ -v -k "tier3"         # E2E tests
"""
