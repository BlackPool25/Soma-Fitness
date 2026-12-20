# OSMIUM Design System — **Obsidian + Ember / Calibrated Instrument** (v3)

## 0. Research Log

- **Embedded refs (v1):** shortlisted Shopify (dark-first, neon signal, inset elevation), Linear (precision data density), Nike (bold athletic type). Picked `taste-skill` (execution discipline) + `shopify.md` (layered inset edges). Full log kept in git history.
- **Lazyweb (v1):** 2 queries, 8 screens downloaded, 3 viewed (Fitbod, Strava, Gentler). Grammar taken: range segmented controls, tinted stat tiles, consistency calendar, fixed bottom tabs. No pixels copied.
- **Imagen drafts:** skipped — `generate_image` is only used when the user explicitly requests imagery.
- **v2 redesign audit:** loaded `redesign-skill` + `interaction-skill`; reviewed every page at 1440×1000 and 390×844. Applied a surface pass: tighter 12 px cards, calmer sentence-case card titles, joined metric rail, square FAB, editorial login composition, removed uniform SaaS/Pill clutter.
- **v3 palette + type pass (current):** user invited a changed palette and fonts. Replaced the green-black/lime palette with a cool blue-black **Obsidian** substrate + warm bone type + one **Ember** signal-orange accent; replaced Barlow/Barlow Condensed with **Big Shoulders Display** (editorial display + gauges), **Instrument Sans** (UI/body) and **JetBrains Mono** (technical labels/chart axes/status strips). Audited mobile Nutrition button row and program overline wrapping; verified login and all 7 authenticated pages at 1440×1000 and 390×844 with zero console errors and zero horizontal overflow.

## 1. Atmosphere & Identity

**A calibrated sports-science instrument, not a SaaS dashboard.** Cool blue-black surfaces with hairline seams, bone-white editorial headlines, and one warm Ember signal. Numbers read like machined gauge readouts; technical labels read like lab-instrument legends; supporting copy stays calm in a modern neo-grotesk. The signature moments are:
1. **Login — “Your body is a system. Read it.”** A large editorial statement in Big Shoulders Display on the left over a concentric octagon + trajectory-line figure, three numbered capability notes and a hardware status line; a quiet, precise access column on the right.
2. **The Trajectory** — weigh-in dots under an Ember Kalman trend with a dashed forecast cone and goal line.
3. **The Metric Rail** — four micro-metrics joined in one surface with hairline dividers instead of four floating cards.
4. **The Type Trio** — oversized condensed display and tabular numerals, neutral UI sans body, and monospaced technical legends.

## 2. Color — Obsidian + Ember

| Role | Token | Value | Usage |
|---|---|---|---|
| Page ink | `--bg` | `#06080C` | Root background (cool blue-black) |
| Surface | `--surface` | `#0B0E13` | Cards |
| Surface raised | `--surface-raised` | `#11151C` | Hover, modals, active |
| Surface hover | `--surface-hover` | `#181D26` | Row/control hover |
| Field | `--field` | `#070A0E` | Inputs, well areas |
| Hairline | `--line` | `#1E242E` | Card borders, dividers |
| Hairline strong | `--line-strong` | `#303947` | Hover edges, focus support |
| Text primary | `--text` | `#F2EFE7` | Headlines, values (warm bone) |
| Text secondary | `--text-2` | `#A8B0BA` | Body/supporting copy (cool steel) |
| Text muted | `--text-3` | `#77828F` | Captions, metadata |
| **Ember** | `--ember` | `#FF6B2C` | Single accent: primary CTA, active nav rail, data signal, key numbers |
| Ember hover | `--ember-hover` | `#FF804D` | Hover on primary |
| Ember ink | `--ember-ink` | `#1A0902` | Text on Ember |
| Ember wash | `--ember-wash` | `rgba(255,107,44,.11)` | Active nav gradient, selected tiles |
| Ember glow | `--ember-glow` | `rgba(255,107,44,.24)` | Focus ring, input glow |
| Success | `--ok` | `#5FE0A0` | On target, PR, complete |
| Warning / carbs | `--warn` | `#F6C453` | Caution, carbs bars |
| Danger / fat | `--bad` | `#FF5D73` | Destructive, over-budget |
| Info / water | `--info` | `#67C7FF` | Water, steps |
| Violet / sleep | `--violet` | `#B5A6FF` | Sleep series |

Rules: no pure black/white; Ember is the only accent and stays precious (one primary action per view, active navigation, data highlight). Status colors only carry semantic meaning. Atmosphere: top-right Ember haze at ~7.5% + bottom-left ice-blue haze at ~4.5%; 28 px cool dot grid at 42% fading downward; noise only in the login art panel. Login art adds a subtle Ember underglow and ice-blue upper-right wash. No purple gradients, no neon glows.

## 3. Typography

Three self-hosted variable families via Fontsource (`@fontsource-variable/*`); no external font requests:

- **Big Shoulders Display Variable** (100–900; used 700–800) — display statements, page titles, sheet titles, metric numerals (tabular), brand wordmark. Narrow, tall industrial condensed cut.
- **Instrument Sans Variable** (400–700) — body, card titles (sentence case), buttons, forms, tables. Calm modern neo-grotesk.
- **JetBrains Mono Variable** (100–800; used 500–600) — overlines/kickers, field labels, badges, chart axes, nav indices, hardware status strips, login labels/meta. Used sparingly as the instrument legend.

| Role | Spec |
|---|---|
| Login display | Big Shoulders Display 800 uppercase, `clamp(76px, 8.7vw, 134px)`, line-height .8, tracking .012em; one phrase (`SYSTEM.`) in Ember |
| Mobile login display | Big Shoulders Display 800 uppercase, `clamp(44px, 12.6vw, 60px)`, line-height .84 |
| Page title | Big Shoulders Display 800 uppercase, `clamp(42px, 5.4vw, 64px)`, line-height .86, tracking .02em |
| Login panel title | Big Shoulders Display 800 uppercase, `clamp(52px, 5.4vw, 68px)`, line-height .86 |
| Card title | **Instrument Sans 600, 14.5 px, sentence case, tracking -.005em** — NOT condensed uppercase |
| Metric XL | Big Shoulders Display 800, `clamp(62px, 6.8vw, 92px)`, tabular |
| Metric M | Big Shoulders Display 700, 26–30 px, tabular |
| Overline / kicker | JetBrains Mono 600, 10 px, tracking .07–.1em, uppercase, muted (18 px Ember hairline tick in page headers) |
| Body | Instrument Sans 400, 14.5–15 px, line-height 1.55 |
| Small / helper | Instrument Sans 400/500, 11.5–13 px |
| Field labels | JetBrains Mono 600, 10 px, tracking .07em, uppercase |
| Badges / technical meta | JetBrains Mono 600, 9–9.5 px, tracking .04–.05em; login footer/status 8.5–9 px |
| Chart axes | JetBrains Mono 500, 9.5 px |

Rules: body copy ≤ 68ch where prose; card titles stay calm sentence case to balance loud uppercase display; tabular numerals everywhere data appears; no serif, no Inter; Big Shoulders is reserved for display/numerals — never for running prose.

## 4. Spacing & Layout

Base 4 px. Tokens `--s1..--s16` (4, 8, 12, 16, 20, 24, 32, 40, 48, 64). Radii: **cards 12 px, controls/inputs/buttons 9 px, chips/rows 6–8 px, pills 999 px**.

- **Shell:** desktop fixed sidebar **232 px** (numbered `01–07` nav, hairline brand block, `WORKSPACE` label, local-engine status line, quick add, user plate) + document-scroll main; max content ~1440 px; page padding 26–36 px desktop / 12–18 px mobile.
- **Page header:** editorial kicker + title + sub-line + right-aligned actions, separated from content by a full hairline with a 34 px Ember tick at the left.
- **Login:** desktop 2-column grid `1.16fr / 0.84fr`; left art panel (display headline, octagon/trajectory figure, three capability notes, hardware status), right access column (max 410 px, left-aligned, step row `ACCESS ——— RETURNING ATHLETE`). Mobile: compact brand + `YOUR BODY IS A SYSTEM.` hero above the form. No card around the form.
- **Mobile shell:** sticky slim top bar (mark + wordmark + rule + page context + bolt quick-add + square avatar), fixed bottom nav with Ember top indicator on active, **square 15 px-radius FAB** (not a generic circle).
- **Metric rail:** `.tile-row` is one surface with hairline dividers (`repeat(4,1fr)` desktop; 2×2 grid mobile with border rules) instead of four separate cards.
- **Nested content:** exercise rows inside a session/plan card use flat tinted rows (transparent border until hover), not another stack of bordered boxes.
- Surfaces collapse gracefully: single column at 375 px, zero horizontal overflow; long strings truncate or wrap (`overflow-wrap:anywhere`).

## 5. Components

- **Button:** primary Ember fill with inset top light + hover `translateY(-1px)` + 0.985 active scale; secondary translucent hairline; ghost; danger; icon. Sizes sm 34 px, md 42 px, lg 48–52 px. Full state set (hover/active/focus/disabled/loading).
- **Sheet / Modal:** bottom sheet mobile (radius 18 px top), centred 14 px modal desktop; gradient-lit top edge; grab handle, sticky head/foot, internal scroll; Esc/backdrop close; focus-visible.
- **PageHeader:** kicker + tick, title, sub, actions; bottom rule + 34 px Ember seam.
- **Metric rail / MiniTile / Stat:** one joined rail for the top four daily metrics; standalone mini tiles inside cards for secondary metrics; condensed tabular values.
- **Card:** 12 px radius, 1 px hairline, faint top gradient sheen, inset 1 px top highlight; `card-feature` gets a short Ember hairline fade at the top; `card-hot` a soft Ember wash; hover lifts border only.
- **Badge:** 4 px radius machine tag, 9.5 px JetBrains Mono 600 tracking .04em; semantic tones from washed tints, not solid fills. **Chip:** 7 px radius, active = solid Ember only when selected. **Segmented:** 8 px container, 6 px active segment.
- **Fields:** 44 px inputs, 8 px radius, `#070A0E` well, Ember border + soft 3 px ring on focus; mono uppercase labels above; inline error with icon; login uses taller 52 px inputs with mono labels.
- **Login composition:** brand mark + wordmark, headline block, octagon SVG figure with dashed projection, three numbered capability columns, live-dot status row; access column with step line, 68 px title, form, full-width Ember submit with arrow slide, security note, version footer.
- **BrandMark:** octagonal crystal outline (outer Ember stroke, inner hairline, rising bone trajectory with an Ember square endpoint and Ember starting tick). Reused in sidebar, mobile bar and login.
- **Charts:** hand-built SVG; dots muted, trend Ember, forecast dashed with cone wash, goal line warning amber dashed; tooltip dark chip.
- **Empty / Skeleton / Toast / Empty missions:** composed copy, no generic spinner; fresh accounts show “Start today” neutral rail and “No data yet” scorecard instead of a red grade.

## 6. Motion & Interaction

| Type | Duration / easing | Use |
|---|---|---|
| Micro | 120–150 ms ease-out | Hover color, border, press |
| Standard | 220 ms cubic-bezier(.16,1,.3,1) | Sheets, tabs, segment changes |
| Page enter | 340 ms cubic-bezier(.16,1,.3,1) | `opacity 0→1, translateY 6px→0` on `.page` |
| Emphasis | 420 ms | First mount reveals / chart entry |
| Login figure | static | No decorative loops |

Only `transform`, `opacity`, `filter` animate. Primary button lifts 1 px on hover, scales .985 on press; FAB lifts 2 px; login arrow slides 3 px. Active mobile tab gets a 2 px Ember top indicator; sidebar active gets a 2 px Ember left rail + soft gradient. `prefers-reduced-motion: reduce` disables all animation/transitions. No slop motion.

## 7. Depth & Surface

Strategy: **tonal shift + hairline + inset top light**. Cards: top gradient sheen (`rgba(255,255,255,.018)` → transparent 38%) over `--surface`, 1 px `--line`, inset `0 1px 0 rgba(255,255,255,.032)`. Hover raises to `--surface-raised` with `--line-strong`. Modal shadow only for overlays (`0 24px 64px rgba(0,0,0,.62)`). No glassmorphism except blurred sheet backdrop; no drop shadows on regular cards. Light source consistent: top edge highlight, bottom slightly darker.

## 8. Accessibility Constraints & Accepted Debt

### Constraints
- WCAG 2.2 AA: `--text` on `--surface` ≈ 16.8:1; `--text-2` on `--surface` ≈ 8.8:1; `--text-3` #77828F on `--surface` ≈ 4.95:1; Ember on page ink ≈ 7.0:1; Ember-ink on Ember ≈ 6.8:1; semantic status colors ≥ 6.5:1 on surface.
- Skip-to-content link (`#main-content`) on `<main>`; semantic header/nav/main; keyboard reachable; `:focus-visible` 2 px Ember ring with offset; Escape closes sheets; backdrop click closes; body scroll lock; `aria-live` toasts; `aria-pressed`/`aria-current` states; 44 px targets; alt text on all photos; charts have text labels/aria summaries.
- Reduced motion honoured; reduced transparency removes backdrop blur.
- Mobile viewport with `viewport-fit=cover`, safe-area padding, `100dvh`; PWA `theme_color` / `background_color` = `#06080C`.

### Accepted Debt
| Item | Location | Why accepted | Exit |
|---|---|---|---|
| Dark theme only | Global | Obsidian + Ember is dark by brand; user selected it | Add light token set only on request |
| Decorative SVG login figure + carbon dot grid | Login / body | Pure CSS/SVG art, no raster asset cost; reduced-motion static | Replace with generated/commissioned artwork if desired |
| No email-change UI | Settings | Single-user local instance; password change exists | Add email update + re-auth if needed |
| Fontsource variable fonts ship extra language subsets in `dist/assets` | Build | Browser only fetches needed unicode-range; self-hosted and cached immutably | Add Latin-only subsetting if bundle budget tightens |
| Big Shoulders Display used for display/numerals only | Global | Not suited to long prose; Instrument Sans carries reading text | Keep split if new weights are added |
