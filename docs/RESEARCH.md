# OSMIUM — Research Notes

Condensed from the evidence and product research that drove the plan, models and UX. Sources are linked for verification; numbers are rounded.

## Training & body recomposition

- **Recomposition is realistic for returning lifters with higher body fat + adequate protein + resistance training** — Barakat et al. 2020 systematic review (15 studies); Xiao et al. 2025; Noh et al. 2025.
- **Deficit size:** meta-regression suggests deficits beyond ~500 kcal/day blunt lean-mass gain; **0.5–1% BW/week** is the common guideline (for an 80 kg athlete → 0.4–0.8 kg/wk). Our default recommendation is ~0.5 kg/wk with a 350–550 kcal deficit and rate-based adjustment.
  - https://burnbodyfat.blog/calories-for-body-recomposition
  - https://theworkoutmag.com/training/lower-body-fat-percentage-evidence-blueprint
- **Protein:** Morton et al. 2018 meta-analysis (49 studies, 1,863 participants): gains plateau near **1.6 g/kg/day**, higher intakes (up to ~2.2; 2.4 g/kg in a 40% deficit, Longland et al.) help during cuts. OSMIUM default: **1.8 g/kg**, rounded and clamped to a sensible range (140–175 g) for the default template; every user can override it in Settings or onboarding.
- **Weekly volume:** Pelland et al. 2024 Bayesian dose–response (67 studies): minimum ~4 sets/muscle/week, clear benefit to **10–20 sets**, diminishing returns beyond. Schoenfeld 2017 meta-analysis: ~0.37% extra hypertrophy per added weekly set. Robinson 2024 frequency meta-analysis: **2×/week per muscle** when volume equated.
  - https://www.stierapp.com/statistics/muscle-growth-statistics
  - https://kaizer.app/en/blogs/training-frequency-and-hypertrophy
  - https://doi.org/10.1249/MSS.0000000000001764
- **Effort:** Grgic et al. 2021 meta-analysis (15 studies): training to failure gives no meaningful hypertrophy advantage over stopping 1–3 reps short → RIR 2–3 main range; Refalo et al. 2023 proximity-to-failure review supports sets near ~3 RIR.
- **Machines vs free weights:** Schwanbeck et al. 2020 meta-analysis (13 studies) found no overall hypertrophy difference; leg press matches squat for quadriceps (squat better for glutes/erectors/jump carryover). Our plan uses **leg press + leg extension + leg curl + hip thrust + DB RDL** and offers smith/split squat alternatives — no squat rack or conventional deadlift required.
  - https://research.poin-t-go.com/en/research/free-weights-vs-machines-muscle-growth
  - https://thelongevitystore.com/blogs/blog/leg-press-vs-squat
- **Aesthetic priorities:** lateral delts, upper chest, lats (V-taper), arms, calves, neck, forearms; jawline is largely body-fat and genetics driven. Preloaded plan double-emphasizes lateral delts and upper chest and adds neck/forearm/calf work.
- **Cardio / NEAT:** low-impact incline walking (`20–25 min, 8–12%, 3.5–4.5 km/h`) preserves recovery; high-volume running causes interference (Wilson et al. 2012 meta-analysis). Zone 2 vs HIIT: similar fat loss when energy matched, HIIT ~40% time-saving (Wewege 2017); steps and adherence win for this use case.
  - https://simplifiedfitness.fit/blog/cardio-concurrent-training-interference-effect
- **Baseline estimates:** Mifflin–St Jeor BMR × activity multiplier is the prior for the Kalman filter; adaptive TDEE replaces it as paired days accumulate (MacroFactor-style energy-balance approach).
  - https://aitrainingplan.app/en/compare/macrofactor-vs-happy-scale
  - https://caleye.fit/blog/macrofactor-tdee-tracking-accuracy

## Forecasting & body composition

- **Energy balance state-space model:** weight change = (intake − expenditure)/7700 kcal/kg; two-state Kalman filter is used in open-source adaptive TDEE implementations (`almostjacked/fitness-tools` v0.4, `cramnivek/adaptive-macro`).
- **Hall / Forbes models:** two-compartment fat/lean dynamics, adaptive thermogenesis and Forbes partition used for the 400-run Monte-Carlo forecast.
  - https://ar5iv.labs.arxiv.org/html/1704.00868
  - https://www.tandfonline.com/doi/pdf/10.1080/17513758.2010.508541
- **Diet breaks (MATADOR trial, Byrne et al.):** alternating 2 weeks deficit + 2 weeks maintenance gave better fat loss and less metabolic slowdown than continuous restriction. Plan includes an optional 5–7 day maintenance break around week 7; `docs`/UI explains it.
- **Running:** Riegel `T2 = T1(D2/D1)^1.06`; Daniels–Gilbert VDOT equations. https://runregimen.com/blog/race-time-predictions-complete-guide
- **ACWR & session-RPE:** Foster 2001 session-RPE load; 0.8–1.3 ACWR sweet spot, >1.5 elevated risk (Gabbett).
  - https://research.poin-t-go.com/en/how-to/how-to-use-rpe-session-rpe-monitoring
- **US Navy body fat:** circumference regression formula; Deurenberg BMI fallback.

## Nutrition data

- Curated **123 foods** based on Indian kitchen composition values: soya chunks ~52 g protein / 100 g dry, paneer ~18 g/100 g, tofu ~12.5 g/100 g, whey ~24 g/scoop, dals/legumes ~20–24 g protein / 100 g dry, roti ~40 g, katori ~150 g. Offline search + Open Food Facts barcode covers packaged foods; custom foods and recipes cover the rest.
  - IFCT 2017 reference: https://github.com/ifct2017/compositions
- **Open Food Facts** v2 product-by-barcode API (free, no key): per-100g energy/protein/carbs/fat/fibre/sugar/sodium/salt; cached locally after first lookup.
  - https://selfhostednutrition.org/api/open-food-facts-api-tutorial
- **Soy safety:** 2021 meta-analysis of 41 clinical studies found no significant effect of soy foods/protein/isoflavones on testosterone, estradiol or SHBG in adult men; normal portions fine for thyroid (meta-analysis of 18 trials).
  - https://simplifiedfitness.fit/blog/soya-chunks-protein-profile-isoflavone-safety-myths
- **Vegetarian nutrients:** B12, vitamin D, omega-3 (EPA/DHA), iron, zinc, iodine are worth checking; vegetarians have lower muscle creatine stores and respond well to 3–5 g/day creatine monohydrate (no loading needed).
  - https://nutsutra.com/blog/creatine-for-vegetarian-athletes-in-india-safety-dosage-and-myths

## Recovery, psychology & behaviour

- **Sleep in a deficit:** Nedeltcheva et al. 2010: 5.5 h vs 8.5 h sleep under identical calorie restriction → 60% more lean-mass loss and 55% less fat loss. Short sleep raises ghrelin (~15%) and lowers leptin (~18%), increasing next-day intake by ~300–550 kcal.
  - https://www.maikwiedenbach.com/sleep-optimization-for-fat-loss-and-muscle-growth
- **Gym anxiety:** 50–65% of people report gym anxiety; exposure + competence building (fixed short routine, 4–8 weeks) reduces it. Resistance training reduces anxiety/depression symptoms in young people (Marinelli et al. 2024 meta-analysis; Gordon et al. 2018 JAMA Psychiatry).
  - https://fitnessrec.com/articles/gym-anxiety-for-athletes-proven-strategies-to-feel-confident-and-train-without-fear
  - https://onlinelibrary.wiley.com/doi/10.1111/eip.13528
- **Habit & relapse:** all-or-nothing thinking and shame drive dropout; self-compassion, "minimum viable" sessions (10-minute rule), never miss twice, and visible process metrics protect adherence. The Today screen's Momentum score + missions + streak implement this.
  - https://www.yazen.com/uk/articles/use-self-compassion-to-succeed-with-exercise
  - https://yourfit.ai/blog/how-to-stay-consistent-gym-workout-habit
- **Progress when the scale stalls:** waist, photos, strength trend, 7-day average and habit score are the evidence-based recomp dashboard; the scale lies daily.
  - https://formatrack.app/guides/track-body-recomposition

## Aesthetics / jawline honesty

- Jawline visibility is driven by genetics and overall body fat; **mewing and gum chewing have no credible evidence** for changing adult jaw shape (2024 randomized trial found no masseter thickness or jaw-shape change; orthodontic associations warn of joint/speech issues). OSMIUM does not sell looksmaxxing gimmicks; it focuses on leanness, posture, grooming basics, sleep and training.
  - https://www.minvelle.com/blogs/oral-health/does-chewing-gum-give-you-a-jawline-2026
  - https://realworldappeal.com/en/blog/face-fat-jawline-myth
- **Posture:** corrective exercise trials (e.g., Seidi et al., Scientific Reports) support chin tucks + strengthening upper-back/scapular muscles for forward-head/rounded-shoulder posture. Plan includes rows, face pulls, rear-delt work, chin tucks.
  - https://www.shred.app/thinking/upper-crossed-syndrome-exercises-rounded-shoulders

## Local AI & web platform

- Local models: **Qwen 3.5 4B** (structured JSON extraction + coach summary) and **Qwen 3-VL 8B Instruct** (meal photos) via Ollama on the 7900 GRE (16 GB VRAM); 2026 16 GB guidance recommends Qwen3-VL 8B / Gemma 4 12B for vision and Qwen 3.5 4B for best quality-per-GB structured extraction.
  - https://insiderllm.com/guides/vision-models-locally
  - https://tecadmin.net/best-local-llms-by-gpu-vram
  - https://www.glukhov.org/nl/post/2026/01/choosing-best-llm-for-ollama-on-16gb-vram-gpu
- **PWA Web Push:** VAPID P-256 keys, `pywebpush`, service worker `push` + `notificationclick` handlers; requires HTTPS (Cloudflare Tunnel provides it) and home-screen install on Android for reliable notifications.
  - https://pusharoo.com/guides/python-web-push
- **Design research:** Shopify dark-first palette/inset elevation + taste-skill anti-slop rules; Lazyweb real screens (Fitbod, Strava, Gentler) for mobile layout grammar (segmented time-range, tinted stat tiles, streak/consistency calendar, bottom tabs). Full log in `DESIGN.md`.
