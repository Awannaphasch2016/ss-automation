# LinkedIn Research Bot Invariants

**Objective**: Automated market research via LinkedIn conversations
**Last Updated**: 2026-01-21

---

## Level 4: Configuration Invariants

- [ ] `LINKEDIN_SESSION_COOKIE` available for API access
- [ ] `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` for LLM calls
- [ ] `MAX_DAILY_OUTREACH` configured (LinkedIn rate limits)
- [ ] `MIN_RESPONSE_WAIT_HOURS` set (avoid spam detection)
- [ ] Research templates stored in accessible location

**Verification**:
```bash
# Check config exists
python -c "from src.config import research_config; print(research_config)"
```

---

## Level 3: Infrastructure Invariants

- [ ] LinkedIn API/scraping access functional
- [ ] LLM API connectivity (OpenAI/Anthropic)
- [ ] Database for storing campaigns, sessions, insights
- [ ] Message queue for scheduling outreach (optional)

**Verification**:
```bash
# Test LinkedIn access
python -c "from src.linkedin import client; print(client.test_connection())"

# Test LLM access
python -c "from src.llm import generate; print(generate('test')[:50])"
```

---

## Level 2: Data Invariants

- [ ] Campaign has valid question_flow before starting
- [ ] Contact list filtered to exclude: existing clients, recently contacted, opted-out
- [ ] Conversation history persisted between messages
- [ ] Insights extracted and linked to source conversations

**Verification**:
```sql
-- Check campaign has questions
SELECT campaign_id, json_array_length(question_flow) as num_questions
FROM research_campaigns WHERE status = 'active';

-- Check no duplicate contacts in active campaigns
SELECT contact_id, COUNT(*) FROM interview_sessions
WHERE status = 'in_progress' GROUP BY contact_id HAVING COUNT(*) > 1;
```

---

## Level 1: Service Invariants

- [ ] `POST /research/campaign` creates new campaign
- [ ] `POST /research/campaign/{id}/start` begins outreach
- [ ] `GET /research/campaign/{id}/status` returns progress
- [ ] `GET /research/campaign/{id}/report` returns synthesized insights
- [ ] Webhook/callback handles incoming LinkedIn messages

**Verification**:
```bash
# Create test campaign
curl -X POST /research/campaign -d '{"topic": "test"}'

# Check campaign status
curl /research/campaign/{id}/status
```

---

## Level 0: User Invariants

- [ ] User can say "collect research on {topic}" and system creates campaign
- [ ] User can see progress: X of Y interviews completed
- [ ] User can pause/resume campaigns
- [ ] User receives research report with actionable insights
- [ ] Conversations feel natural, not robotic

**Verification**:
```
Manual test:
1. Command: "collect research on pain points for agency owners"
2. System creates campaign with 10 target contacts
3. After responses, system produces report with themes
```

---

## Conversation Quality Invariants

- [ ] Questions adapt based on previous answers (not rigid script)
- [ ] Responses acknowledge what contact said (show understanding)
- [ ] Graceful exit if contact disengages or asks to stop
- [ ] No more than 5-7 questions per interview (respect time)
- [ ] Natural conversation gaps (not instant replies)
