# Soma Design System

Soma is a **bound field journal**: a calm, warm graphite surface with one focal data plate per page, borderless ruled ledgers for supporting detail, and one warm letter-style block for the human note. The interface should feel like a well-kept lab notebook, not a cold dashboard or a wall of cards.

## Brand

- **Name:** Soma (Greek σῶμα, “body”).
- **Mark:** a sculpted bone-S ribbon with an ice-cyan seam and apricot orb on a graphite squircle.
- **Tagline:** *Your body, read plainly.*
- **Voice:** direct, warm, specific. Numbers are rounded honestly; copy says what happened and what to do next. No guilt, no hype, no medical claims.

Brand assets live in `docs/brand/` and `frontend/src/assets/soma-mark.webp`; PWA icons are in `frontend/public/icons/`.

## Palette — Graphite + Ice Cyan + Warmth (v7, Direction A)

Warm graphite replaces blue-black. Apricot is the human/action colour; ice cyan is reserved for data, selection and focus. Status colours are separate and semantic.

| Token | Value | Role |
|---|---|---|
| `--bg` | `#0F0D0B` | Page background |
| `--surface` | `#1A1714` | Cards, ledger sheets |
| `--surface-raised` | `#25201B` | Sheets, elevated controls |
| `--surface-hover` | `#332C26` | Hover / pressed well |
| `--field` | `#0B0A08` | Inputs, inset fields |
| `--line` | `#40382F` | Dividers, quiet borders |
| `--line-strong` | `#74675A` | Control boundaries (≥3:1 on field) |
| `--text` | `#F5EFE6` | Primary bone text |
| `--text-2` | `#C4BCB0` | Secondary text |
| `--text-3` | `#9E9588` | Muted metadata (still AA on surfaces) |
| `--sun` | `#FFAE76` | Primary actions, human/warm accent |
| `--sun-hover` | `#FFC092` | Sun hover |
| `--sun-ink` | `#291205` | Text on sun |
| `--ice` | `#6FE3FF` | Data, charts, selection, focus rings |
| `--ice-hover` | `#9DEEFF` | Ice hover |
| `--ice-ink` | `#04171D` | Text on ice |
| `--ok` | `#67E0AE` | Success / good |
| `--warn` | `#F2C95E` | Caution / plateau |
| `--bad` | `#FF6F82` | Error / pain flag |

`--info` aliases ice; the old violet accent is retired/aliased to sun. Legacy colour rules in `styles.css` are superseded by the final **v7** block; edit tokens there, not in older sections.

Contrast rules:

- Primary/secondary/tertiary text meets WCAG AA on `bg`, `surface` and `surface-raised`.
- Form controls and focus rings reach ≥3:1 against `--field`.
- Never use ice for a primary call-to-action; use sun. Never use sun for selected data states; use ice.
- Status colours are only for status (not macro decoration). Macro bars use ice for protein and sun/warm family for the rest.

## Typography

Three voices, no more:

1. **Instrument Serif (400 + true italic) — editorial display.**
   Page titles, section and sheet titles, exercise names in session, and the weekly brief letter. Sentence case, tight tracking (`-0.015em` to `-0.025em`), never synthetic bold, never all-caps except the logo wordmark.
2. **Instrument Sans Variable — UI, body and numbers.**
   Navigation, buttons, labels, paragraphs, tables, metric values and tabular numbers (`font-variant-numeric: tabular-nums lining-nums`).
3. **Geist Mono Variable — telemetry legends only.**
   Overlines, stat/measure labels, badges, chart ticks and small technical metadata. Minimum 11 px; never used for paragraphs, form labels or navigation labels.

`.font-cond` is a legacy hook and resolves to Instrument Serif 400 sentence case. Remove `uppercase` and bold utility classes from any element using it.

Mobile chart text uses an 18 px SVG viewBox size so labels remain ≥10 px at 320–390 px viewports.

## Layout language

- **One focal data plate per page:** the primary card uses `.card-feature` (or `.card-hot` when it is an active/live state). It gets the single warm/ice top rule.
- **Borderless ruled ledgers:** supporting sections use `.card-quiet` — transparent, no border box, just a top rule. Avoid stacking many bordered cards in a column.
- **One warm letter block per page:** `.card-warm` or `.card-quiet.card-warm` holds the human note: Coach Signal, Weekly Body Brief, Protein anchors, Steps & gut check, Account & data, etc.
- **Page header:** overline kicker, serif page title, one-line subtitle, right-aligned actions. On mobile the header compresses to ≤140 px; primary actions share the row.
- **Metric rail:** joined `.tile-row` with hairline dividers, never loose floating mini-tiles unless nested in a card.
- **Sheets:** bottom sheets on mobile, centred dialogs ≥768 px, with a labelled title, focus trap, inert background, Escape/backdrop close, scroll containment and focus restore.
- **Empty states:** say what is missing and the next smallest action.

Spacing uses the 4 px scale (`--s1`…`--s16`). Card radius 12 px; controls 8–9 px; pills only for chips.

## Motion

- Easing: `cubic-bezier(0.16, 1, 0.3, 1)`; 120–240 ms for state changes, 340–520 ms for page/entrance reveals.
- Chart strokes draw once; forecast/area fade in.
- Active navigation rail animates on change; page content rises 6 px.
- All motion is disabled under `prefers-reduced-motion: reduce`.
- Hover transforms are pointer-gated; touch uses a subtle press scale only.

## Accessibility

- Skip link to `#main-content`; route changes update `document.title` and move focus to `<main>`.
- Dialogs: `role="dialog"`, `aria-modal`, `aria-labelledby`, first focus inside, Tab cycling, Escape closes, background `inert`/`aria-hidden`, focus restored to the trigger.
- Inputs are 16 px on mobile to avoid iOS zoom; labels are real `<label>`/Field wrappers.
- Touch targets ≥44 px for primary actions; icon-only buttons have `aria-label`.
- Charts have `role="img"` and descriptive `aria-label`; raw data remains available in tables/summaries.
- Status is never colour-only: badges include text, missions use check icons and labels.
- No nested interactive controls (never wrap a `<Button>` inside `<a>`); navigate programmatically or use link styling.

## Page notes

- **Today:** focal trajectory + fuel plates, joined metric rail, training plate, borderless coach/ledger cards, Momentum as the only score ring (the weekly scorecard number lives in helper text).
- **Nutrition:** fuel plate with ring and macro bars; quick-log ledger for usual meals, recents, copy-yesterday and quick macros; meal sections; supporting water/intake/anchors ledgers.
- **Training:** programme block with automatic deload/phase map; day tabs; editable focal day plate; borderless volume/progression/split/session ledgers; Life Fitness station setup with Station Card editing.
- **Session:** per-exercise cards with target plate, collapsible setup cue, Station Card and swap/pain flags, warm-up and working set rows, persistent rest timer, finish sheet with two-step discard.
- **Body:** focal trajectory/composition plates, joined tiles, scenario planner, measurement ledger, private photo gallery, model explanation letter.
- **Insights:** Coach plate, Weekly Body Lab Brief letter, scorecard, signal feed, adaptive TDEE, calorie target, trajectory cone, readiness breakdown, model registry.
- **Settings:** profile & targets, strength baselines, notifications/reminders (non-clipping time fields on mobile), local AI status, life modes, backup health, account/data letter with ZIP/JSON export and import.

## Verification checklist

- 320 / 360 / 390 / 1440 px layouts have no horizontal overflow.
- No console or page errors during primary flows.
- Keyboard-only dialog open/close restores focus and traps Tab.
- Offline mode shows the status bar, serves cached pages and replays queued writes.
- Screenshots in `docs/screenshots/` come from fictional demo data only.
