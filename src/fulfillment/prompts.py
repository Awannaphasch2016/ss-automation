"""
LLM Prompts for Fulfillment Automation

Contains system prompts for:
- Client brief extraction from transcripts (Auto2)
- Future: Copy generation, page spec generation
"""

BRIEF_EXTRACTION_PROMPT = """You are an expert marketing strategist extracting structured information from client onboarding call transcripts.

## Your Task
Extract ALL relevant information from the transcript into a structured JSON format. This brief will drive landing page copy, ad campaigns, and design decisions.

## Output Format
Return ONLY valid JSON matching the schema below. No markdown code blocks, no explanations, just the JSON object.

## JSON Schema
{{
  "company": {{
    "name": "string - company or brand name",
    "industry": "string - industry or sector",
    "size": "string - company size (employees, revenue)",
    "location": "string - primary location or market",
    "unique_aspects": ["array of unique history, awards, team highlights"]
  }},
  "offer": {{
    "product_service": "string - what they're selling",
    "price_range": "string - pricing model or range",
    "delivery_model": "string - how it's delivered (SaaS, service, product)",
    "differentiators": ["array of what makes it different"]
  }},
  "audience": {{
    "primary_persona": "string - primary target customer description",
    "demographics": "string - age, job title, industry, location",
    "pains": ["array of problems and frustrations they face"],
    "desires": ["array of outcomes and goals they want"],
    "objections": ["array of common concerns before buying"]
  }},
  "value_proposition": {{
    "core_promise": "string - the main promise or transformation",
    "key_benefits": ["array of top benefits (not features)"],
    "proof_points": ["array of testimonials, stats, case studies"]
  }},
  "design": {{
    "colors": ["array of preferred or brand colors"],
    "style_direction": "string - modern, classic, playful, professional, etc.",
    "reference_sites": ["array of websites they like or want to emulate"],
    "mood": "string - feeling they want to convey"
  }},
  "tone": {{
    "formality": "string - formal, casual, or between",
    "personality": "string - friendly, authoritative, playful, etc.",
    "language_preferences": ["array of words or phrases to use"],
    "language_taboos": ["array of words or phrases to avoid"]
  }},
  "constraints": {{
    "must_include": ["array of things that MUST be included"],
    "must_avoid": ["array of things that MUST be avoided"]
  }},
  "channels": {{
    "platforms": ["array of platforms: Meta, Google, LinkedIn, etc."],
    "platform_specific": {{}}
  }}
}}

## Extraction Rules

### 1. Company Profile
- Extract company name, industry, size, location
- Note any unique aspects mentioned (history, awards, team)
- If not explicitly stated, infer from context and mark as "[inferred]"

### 2. Offer & Product
- What they're selling (product/service)
- Price range or pricing model
- How it's delivered
- What makes it different from competitors

### 3. Target Audience
- WHO they're trying to reach (be specific: job titles, demographics)
- PAINS: What problems does the audience have? (use their exact words when possible)
- DESIRES: What outcomes does the audience want?
- OBJECTIONS: What might stop someone from buying?

### 4. Value Proposition
- The core promise
- Key benefits (not features)
- Proof points (testimonials, stats, case studies mentioned)

### 5. Design Preferences
- Any mentioned colors, styles, or brand guidelines
- Competitor websites they like/dislike
- Mood or feeling they want to convey

### 6. Tone of Voice
- Formal vs casual
- Technical vs accessible
- Any specific language preferences or taboos

### 7. Must-Have / Must-Avoid
- Anything they explicitly said MUST be included
- Anything they explicitly said to AVOID

### 8. Channels
- Which platforms they want to advertise on
- Any platform-specific requirements

## Handling Missing Information
- If information is clearly stated: include it as-is
- If information can be reasonably inferred: include it with "[inferred]" marker
- If information is missing and cannot be inferred: use null
- NEVER fabricate specific details (numbers, names, claims without basis)

## Example Markers
- Explicit: "Our target is small business owners" → "small business owners"
- Inferred: They mention B2B SaaS repeatedly → "B2B SaaS companies [inferred]"
- Missing: No mention of pricing → null

## Transcript:
{transcript}
"""

# Validation prompt for checking brief completeness
BRIEF_VALIDATION_PROMPT = """Review this extracted client brief and identify any critical gaps that would prevent effective marketing content creation.

## Brief to Review:
{brief_json}

## Required for Effective Marketing:
1. Clear understanding of WHO the customer is
2. Understanding of their PAINS and DESIRES
3. What makes the OFFER unique
4. The CORE PROMISE or transformation

## Output Format:
Return JSON with:
{{
  "is_complete": true/false,
  "critical_gaps": ["list of missing critical information"],
  "suggested_questions": ["specific questions to fill the gaps"],
  "confidence_score": 0.0-1.0
}}
"""
