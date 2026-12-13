---
name: "Hustle Design System"
description: "Calm, focused, diagnostic-first dark and light design system for Hustle — an AI-powered prerequisite mapping and root-cause study application."
---

## Overview

Hustle is a calm, focused, intelligent study workspace designed to show students *why* they are stuck by mapping prerequisite concepts and diagnosing root causes behind wrong answers. The visual language avoids childish gamification, cartoon mascots, and generic stock imagery in favor of crisp geometric clarity, generous whitespace, and restrained semantic color.

Light mode (`#F7F8FB` canvas, `#FFFFFF` surfaces) is the primary experience for crisp daytime readability, paired with a dark mode (`#0B0F1A` canvas, `#141A2A` surfaces). Every mastery status pairs color with an outlined Lucide-style icon and explicit text label—never color alone.

## Colors

Brand accents and semantic mastery colors remain consistent across modes, while background, surface, border, and text roles adapt cleanly between dark and light themes.

- **Primary Accent (Indigo-Violet):** `#7C5CFF` for primary actions, active navigation indicators, and focus rings.
- **Secondary Accent (Cyan):** `#4CC9F0` for secondary diagnostic highlights and graph connections.
- **Mastery Statuses (always paired with icon + label):**
  - **Mastered (`#2ECC71`):** Paired with `check-circle` icon.
  - **Learning (`#F5B942`):** Paired with `half-filled-circle` icon.
  - **Weak (`#FF5C5C`):** Paired with `alert-triangle` icon.
  - **Not tested (`#6B7280`):** Paired with `dashed-circle` icon.

```yaml
colors:
  accent-indigo: "#7C5CFF"
  accent-cyan: "#4CC9F0"
  mastered: "#2ECC71"
  learning: "#F5B942"
  weak: "#FF5C5C"
  untested: "#6B7280"
  light:
    background: "#F7F8FB"
    surface: "#FFFFFF"
    on-surface: "#0F172A"
    surface-alt: "#EEF0F6"
    on-surface-muted: "#475569"
    border: "#E6E8F0"
    primary: "#7C5CFF"
    on-primary: "#0C0C0C"
    primary-hover: "#6A48F5"
    primary-tint: "#EDE9FE"
    on-primary-tint: "#4C1D95"
    mastered: "#1E8449"
    learning: "#9A6B00"
    weak: "#C62828"
  dark:
    background: "#0B0F1A"
    surface: "#141A2A"
    on-surface: "#F1F5F9"
    surface-alt: "#1B2236"
    on-surface-muted: "#94A3B8"
    border: "#232B3F"
    primary: "#7C5CFF"
    on-primary: "#0C0C0C"
    primary-hover: "#6A48F5"
    primary-tint: "#1F1A3D"
    on-primary-tint: "#C4B5FD"
```

## Typography

Headings use **Plus Jakarta Sans** (semibold/bold) for geometric precision and warmth; body copy, controls, and diagnostic explanations use **Inter** (regular/medium) for effortless reading density. Icons use crisp inline outlined SVGs in the **Lucide** style (`stroke-width: 1.75`, `stroke: currentColor`, `fill: none`)—never filled emojis.

```yaml
typography:
  headline-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 44px
    letterSpacing: -0.5px
  headline-lg-mobile:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.3px
  headline-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 28px
    fontWeight: 600
    lineHeight: 36px
    letterSpacing: -0.3px
  headline-sm:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 20px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.1px
  body-md:
    fontFamily: "Inter"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0px
  body-medium:
    fontFamily: "Inter"
    fontSize: 16px
    fontWeight: 500
    lineHeight: 24px
    letterSpacing: 0px
  label-md:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0.1px
  label-sm:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0.1px
```

## Layout & Spacing

Hustle uses an **8px grid system** with generous breathing room. Desktop (`1280px`) pairs a persistent `240px` left sidebar with a fluid content canvas; Mobile (`360px`) transitions to a compact header and a fixed bottom tab bar with the 5 core destinations (Dashboard, Map, Quiz, Gaps, Revision).

```yaml
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 32px
  2xl: 48px
  3xl: 64px
```

## Elevation & Depth

Hierarchy is established primarily through surface contrast (`background` vs. `surface` vs. `surface-alt`) and crisp `1px` borders (`#232B3F` in dark mode, `#E6E8F0` in light mode) paired with soft ambient shadows. Subtle glassmorphism (`backdrop-blur-md` over translucent surfaces) is reserved strictly for overlays, floating side panels, and modals—never applied to standard cards or navigation bars.

## Shapes

Cards and major containers use a `16px` (`lg`) corner radius; interactive buttons, inputs, and list rows use `10px` (`md`); pills, badges, and circular icon buttons use `full` (`9999px`).

```yaml
rounded:
  sm: 6px
  DEFAULT: 8px
  md: 10px
  lg: 16px
  full: 9999px
```

## Motion & Micro-interaction

Interactions feel immediate and calm. Hover and active states respond within `120ms`, while slide-over diagnosis panels and modals decelerate smoothly over `220ms`. All motion honors `prefers-reduced-motion: reduce` and animates only `transform`, `opacity`, and color properties.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 220ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Voice & Content Strategy

- **Tone:** Calm, analytical, encouraging without hype. Speaks plainly about concepts and root causes.
- **Capitalisation:** Sentence case for headings, labels, and empty states; clear action-verb phrases on buttons (`Analyze Chapter`, `Start Quiz`, `Practice Now`).
- **States:** Every data-driven screen provides explicit Loading (skeleton), Empty, Error (with retry/recovery), and Success states.
- **Numbers:** Tabular numerals (`tabular-nums`) for percentages, streaks, scores, and timestamps.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
- **Modal** → `@components/modal.html` — `modal-standard`, `modal-alert`, `modal-drawer`
- **Skeleton** → `@components/skeleton.html` — `skeleton-text`, `skeleton-card`
- **Tabs** → `@components/tabs.html` — `tabs-horizontal`, `tabs-with-icon`
- **Toast** → `@components/toast.html` — `toast-success`
- **Tooltip** → `@components/tooltip.html` — `tooltip-standard`, `tooltip-dismissible`
