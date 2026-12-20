# OSMIUM Design System

## 0. Research Log (greenfield)

- **Embedded refs:** shortlisted `shopify.md` (dark-first cinematic, neon-green signal, layered depth), `linear.app.md` (dense precision dashboard), `nike.md` (bold athletic monochrome). Picked **`taste-skill.md` (Layer A) + `shopify.md` (Layer B)** because the brief is Carbon + Volt: a dark-first product with one electric signal color. Taste-skill supplies anti-slop execution discipline and motion rules; Shopify supplies the near-black surface hierarchy, single precious accent and multi-layer inset elevation recipe. Rewritten for a data-dense training app: condensed athletic display type replaces the feather-light editorial display, and outlines are sharper (data-lab, not storefront).
- **Lazyweb:** 2 queries (`fitness tracker workout progress dashboard` mobile, `fitness nutrition tracker dark dashboard` desktop), 8 screens downloaded, 3 viewed (`mobile-0-fitbod`, `mobile-0-gentler`, `mobile-0-strava`). Layout grammar taken: large page title + segmented range control; 2×2 tinted stat tiles with one hot tile; full-bleed hairline charts with labelled points; streak/consistency calendar; fixed bottom tab bar on mobile with clear active state. Nothing was pixel-copied; screenshots are not committed.
- **Imagen drafts:** skipped — the `generate_image` tool policy allows image generation only when the user explicitly requests images; the user requested a working web UI. Visual contract is carried by the embedded refs + lazyweb grammar.
- **Palette sanity:** `ui-ux-db` checked for dark sports/analytics palette and typography pairing (Barlow Condensed athletic numerals + Barlow body).

## 1. Atmosphere & Identity

**A dense, nocturnal training instrument.** OSMIUM feels like a matte carbon-fibre lab bench lit by a single volt-lime calibration light: near-black graphite surfaces separated by machined hairlines, condensed uppercase numerals that read like load-cell displays, and one live data story per screen. The signature is the **Trajectory** — a volt forecast cone drawn over raw weigh-in scatter, with today as a glowing point on the line between what you logged and what the model expects. Secondary signatures: the volt ring gauge and the carbon-grid background with a single top-right volt haze. It is calm and precise in layout, loud only where the data speaks.

## 2. Color

### Palette (dark-first; the brand is dark-only)

| Role | Token | Value | Usage |
|---|---|---|---|
| Page carbon | `--bg` | `#080A07` | App background |
| Surface | `--surface` | `#0D100B` | Cards, panels |
| Surface raised | `--surface-raised` | `#13170F` | Modals, popovers, active rows |
| Surface hover | `--surface-hover` | `#191E14` | Row/control hover |
| Field | `--field` | `#0A0D08` | Inputs inside surfaces |
| Hairline | `--line` | `#22271C` | Card borders, dividers |
| Hairline strong | `--line-strong` | `#323A2A` | Focused/hovered edges |
| Text primary | `--text` | `#F3F5EC` | Headings, values |
| Text secondary | `--text-2` | `#A8B09E` | Body, secondary labels |
| Text muted | `--text-3` | `#6C7563` | Captions, placeholders |
| Volt | `--volt` | `#C8FF2E` | Primary CTA, active states, live data, focus |
| Volt hover | `--volt-hover` | `#D7FF5F` | Hover on volt |
| Volt ink | `--volt-ink` | `#0A0F02` | Text on volt fills |
| Volt wash | `--volt-wash` | `rgba(200,255,46,0.10)` | Tinted tiles, selected rows |
| Volt glow | `--volt-glow` | `rgba(200,255,46,0.22)` | Focus ring, chart glow |
| Success | `--ok` | `#7BE495` | On-target, PR, complete |
| Warning | `--warn` | `#FFB454` | Amber states, plateau, carbs data |
| Danger | `--bad` | `#FF6B6B` | Errors, destructive, fat data |
| Info | `--info` | `#6CC5FF` | Neutral info, water/sleep data |
| Violet | `--violet` | `#B3A4FF` | Sleep data, secondary series |

Macro/data tokens: protein `--volt`, carbs `--warn`, fat `--bad`, water `--info`, sleep `--violet`, weight raw dots `--text-3`, trend/forecast `--volt` with a wash gradient fill. Status colors are reserved for state and charts; they do not replace Volt as the interaction accent.

### Gradient & atmosphere
- `--atmosphere`: radial gradient at top-right `rgba(200,255,46,0.10)` → transparent 55%, plus a fixed 28px carbon-dot grid (`rgba(255,255,255,0.025)` 1px dots) and a fixed noise overlay (SVG feTurbulence data URI, opacity 0.035, pointer-events none).
- Never pure `#000` or `#fff`. Never purple-blue "AI" gradients. Volt is precious: large fills only for primary CTA and active data marks.

## 3. Typography

Two families, both self-hosted via Fontsource (no external font requests):
- **Display + numerals: Barlow Condensed** (600/700/800), uppercase for labels/headings, tabular numerals for all metrics and tables.
- **Body + UI: Barlow** (400/500/600/700).

| Level | Size | Weight | Line Height | Tracking | Usage |
|---|---|---|---|---|---|
| Metric XL | clamp(44px, 7vw, 72px) | 700 | 0.92 | -0.01em | Hero metric (Trend weight, readiness) |
| Metric L | 40px | 700 | 0.95 | 0 | Card hero numbers |
| Metric M | 28px | 700 | 1.0 | 0 | Tile values |
| H1 page title | 34px | 700 | 1.05 | 0.01em | Page title (condensed uppercase) |
| H2 section | 22px | 700 | 1.15 | 0.02em | Section headings (condensed uppercase) |
| H3 card title | 17px | 600 | 1.25 | 0.01em | Barlow semibold |
| Body | 15px | 400 | 1.55 | 0 | Default copy |
| Body small | 13px | 400 | 1.5 | 0 | Secondary copy |
| Label | 12px | 600 | 1.2 | 0.04em | Barlow semibold |
| Overline | 11px | 700 | 1.2 | 0.12em | Condensed uppercase labels |
| Mono-ish data tag | 12px | 600 | 1.2 | 0.06em | Condensed uppercase tabular |

Rules: body never below 13px; numeric values always tabular and condensed; no Inter, no serif; buttons 13–14px Barlow 600.

## 4. Spacing & Layout

Base unit 4px. Tokens: `--s1` 4, `--s2` 8, `--s3` 12, `--s4` 16, `--s5` 20, `--s6` 24, `--s8` 32, `--s10` 40, `--s12` 48, `--s16` 64.

- **Shell:** Desktop ≥1024px — fixed left sidebar 236px (logo, nav, quick-add, profile) + scrolling main. Max content width 1440px with 28–36px page padding. Mobile <1024px — sticky top bar (brand mark, page title, actions) + document-scroll body + fixed bottom tab bar (Today, Nutrition, Train, Progress, More) with safe-area padding, plus a floating `+` quick-add button.
- **Scroll ownership:** the document/main region is the only vertical scroll owner. Sidebar and bottom bar are `position: fixed`. Modals/sheets own their internal scroll (`max-height: calc(100dvh - 2rem)`, body `overflow-y:auto; min-height:0`).
- **Grid:** CSS intrinsic grids `repeat(auto-fit, minmax(min(17rem, 100%), 1fr))`; desktop 12-col dashboard splits via `grid-template-columns: 1.35fr 0.9fr` etc. Mobile (<768px) collapses every multi-column region to one readable column, no horizontal scroll of primary content. Segmented controls, chip rows and chart time-ranges are the only horizontal scroll (reel) regions.
- **Radii:** cards 16px, tiles/inputs/buttons 12px, small controls 8px, chips/pills 999px. One scale, no exceptions.
- **Breakpoints:** sm 640, md 768, lg 1024, xl 1280. Both mobile and desktop are first-class.

## 5. Components

Every component traces to tokens above. Primitives (showcase page `/dev/primitives` during dev):
- **Button:** variants `primary` (volt fill, volt-ink text), `secondary` (surface, hairline border), `ghost`, `danger`, `icon`. States default/hover (surface-hover/volt-hover)/active (scale .98)/focus-visible (2px volt glow ring)/disabled (opacity .45)/loading (inline spinner + label). Min height 44px touch target.
- **Card / Tile:** surface, 1px hairline, 16px radius, inset top highlight `inset 0 1px 0 rgba(255,255,255,0.04)`; variants `default`, `feature` (volt wash top border), `hot` (volt tint for the single primary stat tile), `interactive` (hover border `--line-strong`, translateY(-1px)). No drop shadows except modals.
- **Stat:** eyebrow (overline), big condensed value + unit, delta chip (▲/▼ via Phosphor icons or polarity color), helper line.
- **SegmentedControl:** 2–5 options, pill or 10px rect container, active segment raised surface with volt text; keyboard arrow support; aria-pressed/tablist.
- **RangeTabs / Chip:** filter chips, horizontal reel with scroll snap.
- **Field:** label above, input/select/textarea, helper text below, error text in danger; supports suffix/unit; focus ring volt; 44px height.
- **ProgressBar:** track `--surface-hover`, fill colored via `transform: scaleX()`; sizes sm/md; aria-valuenow.
- **Ring:** SVG circular gauge (calorie ring, readiness), `stroke-dasharray` arc with volt stroke and track hairline; center metric.
- **Charts:** hand-built responsive SVG components: `TrajectoryChart` (scatter points + smoothed trend + forecast cone + goal line + hover/tap tooltip), `Sparkline`, `BarChart` (weekly calories/protein/volume), `MacroBars`, `ReadinessGauge`, `VolumeBars`, `CalendarHeat` (adherence grid). Accessible summary text + table fallback in `aria-label`/visually hidden.
- **Modal / Sheet:** desktop centered 560px dialog; mobile bottom sheet (`border-radius 20px 20px 0 0`, drag handle), backdrop blur + dim, focus trap, Esc close, body scroll lock.
- **FoodRow / MealGroup:** meal section header with kcal, item rows (name, qty, macros, edit/delete), add button.
- **SetRow / SetLogger:** set #, previous best, target weight × reps (from ML), editable weight/reps/RIR steppers, check button; completed state with volt tick and stripe.
- **Toast:** bottom-center above tab bar; variants success/error/info; auto-dismiss 3.5s; aria-live.
- **EmptyState / Skeleton:** dashed hairline card with icon, explanation, single action; skeleton shimmer via opacity keyframes, matching layout shape.
- **TopBar / Sidebar / BottomNav:** consistent nav active state (volt left bar on desktop; volt icon+label + top indicator on mobile).
- **StreakCalendar:** month grid of daily dots (trained/logged/rest), today ring.

## 6. Motion & Interaction

| Type | Duration | Easing | Usage |
|---|---|---|---|
| Micro | 120ms | ease-out | Press, toggle, hover color |
| Standard | 220ms | cubic-bezier(0.16, 1, 0.3, 1) | Sheets, tab content, segment thumb |
| Emphasis | 420ms | cubic-bezier(0.16, 1, 0.3, 1) | First page mount (opacity + 8px translateY) |
| Chart draw | 500ms | ease-out | Opacity/stroke reveal only on initial data load |

Rules: only `transform`, `opacity`, `filter` animate. Every interactive control has hover + active + focus-visible. `prefers-reduced-motion: reduce` disables mount slides, shimmer and chart reveal. No decorative infinite animation; only live status dots may pulse. Tactile `:active { transform: scale(.98) }` on buttons. Reduced transparency fallback: solid surfaces instead of backdrop blur.

## 7. Depth & Surface

Strategy: **tonal-shift + hairline border + inset top light** (Shopify multi-layer card recipe adapted):
- Card resting: `background: var(--surface); border: 1px solid var(--line); box-shadow: inset 0 1px 0 rgba(255,255,255,.04), 0 1px 0 rgba(0,0,0,.35);`
- Card hover/interactive: border `--line-strong`, `background: var(--surface-raised)`.
- Modal/sheet: `background: var(--surface-raised); border: 1px solid var(--line-strong); box-shadow: 0 24px 64px rgba(0,0,0,.6), inset 0 1px 0 rgba(255,255,255,.05);`
- Inputs: `background: var(--field); border: 1px solid var(--line);` focus border volt + 0 0 0 3px `--volt-glow`.
- No elevation shadows on normal cards. No glassmorphism except modal backdrop.

## 8. Accessibility Constraints & Accepted Debt

### Constraints
- Target WCAG 2.2 AA: body text contrast ≥ 4.5:1 (`--text-2` on surfaces ≥ 7:1, muted only for non-essential), large text ≥ 3:1; volt on carbon ≥ 12:1; volt-ink on volt ≥ 13:1.
- All interactive elements keyboard reachable with visible focus ring; modals trap focus and restore it; bottom sheets close on Esc/backdrop.
- Minimum 44×44px touch targets; labels associated with inputs; charts have text summaries; toasts `aria-live="polite"`; icon-only buttons have `aria-label`.
- Color never the only signal (icons + labels for deltas/status).
- PWA: viewport-fit=cover, safe-area insets, `100dvh` only.

### Accepted Debt
| Item | Location | Why accepted | Exit |
|---|---|---|---|
| Dark theme only (no light mode) | Global | User chose Carbon + Volt dark direction; brand is dark-first | Add light tokens only if user asks |
| No generated reference-image drafts | Design process | Image tool policy restricts generation to explicit user request | Generate mockups on request |
| Custom hand-built SVG charts (no chart lib) | `components/charts` | Keeps bundle small and lets every chart match tokens; interactive tooltips basic | Upgrade tooltip/hover if richer analytics requested |
