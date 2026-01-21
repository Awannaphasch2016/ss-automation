# n8n Workflow Mock Data for Testing

This document contains ready-to-use mock data for testing all SS-AUTOMATION workflows.

---

## WF-01: Prospect Research Report

**Webhook URL**: `https://anakwannaphaschaiyong.app.n8n.cloud/webhook/C6rEO0feLlNqJsVS`

**Method**: POST

```json
{
  "prospect_name": "Sarah Chen",
  "company": "TechVenture Solutions",
  "linkedin_url": "https://linkedin.com/in/sarahchen",
  "research_focus": "CRM implementation pain points",
  "context": "Prospect showed interest in our automation services during a webinar. She mentioned challenges with lead tracking and follow-up automation."
}
```

**Alternative test case (minimal)**:
```json
{
  "prospect_name": "Mike Johnson",
  "company": "Growth Marketing Co",
  "research_focus": "Marketing automation needs"
}
```

---

## WF-02: Call → Client Profile (Auto2)

**Webhook URL**: `https://anakwannaphaschaiyong.app.n8n.cloud/webhook/onboarding-call`

**Method**: POST

### Option A: With Transcript (recommended for testing)

```json
{
  "client_name": "Alex Rivera",
  "call_date": "2026-01-22",
  "transcript": "Sales Rep: Hi Alex, thanks for joining the onboarding call today. Can you tell me about your business?\n\nAlex: Sure! I run FitLife Coaching, a health and wellness coaching business. We help busy professionals achieve their fitness goals through personalized online coaching.\n\nSales Rep: That sounds great. Who's your typical customer?\n\nAlex: Our target audience is professionals aged 30-50 who want to get healthy but don't have time for the gym. They're usually earning $80K+ and value convenience.\n\nSales Rep: What makes FitLife different from other coaching services?\n\nAlex: We combine AI-powered meal planning with human accountability coaching. Our clients get a dedicated coach plus our app that adapts to their schedule. No one else offers this hybrid approach.\n\nSales Rep: What problems do your clients typically face before finding you?\n\nAlex: They've tried gym memberships that go unused, diet apps that feel impersonal, and expensive personal trainers they can't afford long-term. They want results without the overwhelm.\n\nSales Rep: What are your business goals for the next 6 months?\n\nAlex: We want to grow from 50 active clients to 200. We also want to launch a group coaching tier and improve our lead conversion rate from 10% to 25%.\n\nSales Rep: Do you have a budget range in mind for marketing?\n\nAlex: We're looking at $3,000-5,000 per month for ads and landing pages.\n\nSales Rep: Any competitors you're watching?\n\nAlex: Noom is the big one, but they're too impersonal. Future Fitness and CoachMe are more direct competitors but they don't have our AI component.\n\nSales Rep: How would you describe your brand voice?\n\nAlex: Motivating but not pushy. We're supportive and science-backed. Think friendly personal trainer who happens to be a data nerd.\n\nSales Rep: Perfect. Any key messages you want to emphasize?\n\nAlex: 'Results without the overwhelm', 'Your schedule, your way', and 'Human coaching meets smart technology'."
}
```

### Option B: With Audio URL (requires Groq Whisper)

```json
{
  "client_name": "Alex Rivera",
  "call_date": "2026-01-22",
  "audio_url": "https://example.com/recordings/onboarding-call-alex.mp3"
}
```

---

## WF-03: Profile → Marketing Package (Auto3)

**Webhook URL**: `https://anakwannaphaschaiyong.app.n8n.cloud/webhook/generate-copy`

**Method**: POST

```json
{
  "client_name": "Alex Rivera",
  "client_brief": {
    "business_name": "FitLife Coaching",
    "industry": "Health & Wellness / Online Coaching",
    "target_audience": "Busy professionals aged 30-50, earning $80K+, want fitness results without gym time",
    "main_offering": "Personalized online fitness coaching with AI-powered meal planning and human accountability",
    "unique_value_proposition": "Hybrid approach combining AI meal planning with dedicated human coaching - results without the overwhelm",
    "pain_points_addressed": [
      "Gym memberships that go unused",
      "Diet apps that feel impersonal",
      "Expensive personal trainers they can't afford long-term",
      "Lack of time for traditional fitness routines",
      "Overwhelm from too many fitness options"
    ],
    "goals": [
      "Grow from 50 to 200 active clients",
      "Launch group coaching tier",
      "Improve lead conversion from 10% to 25%"
    ],
    "budget_range": "$3,000-5,000/month",
    "timeline": "6 months",
    "competitors": ["Noom", "Future Fitness", "CoachMe"],
    "brand_voice": "Motivating but not pushy, supportive, science-backed, friendly personal trainer who is also a data nerd",
    "key_messages": [
      "Results without the overwhelm",
      "Your schedule, your way",
      "Human coaching meets smart technology"
    ],
    "completeness_score": 95,
    "missing_info": [],
    "follow_up_questions": []
  }
}
```

---

## WF-04: Copy → Page Specification (Auto4)

**Webhook URL**: `https://anakwannaphaschaiyong.app.n8n.cloud/webhook/generate-page-spec`

**Method**: POST

```json
{
  "client_name": "Alex Rivera",
  "client_brief": {
    "business_name": "FitLife Coaching",
    "industry": "Health & Wellness",
    "brand_voice": "Motivating, supportive, science-backed",
    "target_audience": "Busy professionals aged 30-50"
  },
  "copy_package": {
    "landing_page_copy": {
      "hero": {
        "headline": "Get Fit on Your Schedule, Not the Gym's",
        "subheadline": "Personalized coaching powered by AI, guided by humans. Finally, a fitness plan that works around your life.",
        "cta_text": "Start Your Free Assessment"
      },
      "problem": {
        "headline": "Tired of Fitness Plans That Don't Fit Your Life?",
        "pain_points": [
          "Gym memberships collecting dust",
          "Diet apps that feel like talking to a robot",
          "Personal trainers that cost more than your car payment",
          "Fitness advice that assumes you have 2 hours a day"
        ]
      },
      "solution": {
        "headline": "Introducing FitLife: Where AI Meets Accountability",
        "description": "Our hybrid approach combines smart technology with real human support. Your AI adapts your meal plan in real-time. Your coach keeps you accountable when motivation fades.",
        "features": [
          "AI-powered meal planning that learns your preferences",
          "Dedicated human coach for weekly check-ins",
          "Workouts designed for your schedule (even 15 minutes counts)",
          "Progress tracking that celebrates small wins"
        ]
      },
      "benefits": [
        {
          "title": "Save 10+ Hours Weekly",
          "description": "No gym commute, no meal prep guesswork. Our AI handles the planning so you just follow along."
        },
        {
          "title": "Real Human Support",
          "description": "When you're about to skip a workout, your coach is there. Not a chatbot - a real person who knows your story."
        },
        {
          "title": "Results That Last",
          "description": "Our clients keep 80% of their progress after 12 months. Because we build habits, not quick fixes."
        }
      ],
      "social_proof": {
        "headline": "Join 50+ Professionals Who've Transformed Their Health",
        "testimonial_prompts": [
          "Lost 20 lbs while working 60-hour weeks",
          "Finally found a plan that fits my travel schedule",
          "My energy levels have never been higher"
        ]
      },
      "faq": [
        {
          "question": "How is this different from Noom?",
          "answer": "Noom is app-only. We pair AI with a real human coach who knows your name, your goals, and your excuses."
        },
        {
          "question": "What if I only have 15 minutes a day?",
          "answer": "Perfect. Our AI designs micro-workouts that fit your reality, not some ideal schedule you'll never follow."
        },
        {
          "question": "Is there a contract?",
          "answer": "No long-term commitment. Month-to-month because we believe in earning your trust, not locking you in."
        }
      ],
      "final_cta": {
        "headline": "Ready to Finally Get Results?",
        "description": "Take our free 5-minute assessment and get a personalized preview of your coaching plan.",
        "button_text": "Get My Free Assessment"
      }
    }
  }
}
```

---

## WF-05: Everything → Campaign Structure (Auto5)

**Webhook URL**: `https://anakwannaphaschaiyong.app.n8n.cloud/webhook/bootstrap-campaigns`

**Method**: POST

```json
{
  "client_name": "Alex Rivera",
  "client_brief": {
    "business_name": "FitLife Coaching",
    "industry": "Health & Wellness / Online Coaching",
    "target_audience": "Busy professionals aged 30-50, earning $80K+",
    "main_offering": "Personalized online fitness coaching with AI-powered meal planning",
    "unique_value_proposition": "Hybrid AI + human coaching approach",
    "pain_points_addressed": [
      "Unused gym memberships",
      "Impersonal diet apps",
      "Expensive personal trainers",
      "No time for gym"
    ],
    "goals": ["Grow to 200 clients", "25% conversion rate"],
    "budget_range": "$3,000-5,000/month",
    "competitors": ["Noom", "Future Fitness", "CoachMe"],
    "brand_voice": "Motivating, supportive, science-backed"
  },
  "copy_package": {
    "meta_ad_copy": {
      "primary_text_variations": [
        "Tired of fitness plans that ignore your schedule? FitLife combines AI meal planning with real human coaching.",
        "Your gym membership is judging you. Switch to coaching that fits YOUR life.",
        "What if getting fit didn't mean sacrificing your career? It doesn't have to."
      ],
      "headlines": [
        "Fitness That Fits Your Life",
        "AI + Human Coaching",
        "No Gym Required",
        "Results in 15 Min/Day"
      ],
      "descriptions": [
        "Free Assessment",
        "Month-to-Month",
        "Real Coach Support"
      ]
    },
    "google_ad_copy": {
      "headlines": [
        "Online Fitness Coaching",
        "AI-Powered Meal Plans",
        "Personal Coach Included",
        "No Gym Membership Needed",
        "Busy Professional Fitness",
        "Get Fit Your Schedule"
      ],
      "descriptions": [
        "Personalized coaching for busy professionals. AI meal planning + human accountability.",
        "Finally, a fitness plan that works around your 60-hour weeks. Free assessment."
      ],
      "keywords": {
        "exact": ["online fitness coaching", "personal fitness coach online"],
        "phrase": ["fitness coaching for busy professionals", "ai meal planning"],
        "broad": ["fitness coach", "online personal trainer", "meal planning app"]
      }
    }
  },
  "page_spec": {
    "design_tokens": {
      "colors": {
        "primary": "#4F46E5",
        "secondary": "#10B981",
        "background": "#FFFFFF"
      },
      "typography": {
        "font_family_heading": "Inter",
        "font_family_body": "Inter"
      }
    },
    "sections": ["hero", "problem", "solution", "benefits", "social_proof", "faq", "cta"]
  }
}
```

---

## WF-07: End-to-End Demo (Full Pipeline)

**Webhook URL**: `https://anakwannaphaschaiyong.app.n8n.cloud/webhook/full-pipeline-demo`

**Method**: POST

This workflow chains WF-02 → WF-03 → WF-04 → WF-05. Use the same input as WF-02:

```json
{
  "client_name": "Alex Rivera",
  "call_date": "2026-01-22",
  "transcript": "Sales Rep: Hi Alex, thanks for joining the onboarding call today. Can you tell me about your business?\n\nAlex: Sure! I run FitLife Coaching, a health and wellness coaching business. We help busy professionals achieve their fitness goals through personalized online coaching.\n\nSales Rep: That sounds great. Who's your typical customer?\n\nAlex: Our target audience is professionals aged 30-50 who want to get healthy but don't have time for the gym. They're usually earning $80K+ and value convenience.\n\nSales Rep: What makes FitLife different from other coaching services?\n\nAlex: We combine AI-powered meal planning with human accountability coaching. Our clients get a dedicated coach plus our app that adapts to their schedule. No one else offers this hybrid approach.\n\nSales Rep: What problems do your clients typically face before finding you?\n\nAlex: They've tried gym memberships that go unused, diet apps that feel impersonal, and expensive personal trainers they can't afford long-term. They want results without the overwhelm.\n\nSales Rep: What are your business goals for the next 6 months?\n\nAlex: We want to grow from 50 active clients to 200. We also want to launch a group coaching tier and improve our lead conversion rate from 10% to 25%.\n\nSales Rep: Do you have a budget range in mind for marketing?\n\nAlex: We're looking at $3,000-5,000 per month for ads and landing pages.\n\nSales Rep: Any competitors you're watching?\n\nAlex: Noom is the big one, but they're too impersonal. Future Fitness and CoachMe are more direct competitors but they don't have our AI component.\n\nSales Rep: How would you describe your brand voice?\n\nAlex: Motivating but not pushy. We're supportive and science-backed. Think friendly personal trainer who happens to be a data nerd.\n\nSales Rep: Perfect. Any key messages you want to emphasize?\n\nAlex: 'Results without the overwhelm', 'Your schedule, your way', and 'Human coaching meets smart technology'."
}
```

---

## Quick Test Commands (curl)

### Test WF-01 (Research Report)
```bash
curl -X POST https://anakwannaphaschaiyong.app.n8n.cloud/webhook/C6rEO0feLlNqJsVS \
  -H "Content-Type: application/json" \
  -d '{"prospect_name":"Sarah Chen","company":"TechVenture Solutions","research_focus":"CRM implementation pain points"}'
```

### Test WF-02 (Client Brief)
```bash
curl -X POST https://anakwannaphaschaiyong.app.n8n.cloud/webhook/onboarding-call \
  -H "Content-Type: application/json" \
  -d '{"client_name":"Test Client","call_date":"2026-01-22","transcript":"Sales Rep: Tell me about your business.\n\nClient: I run a SaaS company called DataSync that helps small businesses sync their data across platforms. Our target is small businesses with 10-50 employees. We charge $99/month and want to grow from 100 to 500 customers this year."}'
```

### Test WF-03 (Marketing Package)
```bash
curl -X POST https://anakwannaphaschaiyong.app.n8n.cloud/webhook/generate-copy \
  -H "Content-Type: application/json" \
  -d '{"client_name":"Test Client","client_brief":{"business_name":"DataSync","industry":"SaaS","target_audience":"Small businesses 10-50 employees","main_offering":"Data synchronization platform","unique_value_proposition":"One-click data sync across all your business tools","brand_voice":"Professional but approachable","completeness_score":80}}'
```

---

## Notes

1. **WF-01** ✅ Verified working end-to-end
2. **WF-02** ✅ Verified working end-to-end (2026-01-22) - Fixed Merge node architecture issue
3. **WF-03 through WF-07** have been fixed but not yet tested with live data
4. The mock data is designed to flow through the entire pipeline (WF-02 output feeds WF-03, etc.)
5. All workflows use the same Slack webhook for notifications
6. LLM calls use OpenRouter with Claude Sonnet 4

---

## Workflow Webhook Summary

| Workflow | Path | Input Required |
|----------|------|----------------|
| WF-01 | `/webhook/C6rEO0feLlNqJsVS` | prospect_name, company, research_focus |
| WF-02 | `/webhook/onboarding-call` | client_name, transcript OR audio_url |
| WF-03 | `/webhook/generate-copy` | client_name, client_brief |
| WF-04 | `/webhook/generate-page-spec` | client_name, client_brief, copy_package |
| WF-05 | `/webhook/bootstrap-campaigns` | client_name, client_brief, copy_package, page_spec |
| WF-07 | `/webhook/full-pipeline-demo` | Same as WF-02 (chains all workflows) |
