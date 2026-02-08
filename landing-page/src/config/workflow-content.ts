/**
 * Workflow Page Content Configuration
 * Client-facing fulfillment process walkthrough
 */

export const workflowSteps = [
  {
    number: 1,
    title: "Tell Us About You",
    description: "Share some basics so we can prepare for your project.",
    path: "/workflow/intake",
  },
  {
    number: 2,
    title: "Schedule Your Interview",
    description: "Pick a time that works for you.",
    path: "/workflow/schedule",
  },
  {
    number: 3,
    title: "The Interview",
    description: "A focused conversation about your business and goals.",
    path: "/workflow/interview",
  },
  {
    number: 4,
    title: "Your Deliverables",
    description: "Everything we built for you, ready to go.",
    path: "/workflow/deliverables",
  },
];

export const intakeForm = {
  heading: "Let's get started",
  subheading: "Fill out the basics below so we know who we're working with.",
  fields: {
    name: { label: "Full Name", placeholder: "John Smith" },
    email: { label: "Email", placeholder: "john@company.com" },
    company: { label: "Company Name", placeholder: "Acme Corp" },
    about: {
      label: "What does your business do?",
      placeholder:
        "Tell us a bit about your business — what you offer, who you serve, and what makes you different.",
    },
  },
  cta: "Continue",
};

export const scheduleInterview = {
  heading: "Pick a date & time",
  subheading:
    "Choose a slot that works for you. We'll send a confirmation to your email.",
  timeSlots: ["10:00 AM", "11:30 AM", "1:00 PM", "2:30 PM", "4:00 PM"],
  confirmationMessage:
    "A calendar invite and confirmation will be sent to your email.",
  cta: "Confirm & Continue",
};

export const interviewStep = {
  heading: "Your Interview",
  subheading:
    "This is where we dig into the details — your business, your audience, your goals.",
  topics: [
    {
      title: "Business Overview",
      description: "What you do, who you serve, and your unique value",
    },
    {
      title: "Target Audience",
      description: "Who your ideal customers are and where to find them",
    },
    {
      title: "Goals & Objectives",
      description: "What success looks like for this campaign",
    },
    {
      title: "Brand & Messaging",
      description: "Your voice, tone, and key messages",
    },
    {
      title: "Competitive Landscape",
      description: "Who you're up against and how you stand out",
    },
  ],
  duration: "~30 minutes",
  cta: "Complete Interview",
};

export const deliverablesStep = {
  heading: "You're all set",
  subheading: "Here's everything we created for you.",
  items: [
    {
      title: "Your Landing Page",
      description:
        "A fully built, conversion-optimized landing page tailored to your business.",
      linkText: "View Your Website",
      href: "#",
      icon: "Globe",
    },
    {
      title: "Your Ad Campaigns",
      description:
        "Ready-to-launch Meta & Google ad campaigns with targeting, copy, and creatives.",
      linkText: "View Your Ads",
      href: "#",
      icon: "Megaphone",
    },
  ],
  closing: "We'll be in touch with next steps. Welcome aboard.",
};
