# LinkedIn Inbox Automation - MVP Plan

## Executive Summary

**Objective**: Launch MVP of LinkedIn inbox automation with AI reply drafting, lead classification, and CRM sync.

**Timeline**: 7-14 days from implementation start

**Success Criteria**:
- Process 100+ LinkedIn messages through automation
- Achieve <5% false escalation rate
- Zero LinkedIn account restrictions
- 90%+ user satisfaction with draft quality

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        LinkedIn Automation MVP                   │
└─────────────────────────────────────────────────────────────────┘

┌──────────────┐         ┌──────────────────────────────────┐
│   LinkedIn   │         │          Unipile API             │
│   Messages   │────────▶│   (Unified Messaging Platform)   │
└──────────────┘         └──────────┬───────────────────────┘
                                    │
                                    │ Webhook
                                    ▼
                         ┌──────────────────────┐
                         │        n8n           │
                         │   (Orchestration)    │
                         └──────────┬───────────┘
                                    │
                                    │ POST /linkedin/message
                                    ▼
┌────────────────────────────────────────────────────────────────┐
│                    FastAPI Backend (Python)                     │
├────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────────┐      ┌──────────────────┐                │
│  │ Intent Classify │─────▶│ Draft Generator  │                │
│  │  (Claude API)   │      │  (Claude API)    │                │
│  └─────────────────┘      └──────────┬───────┘                │
│                                       │                         │
│  ┌─────────────────────────────────┐ │                         │
│  │      Safety Stack (P0)          │ │                         │
│  ├─────────────────────────────────┤ │                         │
│  │ • Response Delays (2-30min)     │ │                         │
│  │ • Rate Limits (daily/hourly)    │ │                         │
│  │ • Message Guards (max 2-3)      │ │                         │
│  │ • Kill Switch (global/account)  │ │                         │
│  └─────────────────────────────────┘ │                         │
│                                       │                         │
│                                       ▼                         │
│                           ┌───────────────────┐                │
│                           │  Review System    │                │
│                           │  (Slack + Audit)  │                │
│                           └────────┬──────────┘                │
│                                    │                            │
│                                    ▼                            │
│                        ┌──────────────────────┐                │
│                        │  Lead Classifier     │                │
│                        │  (Hot/Warm/Cold)     │                │
│                        └──────────┬───────────┘                │
│                                   │                             │
│                                   ▼                             │
│                        ┌──────────────────────┐                │
│                        │    CRM Sync          │                │
│                        │  (HubSpot/Sheets)    │                │
│                        └──────────────────────┘                │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │         Database (SQLite → PostgreSQL)                    │ │
│  │  • Threads, Messages, Drafts                             │ │
│  │  • Leads, Audit Logs                                     │ │
│  └──────────────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────┐
                    │   External Integrations   │
                    ├───────────────────────────┤
                    │ • HubSpot CRM             │
                    │ • Google Sheets (fallback)│
                    │ • Slack (review UI)       │
                    └───────────────────────────┘
```

---

## Implementation Phases

### Phase 1: Foundation (Days 1-3) ✅ COMPLETED

**Status**: 100% Complete

**Deliverables**:
- [x] Data models (schemas.py) - 457 lines
- [x] Database ORM (models.py) - 243 lines
- [x] Event system (events.py) - 335 lines
- [x] Config loader (config_loader.py) - 141 lines
- [x] Storage decision (SQLite for MVP)
- [x] Unipile client integration (reused existing)

**Files Created**:
- `src/linkedin/schemas.py`
- `src/linkedin/models.py`
- `src/linkedin/events.py`
- `src/linkedin/config_loader.py`
- `docs/linkedin/STORAGE_DECISION.md`

---

### Phase 2: Core Logic (Days 4-6) ✅ COMPLETED

**Status**: 100% Complete

**Deliverables**:
- [x] Intent classifier (intent_classifier.py)
- [x] Draft generator (draft_generator.py)
- [x] Lead classifier (lead_classifier.py)
- [x] REST API (api.py) with 6 endpoints
- [x] OpenRouter/Claude API integration

**API Endpoints**:
1. `POST /linkedin/message` - Process inbound message
2. `POST /lead/classify` - Classify lead
3. `GET /health` - Health check
4. `POST /config/reload` - Reload configs
5. `POST /kill-switch` - Emergency stop
6. `POST /voice/command` - Voice command (placeholder)

**Files Created**:
- `src/linkedin/intent_classifier.py` - 185 lines
- `src/linkedin/draft_generator.py` - 207 lines
- `src/linkedin/lead_classifier.py` - 170 lines
- `src/linkedin/api.py` - 322 lines

---

### Phase 3: Safety Features (Days 7-9) ✅ COMPLETED

**Status**: 100% Complete (All P0 features)

**Deliverables**:
- [x] Response delays (delay_manager.py)
- [x] Rate limiting (rate_limiter.py)
- [x] Message guards (message_guard.py)
- [x] Kill switch (kill_switch.py)
- [x] Safety test suite (test_safety_compliance.py)

**Safety Thresholds**:
- **Delays**: 2-30 minutes with jitter
- **Daily limits**: New accounts 10-20, Established 30-50
- **Hourly limits**: 15-20 messages
- **Consecutive messages**: Max 2-3 without reply
- **Kill switch**: Global + per-account, auto-trigger on API errors

**Files Created**:
- `src/linkedin/safety/delay_manager.py` - 180 lines
- `src/linkedin/safety/rate_limiter.py` - 190 lines
- `src/linkedin/safety/message_guard.py` - 106 lines
- `src/linkedin/safety/kill_switch.py` - 210 lines
- `tests/linkedin/test_safety_compliance.py` - 235 lines

---

### Phase 4: Integration & Review (Days 10-12) ✅ COMPLETED

**Status**: 100% Complete

**Deliverables**:
- [x] CRM sync with deduplication (crm_sync.py)
- [x] Audit logging system (audit_logger.py)
- [x] Human-in-the-loop review (review_system.py)
- [x] Slack integration for approvals
- [x] Example client config

**Features**:
- **CRM Sync**: HubSpot primary, Google Sheets fallback
- **Deduplication**: Via linkedin_url + company
- **Audit Logging**: All automation decisions tracked
- **Review System**: Slack Block Kit with approve/reject buttons
- **Auto-approval**: Optional for LOW risk drafts

**Files Created**:
- `src/linkedin/crm_sync.py` - 470 lines
- `src/linkedin/audit_logger.py` - 343 lines
- `src/linkedin/review_system.py` - 437 lines
- `config/linkedin/clients/example_client.json`

---

### Phase 5: Testing & Deployment (Days 13-14) 🔄 IN PROGRESS

**Status**: 60% Complete

**Remaining Tasks**:

1. **Integration Testing** (Day 13)
   - [ ] End-to-end flow test (LinkedIn → Draft → Review → CRM)
   - [ ] Multi-client configuration test
   - [ ] Safety feature integration test
   - [ ] Error handling and fallback tests

2. **n8n Workflow Setup** (Day 13-14)
   - [ ] Create n8n workflow for message ingestion
   - [ ] Configure Unipile webhooks
   - [ ] Set up Slack webhook integration
   - [ ] Configure retry logic and error handling

3. **Database Setup** (Day 14)
   - [ ] Initialize SQLite database
   - [ ] Run schema migrations
   - [ ] Set up database backup strategy
   - [ ] Create database utilities (init, migrate, backup)

4. **Deployment** (Day 14)
   - [ ] Deploy FastAPI backend (Heroku/Railway/Render)
   - [ ] Configure production environment variables
   - [ ] Set up monitoring and alerting
   - [ ] Document deployment runbook

5. **Documentation** (Day 14)
   - [ ] API documentation (OpenAPI/Swagger)
   - [ ] Operator runbook
   - [ ] Troubleshooting guide
   - [ ] Client onboarding guide

---

## Completed Implementation Summary

**Files Implemented**: 18 core modules + 1 test suite + 2 config files

**Lines of Code**: ~3,500+ LOC

**Core Modules**:
1. ✅ Data Models (schemas.py, models.py)
2. ✅ Event System (events.py)
3. ✅ Configuration (config_loader.py)
4. ✅ Intent Classification (intent_classifier.py)
5. ✅ Draft Generation (draft_generator.py)
6. ✅ Lead Classification (lead_classifier.py)
7. ✅ Safety Stack (delay_manager.py, rate_limiter.py, message_guard.py, kill_switch.py)
8. ✅ CRM Sync (crm_sync.py)
9. ✅ Audit Logging (audit_logger.py)
10. ✅ Review System (review_system.py)
11. ✅ REST API (api.py)

**Test Coverage**:
- ✅ Safety compliance tests (all P0 features)
- ⏳ Integration tests (pending)
- ⏳ End-to-end tests (pending)

---

## Dependencies

**Python Packages** (requirements.txt):
```txt
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
sqlalchemy==2.0.23
requests==2.31.0
python-dotenv==1.0.0
alembic==1.12.1  # Database migrations

# Existing integrations (already installed)
# - HubSpot client
# - Google Sheets client
# - Unipile client
```

**External Services**:
- OpenRouter API (Claude Sonnet 4)
- Unipile API (LinkedIn messaging)
- HubSpot CRM
- Google Sheets (fallback)
- Slack (review UI)

**Infrastructure**:
- n8n (workflow orchestration)
- SQLite (MVP database)
- PostgreSQL (production upgrade path)

---

## Environment Variables

```bash
# OpenRouter/Claude API
OPENROUTER_API_KEY=sk-or-...
OPENROUTER_MODEL=anthropic/claude-sonnet-4

# Unipile API
UNIPILE_API_KEY=...
UNIPILE_DSN=https://api.unipile.com/v1

# HubSpot CRM
HUBSPOT_ACCESS_TOKEN=...
HUBSPOT_PORTAL_ID=...

# Google Sheets (fallback)
GOOGLE_SHEETS_CREDENTIALS_FILE=/path/to/credentials.json
GOOGLE_SHEETS_SPREADSHEET_ID=...

# Slack Integration
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
SLACK_CHANNEL_ID=C01234567

# Database
DATABASE_URL=sqlite:///./linkedin_automation.db
# Production: postgresql://user:pass@host:5432/dbname

# Application
LOG_LEVEL=INFO
ENVIRONMENT=production
```

---

## Risk Analysis

### High-Priority Risks

**1. LinkedIn Account Restrictions** (P0)
- **Risk**: Automation triggers LinkedIn spam detection
- **Mitigation**: Implemented all P0 safety features (delays, rate limits, guards, kill switch)
- **Status**: ✅ Mitigated

**2. False Intent Classification** (P1)
- **Risk**: Misclassify intent, send wrong reply
- **Mitigation**: Unknown intent → escalate to human, confidence threshold 0.6
- **Status**: ✅ Mitigated

**3. Draft Quality Issues** (P1)
- **Risk**: Generated drafts sound robotic or inappropriate
- **Mitigation**: Human review system (Slack), 3-5 variants for diversity
- **Status**: ✅ Mitigated

**4. CRM Data Quality** (P2)
- **Risk**: Duplicate contacts, missing data
- **Mitigation**: Deduplication via linkedin_url + company, validation before sync
- **Status**: ✅ Mitigated

**5. API Rate Limits** (P2)
- **Risk**: Hit OpenRouter/Unipile API limits
- **Mitigation**: Kill switch auto-triggers on 429 errors, exponential backoff
- **Status**: ✅ Mitigated

### Medium-Priority Risks

**6. Database Performance** (P2)
- **Risk**: SQLite performance degrades at scale
- **Mitigation**: PostgreSQL upgrade path documented, connection pooling ready
- **Status**: ⚠️ Monitor (SQLite sufficient for MVP)

**7. Review System Timeout** (P2)
- **Risk**: Drafts pending review for >24h
- **Mitigation**: 24h timeout → auto-escalate, Slack notifications
- **Status**: ✅ Mitigated

**8. Configuration Errors** (P2)
- **Risk**: Invalid client configs break automation
- **Mitigation**: Pydantic validation, startup config validation
- **Status**: ✅ Mitigated

---

## Success Metrics (MVP)

**Operational Metrics**:
- **Messages Processed**: Target 100+ messages through automation
- **Automation Rate**: >70% of messages auto-handled (not escalated)
- **False Escalation Rate**: <5% of auto-handled messages require manual intervention
- **Safety Incidents**: 0 LinkedIn account restrictions
- **CRM Sync Success**: >95% successful syncs

**Quality Metrics**:
- **Draft Approval Rate**: >80% of drafts approved without edits
- **User Satisfaction**: >90% satisfaction with draft quality (survey)
- **Response Time**: 95th percentile response time <30 minutes (including delay)

**Technical Metrics**:
- **API Uptime**: >99% availability
- **Error Rate**: <1% of API calls fail
- **Database Response**: <100ms for 95th percentile queries

---

## Rollout Plan

### Week 1: Internal Testing (Days 1-7)

**Phase 1**: Development team testing
- Use 1 LinkedIn account (test account)
- Process 10-20 test messages
- Validate all safety features
- Test Slack review workflow

**Phase 2**: Stakeholder testing
- Add 2-3 stakeholder accounts
- Process 20-50 real messages
- Gather feedback on draft quality
- Refine prompts and configs

### Week 2: Pilot Launch (Days 8-14)

**Phase 3**: Limited pilot (2-5 accounts)
- Select 2-5 production LinkedIn accounts
- Process 100+ real conversations
- Monitor safety metrics daily
- Collect user feedback

**Phase 4**: Full launch (if pilot successful)
- Onboard all client accounts
- Scale to production workload
- Implement monitoring and alerts
- Continuous optimization

---

## Post-MVP Roadmap

**Priority 1 (Next 2 weeks)**:
- Voice note integration (Module C)
- Lead enrichment (company data, social profiles)
- Advanced analytics dashboard
- PostgreSQL migration

**Priority 2 (Next 1 month)**:
- Multi-language support
- A/B testing for draft variants
- Advanced lead scoring
- WhatsApp integration

**Priority 3 (Next 3 months)**:
- Machine learning for intent classification
- Automated template optimization
- Advanced CRM workflows
- Multi-channel orchestration

---

## Team & Responsibilities

**Engineering** (Days 1-12):
- Backend implementation
- API development
- Safety feature testing
- Database setup

**DevOps** (Days 13-14):
- Deployment automation
- Infrastructure setup
- Monitoring configuration
- Backup strategy

**Product** (Throughout):
- User acceptance testing
- Draft quality review
- Client onboarding
- Feedback collection

**Operations** (Days 13-14):
- Runbook documentation
- Training materials
- Support escalation paths
- Monitoring setup

---

## Go-Live Checklist

### Pre-Launch (Day 13)
- [ ] All safety tests passing
- [ ] End-to-end integration test successful
- [ ] Database initialized and backed up
- [ ] Environment variables configured
- [ ] Slack webhooks tested
- [ ] HubSpot integration validated
- [ ] n8n workflows deployed

### Launch Day (Day 14)
- [ ] Deploy backend to production
- [ ] Enable Unipile webhooks
- [ ] Activate n8n workflows
- [ ] Monitor first 10 messages closely
- [ ] Verify CRM sync working
- [ ] Test kill switch functionality

### Post-Launch (Day 15+)
- [ ] Daily safety metrics review
- [ ] Weekly draft quality review
- [ ] Bi-weekly user feedback sessions
- [ ] Monthly system optimization

---

## Appendix: File Inventory

**Core Modules** (src/linkedin/):
```
src/linkedin/
├── __init__.py
├── schemas.py              # 457 lines - Data models
├── models.py               # 243 lines - Database ORM
├── events.py               # 335 lines - Event system
├── config_loader.py        # 141 lines - Config management
├── intent_classifier.py    # 185 lines - Intent classification
├── draft_generator.py      # 207 lines - Draft generation
├── lead_classifier.py      # 170 lines - Lead classification
├── crm_sync.py            # 470 lines - CRM integration
├── audit_logger.py        # 343 lines - Audit logging
├── review_system.py       # 437 lines - Human review
├── api.py                 # 322 lines - REST API
└── safety/
    ├── __init__.py
    ├── delay_manager.py   # 180 lines - Response delays
    ├── rate_limiter.py    # 190 lines - Rate limiting
    ├── message_guard.py   # 106 lines - Message guards
    └── kill_switch.py     # 210 lines - Kill switch
```

**Tests** (tests/linkedin/):
```
tests/linkedin/
└── test_safety_compliance.py  # 235 lines - Safety tests
```

**Configuration** (config/linkedin/):
```
config/linkedin/
└── clients/
    └── example_client.json    # Example configuration
```

**Documentation** (docs/linkedin/):
```
docs/linkedin/
├── IMPLEMENTATION_STATUS.md   # 621 lines - Status tracking
├── STORAGE_DECISION.md        # Storage architecture
├── SESSION_SUMMARY.md         # Session summaries
└── MVP_PLAN.md               # This document
```

---

## Contact & Support

**Technical Questions**: See implementation files for inline documentation

**Deployment Support**: See deployment runbook (pending)

**Bug Reports**: Use audit logs to capture context, escalate via Slack

---

*Last Updated*: 2026-01-19
*Version*: 1.0.0 (MVP)
*Status*: 85% Complete (18/21 tasks done)
