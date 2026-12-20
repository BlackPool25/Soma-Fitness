# Soma Design System — **Graphite + Ice Cyan + Warmth / Editorial Body Lab** (v6)

## 0. Research Log

- **v1:** shortlisted Shopify (dark-first, inset elevation), Linear (precision data density), Nike (bold athletic type); Lazyweb queries surfaced range segmented controls, tinted stat tiles, consistency calendar, fixed bottom tabs. Original direction: Carbon + Volt (graphite + lime, Barlow Condensed/Barlow).
- **v2 redesign audit:** loaded `redesign-skill` + `interaction-skill`; reviewed every page at 1440×1000 and 390×844. Tighter 12 px cards, calm sentence-case card titles, joined metric rail, editorial login, removed uniform SaaS pills.
- **v3 type/palette exploration:** Obsidian + Ember (orange) with Big Shoulders / Instrument Sans / JetBrains Mono.
- **v4–v5 Graphite + Ice Cyan:** neutral charcoal + electric cyan, Archivo variable width + Instrument Sans + Geist Mono. Removed the floating mobile FAB in favour of a top-bar Add action; added explicit Today empty-state prompt; purposeful chart/login/nav motion; exposed LAN port 8642 for the user's own Cloudflare Zero Trust tunnel; moved backups to a short-lived one-shot container driven by a host systemd timer.
- **v6 Soma + warmth (current):** product renamed to **Soma** (Greek σῶμα, “body”). The final mark is the user-supplied sculpted S — a soft bone ribbon with an Ice Cyan light seam and apricot orb on a graphite squircle — cropped from the 2048 px master to a rounded 1638 px tile and exported as WebP/PNG for UI, PWA icons, banner and palette art. User asked whether Graphite + Ice Cyan was too plain/dark and wanted layouts that feel human rather than AI-slop. Kept Ice Cyan for precision but warmed the whole system: surfaces lifted from blue-black to visible warm graphite (`#0C0D0E`→`#1B1D20`), text moved from cool white to warm bone (`#F5EFE6`), and a restrained **Sun / apricot** accent (`#FFAE76`) added for human moments (rest days, streaks, coach voice) plus violet for sleep and full-colour macro bars. Replaced Archivo with **Instrument Serif** + true italic for editorial display (login statement, page/sheet/meal titles), retained **Instrument Sans** for UI and tabular gauges, and **Geist Mono** for telemetry. Human UX pass: time-aware greeting on Today, friendlier empty/login copy, quiet borderless secondary sections to break card-grid monotony (`.card-quiet`), warm coach/rest cards (`.card-warm`), new Soma orbit-S mark + icons. Verified rendered login/all 7 pages at 1440×1000, 1280×800, 1024×768, 390×844, 360×640, and 320×640 (zero horizontal overflow, zero console errors).

## 1. Atmosphere & Identity

**A warm editorial body lab — precise enough for sports science, human enough for a daily ritual.** Soma (σῶμα = body) frames tracking as self-knowledge, not surveillance. Warm graphite surfaces and bone copy remove the cold blue-black “terminal” feel; Ice Cyan carries exact data and actions; Sun/apricot arrives in small human moments. Instrument Serif’s high-contrast editorial voice gives the product personality that a fourth neo-grotesque never could.

Signature moments:
1. **Login — “Your body is a system. Read it.”** Instrument Serif sentence case with italic Ice Cyan *system.* on a warm graphite art panel; the sculpted Soma mark sits top-right inside a quiet orbit-ring field, with three numbered capability notes and a staged entrance reveal.
2. **Soma mark** — a sculpted soft-touch bone S ribbon with a glowing Ice Cyan seam and one apricot signal orb, set in a warm graphite squircle lit cool from upper-right and warm from lower-left. Wordmark is a monochrome Instrument Serif **Soma** lockup with a `BODY LAB` Geist Mono tag.
3. **The daily brief** — time-aware greeting (`Good evening, Alex`), serif **Today** title, joined metric rail, warm rest-day card, and a real empty-state prompt (“One more weigh-in”) instead of dead space.
4. **The Trajectory** — weigh-in dots, Ice Cyan Kalman trend drawing once, dashed forecast cone and gold goal line.
5. **Editorial meal sections** — serif Breakfast / Lunch / Snack headings beside compact macro rows; colour-coded bars (Ice protein, gold carbs, coral fat, periwinkle fibre) replace an all-cyan readout.

## 2. Color — Graphite + Ice Cyan + Warmth

| Role | Token | Value | Usage |
|---|---|---|---|
| Page ink | `--bg` | `#0C0D0E` | Root background (lifted warm-neutral charcoal) |
| Surface | `--surface` | `#141517` | Primary cards |
| Surface raised | `--surface-raised` | `#1B1D20` | Hover, modals, active |
| Surface hover | `--surface-hover` | `#25272B` | Row/control hover |
| Field | `--field` | `#0E1012` | Inputs, well areas |
| Hairline | `--line` | `#2B2E33` | Card borders, dividers |
| Hairline strong | `--line-strong` | `#41464D` | Hover edges, focus support |
| Text primary | `--text` | `#F5EFE6` | Headlines, values (warm bone) |
| Text secondary | `--text-2` | `#B4AEA4` | Body/supporting copy (warm grey) |
| Text muted | `--text-3` | `#8F897E` | Captions, metadata |
| **Ice Cyan — precision** | `--ice` | `#6FE3FF` | Primary CTA, active nav, trajectory/data lines, key numbers |
| Ice hover | `--ice-hover` | `#9DEEFF` | Hover on primary |
| Ice ink | `--ice-ink` | `#04171D` | Text on Ice Cyan |
| Ice wash / glow | `--ice-wash` / `--ice-glow` | `rgba(111,227,255,.11)` / `.24` | Selected tiles, focus ring |
| **Sun / apricot — warmth** | `--sun` | `#FFAE76` | Human moments only: rest days, streak badges, coach voice, warm glow/start dot |
| Sun hover | `--sun-hover` | `#FFC092` | Hover on Sun |
| Sun ink | `--sun-ink` | `#291205` | Text on Sun |
| Sun wash | `--sun-wash` | `rgba(255,174,118,.13)` | Warm card washes, selected warm badges |
| Success | `--ok` | `#67E0AE` | On target, PR, complete |
| Warning / carbs | `--warn` | `#F2C95E` | Caution, carbs bars, goal line |
| Danger / fat | `--bad` | `#FF6F82` | Destructive, over-budget, fat bars |
| Info / water | `--info` | `#8CA0FF` | Water, steps, secondary data |
| Sleep / violet | `--violet` | `#B9A4FF` | Sleep icon/series |

Rules: no pure black/white. Surfaces are a 5-step warm graphite ramp, not crushed black; text is bone, not blue-white. Ice Cyan remains the primary accent for actions/data and must stay rare per view. Sun/apricot is a deliberately limited secondary accent for warmth and human cues — never for primary buttons, destructive actions or generic borders. Status colours only carry semantic meaning. Atmosphere: top-right Ice haze (~6–7%) + bottom-left Sun/peach haze (~8%); subtle dot grid on graphite; login art adds orbit rings and noise texture only. No purple gradients, no neon glows.

## 3. Typography — Instrument Serif / Instrument Sans / Geist Mono

Three self-hosted families via Fontsource; no external font requests. Loaded: `instrument-serif/400.css` + `400-italic.css`, `instrument-sans/wght.css` (variable 400–700), `geist-mono/wght.css` (variable 100–900).

- **Instrument Serif** (400 + true italic) — display/editorial: wordmark, login statement, page/sheet/empty/meal titles, onboarding/auth titles. Sentence case, tight negative tracking, regular weight only; italic is for emphasis (`system.` in Ice Cyan), never for body.
- **Instrument Sans** (variable 400–700) — body, card titles (sentence case), buttons, forms, navigation labels, metric numerals/gauges (weight 700, tabular), day-tab names and exercise targets. `.font-cond` and `.num` utilities map here now.
- **Geist Mono** (variable; used 500–600) — overlines, field labels, badges, chart axes, nav indices, status strips, login metadata. Reserved for actual telemetry, not headings.

| Role | Spec |
|---|---|
| Login statement | Instrument Serif 400, `clamp(62px, 7.2vw, 112px)`, line-height .93, tracking -.028em; `<em>` italic in Ice Cyan |
| Mobile login statement | Instrument Serif 400, `clamp(42px, 11.6vw, 56px)`, line-height .98 |
| Page title | Instrument Serif 400, `clamp(42px, 5vw, 64px)` desktop / 44 px ≤640 px, line-height .98, tracking -.025em, sentence case |
| Wordmark | Instrument Serif 400, 27 px sidebar / 30 px login / 25 px mobile, tracking -.02em, monochrome bone |
| Login panel title | Instrument Serif 400, `clamp(42px, 4.6vw, 58px)` (“Welcome back.” / “Welcome to Soma.”) |
| Card title | Instrument Sans 600, 14.5 px, sentence case, tracking -.005em |
| Sheet / empty / section / meal title | Instrument Serif 400, 30 / 26 / 26 / 25 px, tracking -.015 to -.02em |
| Metric XL | Instrument Sans 700, `clamp(52px, 5.6vw, 72px)` / 56 px mobile, tabular, tracking -.02em |
| Metric M / L | Instrument Sans 700, 24 / 34 px, tabular |
| Overline / kicker | Geist Mono 600, 10 px, tracking .07–.1em, uppercase, muted (18 px Ice hairline tick in page headers) |
| Body | Instrument Sans 400, 14.5–15 px, line-height 1.55 |
| Small / helper | Instrument Sans 400/500, 11.5–13 px |
| Field labels / badges / axes | Geist Mono 600/500, 10 px labels/badges/axes (small metadata 8.5–9.5 px for login/footer status only) |

Rules: body prose ≤ 68ch; serif only for editorial display, never dense data; card titles stay calm sentence case; tabular numerals on every changing value; no Inter, no generic neo-grotesk display; font smoothing defined once on root.

## 4. Spacing & Layout

Base 4 px; tokens `--s1..--s16` (4, 8, 12, 16, 20, 24, 32, 40, 48, 64). Radii: cards 12 px, controls 9 px, chips/rows 6–8 px, pills 999 px.

- **Shell:** desktop fixed sidebar **232 px** — Soma lockup (`BODY LAB` tag), numbered `01–07` nav, local-engine status, Quick add, user plate. Mobile: slim top bar with Soma mark + wordmark, page label, **+ Add** pill inside a 44 px button, avatar; fixed bottom nav with Ice top indicator. No floating FAB.
- **Page header:** greeting/kicker with 18 px Ice tick, serif title, sub-line, right-aligned actions, full hairline with 34 px Ice seam.
- **Login:** desktop 2-column `1.16fr / 0.84fr`; warm graphite art panel with sun underglow + ice upper glow, the rendered Soma mark inside a quiet orbit-ring field (top-right), serif statement and three numbered capability notes; quiet access column (max 410 px). Mobile: compact brand + serif hero above form; no card around the form.
- **Card hierarchy:** primary data surfaces keep the bordered card; secondary sections on Today (Coach signal, This week, Quick log) use `.card-quiet` — transparent, borderless, separated by a single hairline — to break card-grid monotony and create an editorial rhythm. Warm human moments use `.card-warm` (rest day, coach voice).
- **Two-column layouts** (`.hero-grid`, `.today-grid`, `.split`, `.body-hero`, `.settings-grid`) switch on at **≥1200 px**; below that they stack cleanly for 1024 px laptop/iPad widths.
- **Metric rail:** one joined surface with hairline dividers (`repeat(4,1fr)` desktop; 2×2 mobile).
- **Today hero empty state:** “One more weigh-in” prompt with friendly sentence copy; mobile hero drops fixed min-height.
- **Responsive:** verified zero horizontal overflow at 320, 360, 390, 1024, 1280 and 1440 px; single column at 360 px; safe-area padding with `viewport-fit=cover`.

## 5. Components

- **Button:** primary Ice Cyan fill with inset top light, hover `translateY(-1px)` + 0.985 active scale; secondary hairline graphite; ghost; danger; icon. Sizes sm 34 / md 42 / lg 48–52 px; complete hover/focus/disabled/loading states. Touch press feedback on interactive tiles/chips.
- **Mobile Add:** 34 px visual pill (`Ice` text/icon on `--ice-wash`, 1 px ice-tinted border) inside a 44 px button target in the top bar; opens the Quick Add sheet.
- **Sheet / Modal:** bottom sheet mobile (radius 18 px top), centred 14 px desktop; gradient top edge, grab handle, sticky head/foot, internal scroll, Esc/backdrop close, focus-visible. (Accessibility hardening for dialog focus/naming is tracked in the review findings.)
- **Card / quiet / warm:** base card = 12 px radius, 1 px hairline, faint top gradient sheen, inset highlight; `card-feature` Ice top hairline fade; `card-hot` soft Ice wash; `card-warm` Sun/apricot wash + warm top line; `card-quiet` transparent with top hairline for secondary Today sections.
- **Metric rail / MiniTile / Stat:** joined rail for top daily metrics; mini tiles inside cards; Instrument Sans tabular values. Icons use semantic tones (Ice, Sun, Mint, gold, coral, lavender).
- **Badges:** 4 px radius Geist Mono 600 10 px; semantic washed tints (`badge-ice`, `badge-sun`, `badge-ok`, `badge-warn`, `badge-bad`, `badge-info`). Chips: 7 px radius, active = solid Ice Cyan. Segmented: 8 px container, 6 px active segment.
- **Fields:** 44 px inputs, 8 px radius, `#0E1012` well, Ice border + soft ring focus; Geist Mono uppercase labels above; login uses 52 px inputs. (iOS 16 px focus-zoom fix pending in review findings.)
- **Login composition:** Soma lockup (rendered mark + serif wordmark), serif statement, quiet orbit rings + large sculpted Soma mark, three capability notes, hardware status; access column with step line, serif “Welcome back.”, form, full-width Ice submit with arrow slide, security note, version footer.
- **BrandMark:** the supplied sculpted Soma mark (bone ribbon + Ice Cyan seam + apricot orb on graphite squircle), bundled as a 256 px WebP in UI and reused in sidebar (36 px), mobile top bar (30 px), login (38 px + 172–238 px emblem) and PWA icons. Wordmark is live Instrument Serif text (`Soma`).
- **Charts:** hand-built SVG; Ice trend (solid) drawing in once, dashed Ice forecast cone, gold goal line, raw dots muted; multi-colour macro bars (Ice/gold/coral/periwinkle); lavender sleep cue.
- **Empty / Skeleton / Toast:** composed copy; fresh accounts show “Start today”, “One more weigh-in”, “No data yet” rather than red grades.

## 6. Motion & Interaction

| Type | Duration / easing | Use |
|---|---|---|
| Micro | 110–150 ms ease-out | Hover colour, border, press scale, chip/day-tab tap |
| Standard | 220–240 ms cubic-bezier(.16,1,.3,1) | Sheets, nav rail scale-in, tab/segment states |
| Page enter | 340 ms cubic-bezier(.16,1,.3,1) | `opacity 0→1, translateY 6px→0` on `.page` |
| Login reveal | 520 ms cubic-bezier(.16,1,.3,1), 0–240 ms delays | Kicker/headline → lede → capability notes → status; access panel 70 ms delay |
| Chart draw | 900 ms cubic-bezier(.16,1,.3,1) | Trajectory/sparkline solid line draws once via `pathLength=1` + `stroke-dashoffset` |
| Chart fade | 700 ms ease-out (140 ms delay); dots 450 ms (650 ms) | Area, band, forecast line, raw dots, endpoint dot |
| Touch press | 110–120 ms | `.mini-tile` .985, `.day-tab`/`.chip`/`.type-tile` .97, primary button .985, Add .96 |
| Ring / bar | 400–500 ms | SVG stroke-dashoffset and progress scaleX transitions |

Only `transform`, `opacity` and stroke drawing animate. Primary button lifts 1 px on hover; login arrow slides 3 px; serif headline reveals add warmth without loops. `prefers-reduced-motion: reduce` disables all CSS animations/transitions, including chart draw, login stagger and nav-rail scale; `prefers-reduced-transparency` removes backdrop blur. No autoplay or decorative infinite loops.

## 7. Depth & Surface

Strategy: **lifted warm graphite ramp + hairline + inset top light**. Cards: top gradient sheen (`rgba(255,255,255,.02)` → transparent 38%) over `--surface`, 1 px `--line`, inset `0 1px 0 rgba(255,255,255,.04)`. Hover raises to `--surface-raised` with `--line-strong`. Modal shadow only on overlays (`0 24px 64px rgba(0,0,0,.62)`). No glassmorphism except blurred sheet backdrop; no drop shadows on regular cards. Warm atmosphere glows are fixed background layers at low alpha and never intercept pointer events.

## 8. Accessibility Constraints & Accepted Debt

### Constraints
- WCAG 2.2 AA contrast: `--text` on `--surface` ≈ 16.0:1; `--text-2` ≈ 8.3:1; `--text-3` #8F897E ≈ 5.3:1 on surface and 4.9:1 on raised; Ice Cyan on page ink ≈ 13.1:1; Sun on page ink ≈ 10.7:1; Ice ink on Ice ≈ 12.3:1; Sun ink on Sun ≈ 9.8:1; coral ≈ 6.8:1 on surface, periwinkle ≈ 7.5:1, violet ≈ 8.5:1.
- Skip-to-content link (`#main-content`) on `<main>`; semantic header/nav/main; keyboard reachable; `:focus-visible` 2 px Ice ring with offset; Escape closes sheets; backdrop click closes; body scroll lock; `aria-live` toasts; `aria-pressed`/`aria-current` states; alt text on photos; charts have text labels/aria summaries.
- Reduced motion honoured; reduced transparency removes backdrop blur.
- Mobile viewport `viewport-fit=cover`, safe-area padding, `100dvh`; PWA `theme_color` / `background_color` = `#0C0D0E`; Soma mark icons.
- Human copy uses direct address, time-aware greeting and recovery-oriented empty/error wording where present.

### Accepted Debt / Open Review Items
| Item | Location | Why accepted / status | Exit |
|---|---|---|---|
| Sheet dialog focus management + accessible name | `frontend/src/components/ui.tsx` | Pending fix from interface review (HIGH) | Native `<dialog>`/`showModal()` or `aria-labelledby` + focus trap/inert/restore |
| Nested interactive links around Buttons | `pages/Today.tsx`, `NotFound.tsx`, `Session.tsx` | Pending fix from review | Style `<Link>` as `.btn` |
| Error states without Retry | page error branches | Pending fix from review | Add `action={<Button onClick={refetch}>Try again</Button>}` |
| Inputs <16 px on mobile (iOS zoom) | `.input`, `.login__input` | Pending fix | 16 px mobile rule or transform-scale recipe |
| Hover rules not gated by pointer | `styles.css` | Pending polish | Wrap hover-only rules in `@media (hover:hover)` |
| Static document title across SPA routes | `frontend/index.html` | Pending accessibility fix | Route-aware `document.title` + focus main/h1 |
| Dark theme only | Global | Graphite + Ice + Warmth is dark by identity; light surfaces are an invitation, not a priority | Add light token set on request |
| Instrument Serif only has 400/italic | Display use | Editorial display needs only regular + italic; never bold serif | Use a high-contrast display serif with more weights if ever needed |
| Raster logo master | Brand / icons | Supplied as a 2048 px rendered image; cropped and masked to the squircle for crisp WebP/PNG at all shipped sizes, but no vector source exists | Keep the 2048 px master safe; commission/auto-trace a vector only if large-format print is needed |
| Fontsource ships extra language subsets | Build | Browser fetches only needed unicode-range; self-hosted | Latin-only subsetting if budget tightens |
| No built-in tunnel | Network | User manages Cloudflare Zero Trust themselves | Optional cloudflared profile only if requested |
