# Platform Rate Limits Reference

**Last Updated**: 2026-01-31
**Source**: Community research, automation tool documentation, session experience

---

## Facebook

### Profile Scraping

| Approach | Rate | Risk | Source |
|----------|------|------|--------|
| **Ultra-safe** | 5/hour | Minimal | PhantomBuster |
| **Safe** | 1/minute | Low | General guidance |
| **Moderate** | 2-3/minute | Low-Medium | Session testing |
| **Current impl** | 8-9/minute | Medium | Session testing |
| **Aggressive** | 10+/minute | High (account flag) | Not recommended |

### Other Facebook Actions (PhantomBuster Data)

| Action | Hourly Limit | Daily Limit | Notes |
|--------|--------------|-------------|-------|
| Profile scraping | 5 | ~40 | Most restrictive |
| Liking posts | 5 | 35 | Includes reactions |
| Friend requests (send) | N/A | 499 | Can trigger captcha |
| Friend requests (accept) | N/A | 20 | Lower than sending |
| Group joins | N/A | 25 | Per account |
| Group invites | N/A | 50 | Per group |
| Page invites | N/A | 200 | Total, not daily |
| Messages | N/A | ~150 | Start with 50 for warmup |

### Facebook Detection Triggers

1. **Timing patterns**: Fixed delays between requests
2. **Volume spikes**: Many requests in short burst
3. **Sequential access**: Profile IDs in order
4. **IP reputation**: Known datacenter IPs
5. **Behavioral analysis**: No scrolling, no hover events
6. **Session anomalies**: Accessing profiles without prior activity

---

## LinkedIn

### Standard Limits

| Action | Daily Limit | Weekly Limit | Notes |
|--------|-------------|--------------|-------|
| Profile views | 80-100 | N/A | Triggers "who viewed you" |
| Connection requests | N/A | 100 | Spreads across week |
| Messages (InMail) | 100-150 | N/A | Higher with Premium |
| Search results | 300 | N/A | Basic accounts |
| Search results (Sales Nav) | 2,500 | N/A | Enterprise tier |
| Endorsements | 20-25 | N/A | Per skill |
| Group joins | N/A | 50 | Per week |

### LinkedIn-Specific Behaviors

LinkedIn is more aggressive than Facebook in detecting automation:
- **Headless browser detection**: Detect Playwright/Puppeteer
- **Session fingerprinting**: Browser characteristics
- **Behavioral patterns**: Mouse movement, scroll patterns
- **Account warmup required**: New accounts flagged immediately

### LinkedIn Detection Triggers

1. **New account + high activity**: Red flag immediately
2. **No profile completion**: Looks like bot
3. **Headless browser markers**: Can be detected
4. **Rapid connection requests**: Triggers manual review
5. **Viewing many profiles from search**: Sales Navigator upsell trigger

---

## Instagram

### Standard Limits

| Action | Hourly Limit | Daily Limit | Notes |
|--------|--------------|-------------|-------|
| Profile views | N/A | ~200 | Approximate |
| Follows | 30-60 | 150-200 | New accounts: lower |
| Unfollows | 30-60 | 150-200 | Similar to follows |
| Likes | 100-150 | 500 | Can go higher carefully |
| Comments | 180 | N/A | Per hour |
| DMs | N/A | 50-100 | Highly monitored |
| Stories viewed | N/A | 200+ | Less restrictive |

### Instagram-Specific Notes

Instagram (owned by Meta) shares detection infrastructure with Facebook:
- **Shadow banning**: Actions appear to work but don't
- **Action blocks**: Temporary blocks (hours to weeks)
- **Account suspension**: Repeated violations
- **Phone verification**: Required to unblock

---

## Twitter/X

### Standard Limits

| Action | Daily Limit | Notes |
|--------|-------------|-------|
| Tweets | 2,400 | Per 24 hours |
| Follows | 400 | Per day |
| DMs | 500 | Per day |
| Likes | ~500 | Unofficial |
| Profile views | Unknown | Less restrictive |

### Twitter-Specific Notes

- API more accessible than other platforms
- Rate limits well-documented (API)
- Web scraping increasingly restricted post-2023 changes

---

## TikTok

### Standard Limits (Approximate)

| Action | Daily Limit | Notes |
|--------|-------------|-------|
| Profile views | Unknown | Less documented |
| Follows | 140-200 | Per day |
| Likes | 50/hour | 500/day |
| Comments | 50/hour | Content filtered |

### TikTok-Specific Notes

- Aggressive anti-bot measures
- Requires app-like behavior
- Web scraping difficult
- Regional variations in limits

---

## General Guidelines

### Conservative Approach (Recommended)

```
Rate = Platform_Safe_Limit × 0.5
Delay = Random(10s, 20s)
Daily_Cap = Hourly_Safe × 4  # Don't max out
```

### Warmup Period

New accounts or new sessions need warmup:

| Day | Activity Level |
|-----|----------------|
| 1-3 | 10% of limits |
| 4-7 | 25% of limits |
| 8-14 | 50% of limits |
| 15+ | 75% of limits (never 100%) |

### Time of Day Patterns

Appear more human by respecting time patterns:

| Time | Activity Level |
|------|----------------|
| 00:00-06:00 | None (sleeping) |
| 06:00-09:00 | Low (waking up) |
| 09:00-12:00 | Medium (morning) |
| 12:00-14:00 | Low (lunch) |
| 14:00-18:00 | Medium (afternoon) |
| 18:00-22:00 | High (evening browsing) |
| 22:00-00:00 | Low (winding down) |

---

## Recovery After Rate Limiting

| Severity | Wait Time | Strategy |
|----------|-----------|----------|
| Soft limit (429 error) | 1-5 minutes | Exponential backoff |
| Temporary block | 24-48 hours | Complete stop |
| Action block | 3-7 days | Different activity type |
| Account flag | 2-4 weeks | Minimal activity, manual use |
| Permanent ban | N/A | New account required |

---

## Monitoring Indicators

Watch for these to detect rate limiting BEFORE hard block:

1. **Response time increase**: Server throttling
2. **CAPTCHA appearance**: First warning
3. **Partial data**: Platform limiting response
4. **Logout**: Session invalidated
5. **Different UI**: A/B testing for bots
6. **Empty responses**: Shadowban or block

---

## Sources

- [PhantomBuster Rate Limits](https://support.phantombuster.com/hc/en-us/articles/360017014479-Automation-Rate-Limits-by-Platform-and-Popular-Phantom-with-daily-limits)
- [Web Scraping Rate Limit Guide](https://scrape.do/blog/web-scraping-rate-limit/)
- [How to Scrape Facebook Ethically](https://webscraping.blog/how-to-scrape-facebook/)
- [Apify Facebook Scraping](https://blog.apify.com/scrape-facebook-python/)
- Session experience: SS-71 Facebook Profile Checker (2026-01-31)
