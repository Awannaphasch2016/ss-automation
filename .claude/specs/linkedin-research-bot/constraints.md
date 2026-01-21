# LinkedIn Research Bot Constraints

**Objective**: Automated market research via LinkedIn conversations
**Last Updated**: 2026-01-21

---

## Platform Constraints (LinkedIn)

- **Rate Limits**: LinkedIn limits connection requests and messages per day
  - Safe range: ~50-100 messages/day for established accounts
  - New accounts should start slower (20-30/day)

- **Detection Risk**: Automated behavior can trigger account restrictions
  - Must include random delays between messages
  - Vary message timing (not perfectly scheduled)
  - Human-like response times (not instant)

- **Connection Required**: Can only message 1st-degree connections or InMail
  - May need connection request before interview
  - Or use InMail credits (limited)

---

## Ethical Constraints

- **Transparency**: Not required to disclose "I'm a bot" but:
  - Don't impersonate specific individuals
  - Don't make false claims about the research purpose

- **Opt-out**: Must respect if someone says "stop" or "not interested"
  - Immediate conversation termination
  - Add to exclusion list

- **Data Privacy**:
  - Don't share individual responses without consent
  - Aggregate insights only in reports
  - Comply with GDPR if targeting EU contacts

---

## Technical Constraints

- **Session Management**: LinkedIn sessions expire
  - Need session refresh mechanism
  - Handle re-authentication gracefully

- **Message Parsing**: LinkedIn message format may vary
  - HTML vs plain text
  - Attachments, emojis, etc.

- **Conversation State**: Multi-turn conversations need state management
  - Which question are we on?
  - What did they already answer?
  - Branch taken in flow?

---

## Business Constraints

- **Quality over Quantity**:
  - 10 deep interviews > 100 shallow ones
  - Focus on getting real insights, not just responses

- **Target Selection**:
  - Research targets may differ from sales targets
  - Include non-customers for unbiased research

---

## Lessons Learned

*(To be updated as we build and learn)*

- **{Date}**: {Lesson learned}

---

## Anti-Patterns to Avoid

- **Spray and Pray**: Sending same generic message to everyone
  - Fix: Personalize based on profile

- **Interrogation Mode**: Rapid-fire questions without acknowledgment
  - Fix: Acknowledge and react to responses

- **Abandonment**: Starting conversations and not following up
  - Fix: Track all active conversations, ensure closure

- **Over-automation**: Making everything automated with no human review
  - Fix: Human reviews question flows and synthesized insights
