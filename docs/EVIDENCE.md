# Evidence & References

Soma's defaults are pragmatic starting points drawn from established nutrition, training and physiology literature. They are not clinical prescriptions. This page lists the main ideas and sources behind the models and default plan.

## Energy balance and body composition

- **Energy balance:** changes in body energy stores track cumulative energy intake minus expenditure; 7700 kcal/kg is the conventional approximation for mixed tissue. Soma uses a state-space filter so noisy daily scale readings are smoothed before inferring expenditure.
- **Mifflin–St Jeor equation** (1990) for resting metabolic rate, multiplied by an activity factor as the TDEE prior.
- **Adaptive TDEE:** Hall-style energy-balance models and commercial adaptive systems (e.g. MacroFactor's approach) motivate combining intake and weight trend rather than trusting a static formula.
- **Forbes / two-compartment models:** fat and lean mass change differently during deficits and surpluses; protein intake and resistance training protect lean mass. Soma's Monte-Carlo forecast uses a simplified partition with adaptive thermogenesis.
- **Diet breaks:** the MATADOR trial (Byrne et al., 2018) found intermittent energy restriction with maintenance breaks can improve fat loss and reduce metabolic adaptation compared with continuous restriction. Soma's template places an optional maintenance week around week 7.
- **Body fat:** US Navy circumference regression (weight/height/waist/neck/hip) and the Deurenberg BMI-based estimate are screening estimates with meaningful individual error; Soma displays an uncertainty range and labels the method.

References:
- Mifflin MD, St Jeor ST, et al. *A new predictive equation for resting energy expenditure in healthy individuals.* Am J Clin Nutr. 1990.
- Hall KD, et al. *Energy balance and its components: implications for body weight regulation.* Am J Clin Nutr. 2012.
- Byrne NM, et al. *Intermittent energy restriction improves weight loss efficiency in obese men: the MATADOR study.* Int J Obes. 2018.
- Deurenberg P, et al. *Body mass index as a measure of body fatness: age- and sex-specific prediction formulas.* Br J Nutr. 1991.
- US Department of Defense. *Body Composition and Body Fat Percentage Standards* (circumference method).

## Protein, volume and effort

- **Protein:** Morton et al. (2018), meta-analysis of 49 trials, found resistance-training gains plateau around 1.6 g/kg/day, with higher intakes (up to ~2.2 g/kg) potentially helpful in a deficit. Soma defaults to 1.8 g/kg with a practical clamp and lets users override it.
- **Weekly volume:** Pelland et al. (2024) Bayesian dose–response analysis and Schoenfeld et al. (2017) support roughly 10–20 hard sets per muscle per week with diminishing returns beyond that. Robinson et al. (2024) supports ≥2 sessions per muscle per week when volume is equated.
- **Proximity to failure:** Grgic et al. (2021) and Refalo et al. (2023) found no meaningful hypertrophy advantage to training to failure versus stopping 1–3 reps short for most sets; RIR 1–3 is the default working range, with RIR 2–3 on main lifts.
- **Machines vs free weights:** Schwanbeck et al. (2020) found similar hypertrophy outcomes for machines and free weights when volume and effort are matched. Machines make the plan accessible and joint-friendly; free-weight compounds remain for bench, row, press and arm work.
- **Frequency:** the 5-day template gives each major muscle at least two weekly touches and arms 2–3 touches, with balanced direct-set targets (chest 12, back 16–19, quads 14–16, hamstrings 9, glutes 9, calves 11, biceps 13–15, triceps 10–11, lateral delts 7–9).

References:
- Morton RW, et al. *A systematic review, meta-analysis and meta-regression of the effect of protein supplementation on resistance training-induced gains in muscle mass and strength.* Br J Sports Med. 2018.
- Schoenfeld BJ, et al. *Dose-response relationship between weekly resistance training volume and increases in muscle mass.* J Sports Sci. 2017.
- Pelland JC, et al. *The resistance training dose-response: meta-analyses for weekly sets and frequency.* (2024).
- Robinson Z, et al. *Training frequency and hypertrophy: a meta-analysis.* (2024).
- Grgic J, et al. *Effects of resistance training performed to repetition failure or non-failure on muscular strength and hypertrophy: a systematic review and meta-analysis.* J Sport Health Sci. 2021.
- Refalo MC, et al. *Influence of resistance training proximity-to-failure on skeletal muscle hypertrophy: a systematic review with meta-analysis.* Sports Med. 2023.
- Schwanbeck SR, et al. *Effects of free weights and machine training on muscular strength in high-school athletes / comparison of free weight and machine training.* J Strength Cond Res. 2020.

## Strength modelling and running

- **Epley formula** for estimated 1RM, adjusted for reps in reserve: `e1RM = weight × (1 + (reps + RIR)/30)`.
- **Daniels–Gilbert VDOT** oxygen-cost equations for equivalent race times; VDOT is a pacing and training guide, not a guarantee.
- **Riegel formula:** `T2 = T1 × (D2/D1)^1.06`, validated approximately within a 0.5×–2× change in distance from the reference effort. Soma withholds Riegel outside that range and rejects runs under 1 km.
- **ACSM metabolic equations** for walking/running energy expenditure with speed and incline.
- **Session-RPE and ACWR:** Foster et al. (2001) session-RPE load; Gabbett's acute:chronic workload ratio is used as one input to readiness, with 0.8–1.3 as the typical sweet spot and >1.5 as a spike flag. With no training history the load component is omitted.

References:
- Epley B. *Poundage chart.* Boyd Epley Workout. 1985.
- Daniels J, Gilbert J. *Oxygen power: performance tables for distance runners.* 1979.
- Riegel PS. *Athletic records and human endurance.* American Scientist. 1981.
- Foster C, et al. *A new approach to monitoring exercise training.* J Strength Cond Res. 2001.
- Gabbett TJ. *The training-injury prevention paradox: should athletes be training smarter and harder?* Br J Sports Med. 2016.
- American College of Sports Medicine. *ACSM's Guidelines for Exercise Testing and Prescription* (metabolic equations).

## Recovery, habits and psychology

- **Sleep:** Nedeltcheva et al. (2010) showed identical calorie restriction with short sleep shifted loss toward lean mass and reduced fat loss, and increased appetite. Soma targets 7–7.5+ hours and includes sleep in readiness and Momentum.
- **Adherence and self-compassion:** all-or-nothing thinking and shame predict dropout; minimum viable sessions, "never miss twice", and process-focused metrics support consistency. Soma's Momentum score, missions and Life modes encode this.
- **Recomposition dashboard:** when scale weight stalls, waist, photos, strength trend and 7-day averages give a more reliable picture than a single morning weight. The Weekly Body Lab Brief and seven progress metrics surface this.
- **Creatine:** 3–5 g/day creatine monohydrate is well supported for strength and lean mass, with vegetarians likely to benefit more due to lower baseline stores; no loading protocol is required.
- **Jawline / posture:** jawline visibility is primarily body fat and genetics; there is no credible evidence that chewing gum or "mewing" changes adult jaw shape. Posture work (rows, face pulls, chin tucks) can help forward-head/rounded-shoulder habits.

References:
- Nedeltcheva AV, et al. *Insufficient sleep undermines dietary efforts to reduce adiposity.* Ann Intern Med. 2010.
- Kreider RB, et al. *ISSN exercise & sport nutrition review: research & recommendations.* J Int Soc Sports Nutr. 2017 (creatine monohydrate section).
- Gordon BR, et al. *Association of efficacy of resistance exercise training with depressive symptoms: meta-analysis.* JAMA Psychiatry. 2018.

## Nutrition data and local AI

- **Food composition:** seed values are approximate Indian-kitchen and common-food composition figures (soya chunks ~52 g protein/100 g dry, paneer ~18 g/100 g, tofu ~12.5 g/100 g, whey ~24 g/scoop, dals/legumes ~20–24 g/100 g dry, roti ~40 g, katori ~150 g). The Indian Food Composition Tables (IFCT 2017) are a useful authoritative reference.
- **Open Food Facts** v2 product API provides packaged-food per-100 g values without an API key; Soma caches products locally after lookup and only calls it when a barcode is scanned.
- **Local language models:** `qwen3.5:4b` for structured JSON extraction and coach summaries, `qwen3-vl:8b-instruct` for meal-photo parsing through Ollama. Parsed items are always shown for user confirmation before logging; the model is optional and rules/deterministic search work without it.
- **Web Push:** VAPID P-256 keys + service worker `push`/`notificationclick` handlers; HTTPS and home-screen install on Android improve reliability. Soma reports push-service acceptance, not guaranteed device display.

References:
- Longvah T, Ananthan R, Bhaskarachary K, Venkaiah K. *Indian Food Composition Tables.* National Institute of Nutrition, 2017.
- Open Food Facts API documentation: https://openfoodfacts.github.io/openfoodfacts-server/api/
- Ollama model library: https://ollama.com/library
