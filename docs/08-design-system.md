# Hustle: Design System (v2)

Source of truth for all frontend work. Tokens, components, and screen status.
Frontend agent ee doc ni follow cheyyali; design lo deviation unte docs/00-open-questions.md lo rayali.

## 1. Principles
- Calm, focused, diagnostic-first. No gamification, no mascots, no stock photos.
- Every mastery status = color + icon + text label. Color alone never.
- Light mode is primary; dark mode is a full variant.
- Readiness is always labeled "estimate" with coverage ("Based on 10 of 14 concepts tested").

## 2. Color tokens

Brand and mastery (same in both modes, used for fills, borders, dots, icons):

| Token | Hex | Use |
|---|---|---|
| accent-indigo | #7C5CFF | primary actions, focus ring, active nav |
| accent-cyan | #4CC9F0 | graph connections, secondary highlights |
| mastered | #2ECC71 | fills, dots, borders, icons |
| learning | #F5B942 | fills, dots, borders, icons |
| weak | #FF5C5C | fills, dots, borders, icons |
| untested | #6B7280 | dashed-circle icon, dots |

Text-safe variants (use ONLY for text on light backgrounds):

| Token | Hex | Contrast target |
|---|---|---|
| light-mastered | #1E8449 | >= 4.5:1 on #FFFFFF |
| light-learning | #9A6B00 | >= 4.5:1 on #FFFFFF |
| light-weak | #C62828 | >= 4.5:1 on #FFFFFF |

Dark mode text uses the original mastery colors (already AA on #141A2A).

Surfaces:

| Token | Light | Dark |
|---|---|---|
| background | #F7F8FB | #0B0F1A |
| surface | #FFFFFF | #141A2A |
| surface-alt | #EEF0F6 | #1B2236 |
| border | #E6E8F0 | #232B3F |
| on-surface | #0F172A | #F1F5F9 |
| on-surface-muted | #475569 | #94A3B8 |
| primary | #7C5CFF | #7C5CFF |
| primary-hover | #6A48F5 | #6A48F5 |
| primary-tint | #EDE9FE | #1F1A3D |
| on-primary-tint | #4C1D95 | #C4B5FD |
| on-primary | #0C0C0C | #0C0C0C |

## 3. Mastery status rules

| Status | Range (score) | Color | Icon | Label |
|---|---|---|---|---|
| Mastered | >= 0.70 | mastered | check-circle-2 | Mastered |
| Learning | 0.40 to 0.69 | learning | circle-dot | Learning |
| Weak | < 0.40 | weak | alert-triangle | Weak |
| Not tested | no attempts | untested | circle-dashed | Not tested |

Boundary rule: 41% = Learning (yellow). 32% = Weak (red). Thresholds come from doc 06 config, never hardcoded in UI.

## 4. Typography

| Token | Font | Size / line | Weight | Use |
|---|---|---|---|---|
| headline-lg | Plus Jakarta Sans | 36 / 44 | 700 | desktop hero |
| headline-lg-mobile | Plus Jakarta Sans | 28 / 36 | 700 | mobile hero |
| headline-md | Plus Jakarta Sans | 28 / 36 | 600 | section titles |
| headline-sm | Plus Jakarta Sans | 20 / 28 | 600 | card titles |
| body-md | Inter | 16 / 24 | 400 | paragraphs |
| body-medium | Inter | 16 / 24 | 500 | buttons, emphasis |
| label-md | Inter | 13 / 18 | 500 | chips, metadata |
| label-sm | Inter | 13 / 18 | 400 | captions |

Numbers (percentages, scores, streaks, timestamps) use `tabular-nums`.

## 5. Spacing, radius, elevation, motion

- Spacing (8px grid): xs 4, sm 8, md 16, lg 24, xl 32, 2xl 48, 3xl 64.
- Radius: sm 6, DEFAULT 8, md 10 (buttons, inputs, rows), lg 16 (cards), full (pills, icon buttons).
- Elevation: surface contrast + 1px border. Shadow only on floating panels.
- Glass (`backdrop-blur-md` + translucent surface): only diagnosis panel, concept sheet, modals. Never on cards or navbars.
- Motion: state change 120ms ease-out; surface enter 220ms cubic-bezier(0.2,0,0,1); surface exit 150ms cubic-bezier(0.3,0,1,1). Animate only transform, opacity, color. Respect prefers-reduced-motion.

## 6. Components

Each component needs these states: default, hover, focus-visible, active, disabled (where applicable), loading (where applicable).

| Component | Variants | Notes |
|---|---|---|
| Button | primary, secondary (outline), ghost, destructive, icon | Sizes: L 48px (primary CTA), M 40px (default), S 32px (inline). Loading keeps width. |
| Card | default, interactive | 16px radius, 1px border |
| Input | default, focus, error | Label above, helper below, error = weak border + text |
| Mastery badge | 4 statuses | Always icon + label + %; `tabular-nums` |
| Progress ring | default, mini | Use stroke-dasharray math: circumference 326.7 for r=52 |
| Progress bar | default | 6px height, pill |
| Skeleton | text, card, graph-node | Pulsing surface-alt blocks, same layout as final |
| Modal | standard, alert | Glass overlay, Cancel (ghost) + Confirm (primary or destructive) |
| Toast | success, error | Bottom-right desktop, bottom above tab bar mobile |
| Tooltip | standard, dismissible | Used for "Estimate" info |
| Tabs | horizontal, with-icon | Underline active state |
| Bottom tab bar (mobile) | 5 items | Dashboard, Map, Quiz, Gaps, Revision |
| Sidebar (desktop) | 240px | Same 5 items, active = primary-tint + left bar |

## 7. Required states per data screen
Loading (skeleton, same layout), Empty (icon + one line + one primary button), Error (alert icon + message + Retry), Success.

## 8. Screen inventory and status

| Screen | Mobile 360 | Desktop 1280 | Notes |
|---|---|---|---|
| Landing | done (01-landing) | pending | Projectile Motion 41% = learning (yellow) |
| Upload | done (02-upload) | pending | Default, selected, uploading, no-text, too-large |
| Processing | done (03-processing) | done (03-processing) | Progress + error |
| Knowledge Map | pending fix | pending | 41% must be yellow; add "Prerequisite for" / "Requires" labels; loading + empty states |
| Quiz + Diagnosis | done (05) | pending | Finished summary included |
| Gap Analysis | done (06) | pending | Projectile = learning, Vectors = weak |
| Revision | done (07) | pending | 2 tasks today |
| Dashboard | pending fix | pending | Coverage "10 of 14"; "2 tasks due today"; loading + error |

## 9. Known fixes before handoff
- Map: Projectile Motion yellow (border-learning/60, text-light-learning, circle-dot). Vectors red.
- Dashboard: "Based on 10 of 14 concepts tested." Mastered 3, Learning 4, Weak 3, Not tested 4.
- Revision and Dashboard task count both "2 tasks due today".
- Quiz progress 30% (3 of 10 answered) with "Question 4 of 10" label. Progress bar width matches.
- Landing "Root cause found" pill: border/icon stays weak (correct, Vectors is weak).

## 10. Production rules (frontend agent)
- Remove `min-h-[884px]`, `min-h-[1024px]`, `data-stitch-vh`, `data-design-text-token`. Use responsive classes.
- Remove Tailwind CDN script and `unpkg lucide`. Use Tailwind config in `frontend/tailwind.config.ts` and `lucide-react`.
- Move the tokens above into `tailwind.config.ts` `theme.extend` (same names as the HTML: `light-weak`, `dark-background`, etc.).
- Dark/light via `class` strategy (`darkMode: 'class'`), same as the prototypes.
- Fonts via `next/font/google` (Inter, Plus Jakarta Sans), not the Google Fonts link.
- Icons: lucide-react names match the prototypes (git-branch, check-circle-2, circle-dot, alert-triangle, circle-dashed, etc.).
- No secrets in frontend. `NEXT_PUBLIC_API_URL` only.

## 11. Source files
- Mobile prototypes: `docs/design/mobile/`
- Desktop prototypes: `docs/design/desktop/`
- Stitch export: `docs/design/pdf/`
- Component sheet: `docs/design/components/` (pending)
