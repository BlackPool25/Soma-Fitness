# OSMIUM Design System — **Graphite + Ice Cyan / Cold-Engineered Instrument** (v5)

## 0. Research Log

- **v1:** shortlisted Shopify (dark-first, inset elevation), Linear (precision data density), Nike (bold athletic type); picked `taste-skill` + `shopify.md`; Lazyweb queries surfaced range segmented controls, tinted stat tiles, consistency calendar, fixed bottom tabs. Imagen drafts skipped (no requested imagery). Original direction: Carbon + Volt (graphite + lime, Barlow Condensed/Barlow).
- **v2 redesign audit:** loaded `redesign-skill` + `interaction-skill`; reviewed every page at 1440×1000 and 390×844. Applied tighter 12 px cards, calm sentence-case card titles, joined metric rail, square FAB, editorial login composition, removed uniform SaaS pills.
- **v3 palette + type pass:** tested Obsidian + Ember (blue-black + orange) with Big Shoulders Display / Instrument Sans / JetBrains Mono. Verified login and all 7 pages; zero console errors/overflow.
- **v4–v5 Graphite + Ice Cyan (current):** after user feedback preferring **Graphite + Ice Cyan — charcoal/cyan**, switched to a neutral charcoal/graphite substrate with Ice Cyan (`#6FE3FF`) as the single signal accent, replaced display/mono faces with **Archivo Variable** (width axis for condensed display/gauges) and **Geist Mono Variable** (telemetry labels) alongside **Instrument Sans Variable**. UX pass: removed the floating mobile FAB that covered content in favour of a compact top-bar **+ Add** action; added an explicit “Awaiting second weigh-in” empty state in the Today hero; ensured two-column layouts stack below 1200 px; added purposeful motion (chart draw-in, staggered login reveal, nav-rail scale-in, touch press feedback) with reduced-motion fallbacks. Operations pass: removed the built-in `cloudflared` sidecar and backup sidecar; the UI is exposed on LAN port **8642** for the user's own Cloudflare Zero Trust tunnel; backups run from a persistent host systemd user timer as short-lived one-shot jobs. Verified at 1440×1000, 1280×800, 1024×768, 390×844 and 360×640 with zero console errors and zero horizontal overflow, and LAN HTTP 200 on port 8642.

## 1. Atmosphere & Identity

**A cold-engineered sports-science instrument, not a SaaS dashboard.** Neutral charcoal/graphite surfaces with hairline seams, bone-white headlines, and one Ice Cyan signal. Numbers read like calibrated gauge readouts; Geist Mono metadata reads like clean telemetry; supporting copy stays calm in Instrument Sans. Signature moments:

1. **Login — “Your body is a system. Read it.”** A large Archivo statement on the left (at 80% width) over a concentric octagon + trajectory-line figure, three numbered capability notes and a hardware status line; a quiet, precise access column on the right. Blocks rise in sequence on load.
2. **The Trajectory** — weigh-in dots under an Ice Cyan Kalman trend with a dashed forecast cone and goal line; the trend line draws in once on mount.
3. **The Metric Rail** — four micro-metrics joined in one surface with hairline dividers instead of four floating cards.
4. **The Type Trio** — condensed variable-width Archivo display and tabular gauge figures, neutral Instrument Sans UI body, and Geist Mono technical legends.

## 2. Color — Graphite + Ice Cyan

| Role | Token | Value | Usage |
|---|---|---|---|
| Page ink | `--bg` | `#0A0B0C` | Root background (neutral charcoal-black) |
| Surface | `--surface` | `#111315` | Cards |
| Surface raised | `--surface-raised` | `#171A1D` | Hover, modals, active |
| Surface hover | `--surface-hover` | `#1F2327` | Row/control hover |
| Field | `--field` | `#0C0E10` | Inputs, well areas |
| Hairline | `--line` | `#262B30` | Card borders, dividers |
| Hairline strong | `--line-strong` | `#3A4149` | Hover edges, focus support |
| Text primary | `--text` | `#F3F5F6` | Headlines, values (cool bone) |
| Text secondary | `--text-2` | `#A9B2BB` | Body/supporting copy (steel) |
| Text muted | `--text-3` | `#7E8892` | Captions, metadata |
| **Ice Cyan** | `--ice` | `#6FE3FF` | Single accent: primary CTA, active nav rail, data signal, key numbers |
| Ice hover | `--ice-hover` | `#96EDFF` | Hover on primary |
| Ice ink | `--ice-ink` | `#04161C` | Text on Ice Cyan |
| Ice wash | `--ice-wash` | `rgba(111,227,255,.11)` | Active nav gradient, selected tiles, top-bar Add |
| Ice glow | `--ice-glow` | `rgba(111,227,255,.24)` | Focus ring, input glow |
| Success | `--ok` | `#5BE3A4` | On target, PR, complete |
| Warning / carbs | `--warn` | `#F5C451` | Caution, carbs bars |
| Danger / fat | `--bad` | `#FF607A` | Destructive, over-budget |
| Info / water | `--info` | `#7C9BFF` | Water, steps, secondary data (separate from accent) |
| Violet / sleep | `--violet` | `#B59EFF` | Sleep series |

Rules: no pure black/white; Ice Cyan is the only accent colour and stays precious (one primary action per view, active navigation, data highlight). Status colours only carry semantic meaning. Atmosphere: restrained Ice Cyan haze top-right (~6–7%) + neutral cool light bottom-left (~6%); 26–28 px graphite dot grid at ~42–55% fading downward; noise only in the login art panel. No purple gradients, no neon glows.

## 3. Typography — Archivo / Instrument Sans / Geist Mono

Three self-hosted variable families via Fontsource (`@fontsource-variable/*`); no external font requests. Loaded files: `archivo/wdth.css`, `instrument-sans/wght.css`, `geist-mono/wght.css`.

- **Archivo Variable** (Omnibus-Type; weight 100–900, width 62–125%) — display statements, page/sheet titles, metric numerals (tabular), wordmark, day tabs, exercise targets, chart callout labels. Display uses **80–86% width** via `font-stretch`; headlines use weight 800, supporting display 700.
- **Instrument Sans Variable** (Instrument; 400–700) — body, card titles in sentence case, buttons, forms, tables, navigation labels.
- **Geist Mono Variable** (100–900; used 500–600) — overlines/kickers, field labels, badges, chart axes, nav indices, status strips, login labels/meta. Used as a clean telemetry layer, not for prose.

| Role | Spec |
|---|---|
| Login display | Archivo 800, width 80%, `clamp(62px, 6.8vw, 104px)`, line-height .9, tracking -.02em; one phrase (`SYSTEM.`) in Ice Cyan |
| Mobile login display | Archivo 800, width 80%, `clamp(38px, 10.6vw, 52px)`, line-height .94 |
| Page title | Archivo 800, width 80%, `clamp(38px, 4.8vw, 56px)` desktop / 42 px ≤640 px, line-height .94, tracking -.012em |
| Login panel title | Archivo 800, width 82%, `clamp(40px, 4.4vw, 54px)`, line-height .95 |
| Card title | **Instrument Sans 600, 14.5 px, sentence case, tracking -.005em** — NOT condensed uppercase |
| Metric XL | Archivo 800, width 80%, `clamp(54px, 6vw, 78px)`, tabular, line-height .95 |
| Metric M | Archivo 700/800, width 84%, 26–30 px, tabular |
| Section / sheet / day-tab / exercise targets | Archivo 700, width 84%, tracking ~.015em |
| Overline / kicker | Geist Mono 600, 10 px, tracking .07–.1em, uppercase, muted (18 px Ice hairline tick in page headers) |
| Body | Instrument Sans 400, 14.5–15 px, line-height 1.55 |
| Small / helper | Instrument Sans 400/500, 11.5–13 px |
| Field labels | Geist Mono 600, 10 px, tracking .07em, uppercase |
| Badges / technical meta | Geist Mono 600, 9–9.5 px, tracking .04–.05em; login footer/status 8.5–9 px |
| Chart axes | Geist Mono 500, 9.5 px |

Rules: body prose ≤ 68ch; card titles stay calm sentence case to balance the loud display; tabular numerals everywhere data appears; Archivo is for display/numbers only; no serif, no Inter.

## 4. Spacing & Layout

Base 4 px. Tokens `--s1..--s16` (4, 8, 12, 16, 20, 24, 32, 40, 48, 64). Radii: **cards 12 px, controls/inputs/buttons 9 px, chips/rows 6–8 px, pills 999 px**.

- **Shell:** desktop fixed sidebar **232 px** (numbered `01–07` nav, hairline brand block, `WORKSPACE` label, local-engine status line, quick add, user plate) + document-scroll main; max content ~1440 px; page padding 26–36 px desktop / ~18 px mobile.
- **Page header:** editorial kicker + title + sub-line + right-aligned actions, separated from content by a full hairline with a 34 px Ice Cyan tick at the left.
- **Login:** desktop 2-column grid `1.16fr / 0.84fr`; left art panel (display headline, octagon/trajectory figure, three capability notes, hardware status), right access column (max 410 px, left-aligned, step row `ACCESS ——— RETURNING ATHLETE`). Mobile gets a compact brand + `YOUR BODY IS A SYSTEM.` hero above the form. No card around the form.
- **Mobile shell:** sticky slim top bar (mark + wordmark + rule + page context + compact **+ Add** button + avatar), bottom tab bar with Ice Cyan top indicator on active. **No floating action button** — it covered card content and controls; all quick-add actions live in the top-bar Add button on mobile and the sidebar on desktop.
- **Two-column layouts** (`.hero-grid`, `.today-grid`, `.split`, `.body-hero`, `.settings-grid`) switch on at **≥1200 px**; below that, cards stack in one column so 1024 px laptop/iPad widths have breathing room.
- **Metric rail:** `.tile-row` is one surface with hairline dividers (`repeat(4,1fr)` desktop; 2×2 grid mobile with border rules) instead of four separate cards.
- **Today hero empty state:** with fewer than two weigh-ins, the trajectory area shows an “Awaiting second weigh-in” prompt instead of a flat placeholder line or dead space; the hero drops its old fixed min-height on mobile.
- **Nested content:** exercise rows inside a session/plan card use flat tinted rows (transparent border until hover), not another stack of bordered boxes.
- Surfaces collapse gracefully: single column at 360 px, zero horizontal overflow; long strings truncate or wrap (`overflow-wrap:anywhere`).

## 5. Components

- **Button:** primary Ice Cyan fill with inset top light + hover `translateY(-1px)` + 0.985 active scale; secondary translucent hairline; ghost; danger; icon. Sizes sm 34 px, md 42 px, lg 48–52 px. Full state set (hover/active/focus/disabled/loading).
- **Mobile Add:** compact 34 px pill inside a 44 px-tall button target in the mobile top bar (`Ice` text/icon on `--ice-wash` with 1px ice-tinted border); opens the Quick Add sheet; avoids the floating overlay.
- **Sheet / Modal:** bottom sheet mobile (radius 18 px top), centred 14 px modal desktop; gradient-lit top edge; grab handle, sticky head/foot, internal scroll; Esc/backdrop close; focus-visible.
- **PageHeader:** kicker + tick, title, sub, actions; bottom rule + 34 px Ice seam.
- **Metric rail / MiniTile / Stat:** one joined rail for the top four daily metrics; standalone mini tiles inside cards for secondary metrics; condensed tabular values.
- **Card:** 12 px radius, 1 px hairline, faint top gradient sheen, inset 1 px top highlight; `card-feature` gets a short Ice hairline fade at the top; `card-hot` a soft Ice wash; hover lifts border only.
- **Badge:** 4 px radius machine tag, 9.5 px Geist Mono 600 tracking .04em; semantic tones from washed tints, not solid fills. **Chip:** 7 px radius, active = solid Ice Cyan only when selected. **Segmented:** 8 px container, 6 px active segment.
- **Fields:** 44 px inputs, 8 px radius, `#0C0E10` well, Ice border + soft 3 px ring on focus; mono uppercase labels above; inline error with icon; login uses taller 52 px inputs with mono labels.
- **Login composition:** brand mark + wordmark, headline block, octagon SVG figure with dashed projection, three numbered capability columns, live-dot status row; access column with step line, 54 px title, form, full-width Ice Cyan submit with arrow slide, security note, version footer.
- **BrandMark:** octagonal crystal outline (outer Ice Cyan stroke, inner hairline, rising bone trajectory with an Ice Cyan square endpoint and Ice Cyan starting tick). Reused in sidebar, mobile bar, login and app icons.
- **Charts:** hand-built SVG; dots muted, trend Ice Cyan (solid), forecast dashed with cone wash, goal line warning amber dashed; tooltip dark chip.
- **Empty / Skeleton / Toast / Empty missions:** composed copy, no generic spinner; fresh accounts show “Start today” neutral rail, “Awaiting second weigh-in” hero prompt and “No data yet” scorecard instead of a red grade.

## 6. Motion & Interaction

| Type | Duration / easing | Use |
|---|---|---|
| Micro | 110–150 ms ease-out | Hover color, border, press scale, chip/day-tab tap |
| Standard | 220–240 ms cubic-bezier(.16,1,.3,1) | Sheets, tabs, segment changes, nav rail scale-in |
| Page enter | 340 ms cubic-bezier(.16,1,.3,1) | `opacity 0→1, translateY 6px→0` on `.page` |
| Login reveal | 520 ms cubic-bezier(.16,1,.3,1), staged 0–240 ms delays | Kicker/headline → lede → capability notes → status; access panel enters at 70 ms |
| Chart draw | 900 ms cubic-bezier(.16,1,.3,1) | Trajectory/sparkline solid line draws once via `pathLength=1` + `stroke-dashoffset` |
| Chart fade | 700 ms ease-out (140 ms delay); dots 450 ms (650 ms delay) | Area, band, forecast line, raw dots and endpoint dot |
| Touch press | 110–120 ms | `.mini-tile` scale .985, `.day-tab`/`.chip`/`.type-tile` scale .97, primary button .985, Add .96 |
| Ring/bar value | 400–500 ms | SVG `stroke-dashoffset` transition and progress `scaleX` transition |

Only `transform`, `opacity` and stroke drawing animate. Primary button lifts 1 px on hover; login arrow slides 3 px; FAB is gone. `prefers-reduced-motion: reduce` disables all animations and transitions, including chart draw, login stagger and nav-rail scale; `prefers-reduced-transparency` removes backdrop blur. No decorative loops.

## 7. Depth & Surface

Strategy: **tonal shift + hairline + inset top light**. Cards: top gradient sheen (`rgba(255,255,255,.018)` → transparent 38%) over `--surface`, 1 px `--line`, inset `0 1px 0 rgba(255,255,255,.032)`. Hover raises to `--surface-raised` with `--line-strong`. Modal shadow only for overlays (`0 24px 64px rgba(0,0,0,.62)`). No glassmorphism except blurred sheet/backdrop; no drop shadows on regular cards. Light source consistent: top edge highlight, bottom slightly darker. The palette is neutral graphite, not blue-tinted: density comes from hairlines and inset light rather than coloured surfaces.

## 8. Accessibility Constraints & Accepted Debt

### Constraints
- WCAG 2.2 AA contrast: `--text` on `--surface` ≈ 17.0:1; `--text-2` ≈ 8.7:1; `--text-3` #7E8892 ≈ 5.2:1 on surface and 4.85:1 on raised; Ice Cyan on page ink ≈ 13.2:1; Ice ink on Ice Cyan ≈ 12.4:1; semantic status colours ≥ 6.0:1 on raised.
- Skip-to-content link (`#main-content`) on `<main>`; semantic header/nav/main; keyboard reachable; `:focus-visible` 2 px Ice ring with offset; Escape closes sheets; backdrop click closes; body scroll lock; `aria-live` toasts; `aria-pressed`/`aria-current` states; 44 px targets (mobile Add button is 44 px tall with a 34 px visual pill); alt text on all photos; charts have text labels/aria summaries.
- Reduced motion honoured; reduced transparency removes backdrop blur.
- Mobile viewport with `viewport-fit=cover`, safe-area padding, `100dvh`; PWA `theme_color` / `background_color` = `#0A0B0C`; app icons use the Graphite + Ice mark.

### Accepted Debt
| Item | Location | Why accepted | Exit |
|---|---|---|---|
| Dark theme only | Global | Graphite + Ice Cyan is dark by brand; user selected it | Add light token set only on request |
| Decorative SVG login figure + graphite dot grid | Login / body | Pure CSS/SVG art, no raster asset cost; reduced-motion static | Replace with generated/commissioned artwork if desired |
| No email-change UI | Settings | Single-user local instance; password change exists | Add email update + re-auth if needed |
| Fontsource variable fonts ship extra language subsets in `dist/assets` | Build | Browser only fetches needed unicode-range; self-hosted | Add Latin-only subsetting if bundle budget tightens |
| `font-stretch` on Archivo | Display/gauges | Chromium/Android Chrome/Safari support variable width; fallback is expanded Archivo if unsupported | Provide static condensed fallback if a legacy browser matters |
| No built-in tunnel | Network | User manages Cloudflare Zero Trust themselves | Add optional cloudflared profile only if explicitly requested |
