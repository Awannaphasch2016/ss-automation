# Research: Website Style Cloning Analysis

**Date**: 2026-01-14
**Focus**: Replicating jousefmurad.com and automatisierungen.de styles
**Status**: Complete

---

## Executive Summary

Both websites are **German B2B consultant/agency landing pages** targeting similar audiences (agencies, coaches, service providers). They share a **dark theme aesthetic** with gold/yellow accent colors and focus heavily on **lead generation through consultation booking CTAs**.

### Key Finding: Different Platforms, Similar Goals

| Attribute | jousefmurad.com | automatisierungen.de |
|-----------|-----------------|----------------------|
| **Platform** | Framer | Webflow |
| **Primary Color** | Gold (#DAC5A7) | Yellow (#F7C10B) |
| **Background** | Dark (#0E0E0E) | Dark (#222222) / White sections |
| **Typography** | Satoshi + Gambetta (elegant) | System-ui (clean) |
| **Style** | Premium personal brand | Direct-response sales |
| **Animations** | Framer Motion (subtle) | Minimal CSS |

---

## Site 1: jousefmurad.com (Framer)

### Visual Identity

**Color Palette**:
- Background: `rgb(14, 14, 14)` - Near black
- Primary accent: `rgb(218, 197, 167)` - Warm gold/champagne
- Text variations: Gold at 60%, 15%, 10% opacity for hierarchy
- Green indicator: `rgb(78, 255, 59)` - "Available" status

**Typography**:
- Headings: **Satoshi Light** (48px, weight 400, 1.3 line-height)
- Accent headings: **Gambetta Light Italic** - Elegant serif for emphasis
- Body: **Satoshi Regular** (13px)
- Letter spacing: 1px on headings (adds sophistication)

### Page Structure & Customer Journey

```
1. Hero Section (1056px)
   - Circular headshot (premium personal branding)
   - "AI Consultant & Engineer" title
   - Mix of sans-serif + italic serif fonts
   - "Let's Talk" CTA in navbar (Calendly link)

2. Logo Marquee (146px)
   - Client logos in infinite scroll
   - Social proof immediately after hero

3. Services Section (459px)
   - Cards with subtle borders
   - Gold accent color highlights

4. Selected Work (case studies)
   - Two-column card grid
   - Dark cards with company logos
   - Hover effects on cards

5. Process/How We Work
   - Numbered steps (01, 02, 03)
   - Timeline-style layout
   - "FREE 30 MIN CONSULTATION" badge
   - "1 HOUR" time indicators

6. Testimonials
   - Company logo + quote
   - Headshot + name + title
   - Two-column layout

7. CTA Section
   - "Strategies that leave a lasting impression!"
   - Calendar booking integration

8. Footer
   - Signature logo
   - Social links
   - Navigation
```

### Key Conversion Elements

- **Sticky "AVAILABLE" indicator** (bottom-left) - Shows availability status
- **"Let's Talk" CTA** in navbar throughout scroll
- **Calendly integration** for instant booking
- **Trust badges**: Client logos, testimonials with photos
- **Process transparency**: Shows exactly what working together looks like

### Technical Implementation

- **Framework**: Framer (React-based)
- **Animations**: Framer Motion for scroll-triggered effects
- **Fonts**: Custom (Satoshi, Gambetta) - Premium feel
- **Images**: WebP format, optimized
- **Layout**: CSS Grid/Flexbox via Framer's design tools

---

## Site 2: automatisierungen.de (Webflow)

### Visual Identity

**Color Palette**:
- Background: `rgb(255, 255, 255)` white + `rgb(17, 17, 17)` dark sections
- Primary CTA: `rgb(247, 193, 11)` - Bright yellow
- Text: `rgb(34, 34, 34)` - Dark gray
- Accent: Red for "problem" sections (striking contrast)

**Typography**:
- Headings: **System-ui** (48-51px, weight 600-700)
- Body: **System-ui** (14px, weight 400)
- Approach: Clean, highly readable, fast-loading

### Page Structure & Customer Journey

```
1. Hero Section (994px)
   - Strong value prop: "Bis zu 50% Gewinnmarge"
   - Founder photo with floating service tags
   - 3 benefit checkmarks (Drastisch mehr Marge, Zufriedenere Kunden, Mehr Zeit)
   - Yellow CTA: "Kostenlose Prozess-Analyse buchen"
   - Trust badges: Agentur-Score 5.0 rating

2. Logo Marquee
   - Client/partner logos
   - Continuous scroll animation

3. Problem Agitation Section
   - "Das Umsatz-Stress-Dilemma" - Pain points
   - Timeline/steps showing current struggles

4. False Solutions Section (dark background)
   - "Diese Ansätze lösen dein Problem nicht"
   - Red-bordered cards showing what DOESN'T work
   - Zapier, Make & n8n mentioned as incomplete solutions

5. Solution Section
   - "Ein Fließband-Business bringt dich voran"
   - Shows the transformation

6. Services Tabs Section
   - Vertrieb, Marketing, Fulfillment, Support, Controlling, Backoffice
   - Tab-based navigation
   - Detailed breakdown per service

7. Case Studies/Testimonials
   - Video testimonials
   - Results-focused

8. Team Section
   - Team photos
   - Credentials

9. FAQ Accordion
   - Common questions
   - Expandable answers

10. Final CTA
    - Repeat of "Kostenlose Prozess-Analyse buchen"

11. Footer
    - Navigation links
    - Legal pages
```

### Key Conversion Elements

- **Repeated CTA**: Yellow "Kostenlose Prozess-Analyse buchen" appears 6+ times
- **Problem-Agitate-Solve structure**: Classic direct response copywriting
- **Trust indicators**: 5.0 Agentur-Score, client logos, testimonials
- **Tabbed services**: Clear categorization of offerings
- **Red contrast**: Used for "false solutions" - visual pattern interrupt

### Technical Implementation

- **Framework**: Webflow
- **Class naming**: BEM-like (`section_hero1`, `cta47_component`)
- **Animations**: Webflow interactions (minimal)
- **Fonts**: System fonts (fast loading)
- **Structure**: Webflow's Client-First methodology

---

## Design Pattern Comparison

### Shared Patterns (Both Sites)

| Pattern | Purpose | Implementation |
|---------|---------|----------------|
| Dark hero background | Premium feel, focus on content | Black/near-black with light text |
| Gold/yellow accent | Warmth, trust, premium signal | CTAs, highlights, borders |
| Client logo marquee | Social proof | Infinite horizontal scroll |
| Founder photo in hero | Personal brand, trust | Professional headshot |
| Process/timeline | Transparency, reduce uncertainty | Numbered steps |
| Testimonials with photos | Social proof with faces | Quote + photo + title |
| Sticky/repeated CTA | Conversion optimization | Throughout page |
| FAQ section | Objection handling | Accordion style |

### Differentiating Patterns

| jousefmurad.com | automatisierungen.de |
|-----------------|----------------------|
| Elegant, understated | Bold, direct-response |
| Signature logo | Text-based logo |
| Serif accent fonts | System fonts only |
| Subtle animations | Minimal animations |
| Single CTA style | Aggressive CTA repetition |
| Personal brand focus | Agency brand focus |
| English content | German content |

---

## Template Matching Analysis

Based on the previous research (`.claude/research/2026-01-14-marketing-landing-page-templates.md`), here's how templates match:

### Best Match: Framer (for jousefmurad.com style)

**Recommended approach**: Use Framer directly or replicate with:

1. **Page UI** (1.6k stars) - Best code-based option
   - Copy-paste components
   - Dark theme support
   - Tailwind CSS (easy to customize)
   - Missing: Italic serif font mixing, Framer-quality animations

2. **Shadcn Landing Page** (1.8k stars) - Good structure
   - 16 pre-built sections
   - Needs: Custom font integration, animation additions
   - Dark mode built-in

### Best Match: Webflow style (for automatisierungen.de style)

**Recommended approach**: Use Webflow directly or replicate with:

1. **Next SaaS Starter** (1.7k stars) - Closest structural match
   - CMS integration (content management like Webflow)
   - Blog/content sections
   - Needs: Yellow accent color, tabbed content

2. **Cruip Simple Light** (4.4k stars) - Design quality
   - Professional polish
   - Figma files included
   - Needs: Dark sections, more aggressive CTAs

---

## Recommended Template for Both Styles

### Winner: Custom Build with Shadcn Landing Page Base

**Reasoning**:
1. Both sites use **similar section types** that Shadcn Landing Page provides
2. **Dark theme** is built-in
3. **Component structure** allows mixing elements from both styles
4. **TypeScript + Tailwind** = easy customization for Claude

### Implementation Strategy

```
Base: Shadcn Landing Page (https://github.com/leoMirandaa/shadcn-landing-page)

Modifications needed:

For jousefmurad.com style:
├── Add custom fonts (Satoshi, Gambetta)
├── Implement gold color palette (#DAC5A7)
├── Add "AVAILABLE" status indicator
├── Create signature-style logo component
├── Add Framer Motion for subtle animations
└── Style testimonials with company logos

For automatisierungen.de style:
├── Use system fonts (faster, cleaner)
├── Implement yellow CTA (#F7C10B)
├── Create tabbed services section
├── Add problem/solution sections with red accents
├── Repeat CTA button throughout page
└── Add FAQ accordion
```

### Alternative: Framer + Webflow Templates

If you prefer no-code/low-code:

1. **For jousefmurad.com style**:
   - Use Framer directly
   - Start with Framer's "Personal" or "Portfolio" templates
   - Framer has built-in scroll animations

2. **For automatisierungen.de style**:
   - Use Webflow directly
   - Start with Webflow's "Agency" templates
   - Relume.io has similar component library

---

## Claude Automation Architecture

### For Generating Sites Like These

```python
# Page Configuration Schema
page_config = {
    "style": "jousefmurad" | "automatisierungen",
    "brand": {
        "name": str,
        "tagline": str,
        "logo_type": "signature" | "text" | "icon",
        "primary_color": str,  # hex
        "accent_color": str,
    },
    "hero": {
        "headline": str,
        "subheadline": str,
        "cta_text": str,
        "cta_link": str,
        "photo_url": str,
        "benefits": list[str],  # 3 bullet points
    },
    "social_proof": {
        "logos": list[str],  # Client logo URLs
        "rating": float,  # Optional: 5.0 rating
    },
    "services": list[{
        "title": str,
        "description": str,
        "icon": str,
    }],
    "process": list[{
        "step": int,
        "title": str,
        "description": str,
        "duration": str,  # e.g., "1 HOUR"
    }],
    "testimonials": list[{
        "company_logo": str,
        "quote": str,
        "author_name": str,
        "author_title": str,
        "author_photo": str,
    }],
    "faq": list[{
        "question": str,
        "answer": str,
    }],
}
```

### Generation Flow

```
1. User provides:
   - Business description
   - Target style (jousefmurad/automatisierungen)
   - Brand assets (logo, colors)

2. Claude generates:
   - page_config JSON
   - Copy for all sections
   - Color palette based on style

3. Template renders:
   - Sections from config
   - Applies style-specific CSS
   - Outputs deployable code

4. User reviews:
   - Requests modifications
   - Claude updates specific sections

5. Export:
   - Static HTML/CSS/JS
   - Or Next.js project
```

---

## Key Techniques to Replicate

### Visual Techniques

1. **Typography Hierarchy**:
   ```css
   /* jousefmurad style */
   h1 { font-family: "Satoshi Light"; font-size: 48px; letter-spacing: 1px; }
   h1 span.accent { font-family: "Gambetta Light Italic"; }

   /* automatisierungen style */
   h1 { font-family: system-ui; font-size: 51px; font-weight: 600; }
   ```

2. **Gold/Yellow Accent System**:
   ```css
   /* jousefmurad */
   --accent: rgb(218, 197, 167);
   --accent-60: rgba(218, 197, 167, 0.6);
   --accent-15: rgba(218, 197, 167, 0.15);

   /* automatisierungen */
   --accent: rgb(247, 193, 11);
   --cta-bg: var(--accent);
   ```

3. **Dark Section Transitions**:
   ```css
   .section-dark {
     background: rgb(14, 14, 14);
     color: white;
   }
   .section-light {
     background: white;
     color: rgb(34, 34, 34);
   }
   ```

### Conversion Techniques

1. **Sticky availability indicator** (jousefmurad)
2. **Repeated CTA buttons** (automatisierungen - 6+ times)
3. **Problem-Agitate-Solve** copywriting structure
4. **Social proof stacking**: Logos → Ratings → Testimonials → Case studies
5. **Process transparency**: Show exactly what working together looks like
6. **FAQ objection handling**: Address common concerns

### Animation Techniques

1. **Logo marquee**: CSS animation or Swiper.js
2. **Scroll reveal**: Intersection Observer or Framer Motion
3. **Hover effects**: Transform + transition on cards
4. **Tab transitions**: Smooth content swapping

---

## Next Steps

```bash
# Option 1: Use Shadcn Landing Page as base
git clone https://github.com/leoMirandaa/shadcn-landing-page.git
cd shadcn-landing-page
# Customize for desired style

# Option 2: Use Framer directly (jousefmurad style)
# Go to framer.com, start from template

# Option 3: Use Webflow directly (automatisierungen style)
# Go to webflow.com, use Agency template

# Option 4: Create custom Next.js with Page UI components
npx @page-ui/wizard
# Select components matching the analysis
```

---

## Summary: Template Recommendation

| If replicating... | Best Template | Why |
|-------------------|---------------|-----|
| jousefmurad.com | **Framer** (native) or **Page UI** (code) | Elegant animations, custom fonts, personal brand feel |
| automatisierungen.de | **Webflow** (native) or **Next SaaS Starter** (code) | Direct-response style, CMS-like content, tabbed sections |
| **Both styles** (flexible) | **Shadcn Landing Page** | Most sections available, dark mode, highly customizable |

**For Claude automation**: Shadcn Landing Page is the best base because:
1. Clear component boundaries
2. JSON-configurable content
3. TypeScript for type safety
4. Tailwind for easy style customization
5. MIT license for commercial use
