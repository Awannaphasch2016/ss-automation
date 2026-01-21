"""
Client Brief JSON Schema

Defines the structure for extracted client briefs from onboarding calls.
This schema drives downstream automations (copy generation, page design, ads).
"""

# Required fields that must be present for a brief to be considered "complete"
# These are checked after extraction to identify gaps
REQUIRED_BRIEF_FIELDS = [
    "company.name",
    "offer.product_service",
    "audience.primary_persona",
    "audience.pains",
    "value_proposition.core_promise",
]

# Full JSON schema for client brief
# Used for documentation and validation
CLIENT_BRIEF_SCHEMA = {
    "type": "object",
    "required": [
        "company",
        "offer",
        "audience",
        "value_proposition",
        "design",
        "tone",
        "constraints",
        "channels",
    ],
    "properties": {
        "company": {
            "type": "object",
            "description": "Company profile and background",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Company or brand name",
                },
                "industry": {
                    "type": "string",
                    "description": "Industry or sector",
                },
                "size": {
                    "type": "string",
                    "description": "Company size (employees, revenue range)",
                },
                "location": {
                    "type": "string",
                    "description": "Primary location or market",
                },
                "unique_aspects": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Unique history, awards, team highlights",
                },
            },
        },
        "offer": {
            "type": "object",
            "description": "Product or service details",
            "properties": {
                "product_service": {
                    "type": "string",
                    "description": "What they're selling",
                },
                "price_range": {
                    "type": "string",
                    "description": "Pricing model or range",
                },
                "delivery_model": {
                    "type": "string",
                    "description": "How it's delivered (SaaS, service, product)",
                },
                "differentiators": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "What makes it different from competitors",
                },
            },
        },
        "audience": {
            "type": "object",
            "description": "Target audience profile",
            "properties": {
                "primary_persona": {
                    "type": "string",
                    "description": "Primary target customer description",
                },
                "demographics": {
                    "type": "string",
                    "description": "Age, job title, industry, location",
                },
                "pains": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Problems and frustrations they face",
                },
                "desires": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Outcomes and goals they want",
                },
                "objections": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Common concerns before buying",
                },
            },
        },
        "value_proposition": {
            "type": "object",
            "description": "Core value and proof",
            "properties": {
                "core_promise": {
                    "type": "string",
                    "description": "The main promise or transformation",
                },
                "key_benefits": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Top benefits (not features)",
                },
                "proof_points": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Testimonials, stats, case studies",
                },
            },
        },
        "design": {
            "type": "object",
            "description": "Visual and design preferences",
            "properties": {
                "colors": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Preferred or brand colors",
                },
                "style_direction": {
                    "type": "string",
                    "description": "Modern, classic, playful, professional, etc.",
                },
                "reference_sites": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Websites they like or want to emulate",
                },
                "mood": {
                    "type": "string",
                    "description": "Feeling they want to convey",
                },
            },
        },
        "tone": {
            "type": "object",
            "description": "Voice and language preferences",
            "properties": {
                "formality": {
                    "type": "string",
                    "description": "Formal, casual, or somewhere between",
                },
                "personality": {
                    "type": "string",
                    "description": "Friendly, authoritative, playful, etc.",
                },
                "language_preferences": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Words or phrases to use",
                },
                "language_taboos": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Words or phrases to avoid",
                },
            },
        },
        "constraints": {
            "type": "object",
            "description": "Must-have and must-avoid items",
            "properties": {
                "must_include": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Things that MUST be included",
                },
                "must_avoid": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Things that MUST be avoided",
                },
            },
        },
        "channels": {
            "type": "object",
            "description": "Advertising and marketing channels",
            "properties": {
                "platforms": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Platforms to advertise on (Meta, Google, LinkedIn)",
                },
                "platform_specific": {
                    "type": "object",
                    "description": "Platform-specific requirements or notes",
                },
            },
        },
    },
}


# Follow-up question templates for missing fields
FOLLOWUP_QUESTION_TEMPLATES = {
    "company.name": "What is your company or brand name?",
    "company.industry": "What industry or sector does your company operate in?",
    "offer.product_service": "Can you describe your main product or service?",
    "offer.differentiators": "What makes your offering different from competitors?",
    "audience.primary_persona": "Who is your ideal customer? (job title, demographics)",
    "audience.pains": "What are the main problems or frustrations your target customers face?",
    "audience.desires": "What outcomes or goals do your customers want to achieve?",
    "audience.objections": "What concerns or objections do potential customers typically have before buying?",
    "value_proposition.core_promise": "What is the main promise or transformation you offer customers?",
    "value_proposition.proof_points": "Do you have testimonials, case studies, or statistics that demonstrate results?",
    "design.colors": "Do you have brand colors or color preferences for the design?",
    "design.reference_sites": "Are there any websites whose visual style you admire or want to emulate?",
    "tone.formality": "Should the tone be more formal/professional or casual/friendly?",
    "channels.platforms": "Which advertising platforms do you want to use? (Meta, Google, LinkedIn, etc.)",
}
