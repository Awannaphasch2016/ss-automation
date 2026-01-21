# LinkedIn Inbox Automation - Storage Decision

**Decision Date**: 2026-01-19
**Status**: Decided
**Decision**: SQLite for MVP, migrate to PostgreSQL for production

---

## Context

Per spec Section 7 (Open Question):
> "Storage: Postgres vs lightweight DB?"

The LinkedIn inbox automation requires persistent storage for:
- **Threads**: Conversation state tracking
- **Messages**: Full message history
- **Drafts**: AI-generated replies with review status
- **Leads**: Lead data with deduplication
- **Audit Logs**: Every outbound message (compliance requirement per spec Section 10.10)
- **Client Configs**: Per-client configuration (could be JSON files)

### Data Volume Estimates

**MVP (7-14 days)**:
- 1-3 clients
- ~50-100 conversations/day across all clients
- ~3-5 messages/conversation
- ~3-5 drafts/message
- Total: ~15,000 records/month (threads + messages + drafts + audit logs)

**Production (6 months)**:
- 10-20 clients
- ~500-1000 conversations/day across all clients
- Total: ~450,000 records/month

---

## Decision

### Phase 1 (MVP): SQLite

**Rationale**:
1. **Zero operational overhead**: No database server to deploy/manage
2. **Fast development**: Simple setup, embedded in Python
3. **ACID compliance**: Full transaction support
4. **Sufficient for MVP scale**: Handles 15K records/month easily
5. **Easy testing**: In-memory mode for unit tests
6. **File-based**: Easy backup (just copy .db file)

**Limitations**:
- Single-writer (acceptable for MVP with low concurrency)
- No horizontal scaling (not needed for MVP)
- Manual migration to Postgres required later

### Phase 2 (Production): PostgreSQL

**Rationale**:
1. **Multi-writer**: Supports concurrent writes from multiple workers
2. **Horizontal scaling**: Can add read replicas for reporting
3. **Rich querying**: Better support for complex analytics
4. **Industry standard**: Well-understood operational patterns
5. **Cloud-native**: Managed services available (RDS, Cloud SQL, etc.)

**Migration path**:
- Use SQLAlchemy ORM for both (abstraction layer)
- Test migration with synthetic data
- Run parallel writes during migration for validation
- Cutover during low-traffic window

---

## Implementation Plan

### MVP (Days 1-14)

```python
# SQLite with SQLAlchemy
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Development: In-memory
engine = create_engine("sqlite:///:memory:")

# MVP: File-based
engine = create_engine("sqlite:///linkedin_automation.db")

# Same ORM models work for both SQLite and Postgres
```

**Storage locations**:
- Development: `:memory:` (ephemeral, for testing)
- MVP: `./data/linkedin_automation.db` (file-based)
- Production: PostgreSQL connection string from env var

### Post-MVP (Production)

```python
# PostgreSQL with SQLAlchemy (same ORM models!)
from sqlalchemy import create_engine

# Connection string from environment
DATABASE_URL = os.environ.get("DATABASE_URL")  # postgres://...
engine = create_engine(DATABASE_URL)
```

---

## Schema Design

Using SQLAlchemy ORM models that work for both SQLite and Postgres:

```python
# src/linkedin/models.py
from sqlalchemy import Column, String, Integer, DateTime, Boolean, JSON, Float, Enum
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class ThreadORM(Base):
    __tablename__ = "threads"

    id = Column(String, primary_key=True)
    unipile_account_id = Column(String, nullable=False, index=True)
    client_id = Column(String, nullable=False, index=True)
    lead_linkedin_url = Column(String, nullable=False, index=True)
    # ... (rest of fields from Thread Pydantic model)

class MessageORM(Base):
    __tablename__ = "messages"

    id = Column(String, primary_key=True)
    thread_id = Column(String, nullable=False, index=True)
    # ... (rest of fields)

class DraftORM(Base):
    __tablename__ = "drafts"

    id = Column(String, primary_key=True)
    thread_id = Column(String, nullable=False, index=True)
    # ... (rest of fields)

class LeadORM(Base):
    __tablename__ = "leads"

    id = Column(String, primary_key=True)
    linkedin_url = Column(String, nullable=False, unique=True)  # Deduplication key
    company = Column(String, index=True)  # Deduplication key
    # ... (rest of fields)

class AuditLogORM(Base):
    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True)
    sent_at = Column(DateTime, nullable=False, index=True)
    # ... (rest of fields per spec Section 10.10)
```

---

## Key Indexes

**Critical for performance**:
```sql
-- Thread lookups by account/client
CREATE INDEX idx_threads_unipile_account ON threads(unipile_account_id);
CREATE INDEX idx_threads_client ON threads(client_id);
CREATE INDEX idx_threads_lead_url ON threads(lead_linkedin_url);

-- Message lookups by thread
CREATE INDEX idx_messages_thread ON messages(thread_id);
CREATE INDEX idx_messages_timestamp ON messages(timestamp);

-- Draft lookups by thread
CREATE INDEX idx_drafts_thread ON drafts(thread_id);
CREATE INDEX idx_drafts_reviewed ON drafts(reviewed, approved);

-- Lead deduplication
CREATE UNIQUE INDEX idx_leads_linkedin_url ON leads(linkedin_url);
CREATE INDEX idx_leads_company ON leads(company);

-- Audit log queries (compliance)
CREATE INDEX idx_audit_sent_at ON audit_logs(sent_at);
CREATE INDEX idx_audit_client ON audit_logs(client_id);
CREATE INDEX idx_audit_account ON audit_logs(unipile_account_id);
```

---

## Migration Strategy

### Step 1: Develop with SQLite (MVP)

- Use SQLAlchemy ORM
- Write integration tests against SQLite
- Validate business logic

### Step 2: Test with Postgres (Pre-Production)

- Spin up Postgres instance (local or cloud)
- Run same tests against Postgres
- Verify no behavioral differences
- Load test with synthetic data

### Step 3: Migrate to Postgres (Production)

**Pre-migration**:
1. Export SQLite data to JSON
2. Create Postgres database
3. Run Alembic migrations to create schema
4. Import JSON data to Postgres
5. Validate data integrity

**Cutover**:
1. Stop automation (maintenance window)
2. Final SQLite export
3. Import to Postgres
4. Update `DATABASE_URL` environment variable
5. Restart automation
6. Monitor for errors

**Rollback plan**:
- Keep SQLite backup for 7 days
- Can revert `DATABASE_URL` if issues detected

---

## Client Config Storage

**Separate decision**: Client configs stored as JSON files, not in database.

**Rationale**:
- Per spec Section 6: Need hot-reload capability
- Configs are small, read-heavy
- Version control friendly (Git)
- Easy to edit without database access

**Location**: `./config/linkedin/clients/*.json`

---

## Backup Strategy

### SQLite (MVP)

```bash
# Simple file backup
cp linkedin_automation.db linkedin_automation_backup_$(date +%Y%m%d).db

# Automated daily backups
0 2 * * * /path/to/backup_sqlite.sh
```

### PostgreSQL (Production)

```bash
# pg_dump backups
pg_dump -Fc linkedin_automation > backup_$(date +%Y%m%d).dump

# Point-in-time recovery (cloud providers)
# RDS automated backups with 7-day retention
```

---

## Performance Considerations

### SQLite Limitations

**Write concurrency**: Single writer only
- Acceptable for MVP (low message volume)
- Queue write operations if needed
- Read operations can be concurrent

**Database size**: SQLite handles multi-GB databases well
- 450K records/month ≈ 100MB/month
- Can run for 6+ months before migration needed

### PostgreSQL Benefits

**Concurrent writes**: Multiple workers can write simultaneously
- Important for production scale (1000+ conversations/day)
- Enables horizontal scaling with multiple automation workers

**Connection pooling**: Efficient resource usage
```python
from sqlalchemy.pool import QueuePool

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=10,
    max_overflow=20
)
```

---

## Decision Summary

| Aspect | SQLite (MVP) | PostgreSQL (Production) |
|--------|--------------|-------------------------|
| **Setup** | Zero config | Requires server |
| **Scale** | <100 conversations/day | 1000+ conversations/day |
| **Concurrency** | Single writer | Multi-writer |
| **Hosting** | File-based | Cloud-managed service |
| **Cost** | Free | ~$20-50/month (RDS) |
| **Migration** | None | From SQLite (one-time) |
| **When** | Days 1-90 | Day 90+ |

---

## Next Steps

1. ✅ **Decided**: Use SQLite for MVP, PostgreSQL for production
2. **Implement**: Create SQLAlchemy ORM models (task-20260119-001)
3. **Test**: Write integration tests against SQLite
4. **Document**: Migration procedure for SQLite → Postgres
5. **Monitor**: Track database size and query performance
6. **Plan**: Schedule Postgres migration when approaching 100 conversations/day

---

## References

- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [SQLite When to Use](https://www.sqlite.org/whentouse.html)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- Spec Section 7: Open Questions
- Spec Section 10.10: Audit Logging Requirements
