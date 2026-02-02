---
name: batch-processing-pipeline
description: Patterns for robust batch data processing with Google Sheets, rate limiting, LLM APIs, and multi-tier orchestration

# Agent Kernel Protocol (Principle #29)
domain: batch_data_processing
tuple_binding:
  slot: Aspects
  effect: methodology
local_check: "Multi-tier processing pipeline with checkpointing, batch records processed with rate limiting, API calls succeed with retry, progress tracked in data source"
entities:
  - batch_job
  - processing_tier
  - data_record
  - api_client
  - checkpoint
  - rate_limiter
relations:
  - tier_processes_records
  - record_has_status
  - job_checkpoints_progress
  - client_respects_rate_limits
  - api_retries_with_backoff
  - batch_writes_with_retry
---

# Batch Processing Pipeline

**Focus**: Robust patterns for processing large datasets through multi-stage pipelines with external API dependencies

**Source**: SS-85 Lead Enrichment & Qualification System (2026-02-01)

---

## When to Use This Skill

Use batch-processing-pipeline when:
- Processing hundreds/thousands of records through multiple stages
- Integrating Google Sheets as data source/sink
- Calling external APIs (LLM, search, scraping) with rate limits
- Orchestrating multi-tier processing (T1 → T2 → T3 → Scoring)
- Need checkpointing for long-running batch jobs

**DO NOT use for:**
- Simple one-off data transformations
- Real-time streaming data
- Sub-second latency requirements

---

## Core Anti-Patterns (Lessons Learned)

### Anti-Pattern 1: Sheet Name Doubling Bug

**Symptom**: `APIError: Unable to parse range: 'Tabellenblatt1'!'Tabellenblatt1'!AK780`

**Root Cause**: Using `worksheet.title` in A1 notation when the sheet is already the context.

```python
# ❌ BAD: Sheet name gets doubled
cell = f"'{worksheet.title}'!A{row}"  # Results in 'Sheet1'!'Sheet1'!A1

# ✅ GOOD: Use simple cell reference
cell = gspread.utils.rowcol_to_a1(row, column)  # Returns "A1" format
```

**Best Practice**: Always use `gspread.utils.rowcol_to_a1()` for cell references, never construct A1 notation manually with sheet names.

### Anti-Pattern 2: Column Assumption Without Validation

**Symptom**: `KeyError: 'Full Name'` when column is actually `Username`

**Root Cause**: Assuming column names without reading schema first.

```python
# ❌ BAD: Assume column name exists
name = record.get("Full Name", "")

# ✅ GOOD: Validate columns at startup
def validate_required_columns(headers: list[str], required: list[str]):
    """Fail fast if required columns missing."""
    missing = [col for col in required if col not in headers]
    if missing:
        raise ValueError(f"Missing required columns: {missing}\nAvailable: {headers}")
```

**Best Practice** (Principle #1 - Defensive Programming): Validate column schema at startup, not on first use. Log available columns when processing starts.

### Anti-Pattern 3: Fixed Retry Delays

**Symptom**: Either too aggressive (hit limits repeatedly) or too conservative (wastes time).

```python
# ❌ BAD: Fixed delay
time.sleep(60)  # Too long for transient errors

# ❌ BAD: Same delay on every retry
for attempt in range(3):
    try:
        result = api_call()
    except RateLimitError:
        time.sleep(30)  # Same delay every time

# ✅ GOOD: Exponential backoff with jitter
import random

for attempt in range(max_retries):
    try:
        result = api_call()
        break
    except RateLimitError:
        base_delay = 30 * (2 ** attempt)  # 30s, 60s, 120s
        jitter = random.uniform(0, base_delay * 0.1)
        wait_time = base_delay + jitter
        logger.warning(f"Rate limit hit, waiting {wait_time:.0f}s (attempt {attempt + 1}/{max_retries})")
        time.sleep(wait_time)
```

### Anti-Pattern 4: Silent LLM Timeout Failures

**Symptom**: Batch job appears stuck; LLM calls hang at 30s then fail silently.

```python
# ❌ BAD: Default timeout, no logging
response = requests.post(llm_url, json=payload)

# ✅ GOOD: Explicit timeout, logged failure, graceful degradation
try:
    response = requests.post(
        llm_url,
        json=payload,
        timeout=30,  # Explicit
    )
except requests.Timeout:
    logger.error(f"LLM API timeout after 30s for: {context[:50]}")
    # Return graceful fallback, don't crash batch
    return ClassificationResult(
        category=BusinessCategory.UNCLEAR,
        confidence=0.0,
        is_agency=False,
        reasoning="LLM timeout - manual review needed"
    )
```

---

## Core Patterns

### Pattern 1: Multi-Tier Processing Architecture

**Problem**: Different data quality tiers require different processing strategies.

**Solution**: Define tiers by data quality, process each with specialized pipeline.

```python
# Tier classification by data quality
class DataTier(Enum):
    TIER_1 = "high_quality"    # Has company name + bio → Direct search
    TIER_2 = "medium_quality"  # Has bio but ambiguous → AI classification
    TIER_3 = "low_quality"     # Name only → Multi-query search

# Each tier has its own processor
processors = {
    DataTier.TIER_1: Tier1Processor(),  # Google + Impressum
    DataTier.TIER_2: Tier2Processor(),  # Website + LLM
    DataTier.TIER_3: Tier3Processor(),  # Multi-query search
}

# Classification happens first, then processing
for record in records:
    tier = classify_tier(record)
    result = processors[tier].process(record)
```

**Key Insight**: Lower tier = less data = more API calls = higher cost per lead. Process T1 first, T3 last.

### Pattern 2: Multi-Query Search Strategy

**Problem**: Name-only leads (Tier 3) don't match with single query.

**Solution**: Try multiple query variations until match found.

```python
SEARCH_SUFFIXES = [
    "",                    # Just the name
    " marketing",          # Common industry terms
    " agentur",            # Domain-specific (German: agency)
    " gründer",            # Founder
    " geschäftsführer",    # Managing director
    " ceo",
    " unternehmer",        # Entrepreneur
]

def multi_query_search(name: str, search_client) -> tuple[SearchResult, str, int]:
    """Try multiple queries until website found."""
    for idx, suffix in enumerate(SEARCH_SUFFIXES):
        query = f'"{name}"{suffix}'
        result = search_client.search(query)
        if result.website_url:
            return result, query, idx + 1
    return None, "", len(SEARCH_SUFFIXES)
```

**Metrics to track**: Queries tried per lead, query that found match, overall match rate per suffix.

### Pattern 3: Column Discovery and Mapping

**Problem**: Spreadsheet columns vary by context; assumptions break processing.

**Solution**: Dynamic column discovery with validation.

```python
def discover_column_mapping(worksheet) -> dict[str, int]:
    """
    Discover column indices dynamically.
    Returns: {"Column Name": 1-based-index}
    """
    headers = worksheet.row_values(1)
    mapping = {h: idx + 1 for idx, h in enumerate(headers) if h}

    logger.info(f"Discovered {len(mapping)} columns: {list(mapping.keys())}")
    return mapping

def find_or_create_output_columns(
    worksheet,
    required_columns: list[str],
    column_map: dict[str, int]
) -> dict[str, int]:
    """Ensure output columns exist, create if missing."""
    headers = worksheet.row_values(1)
    missing = [col for col in required_columns if col not in column_map]

    if missing:
        # Add missing columns at end
        next_col = len(headers) + 1
        updates = []
        for col_name in missing:
            cell = gspread.utils.rowcol_to_a1(1, next_col)
            updates.append({"range": cell, "values": [[col_name]]})
            column_map[col_name] = next_col
            next_col += 1

        worksheet.batch_update(updates)
        logger.info(f"Created columns: {missing}")

    return column_map
```

### Pattern 4: Batch Write with Retry

**Problem**: Google Sheets API has 100 requests/100 seconds quota, 429 errors common.

**Solution**: Batch updates with exponential backoff.

```python
def batch_write_with_retry(
    worksheet,
    cell_updates: list[dict],
    max_retries: int = 3
) -> bool:
    """
    Write batch updates with exponential backoff.

    Args:
        worksheet: gspread worksheet
        cell_updates: List of {"range": "A1", "values": [[...]]}
        max_retries: Maximum retry attempts

    Returns:
        True if successful, raises on permanent failure
    """
    for attempt in range(max_retries):
        try:
            worksheet.batch_update(cell_updates)
            return True
        except gspread.exceptions.APIError as e:
            if "429" in str(e) or "RATE_LIMIT" in str(e):
                if attempt < max_retries - 1:
                    wait_time = 30 * (2 ** attempt)  # 30s, 60s, 120s
                    logger.warning(f"Rate limit, waiting {wait_time}s (attempt {attempt + 1})")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Rate limit persists after {max_retries} attempts")
                    raise
            else:
                # Non-rate-limit error, fail fast
                raise

    return False
```

### Pattern 5: Progress Checkpointing

**Problem**: Long batch jobs (hours) need to survive interruptions.

**Solution**: Track progress in the data itself (status columns).

```python
# Status-based checkpointing (data is the checkpoint)
STATUS_COLUMN = "Processing Status"
VALID_STATUSES = ["pending", "done", "error", "no_match"]

def get_unprocessed_records(worksheet, status_col_idx: int):
    """Get records that haven't been processed yet."""
    all_records = worksheet.get_all_records()
    return [
        (idx + 2, record)  # +2 for header + 0-indexing
        for idx, record in enumerate(all_records)
        if record.get(STATUS_COLUMN) not in ("done", "error", "no_match")
    ]

def mark_processed(worksheet, row: int, status: str, column_map: dict):
    """Mark record as processed (checkpoint)."""
    cell = gspread.utils.rowcol_to_a1(row, column_map[STATUS_COLUMN])
    worksheet.update(cell, status)
```

**Key Insight**: The spreadsheet IS the checkpoint. On restart, just skip rows where status != pending.

### Pattern 6: Background Execution with Monitoring

**Problem**: Long batch jobs block terminal; need progress visibility.

**Solution**: nohup + log file + periodic tail.

```bash
# Start background job with logging
nohup doppler run -- python -m src.leads.tier3_processor > /tmp/tier3.log 2>&1 &
echo $! > /tmp/tier3.pid

# Check progress
tail -20 /tmp/tier3.log

# Check if still running
ps aux | grep tier3_processor | grep -v grep
```

```python
# In processor: Log at milestones
if idx % 50 == 0:
    pct = (idx / total) * 100
    logger.info(f"Progress: {idx}/{total} ({pct:.1f}%)")
```

---

## Scoring Pattern

**Problem**: Need to consolidate data from multiple tiers and calculate unified score.

**Solution**: Priority-based field consolidation + weighted scoring.

```python
@dataclass
class ScoreComponents:
    company_data: int = 0       # Max 25
    online_presence: int = 0    # Max 25
    contact_quality: int = 0    # Max 30
    revenue_indicators: int = 0 # Max 20

    @property
    def total(self) -> int:
        return sum([
            self.company_data,
            self.online_presence,
            self.contact_quality,
            self.revenue_indicators
        ])

def consolidate_from_tiers(record: dict) -> dict:
    """
    Consolidate data from T1/T2/T3 columns.
    Priority: T1 > T2 > T3 (higher tier = better data)
    """
    def first_non_empty(*values):
        for v in values:
            if v and str(v).strip():
                return v
        return ""

    return {
        "website": first_non_empty(
            record.get("Website URL"),      # T1
            record.get("T2 Website URL"),   # T2
            record.get("T3 Website URL"),   # T3
        ),
        "email": first_non_empty(
            record.get("Email"),
            record.get("T2 Email"),
            record.get("T3 Email"),
        ),
        # ... etc
    }
```

---

## Verification Levels

**Problem**: Need to communicate data quality to downstream systems.

**Solution**: Verification level based on what data points exist.

```python
class VerificationLevel(str, Enum):
    HIGH = "HIGH"      # Phone + Email + Website + Impressum
    MEDIUM = "MEDIUM"  # Email + Website
    LOW = "LOW"        # Only Facebook profile

def calculate_verification_level(record: dict) -> VerificationLevel:
    has_phone = bool(record.get("phone"))
    has_email = bool(record.get("email"))
    has_website = bool(record.get("website"))
    has_impressum = bool(record.get("impressum_url"))

    if has_phone and has_email and has_website and has_impressum:
        return VerificationLevel.HIGH
    elif has_email and has_website:
        return VerificationLevel.MEDIUM
    else:
        return VerificationLevel.LOW
```

---

## Statistics Tracking

**Problem**: Need visibility into pipeline performance.

**Solution**: Track key metrics throughout processing.

```python
stats = {
    "total": 0,
    "success": 0,
    "error": 0,
    "no_match": 0,
    "total_queries": 0,
    "by_category": defaultdict(int),
}

# Update during processing
stats["total"] += 1
if result.success:
    stats["success"] += 1
    stats["by_category"][result.category] += 1
elif result.error:
    stats["error"] += 1
else:
    stats["no_match"] += 1

# Log summary at end
logger.info("=" * 60)
logger.info("PROCESSING COMPLETE")
logger.info(f"Total: {stats['total']}")
logger.info(f"Success: {stats['success']} ({stats['success']/stats['total']*100:.1f}%)")
logger.info(f"Error: {stats['error']} ({stats['error']/stats['total']*100:.1f}%)")
logger.info(f"No Match: {stats['no_match']} ({stats['no_match']/stats['total']*100:.1f}%)")
```

---

## LLM Integration Pattern

**Problem**: LLM API calls are slow, expensive, and can timeout.

**Solution**: Explicit timeouts, graceful degradation, structured prompts.

```python
def classify_with_llm(
    bio: str,
    website_content: str,
    timeout: int = 30,
) -> ClassificationResult:
    """
    Classify lead using LLM with graceful fallback.
    """
    prompt = f"""Classify this business into one category:
    - AGENCY: Marketing/advertising agency
    - COACH_CONSULTANT: Business coach or consultant
    - SAAS_SOFTWARE: Software company
    - ECOMMERCE: Online store
    - OTHER_SERVICE: Other service business
    - UNCLEAR: Cannot determine

    Bio: {bio}
    Website signals: {website_content}

    Return JSON: {{"category": "...", "confidence": 0.0-1.0, "reasoning": "..."}}
    """

    try:
        response = requests.post(
            LLM_API_URL,
            json={"prompt": prompt, "model": "claude-3-sonnet"},
            timeout=timeout,
            headers={"Authorization": f"Bearer {API_KEY}"}
        )
        response.raise_for_status()
        return parse_classification(response.json())

    except requests.Timeout:
        logger.error("LLM timeout after {timeout}s")
        return ClassificationResult(category="UNCLEAR", confidence=0.0)

    except Exception as e:
        logger.error(f"LLM error: {e}")
        return ClassificationResult(category="UNCLEAR", confidence=0.0)
```

---

## File Organization

```
.claude/skills/batch-processing-pipeline/
├── SKILL.md              # This file (entry point)
├── PATTERNS.md           # Detailed pattern implementations
├── ANTI-PATTERNS.md      # What NOT to do
└── examples/
    ├── tier_processor.py    # Template for tier processor
    └── scoring_processor.py # Template for scoring stage
```

---

## Integration with Other Skills

| Scenario | Use With |
|----------|----------|
| Google Sheets operations | [google-sheets](../google-sheets/SKILL.md) |
| Rate limiting strategies | [social-media-scraping](../social-media-scraping/SKILL.md) |
| Error investigation | [error-investigation](../error-investigation/SKILL.md) |

---

## Session Origins

Distilled from SS-85 Lead Enrichment & Qualification System:
- SS-86: Tier Classification (1,288 leads)
- SS-87: Tier 1 Processing (Google + Impressum)
- SS-88: Tier 2 AI Classification
- SS-89: Tier 3 Multi-Query Search
- SS-90: Scoring & Final Output

**Key errors encountered and fixed**:
1. Sheet name doubling in A1 notation
2. Column name assumption without validation
3. Fixed retry delays instead of exponential backoff
4. LLM timeout handling
5. Rate limit handling for parallel writes
