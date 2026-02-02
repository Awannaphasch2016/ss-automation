---
name: google-docs-access
description: Access Google Docs content via WebFetch using export URL pattern
depends_on:
  - url-semantic-transformation

# Agent Kernel Protocol (Principle #29)
domain: google_api
tuple_binding:
  slot: Aspects
  effect: methodology
local_check: "Export URL transformation applied, redirect followed, content retrieved"
entities:
  - google_doc
  - export_url
  - redirect_url
  - webfetch_response
  - sharing_permission
relations:
  - doc_transforms_to_export_url
  - export_url_redirects_to_content
  - webfetch_retrieves_content
  - sharing_enables_access
  - format_determines_output
properties:
  domain_specific:
    - document_id
    - export_format
    - redirect_location
    - sharing_mode
constraints:
  - doc_must_be_publicly_shared
  - export_url_requires_redirect_follow
  - txt_format_cleanest_for_extraction
---

# Google Docs Access Pattern

**Focus**: Accessing Google Docs content without OAuth authentication

**Source**: Discovered 2026-02-01 when attempting to fetch credentials from a Google Doc

**Parent Pattern**: This is an instance of [URL Semantic Transformation](../url-semantic-transformation/SKILL.md) - the Export Transformation variant

---

## When to Use This Skill

Use google-docs-access when:
- Need to read content from a Google Doc via WebFetch
- Doc is shared publicly or via link ("anyone with link can view")
- Need to extract data (credentials, config, documentation) from Google Docs

**DO NOT use for:**
- Private/unshared Google Docs (will fail)
- Google Sheets (use gspread instead)
- Editing Google Docs (read-only access)

---

## The Problem

Direct Google Docs URLs require authentication:

```
https://docs.google.com/document/d/{DOC_ID}/edit
```

WebFetch fails with redirect to Google sign-in page, returning no useful content.

---

## The Solution: Export URL Pattern

Google Docs provides export endpoints that redirect to publicly accessible content:

### Step 1: Convert to Export URL

```
Original: https://docs.google.com/document/d/{DOC_ID}/edit
Export:   https://docs.google.com/document/d/{DOC_ID}/export?format=txt
```

### Step 2: Follow the Redirect

The export URL returns a 307 redirect to `googleusercontent.com`:

```
Redirect: https://doc-{hash}-docstext.googleusercontent.com/export/...
```

### Step 3: Fetch the Redirect URL

The `googleusercontent.com` URL is publicly accessible (no auth required).

---

## Implementation

```python
# Pattern for WebFetch tool usage

# 1. First attempt: Try export URL
WebFetch(
    url="https://docs.google.com/document/d/{DOC_ID}/export?format=txt",
    prompt="Extract the content I need"
)

# 2. WebFetch will indicate redirect - follow it
# Response: "REDIRECT DETECTED... Redirect URL: https://doc-xxx.googleusercontent.com/..."

# 3. Second attempt: Fetch the redirect URL
WebFetch(
    url="https://doc-xxx.googleusercontent.com/export/...",
    prompt="Extract the content I need"
)
```

---

## Export Formats Available

| Format | URL Suffix | Use Case |
|--------|-----------|----------|
| Plain text | `?format=txt` | Extracting data, credentials |
| PDF | `?format=pdf` | Document download |
| HTML | `?format=html` | Preserves formatting |
| DOCX | `?format=docx` | Microsoft Word |
| ODT | `?format=odt` | OpenDocument |

**Recommendation**: Use `?format=txt` for data extraction - cleanest output.

---

## Sharing Requirements

The Google Doc MUST be shared with one of:
- "Anyone with the link can view"
- "Anyone with the link can comment"
- "Anyone with the link can edit"

Private docs (owner-only or specific people) will fail even with export URL.

---

## Error Handling

| Symptom | Cause | Solution |
|---------|-------|----------|
| Redirect to sign-in | Doc not publicly shared | Ask user to share doc |
| 404 error | Doc deleted or ID wrong | Verify doc ID |
| Empty content | Doc is empty | Check doc has content |
| Auth required after redirect | Unusual sharing settings | Ask user to re-share |

---

## Anti-Pattern: Assuming Access

**BAD**: Claiming "I can't access Google Docs" without trying export pattern

**GOOD**: Try export URL pattern first, then report if it fails

---

## Example: Extracting Credentials

```
User: Add credentials from this doc: https://docs.google.com/document/d/18yhOjbm25FE8cTe54htc_qSCSJHWXp35WzXnrMCtOqQ/edit

# Step 1: Convert to export URL and fetch
WebFetch(
    url="https://docs.google.com/document/d/18yhOjbm25FE8cTe54htc_qSCSJHWXp35WzXnrMCtOqQ/export?format=txt",
    prompt="Extract all API credentials and configuration values"
)

# Step 2: Follow redirect (WebFetch will indicate this)
WebFetch(
    url="https://doc-0k-a0-docstext.googleusercontent.com/export/...",
    prompt="Extract all API credentials and configuration values"
)

# Result: Clean text content with credentials
```

---

## Related Skills

| Scenario | Use With |
|----------|----------|
| Writing to Google Sheets | [google-sheets](../google-sheets/SKILL.md) |
| Reading PDF content | [pdf](../pdf/SKILL.md) |
