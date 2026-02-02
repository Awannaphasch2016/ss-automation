---
name: social-media-scraping
description: Authenticated social media profile scraping with rate limiting, bot detection avoidance, and platform-specific patterns

# Agent Kernel Protocol (Principle #29)
domain: web_scraping
tuple_binding:
  slot: Aspects
  effect: methodology
local_check: "Authenticated session active AND rate limits respected (randomized delays) AND profile data extracted without triggering detection"
entities:
  - social_media_platform
  - profile
  - authentication_session
  - rate_limit
  - scraping_request
  - detection_pattern
  - browser_session
relations:
  - platform_has_rate_limit
  - session_authenticates_to_platform
  - request_accesses_profile
  - request_respects_rate_limit
  - pattern_triggers_detection
  - delay_avoids_detection
  - session_connects_via_cdp
---

# Social Media Scraping

**Focus**: Safe, authenticated web scraping of social media platforms with proper rate limiting and detection avoidance

**Source**: Patterns from Facebook profile validation project (SS-71, 2026-01-31)

---

## When to Use This Skill

Use social-media-scraping when:
- ✓ Validating profile URLs for dead links
- ✓ Bulk checking if accounts exist/are accessible
- ✓ Scraping public profile data with authentication
- ✓ Extracting profile information for lead validation
- ✓ Cross-platform profile verification

**DO NOT use for:**
- ✗ Scraping private data without authorization
- ✗ Mass data harvesting for commercial purposes
- ✗ Circumventing platform security measures maliciously
- ✗ Creating fake accounts or impersonation

---

## Core Principle: Authenticated vs Unauthenticated

**Critical Insight**: Many platforms show DIFFERENT content to logged-in vs logged-out users.

| Platform | Logged Out | Logged In |
|----------|------------|-----------|
| **Facebook** | May show "profile exists" | Shows actual availability |
| **LinkedIn** | Limited profile view | Full profile access |
| **Instagram** | Public posts only | Stories, private accounts |

**Anti-pattern**: Running Playwright without authentication and assuming results are accurate.

**Solution**: Use CDP (Chrome DevTools Protocol) to connect to a logged-in browser session.

---

## Rate Limits by Platform

### Facebook

| Source | Limit | Context |
|--------|-------|---------|
| **PhantomBuster** (automation tool) | 5 profiles/hour | Commercial automation, most conservative |
| **General guidance** | <100 requests/minute | Behavioral detection threshold |
| **Session research** | 8-15 sec between requests | Randomized delay for human-like behavior |

**Detection triggers**:
- Identical timing between requests
- Many profiles accessed in rapid succession
- Bot-like behavioral patterns
- Same IP hammering profiles

**Facebook-specific limits (PhantomBuster data)**:
| Action | Limit |
|--------|-------|
| Profile scraping | 5/hour |
| Liking posts | 5/hour, 35/day |
| Friend requests (sending) | 499/day |
| Friend requests (accepting) | 20/day |
| Group invites | 50/day |
| Page invites | 200 total |
| Messages | ~150/day, start with 50 |

### LinkedIn

| Action | Limit |
|--------|-------|
| Profile views | 80-100/day |
| Connection requests | 100/week |
| Messages | 100-150/day |
| Search results | 300/day (Sales Navigator: 2500) |

### Instagram

| Action | Limit |
|--------|-------|
| Profile views | ~200/day |
| Follows | 150-200/day |
| Likes | 500/day |
| Comments | 180/hour |

---

## Authentication Methods

### Method 1: CDP Connection (Recommended)

Connect to an existing Chrome session with remote debugging enabled.

**Advantages**:
- Uses your actual logged-in session
- No cookie management needed
- Most natural behavior (human session)
- Works with 2FA accounts

**Setup** (WSL2 + Windows Chrome):

```bash
#!/bin/bash
# scripts/start-chrome-debug.sh

# Launch Chrome with remote debugging (separate profile, doesn't affect main Chrome)
powershell.exe -Command 'Start-Process "C:\Program Files\Google\Chrome\Application\chrome.exe" -ArgumentList "--remote-debugging-port=9222","--user-data-dir=$env:TEMP\chrome-debug-profile"'

# Wait for startup
sleep 4

# Verify
curl -s http://localhost:9222/json/version | grep "Browser"
```

**Usage in Playwright**:

```python
from playwright.async_api import async_playwright

async def connect_via_cdp(cdp_url: str = "http://localhost:9222"):
    playwright = await async_playwright().start()
    browser = await playwright.chromium.connect_over_cdp(cdp_url)

    # Use existing context (logged-in session)
    contexts = browser.contexts
    if contexts:
        context = contexts[0]  # Use existing logged-in context
    else:
        context = await browser.new_context()  # Fresh context

    return browser, context
```

### Method 2: Cookie Injection

Export cookies from browser, inject into Playwright session.

**Less recommended because**:
- Cookies expire
- Manual export process
- May trigger security checks on login

```python
# Only if CDP not available
import json

async def inject_cookies(context, cookie_file: str):
    with open(cookie_file) as f:
        cookies = json.load(f)
    await context.add_cookies(cookies)
```

### Method 3: Persistent Browser Profile

Playwright's persistent context with stored authentication.

```python
context = await playwright.chromium.launch_persistent_context(
    user_data_dir="/path/to/profile",
    headless=False
)
# First run: manually log in
# Subsequent runs: already authenticated
```

---

## Rate Limiting Patterns

### Pattern 1: Randomized Delays

**Never use fixed delays** - creates detectable patterns.

```python
import random
import asyncio

async def human_like_delay(min_sec: float = 8.0, max_sec: float = 15.0):
    """Randomized delay to avoid bot detection."""
    delay = random.uniform(min_sec, max_sec)
    await asyncio.sleep(delay)
```

### Pattern 2: Exponential Backoff

When you hit rate limits, back off exponentially.

```python
async def with_backoff(operation, max_retries: int = 5):
    """Execute with exponential backoff on rate limit."""
    for attempt in range(max_retries):
        try:
            return await operation()
        except RateLimitError:
            if attempt == max_retries - 1:
                raise
            wait_time = (2 ** attempt) + random.uniform(0, 1)
            print(f"Rate limited. Waiting {wait_time:.1f}s...")
            await asyncio.sleep(wait_time)
```

### Pattern 3: Session Warmup

Don't start scraping immediately - warm up the session first.

```python
async def warmup_session(page):
    """Make session look natural before scraping."""
    # Visit homepage first
    await page.goto("https://facebook.com")
    await human_like_delay(3, 5)

    # Scroll a bit
    await page.evaluate("window.scrollBy(0, 500)")
    await human_like_delay(2, 4)

    # Maybe click something benign
    # ...
```

---

## Detection Patterns

### Profile Existence Detection (Facebook)

Facebook shows different content for different profile states.

```python
class ProfileStatus(Enum):
    EXISTS = "exists"
    NOT_FOUND = "not_found"
    BLOCKED = "blocked"
    PRIVATE = "private"
    DEACTIVATED = "deactivated"
    UNKNOWN = "unknown"

async def detect_facebook_profile_status(page) -> ProfileStatus:
    """Detect Facebook profile availability."""
    content = await page.content()
    url = page.url

    # Check for redirects to login
    if "login" in url or "checkpoint" in url:
        return ProfileStatus.BLOCKED

    # Check page content for indicators
    not_found_indicators = [
        "This content isn't available",
        "This page isn't available",
        "The link you followed may be broken",
        "Sorry, this content isn't available",
    ]

    for indicator in not_found_indicators:
        if indicator.lower() in content.lower():
            return ProfileStatus.NOT_FOUND

    # Check for profile elements
    profile_selectors = [
        'div[data-pagelet="ProfileTimeline"]',
        'div[data-pagelet="ProfileActions"]',
        'h1[data-testid="profile-name"]',
    ]

    for selector in profile_selectors:
        if await page.query_selector(selector):
            return ProfileStatus.EXISTS

    return ProfileStatus.UNKNOWN
```

---

## Batch Processing Pattern

For processing large lists of profiles safely:

```python
import asyncio
import csv
from dataclasses import dataclass
from datetime import datetime

@dataclass
class ProfileResult:
    url: str
    status: str
    checked_at: datetime
    error: str = None

async def batch_check_profiles(
    urls: list[str],
    output_file: str,
    min_delay: float = 8.0,
    max_delay: float = 15.0,
    checkpoint_interval: int = 50,
):
    """
    Batch check profiles with checkpointing.

    Args:
        urls: List of profile URLs
        output_file: CSV file for results
        min_delay: Minimum delay between checks (seconds)
        max_delay: Maximum delay between checks (seconds)
        checkpoint_interval: Save progress every N profiles
    """
    results = []

    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp("http://localhost:9222")
        context = browser.contexts[0]
        page = await context.new_page()

        for i, url in enumerate(urls):
            try:
                await page.goto(url, wait_until="networkidle")
                status = await detect_profile_status(page)

                results.append(ProfileResult(
                    url=url,
                    status=status.value,
                    checked_at=datetime.now()
                ))

            except Exception as e:
                results.append(ProfileResult(
                    url=url,
                    status="error",
                    checked_at=datetime.now(),
                    error=str(e)
                ))

            # Checkpoint
            if (i + 1) % checkpoint_interval == 0:
                save_results(results, output_file)
                print(f"Checkpoint: {i + 1}/{len(urls)} processed")

            # Rate limiting
            await human_like_delay(min_delay, max_delay)

        # Final save
        save_results(results, output_file)

    return results

def save_results(results: list[ProfileResult], output_file: str):
    """Save results to CSV with append mode."""
    with open(output_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['url', 'status', 'checked_at', 'error'])
        writer.writeheader()
        for r in results:
            writer.writerow({
                'url': r.url,
                'status': r.status,
                'checked_at': r.checked_at.isoformat(),
                'error': r.error or ''
            })
```

---

## Time Estimates

| Profile Count | Rate (safe) | Total Time |
|---------------|-------------|------------|
| 100 | 5/min | ~20 min |
| 500 | 5/min | ~100 min (~1.7 hours) |
| 1,000 | 5/min | ~200 min (~3.3 hours) |
| 5,000 | 5/min | ~1,000 min (~16.7 hours) |

**Recommendation**: Run overnight for large batches.

---

## Warning Signs (Stop Immediately)

If you encounter ANY of these, **stop scraping**:

1. **CAPTCHA challenges** - Account flagged
2. **Unexpected logouts** - Session invalidated
3. **Different content than expected** - Blocked or shadowbanned
4. **"Something went wrong" errors** - Rate limited
5. **Empty responses** - IP blocked

**Recovery**:
1. Stop all scraping
2. Wait 24-48 hours
3. Reduce rate significantly
4. Consider using different account/IP

---

## WSL2 + Windows Integration

Special considerations for WSL2 development:

### Chrome Location
```bash
# Windows Chrome path (accessed from WSL)
"/mnt/c/Program Files/Google/Chrome/Application/chrome.exe"

# Better: Launch via PowerShell
powershell.exe -Command 'Start-Process "C:\Program Files\Google\Chrome\Application\chrome.exe" ...'
```

### Port Access
```bash
# localhost in WSL2 accesses Windows localhost
curl http://localhost:9222/json/version  # Works!
```

### Separate Profile (Don't Kill Main Chrome)
```bash
# Use --user-data-dir for separate profile
--user-data-dir=$env:TEMP\chrome-debug-profile
```

---

## File Organization

```
.claude/skills/social-media-scraping/
├── SKILL.md              # This file (entry point)
├── RATE-LIMITS.md        # Platform-specific limits (detailed)
├── DETECTION.md          # Profile detection patterns
└── examples/
    ├── facebook_checker.py  # Facebook profile validator
    └── batch_processor.py   # Generic batch processing
```

---

## Integration with Other Skills

| Scenario | Use With |
|----------|----------|
| Writing results to Sheets | [google-sheets](../google-sheets/SKILL.md) |
| Managing credentials | [python-env](../python-env/SKILL.md) |
| Running as scheduled job | [deployment](../deployment/SKILL.md) |

---

## Legal Considerations

**Know before you scrape**:

1. **Terms of Service**: Most platforms prohibit scraping
2. **CFAA**: US Computer Fraud and Abuse Act applies
3. **GDPR**: Scraping EU user data has privacy implications
4. **hiQ v. LinkedIn (2022)**: Public data scraping generally legal, but platforms can still block

**Best practices**:
- Only scrape public data
- Don't circumvent security measures aggressively
- Don't sell scraped data commercially
- Respect rate limits
- Use for legitimate purposes (lead validation, dead link checking)

---

## References

- [PhantomBuster Rate Limits](https://support.phantombuster.com/hc/en-us/articles/360017014479)
- [Playwright CDP Connection](https://playwright.dev/python/docs/api/class-browsertype#browser-type-connect-over-cdp)
- [Web Scraping Rate Limit Guide](https://scrape.do/blog/web-scraping-rate-limit/)
- Session: Facebook Profile Checker (SS-71, 2026-01-31)
