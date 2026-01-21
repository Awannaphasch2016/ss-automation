# LinkedIn Research Bot Acceptance Criteria

**Objective**: Automated market research via LinkedIn conversations
**Last Updated**: 2026-01-21

---

## Definition of Done

### Core Functionality

- [ ] **Research Planner**
  - [ ] Given topic "pain points for agency owners", generates 5-7 relevant questions
  - [ ] Questions have logical flow (general → specific)
  - [ ] Includes branching logic for follow-ups based on answers

- [ ] **Contact Selector**
  - [ ] Filters contacts by criteria (job title, industry, etc.)
  - [ ] Excludes: existing clients, recently contacted (<30 days), opted-out
  - [ ] Returns ranked list by relevance to research topic

- [ ] **Conversation Manager**
  - [ ] Sends initial outreach message
  - [ ] Handles incoming responses via webhook/polling
  - [ ] Generates contextual follow-up questions
  - [ ] Tracks conversation state across messages
  - [ ] Detects conversation end (completed, abandoned, opt-out)

- [ ] **Insight Synthesizer**
  - [ ] Extracts key points from each conversation
  - [ ] Identifies common themes across interviews
  - [ ] Generates actionable summary report

---

### User Experience

- [ ] User can initiate research with natural language command
  ```
  "collect research on what frustrates B2B service providers about invoicing"
  ```

- [ ] User receives confirmation with:
  - Number of target contacts
  - Generated question flow for review
  - Estimated completion time

- [ ] User can monitor progress:
  - X contacts reached
  - Y responses received
  - Z interviews completed

- [ ] User receives final report with:
  - Top pain points identified
  - Notable quotes
  - Recommended target segments
  - Raw data access if needed

---

### Conversation Quality

- [ ] Messages read naturally (not template-y)
- [ ] Bot acknowledges previous answers before asking next question
- [ ] Graceful handling of:
  - Off-topic responses
  - Requests to stop
  - Questions back to the bot
  - No response (appropriate follow-up timing)

- [ ] Conversation completes in 5-7 exchanges max

---

### Safety & Compliance

- [ ] Rate limiting enforced (no more than X messages/day)
- [ ] Random delays between messages (human-like timing)
- [ ] Opt-out requests immediately honored
- [ ] No personally identifiable data in aggregated reports

---

### Performance

- [ ] Campaign creation < 5 seconds
- [ ] Message generation < 3 seconds
- [ ] Report generation < 30 seconds for 50 interviews

---

### Integration

- [ ] Works with existing LinkedIn bot infrastructure
- [ ] Shares session management with chat responder
- [ ] Can run alongside (not interfere with) fulfillment conversations

---

## MVP Scope (Phase 1)

For initial release, focus on:

1. [ ] Manual question flow creation (LLM-assisted but human-approved)
2. [ ] Single campaign at a time
3. [ ] 10-20 interviews per campaign
4. [ ] Basic text report output

### Deferred to Phase 2

- Fully autonomous question flow generation
- Multiple concurrent campaigns
- Advanced branching logic
- Rich report formats (PDF, dashboard)
- A/B testing different question flows

---

## Test Scenarios

### Scenario 1: Happy Path
```
1. User: "collect research on biggest challenges for marketing agencies"
2. System generates 6-question flow
3. User approves
4. System sends to 10 contacts
5. 6 respond with 2+ messages each
6. System produces report with 3 main themes
```

### Scenario 2: Low Response Rate
```
1. Campaign starts with 15 contacts
2. Only 2 respond after initial message
3. System sends 1 follow-up after 48 hours
4. 2 more respond
5. Report generated with "low response" caveat
```

### Scenario 3: Opt-Out Handling
```
1. Contact responds: "Please don't message me"
2. System immediately: "Understood, thanks for your time!"
3. Contact added to permanent exclusion list
4. No further messages sent
```
