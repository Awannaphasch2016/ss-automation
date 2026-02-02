---
name: url-semantic-transformation
description: Transform protected URLs to accessible endpoints using semantic URL patterns (export, raw, download, API)

# Agent Kernel Protocol (Principle #29)
domain: null
tuple_binding:
  slot: Aspects
  effect: methodology
local_check: "Transformed URL returns 200 status, content successfully extracted, format matches expected"
entities:
  - url
  - service
  - endpoint
  - transformation_pattern
  - format
  - redirect
relations:
  - url_belongs_to_service
  - service_supports_transformation
  - url_transformed_to_endpoint
  - endpoint_returns_format
  - url_redirects_to_url
  - transformation_follows_pattern
---

# URL Semantic Transformation

**Focus**: When direct URL access fails, transform the URL semantically to find an accessible variant

**Source**: Generalized from Google Docs export pattern (2026-02-01)

---

## When to Use This Skill

Use url-semantic-transformation when:
- Direct WebFetch fails (auth required, redirect to login)
- Need to access content from web services without credentials
- Want to extract data/content in different formats
- Need raw/downloadable version of web content

**DO NOT use for:**
- Truly private content (no public variant exists)
- APIs that strictly require authentication (no fallback)
- When you already have proper credentials configured

---

## The Core Principle

**Many web services expose the same resource at multiple URL endpoints with different access requirements.**

```
Protected URL (UI, edit view)
        ↓ Transform
Accessible URL (export, raw, download, API)
```

The key insight: **URL structure is semantic**. The path and query parameters encode access intent, not just location.

---

## Transformation Taxonomy

### 1. Export Transformation

**Pattern**: Append export endpoint to document URL

| Service | Protected | Accessible |
|---------|-----------|------------|
| Google Docs | `/d/{id}/edit` | `/d/{id}/export?format=txt` |
| Google Sheets | `/d/{id}/edit` | `/d/{id}/export?format=csv` |
| Google Slides | `/d/{id}/edit` | `/d/{id}/export?format=pdf` |

**Implementation**:
```python
# Transform Google Doc URL
doc_id = extract_id_from_url(url)  # e.g., from /d/{id}/edit
export_url = f"https://docs.google.com/document/d/{doc_id}/export?format=txt"

# WebFetch will return redirect to googleusercontent.com
# Follow the redirect to get content
```

**Export Formats**:
- Google Docs: `txt`, `pdf`, `html`, `docx`, `odt`
- Google Sheets: `csv`, `xlsx`, `pdf`, `ods`
- Google Slides: `pdf`, `pptx`, `odp`

### 2. Raw Content Transformation

**Pattern**: Replace UI host with raw content host

| Service | Protected | Accessible |
|---------|-----------|------------|
| GitHub file | `github.com/{user}/{repo}/blob/{branch}/{path}` | `raw.githubusercontent.com/{user}/{repo}/{branch}/{path}` |
| Gist | `gist.github.com/{user}/{id}` | `gist.githubusercontent.com/{user}/{id}/raw` |
| GitLab file | `gitlab.com/{repo}/-/blob/{branch}/{path}` | `gitlab.com/{repo}/-/raw/{branch}/{path}` |

**Implementation**:
```python
# Transform GitHub file URL
if "github.com" in url and "/blob/" in url:
    raw_url = url.replace("github.com", "raw.githubusercontent.com")
    raw_url = raw_url.replace("/blob/", "/")
```

### 3. Query Parameter Transformation

**Pattern**: Modify query parameters to change access mode

| Service | Protected | Accessible |
|---------|-----------|------------|
| Dropbox | `?dl=0` | `?dl=1` |
| Google Drive | `/view` | `/uc?export=download` |
| OneDrive | `?e=...` | `?download=1` |

**Implementation**:
```python
# Transform Dropbox shared link
if "dropbox.com" in url:
    accessible_url = url.replace("dl=0", "dl=1")
    # Or append ?dl=1 if not present
```

### 4. API Transformation

**Pattern**: Switch from UI URL to API endpoint

| Service | UI URL | API Endpoint |
|---------|--------|--------------|
| Notion | `notion.so/{page}` | `api.notion.com/v1/pages/{id}` |
| Figma | `figma.com/file/{id}` | `api.figma.com/v1/files/{id}` |
| Linear | `linear.app/{team}/issue/{id}` | Use Linear MCP |
| GitHub | `github.com/{repo}` | Use `gh` CLI |

**Note**: API transformations usually require auth tokens, but the token may already be configured (MCP, CLI, env vars).

### 5. Redirect Following

**Pattern**: Initial URL redirects to accessible final URL

| Service | Initial URL | Follows to |
|---------|-------------|------------|
| Google export | `docs.google.com/.../export` | `googleusercontent.com/...` |
| URL shorteners | `bit.ly/xxx` | Final destination |
| CDN redirects | `cdn.example.com/...` | Edge server URL |

**Implementation**:
```
1. WebFetch(initial_url)
2. Response indicates redirect: "REDIRECT DETECTED... Redirect URL: ..."
3. WebFetch(redirect_url)
4. Get final content
```

---

## Decision Tree

```
URL fails to fetch?
    │
    ├─ Is it a Google Docs/Sheets/Slides URL?
    │   └─ YES → Try /export?format={txt,csv,pdf} + follow redirect
    │
    ├─ Is it a GitHub/GitLab file URL?
    │   └─ YES → Transform to raw.githubusercontent.com or /-/raw/
    │
    ├─ Is it a Dropbox/Drive/OneDrive share link?
    │   └─ YES → Modify dl/download query parameter
    │
    ├─ Is there an MCP or CLI for this service?
    │   └─ YES → Use the tool (gh, linear, notion MCP)
    │
    └─ None of the above?
        └─ Check if service has documented API → Use with configured credentials
```

---

## Anti-Patterns

### 1. Assuming Inaccessibility

**BAD**: "I can't access Google Docs"

**GOOD**: Try export URL transformation first, report failure only after attempts

### 2. Stopping at Redirect

**BAD**: Get redirect response, report "redirect detected"

**GOOD**: Follow the redirect to get final content

### 3. Wrong Format Selection

**BAD**: Using `?format=pdf` when you need text content

**GOOD**: Match format to use case (txt for extraction, csv for data)

### 4. Ignoring Existing Tools

**BAD**: Trying to WebFetch a GitHub issue URL

**GOOD**: Use `gh issue view` - it's already configured

---

## Examples

### Example 1: Google Doc with Credentials

```
User: Get credentials from https://docs.google.com/document/d/ABC123/edit

Step 1: Transform URL
  https://docs.google.com/document/d/ABC123/export?format=txt

Step 2: WebFetch → Redirect detected
  Redirect: https://doc-xxx.googleusercontent.com/export/...

Step 3: WebFetch redirect URL
  → Content extracted successfully
```

### Example 2: GitHub README

```
User: Fetch the README from https://github.com/user/repo/blob/main/README.md

Step 1: Transform URL
  https://raw.githubusercontent.com/user/repo/main/README.md

Step 2: WebFetch
  → Markdown content returned directly
```

### Example 3: Dropbox File

```
User: Download https://www.dropbox.com/s/abc123/file.csv?dl=0

Step 1: Transform URL
  https://www.dropbox.com/s/abc123/file.csv?dl=1

Step 2: WebFetch
  → CSV content returned directly
```

---

## Integration with Other Skills

| Scenario | Combine With |
|----------|--------------|
| Google Sheets data extraction | [google-sheets](../google-sheets/) (gspread for write operations) |
| GitHub repository analysis | Use `gh` CLI directly |
| PDF extraction after download | [pdf](../pdf/) skill |

---

## Related Principles

- **Principle #35 (Principle Instantiation Discipline)**: This skill is an instantiation of "try alternatives before declaring failure"
- **Principle #2 (Progressive Evidence)**: Transform → Redirect → Content = progressive evidence strengthening
- **Principle #1 (Defensive Programming)**: Validate access before declaring "can't access"

---

## File Organization

```
.claude/skills/url-semantic-transformation/
├── SKILL.md              # This file (entry point)
└── (future) PATTERNS.md  # Extended patterns as discovered
```

---

## References

- Supersedes: `google-docs-access` skill (which is now a specific instance of this pattern)
- Related: WebFetch tool documentation
- Source: Pattern extracted from 2026-02-01 Google Docs access incident
