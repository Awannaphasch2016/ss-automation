# Research: Marketing-Optimized Landing Page Templates for AI Automation

**Date**: 2026-01-14
**Focus**: Lead generation, marketing optimization, Claude automation potential
**Status**: Complete

---

## Problem Decomposition

**Goal**: Find GitHub repositories with marketing-optimized websites/landing pages that can serve as templates for automated website creation using Claude.

**Core Requirements**:
- [x] Open source (MIT or similar permissive license)
- [x] Marketing/conversion optimized (lead capture, CTAs, social proof)
- [x] Modern tech stack (React/Next.js + Tailwind preferred)
- [x] Well-structured code suitable for AI generation/modification
- [x] Active maintenance (updated in 2025/2026)

**Constraints**:
- Must be freely usable for commercial projects
- Should have clear component structure for Claude to understand
- Prefer TypeScript for better type safety during generation

**Success Criteria**:
- [x] Templates have conversion-focused sections (hero, testimonials, pricing, CTA)
- [x] Code is modular and component-based
- [x] Good documentation for understanding structure

---

## Solution Space (Divergent Phase)

### Option 1: Shadcn Landing Page (leoMirandaa)

**GitHub**: https://github.com/leoMirandaa/shadcn-landing-page
**Stars**: 1.8k ⭐
**License**: MIT

**Description**: Free landing page template with 16 pre-built marketing sections.

**Pre-built Sections**:
- Navbar, Hero, Sponsors/logos
- About, Stats, Features, Services
- Testimonials, Team, Pricing
- FAQ, Newsletter signup, Footer

**Tech Stack**:
- React + TypeScript
- Tailwind CSS
- Shadcn/UI components

**Pros**:
- Most comprehensive section coverage (16 sections)
- Uses Shadcn/UI (industry standard, well-documented)
- Clean component structure ideal for AI generation
- Dark mode support built-in
- SEO meta tags included

**Cons**:
- No built-in CMS integration
- No email service integration out of the box

**Claude Automation Potential**: ⭐⭐⭐⭐⭐
- Clear component boundaries
- JSON/props-based content makes generation easy
- Shadcn components are well-documented for Claude

---

### Option 2: Cruip Simple Light

**GitHub**: https://github.com/cruip/tailwind-landing-page-template
**Stars**: 4.4k ⭐
**License**: GPL (more restrictive)

**Description**: Polished landing page template with Figma design files.

**Tech Stack**:
- React/Next.js (App Router)
- Tailwind CSS v4
- TypeScript (89%)

**Pros**:
- Highest star count (social proof of quality)
- Figma files available for design reference
- Updated to Tailwind v4 (latest)
- Professional design quality

**Cons**:
- GPL license (copyleft restrictions)
- Fewer pre-built sections than Shadcn version
- Less explicit marketing optimization

**Claude Automation Potential**: ⭐⭐⭐⭐
- Clean code structure
- Good documentation
- GPL may restrict commercial use

---

### Option 3: Next SaaS Starter (Blazity)

**GitHub**: https://github.com/Blazity/next-saas-starter
**Stars**: 1.7k ⭐
**License**: MIT

**Description**: Complete SaaS landing page with CMS and email integrations.

**Built-in Integrations**:
- Tina CMS for content management
- Mailchimp newsletter integration
- Sendgrid email functionality
- MDX blog support

**Tech Stack**:
- Next.js + TypeScript
- Styled Components
- MDX

**Pros**:
- Production-ready with CMS
- Email/newsletter integrations built-in
- Best SEO setup (meta tags, JSON-LD, OG tags)
- One-click Vercel deployment
- Dark mode with customizable themes

**Cons**:
- Uses Styled Components (not Tailwind)
- More complex setup due to CMS integration
- Heavier initial configuration

**Claude Automation Potential**: ⭐⭐⭐⭐
- CMS integration could help with content generation
- More complex architecture for Claude to navigate
- Good for full-featured sites

---

### Option 4: Page UI (danmindru)

**GitHub**: https://github.com/danmindru/page-ui
**Stars**: 1.6k ⭐
**License**: MIT

**Description**: Copy-paste landing page components and templates.

**Features**:
- CLI wizard for quick setup (`@page-ui/wizard`)
- Multiple template designs (Specta, Gnomie AI, etc.)
- Shadcn-inspired theming
- Dark mode support

**Tech Stack**:
- React/Next.js + TypeScript
- Tailwind CSS v3
- Radix UI

**Pros**:
- Copy-paste ready components
- Multiple template variations
- CLI for quick project setup
- Well-organized component library

**Cons**:
- Still on Tailwind v3 (v4 in development)
- Less comprehensive than full templates

**Claude Automation Potential**: ⭐⭐⭐⭐⭐
- Modular component approach perfect for AI
- Clear component boundaries
- Easy to mix and match sections

---

### Option 5: Launch UI

**GitHub**: https://github.com/launch-ui/launch-ui
**Stars**: 639 ⭐
**License**: MIT

**Description**: Production-ready component library for landing pages.

**Components Included**:
- Navbar, Hero sections
- Items grid, Logo showcase
- FAQ accordion, Stats display
- Call-to-action, Footer variants

**Tech Stack**:
- Next.js 15 + TypeScript
- Tailwind CSS v4.1
- Shadcn/UI

**Pros**:
- Latest tech stack (Next.js 15, Tailwind v4.1)
- WCAG accessibility compliance
- Performance optimized
- SEO built-in

**Cons**:
- Lower star count (newer project)
- Fewer complete templates

**Claude Automation Potential**: ⭐⭐⭐⭐
- Modern architecture
- Clean component structure
- Good for building custom pages

---

### Option 6: OpenV0 (AI Generation Framework)

**GitHub**: https://github.com/raidendotai/openv0
**Stars**: 3.9k ⭐
**License**: Open source

**Description**: AI-powered UI component generation framework.

**Features**:
- Multipass pipeline architecture
- Live preview during generation
- Supports React, Next.js, Svelte
- Integrates with Shadcn, NextUI, Flowbite

**Tech Stack**:
- TypeScript (42%)
- JavaScript (33%)
- Svelte (23%)

**Pros**:
- Purpose-built for AI generation
- Modular pipeline approach
- Multiple framework support

**Cons**:
- No longer actively maintained
- Creator moved to new project (Cofounder)

**Claude Automation Potential**: ⭐⭐⭐
- Shows patterns for AI generation pipelines
- Could inform automation architecture
- Not a direct template to use

---

### Option 7: v0.diy (Open Source v0 Alternative)

**GitHub**: https://github.com/SujalXplores/v0.diy
**Stars**: 109 ⭐
**License**: Open source

**Description**: Self-hosted alternative to Vercel's v0.app.

**Features**:
- AI-powered component generation
- Real-time streaming code output
- Split-screen live preview
- Chat history persistence
- Voice input and image attachments

**Tech Stack**:
- Next.js 16 + React 19
- TypeScript, Tailwind CSS
- PostgreSQL + Drizzle ORM
- NextAuth.js

**Pros**:
- Full AI generation pipeline
- Self-hosted (full control)
- Modern tech stack

**Cons**:
- Lower maturity (109 stars)
- Requires infrastructure setup
- Rate limiting built-in

**Claude Automation Potential**: ⭐⭐⭐⭐
- Shows how to build AI-powered generators
- Could be adapted for Claude integration
- Reference architecture for your automation

---

## Evaluation Matrix

| Criterion | Shadcn LP | Cruip | Next SaaS | Page UI | Launch UI | OpenV0 | v0.diy |
|-----------|-----------|-------|-----------|---------|-----------|--------|--------|
| Marketing Sections | 10/10 | 7/10 | 8/10 | 8/10 | 7/10 | 5/10 | 5/10 |
| License Freedom | 10/10 | 5/10 | 10/10 | 10/10 | 10/10 | 8/10 | 8/10 |
| Claude-Friendly Code | 9/10 | 8/10 | 7/10 | 9/10 | 8/10 | 7/10 | 8/10 |
| Modern Stack | 8/10 | 9/10 | 7/10 | 7/10 | 10/10 | 7/10 | 10/10 |
| Community/Stars | 8/10 | 10/10 | 8/10 | 8/10 | 6/10 | 9/10 | 4/10 |
| Documentation | 8/10 | 8/10 | 9/10 | 8/10 | 7/10 | 6/10 | 7/10 |
| **Total** | **53** | **47** | **49** | **50** | **48** | **42** | **42** |

---

## Ranked Recommendations

### 1. Shadcn Landing Page (Score: 53/60) ⭐ TOP PICK

**Why**:
- Most comprehensive marketing sections (16 pre-built)
- MIT license allows full commercial use
- Shadcn/UI components are extremely well-documented
- Perfect component structure for Claude to understand and modify
- TypeScript + Tailwind = clean, predictable code generation

**Trade-offs**:
- No CMS/email integration (add separately)
- You gain: Maximum automation potential
- You lose: Out-of-box integrations

**Claude Automation Strategy**:
```
1. Clone template as base
2. Create JSON schema for page configuration
3. Claude generates section configurations
4. Render sections dynamically from config
```

**Next step**: `/specify "Shadcn Landing Page automation with Claude"`

---

### 2. Page UI (Score: 50/60)

**When to choose**:
- Need maximum flexibility in component selection
- Building multiple different page styles
- Want CLI tooling for quick setup

**Trade-offs**:
- More assembly required vs complete template
- Better for component-by-component generation

---

### 3. Next SaaS Starter (Score: 49/60)

**When to choose**:
- Need CMS integration out of the box
- Want built-in email/newsletter functionality
- Building a complete SaaS marketing site

**Trade-offs**:
- More complex setup
- Styled Components instead of Tailwind

---

## Claude Automation Architecture Recommendation

Based on this research, here's the recommended approach:

### Recommended Stack
```
Base Template:     Shadcn Landing Page
UI Components:     Shadcn/UI + Tailwind CSS
Content Schema:    JSON configuration files
AI Engine:         Claude (via API or Claude Code)
```

### Automation Flow
```
┌─────────────────────────────────────────────────────┐
│  1. User provides business/product description      │
│                       ↓                             │
│  2. Claude generates page configuration JSON        │
│     - Section order                                 │
│     - Content for each section                      │
│     - Color scheme / branding                       │
│                       ↓                             │
│  3. Template renders sections from config           │
│                       ↓                             │
│  4. User reviews and requests modifications         │
│                       ↓                             │
│  5. Claude modifies specific sections               │
│                       ↓                             │
│  6. Export final code / deploy                      │
└─────────────────────────────────────────────────────┘
```

### Key Files to Study in Shadcn Landing Page
```
src/
├── components/
│   ├── Hero.tsx          # Main value proposition
│   ├── Features.tsx      # Feature grid
│   ├── Testimonials.tsx  # Social proof
│   ├── Pricing.tsx       # Conversion section
│   ├── FAQ.tsx           # Objection handling
│   ├── Newsletter.tsx    # Lead capture
│   └── CTA.tsx           # Call to action
└── App.tsx               # Section composition
```

---

## Resources Gathered

**Primary Templates**:
- [Shadcn Landing Page](https://github.com/leoMirandaa/shadcn-landing-page) - Top recommendation
- [Cruip Simple Light](https://github.com/cruip/tailwind-landing-page-template) - High-quality design
- [Next SaaS Starter](https://github.com/Blazity/next-saas-starter) - Full-featured

**Component Libraries**:
- [Page UI](https://github.com/danmindru/page-ui) - Copy-paste components
- [Launch UI](https://github.com/launch-ui/launch-ui) - Modern components

**AI Generation References**:
- [OpenV0](https://github.com/raidendotai/openv0) - AI generation patterns
- [v0.diy](https://github.com/SujalXplores/v0.diy) - Self-hosted AI generator

**GitHub Topics for Exploration**:
- [landing-page](https://github.com/topics/landing-page)
- [lead-generation](https://github.com/topics/lead-generation)
- [saas-landing-page](https://github.com/topics/saas-landing-page)

---

## Next Steps

```bash
# Recommended: Start with Shadcn Landing Page
git clone https://github.com/leoMirandaa/shadcn-landing-page.git

# Then specify automation approach
/specify "Claude-powered landing page generator using Shadcn template"

# Alternative: Compare Page UI vs Shadcn
/what-if "compare Shadcn Landing Page vs Page UI for automation"
```

---

## Summary for Quick Reference

| If you want... | Use this template |
|----------------|-------------------|
| Most marketing sections | Shadcn Landing Page |
| Best design quality | Cruip Simple Light |
| Built-in CMS + email | Next SaaS Starter |
| Component flexibility | Page UI |
| Latest tech stack | Launch UI |
| AI generation reference | OpenV0 / v0.diy |
