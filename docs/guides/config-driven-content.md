# Config-Driven Content Pattern

**Pattern**: Centralize all editable content in a single configuration file

**Category**: Frontend Architecture

**Source**: Landing page implementation (2026-01-14) using Shadcn template

---

## Overview

### Problem

Content scattered across components creates maintenance burden:
- Strings duplicated (company name appears in 5 places)
- Non-developers can't edit copy
- Inconsistencies creep in over time
- A/B testing requires code changes

### Solution

Single configuration file exports all editable content:

```typescript
// src/config/content.ts
export const siteConfig = {
  name: "Company Name",
  tagline: "Value proposition here",
};

export const services = [...];
export const testimonials = [...];
```

Components import from config:

```tsx
import { siteConfig } from "@/config/content";
<h1>{siteConfig.name}</h1>
```

---

## Core Pattern

### File Structure

```
src/
├── config/
│   └── content.ts    # ALL editable content
├── components/
│   ├── Hero.tsx      # Imports from config
│   ├── Services.tsx  # Imports from config
│   └── ...
```

### Config Organization

```typescript
// src/config/content.ts

// ============================================
// Site Configuration (global)
// ============================================
export const siteConfig = {
  name: "Your Name",
  title: "Your Title",
  titleAccent: "& Specialty",
  tagline: "Your value proposition",
  cta: {
    text: "Get Started",
    href: "https://calendly.com/...",
  },
};

// ============================================
// Typed Arrays (services, testimonials, etc.)
// ============================================
export interface Service {
  title: string;
  description: string;
  icon: string;
}

export const services: Service[] = [
  {
    title: "Service Name",
    description: "What it does...",
    icon: "Zap",
  },
];
```

---

## Benefits

### 1. Single Source of Truth

```typescript
// Before: Company name in 5 places
// Hero.tsx
<h1>Acme Corp</h1>
// Footer.tsx
<span>Acme Corp</span>
// Navbar.tsx
<Logo>Acme Corp</Logo>

// After: Company name in 1 place
// config/content.ts
export const siteConfig = { name: "Acme Corp" };
// All components import siteConfig.name
```

### 2. Non-Developer Editing

Content editors only touch one file:
```typescript
// Just edit content.ts
export const tagline = "New tagline here";
```

No need to understand React components.

### 3. Type Safety

TypeScript catches content errors:
```typescript
export interface Service {
  title: string;
  description: string;
  icon: string;
}

const services: Service[] = [
  { title: "Test" },  // Error: missing description, icon
];
```

### 4. Easy A/B Testing

```typescript
const variant = getABVariant();

export const siteConfig = {
  tagline: variant === 'A'
    ? "Transform your business"
    : "Scale with automation",
};
```

---

## Implementation

### Step 1: Create Config File

```typescript
// src/config/content.ts
export const siteConfig = {
  name: "Your Name",
  title: "Your Title",
  tagline: "Your value proposition",
  cta: {
    text: "Get Started",
    href: "/signup",
  },
};

export const navLinks = [
  { label: "Services", href: "#services" },
  { label: "About", href: "#about" },
];
```

### Step 2: Add TypeScript Interfaces

```typescript
export interface Service {
  title: string;
  description: string;
  icon: string;
}

export const services: Service[] = [
  {
    title: "AI Automation",
    description: "Automate repetitive tasks...",
    icon: "Bot",
  },
];
```

### Step 3: Update Components

```tsx
// Before
export const Hero = () => (
  <h1>Welcome to Our Platform</h1>
);

// After
import { siteConfig } from "@/config/content";

export const Hero = () => (
  <h1>Welcome to {siteConfig.name}</h1>
);
```

### Step 4: Handle Dynamic Icons

```tsx
import * as Icons from "lucide-react";

const iconMap: Record<string, React.ComponentType> = {
  Bot: Icons.Bot,
  Zap: Icons.Zap,
  Send: Icons.Send,
};

const Icon = iconMap[service.icon] || Icons.HelpCircle;
```

---

## Content Sections Checklist

Standard landing page sections:

- [ ] `siteConfig` - Name, title, tagline, CTA
- [ ] `navLinks` - Navigation menu
- [ ] `clientLogos` - Social proof logos
- [ ] `services` - Service offerings
- [ ] `processSteps` - How it works
- [ ] `testimonials` - Customer quotes
- [ ] `faqItems` - FAQ questions/answers
- [ ] `footerLinks` - Footer navigation
- [ ] `aboutContent` - About section

---

## Anti-Patterns

### 1. Logic in Config

```typescript
// DON'T: Logic in config
export const greeting = () => `Hello ${getName()}`;

// DO: Pure data in config
export const greetingTemplate = "Hello {name}";
```

### 2. Deep Nesting

```typescript
// DON'T: Deep nesting
export const config = {
  sections: {
    hero: {
      content: {
        title: { text: "Hello" }
      }
    }
  }
};

// DO: Flat structure
export const heroTitle = "Hello";
```

### 3. Component References

```typescript
// DON'T: Components in config
export const icon = <BotIcon />;

// DO: Icon names/strings
export const icon = "Bot";  // Resolve in component
```

---

## Real-World Example

From landing-page implementation:

```typescript
// src/config/content.ts (excerpt)

export const siteConfig = {
  name: "Your Name",
  title: "AI Consultant",
  titleAccent: "& Engineer",
  tagline: "We implement intelligent automation...",
  cta: {
    text: "Let's Talk",
    href: "https://calendly.com/your-link/30min",
  },
  available: true,
};

export const testimonials: Testimonial[] = [
  {
    companyLogo: "/logos/company-a.svg",
    quote: "One of the most valuable investments!",
    description: "Their team understood our goals...",
    author: {
      name: "John Smith",
      title: "CEO at Company A",
      image: "/avatars/john.jpg",
    },
  },
];
```

Components import and render:

```tsx
// components/Testimonials.tsx
import { testimonials } from "@/config/content";

export const Testimonials = () => (
  <section>
    {testimonials.map((t, i) => (
      <TestimonialCard key={i} {...t} />
    ))}
  </section>
);
```

---

## Migration Guide

### 1. Audit Existing Content

```bash
# Find hardcoded strings
grep -r "Lorem" src/
grep -r "Company Name" src/
grep -r "placeholder" src/
```

### 2. Extract to Config

Move each hardcoded string to appropriate config section.

### 3. Update Imports

Replace hardcoded values with config imports.

### 4. Verify

```bash
# No hardcoded content should remain
grep -r "Lorem" src/
# Should return empty
```

---

## Related

- **Skill**: [template-cloning](../../.claude/skills/template-cloning/) - Full template cloning workflow
- **Pattern**: Style Extraction - Extract design tokens from reference sites
- **Principle**: Configuration Variation Axis (#23) - Choose config mechanism by what varies
