# fiscal_calendar_arena

> **Time Series 101 — "Your forecast is comparing 4 weeks to 5 and calling it seasonality."**
> An educational "101" / ARENA portfolio project for a data-science audience.

This file is the single source of truth for how to build and reason about this repo. Read §5
(**Domain knowledge**) before writing or changing anything under `src/calendar/` — the fiscal
calendar is fiddly and easy to get subtly wrong, so correctness there is *asserted*, never assumed.

---

## 1. Identity

Fiscal-calendar forecasting **arena** on **planted-truth synthetic demand**. The core deliverable is a
**from-scratch fiscal-calendar engine** (4-4-5 / 4-5-4 / 5-4-4 grouping, 13-week quarters, 52/53-week
years, ISO week-date cross-check). On top of it sit calendar features, a holiday mapper, a planted-truth
generator, two forecasting models + baselines, a fiscal-aware backtester, **6 notebooks**, and **1
Streamlit app**.

- **Format:** GitHub repo — `src/` library + Jupyter notebooks + Streamlit app.
- **Runs in:** a 2-CPU / 8 GB GitHub Codespace, **no GPU**. Everything fits in seconds; each notebook < 4 min.
- **Everything is free/open-source, keyless, CPU-only. No scraping, no API keys, no registration.**

**Narrative build-up (also the notebook order):**
the calendar you forgot → **phantom seasonality** (showpiece 1) → **the 53rd week + broken YoY**
(showpiece 2) → forecasting on the right grain → holidays that won't sit still → what to actually do.

---

## 2. The thesis (the whole point, on one screen)

Most forecasting a DS does is for a business that does **not** run on the Gregorian calendar. Retail,
manufacturing, and finance run on a **4-4-5 / 4-5-4** fiscal calendar where a "month" is a whole number
of **weeks** (4 or 5), a quarter is exactly **13 weeks**, a year is **52 weeks**, and a **53rd week** is
inserted roughly every 5–6 years to stay anchored. The default workflow ("resample to monthly and fit")
silently assumes Gregorian months and breaks in two measurable ways:

1. **Phantom seasonality (arithmetic, not behavior).** A 4-week fiscal month has **25% less** selling
   time than a 5-week one. Summing demand to calendar/fiscal-month *totals* mixes periods of unequal
   length, so **even dead-flat weekly demand** produces a strong, regular month-over-month swing. Hand
   that to a seasonal model and it confidently "learns" quarterly seasonality that does not exist.
   **Fix:** carry period length — divide by weeks-in-period, or add it as a regressor — and it vanishes.

2. **Broken year-over-year.** Fiscal periods drift against Gregorian dates; the inserted 53rd week shifts
   everything after it. **Date-based YoY** then lines up mismatched weeks and reports a phantom
   boom-and-bust around every 53-week year with **zero** real demand change. **Fix:** align YoY by
   **fiscal week number** (week *W* this year vs week *W* last year), handling week 53 explicitly.

3. **Holidays don't sit still.** A holiday falls in a **different fiscal week** each year (Easter wanders
   >1 month). Keyed to calendar dates, its spike smears across the wrong fiscal periods. **Fix:** map
   holidays into **fiscal weeks**.

**The recipe (Notebook 06):** find out what calendar the business runs on → forecast at the **weekly**
(or daily) grain and aggregate up, **never** resample to calendar months → always include **period
length + trading days + a 53-week flag** as regressors → align YoY by **fiscal week** → place holidays in
**fiscal space** → backtest with **fiscal-aware rolling-origin CV** so evaluation doesn't leak.

> **On magnitudes — do not over-claim.** The effect sizes are *arithmetic* and **setting-dependent**, so
> measure them against the planted truth; never hard-code a headline number. One extra week is ≈ **1/52
> (~1.9%)** of a year, ≈ **1/13 (~7.7%)** of a quarter, and up to **~25%** of a month when a 4-week span
> is compared against a 5-week one. The *mechanism* is the lesson, not the percentage.

> **No overreach.** Gregorian months are fine for purely operational daily series with **no** fiscal
> reporting. The rule is "match the model's time axis to the business's calendar and carry period-length
> regressors," **not** "never use monthly."

---

## 3. Stack & environment

- **Python 3.11+.** Package manager: **`uv`** (lockfile `uv.lock` is committed).
- **Core deps:** `numpy`, `scipy`, `pandas`, `statsmodels`, `scikit-learn`, `xgboost`,
  `holidays` (keyless), `matplotlib`, `plotly`, `streamlit`, `pydantic`, `pydantic-settings`, `pyyaml`.
- **Optional extras:** `prophet` + `statsforecast` (`extra-models`, cross-check the fiscal model);
  `workalendar` (`holidays-extra`, more holiday systems).
- **Dev:** `pytest`, `pytest-cov`, `ruff`, `ty`, `jupyter`, `jupyterlab`, `ipykernel`, `nbconvert`, `nbclient`.
- **Constraints:** 2 CPU / 8 GB / no GPU. Weekly series spanning several years = thousands of rows;
  feature frames are tiny. ETS / SARIMA / gradient boosting all fit in seconds.

---

## 4. Repository layout

```
src/
  config.py              # pydantic-settings; loads config/settings.yaml (calendar type, anchor, week-start, seeds)
  calendar/              # ← THE ENGINE (core deliverable). See §5 before editing.
    fiscal.py            # 4-4-5 / 4-5-4 / 5-4-4 month grouping within 13-week quarters
    weeks.py             # 52- vs 53-week-year logic; year-end anchoring; ISO 8601 week-date
    map.py               # Gregorian date <-> fiscal (week, period/month, quarter, year)
    align.py             # fiscal-week-aligned YoY and lag alignment (handles week 53)
  features/
    calendar_features.py # weeks-per-period, weekend/trading-day counts, 53-week flag, period length
    holidays.py          # fixed + moving holidays (keyless `holidays` lib) mapped into fiscal weeks
  synthetic/
    generate.py          # PLANTED weekly seasonality + trend + holiday lifts + noise; spans a 53-week year
  models/
    calendar_month.py    # naive calendar-month model (ETS / SARIMA on resampled monthly totals)
    fiscal_weekly.py     # fiscal-aware weekly model WITH calendar regressors
    baselines.py         # seasonal-naive by calendar date  vs  seasonal-naive by fiscal week
  evaluation/
    backtest.py          # fiscal-aware rolling-origin cross-validation (no leakage)
    decompose.py         # calendar artifact vs real signal, measured against the planted truth
    metrics.py           # MASE, RMSSE, and YoY error
    comparison.py        # the arena harness that runs models and tabulates results
  visualisation.py       # shared plotting helpers (matplotlib + plotly)

config/settings.yaml     # calendar type, fiscal year-end anchor, week-start, seasonality knobs, seeds
notebooks/01..06         # see §8
app/streamlit_app.py     # see §9
tests/                   # see §12 — every headline claim is an assertion here
outputs/figures/         # saved figures for the article (generated, not hand-edited)
```

Import style: the top-level package is **`src`** (e.g. `from src.calendar.map import to_fiscal`).
Notebooks and `python -m src...` are run **from the repo root** (the code is not pip-installed; see §11).

---

## 5. Domain knowledge — the fiscal calendar (read before touching `src/calendar/`)

### 5.1 The 4-4-5 family (a.k.a. the 52/53-week calendar)
- The **week** is the atomic unit: 7 days starting on a configurable weekday (retail default **Sunday**).
- A fiscal **month/period** = **4 or 5 whole weeks** (never a partial week).
- A **quarter = 3 months = exactly 13 weeks**. The pattern names the week-counts per quarter and repeats
  every quarter:
  - **4-4-5** → month lengths `[4,4,5, 4,4,5, 4,4,5, 4,4,5]`
  - **4-5-4** (NRF retail standard) → `[4,5,4, 4,5,4, 4,5,4, 4,5,4]`
  - **5-4-4** → `[5,4,4, 5,4,4, 5,4,4, 5,4,4]`
- A **normal fiscal year = 4 quarters = 52 weeks = 364 days.**

### 5.2 Why the 53rd week exists
52 weeks = 364 days, but a solar year ≈ 365.25 days, so the fiscal year-end date drifts ~1.25 days
earlier each year. To stay anchored near a target date, a **53rd week** is inserted roughly every **5–6
years**. The extra week is appended to the **last month of the fiscal year** (so Q4's final month becomes
5 or 6 weeks that year). A 53-week year has **53 weeks = 371 days**.

### 5.3 Year-end anchor rules (configurable)
Two common conventions — the engine computes which years get a 53rd week **from the rule**, then is
validated against a reference:
1. **"Last `<weekday>` of `<month>`"** (e.g. last Saturday of January).
2. **"`<weekday>` nearest the end of `<month>`"** — the **NRF 4-5-4** standard: the fiscal year **ends on
   the Saturday nearest January 31** (equivalently, **starts the Sunday nearest February 1**); weeks run
   **Sunday→Saturday**.

### 5.4 Reference data for tests
- **NRF 4-5-4 53-week years:** **2006, 2012, 2017, 2023, 2028, 2034.** The engine's 53-week detection
  must reproduce this list over a long span (asserted).
- **ISO 8601 week-date** (`date.isocalendar()`): Monday-start weeks, week 1 contains the first Thursday
  (i.e. Jan 4). Used as an **independent, standard 52/53-week system** to cross-check the engine's week
  arithmetic. (ISO 53-week years are a *different* set from NRF — they are not interchangeable; ISO is a
  sanity check on week counting, not the retail calendar itself.)

### 5.5 Invariants the engine must satisfy (assert these)
- Every quarter is **13 weeks** (in a 52-week year); the 4 quarters sum to 52, or **53** in a 53-week year.
- Month lengths follow the configured pattern exactly, with the extra week landing only in the year's
  **last** month.
- `to_fiscal(greg_date)` and `to_gregorian(fiscal_tuple)` are **round-trip inverses** on week boundaries.
- Consecutive fiscal weeks are exactly **7 days** apart; the year-end date tracks the anchor rule.
- Fiscal-week YoY aligns **week W ↔ week W** across years, including the 53-week boundary (define and
  test the week-53 case — e.g. compare wk 53 against wk 52 of a 52-week neighbor, or flag it; whatever is
  chosen, it is explicit and tested).

### 5.6 Gotcha: the `calendar` package name
`src/calendar/` deliberately shadows nothing at import time because imports are **absolute** (`src.calendar`),
so `import calendar` *inside* those files still resolves to the **stdlib** `calendar`. Ruff's `A005`
(module-shadows-stdlib) is therefore silenced for `src/calendar/*` only — see `pyproject.toml`.

---

## 6. The arena methodology — planted truth

The project rests on **synthetic data with a known ground truth**, because only then can each claim be
*measured* instead of asserted. `src/synthetic/generate.py` plants exactly-known **weekly** seasonality,
trend, holiday lifts, and noise, recorded on a configurable fiscal calendar, and produces several
multi-year series:
- **flat** (no seasonality at all — makes phantom seasonality unmistakable),
- **seasonal**, **trending**, **holiday-driven**.

At least one series **deliberately spans a 53-week year** so the YoY break is observable. Every showpiece
compares reported numbers against this planted truth. An **optional** notebook cross-checks the phantom
effect on a real **keyless** open retail series (e.g. **UCI Online Retail II**) to show it is not a
synthetic artifact — no scraping, no registration.

---

## 7. Module contracts (public API — as built; keep names stable)

The engine is functional and side-effect-free. Actual surface (all `cfg`/`config` args default to
`get_settings().calendar`):

- `src/calendar/weeks.py`: `fiscal_year_end(fy, cfg)`, `fiscal_year_start(fy, cfg)`,
  `weeks_in_fiscal_year(fy, cfg) -> {52|53}`, `is_53_week_year(fy, cfg)`,
  `nearest_weekday(date, weekday)`, `iso_week(date) -> (iso_year, iso_week, iso_weekday)`.
- `src/calendar/fiscal.py`: `PATTERNS`, `month_lengths(pattern, is_53_week) -> list[int]` (len 12,
  sums to 52/53), `period_boundaries(pattern, is_53_week)`, `quarter_of_period(period)`.
- `src/calendar/map.py`: `FiscalDate`, `to_fiscal(date, cfg=None) -> FiscalDate`,
  `to_gregorian(FiscalDate, cfg=None) -> date` (round-trip inverses), `fiscal_week_start(...)`,
  `fiscal_frame(start_fy, end_fy, cfg=None) -> DataFrame` (per-week backbone; index `week_start`).
- `src/calendar/align.py`: `fiscal_week_yoy(df, value_col)` (the fix), `period_total_yoy(df, value_col,
  grain)` (the naive dashboard comparison it replaces), `date_yoy(series, weeks=52)`.
- `src/features/calendar_features.py`: `add_time_index`, `add_fourier`, `period_features(frame, value_col)`
  (weeks_in_period, trading/weekend days, 53-week flag, totals), `per_week_average`, `design_matrix`.
- `src/features/holidays.py`: `holiday_fiscal_weeks(country, years, cfg)`, `add_holiday_flag(frame, ...)`.
- `src/synthetic/generate.py`: `generate(kind, settings=None, seed=None, amplitude=None) -> DataFrame`
  with `true_demand` (truth) + `demand` (observed); `KINDS = (flat, seasonal, trend, holiday)`; `main()`.
- `src/models/`: `baselines.seasonal_naive_by_fiscal_week / seasonal_naive_by_date(frame, holdout_mask)`;
  `CalendarMonthModel(method="ets").fit(frame).predict_weeks(test)`; `FiscalWeeklyModel().fit(frame).predict(test)`.
- `src/evaluation/`: `metrics.{mae,rmse,mase,rmsse,yoy_error}`; `backtest.fiscal_year_splits(frame,
  min_train_years)`; `decompose.{calendar_month_totals,phantom_table,seasonality_strength}`;
  `comparison.run_arena(frame, holdout_fy) -> DataFrame` (rmse+mase per model).

Config: `src/config.py` — `load_settings()/get_settings()` parse `config/settings.yaml` into pydantic
models (`CalendarConfig`: pattern/anchor/week_start; `GenerationConfig`: FY range, base_demand, trend,
seasonal_amplitude, holiday_lift, noise_sd, holiday_country, **seed=806**). Default span **FY2015–2024**
covers the 53-week **FY2017** and **FY2023**.

---

## 8. Notebooks (each < 4 min, run top-to-bottom from repo root)

1. **01 — The Calendar You Forgot:** build the engine; map Gregorian → fiscal week/period/quarter/year
   under 4-4-5 / 4-5-4 / 5-4-4; show month = 4 or 5 weeks, quarter = 13; identify 53-week years over a span.
2. **02 — The Phantom Seasonality (showpiece 1):** plant **flat** demand → aggregate to month totals →
   watch strong seasonality appear → a seasonal model "learns" it → carry period length → it vanishes.
3. **03 — The 53rd Week & Broken YoY (showpiece 2):** flat series spanning a 53-week year → **date-based
   YoY** shows a phantom boom/bust → **fiscal-week alignment** flattens it → quantify the injected error.
4. **04 — Forecasting on the Right Grain:** calendar-month model vs fiscal-aware weekly model (+ calendar
   regressors); fiscal-aware rolling-origin backtest; fiscal model **beats** calendar model vs the truth.
5. **05 — Holidays That Won't Sit Still:** fixed holidays shifting fiscal weeks across years, Easter
   wandering >1 month; map into fiscal weeks; forecast improves once holidays are placed where they fall.
6. **06 — What to Actually Do:** the honest framework (see §2 recipe); when Gregorian is genuinely fine;
   ships the engine + features + backtester for the reader's own series. Cross-links `data_leakage_101`
   (fiscal-aware CV = temporal CV done right).

---

## 9. Streamlit app (`app/streamlit_app.py`)

Four tabs, all on synthetic planted-truth data:
1. **Calendar explorer** — pick pattern / year-end anchor / week-start; look up any date's fiscal week,
   period, quarter, year; 53-week years highlighted.
2. **Phantom seasonality** — start from flat truth; toggle fiscal vs calendar-month aggregation.
3. **YoY aligner** — date-based vs fiscal-week-aligned YoY on a series spanning a 53-week year.
4. **Forecast arena** — calendar-month vs fiscal-aware model; error shown against the planted truth.

---

## 10. Configuration & reproducibility

- All knobs live in `config/settings.yaml`, loaded through `src/config.py` (pydantic-settings).
- **Everything is seeded** — generation and CV splits. Re-running reproduces identical series and results.
- The headline claims are **asserted** against the planted truth or a reference calendar (see §12), not
  eyeballed. Figures saved to `outputs/figures/` are build artifacts.

---

## 11. Commands (`make help` lists all)

| Command | Does |
|---|---|
| `make setup` | install `uv` if missing, `uv sync --all-extras`, register the Jupyter kernel |
| `make sync` | `uv sync --all-extras` |
| `make generate` | generate the synthetic fiscal series (`python -m src.synthetic.generate`) |
| `make lint` | `format` + `check` + `typecheck` (ruff format, ruff check --fix, ty) |
| `make test` / `make test-cov` | pytest (with coverage) |
| `make notebooks` | execute all notebooks **in place** (`nbconvert --execute --inplace`, 240 s each) → writes PNGs to `outputs/figures/` + JSON to `outputs/tables/` |
| `make run` | Streamlit app on :8501 |
| `make lab` | JupyterLab on :8888 |
| `make ci` | `sync lint test` | 
| `make dev` | `lint test` (fast loop) |
| `make clean` / `make reset` | clear caches / also drop `.venv` |

The project is **not pip-installed** (`tool.uv.package = false`); `src` is importable because
`python -m` and notebooks run **from the repo root**. Always invoke through `uv run` / `make`.

---

## 12. Testing & success criteria (`make test` must pass 100%, `make lint` zero errors)

Each test file pins one headline claim:
- `test_fiscal.py` — 4-4-5 / 4-5-4 / 5-4-4 grouping correct; **every quarter is 13 weeks**.
- `test_53_week.py` — 53-week years detected correctly over a long span (**vs the NRF reference**, §5.4).
- `test_align.py` — fiscal-week YoY aligns correctly **across a 53-week boundary**.
- `test_phantom.py` — **flat** demand yields calendar-month seasonality; period-length handling **removes** it.
- `test_fiscal_beats_calendar.py` — fiscal-aware weekly model **beats** the calendar-month model vs truth.
- `test_holidays.py` — a moving holiday lands in the **correct fiscal week each year**.

The headline **fiscal-beats-calendar** assertion rides on the two seasonal-naive **baselines** (robust,
deterministic) plus `run_arena`; the ETS `CalendarMonthModel` / `FiscalWeeklyModel` are exercised in NB04.
Also demonstrated (not necessarily asserted): fiscal-aware rolling-origin CV does not leak; the optional
real-data cross-check reproduces the phantom effect. **As built: 31 tests pass, `make ci` is green.**

---

## 13. Conventions & gotchas

- **Dates:** prefer `datetime.date`; be explicit about week-start and anchor — never assume Monday/ISO
  for the *retail* calendar (it's Sunday-start). Keep the ISO system strictly as a cross-check (§5.4).
- **Never resample to calendar months in a model path** except in `calendar_month.py`, which exists
  precisely to demonstrate the wrong way. Everywhere else, model weekly and aggregate up.
- **Period length is a feature, not a nuisance** — carry `weeks_in_period` / `trading_days` everywhere.
- Keep the engine pure/functional and fast; no network, no hidden state, no global seeds set at import.
- Ruff line length is **99**; `E501` is ignored; imports sorted with `src` as first-party.
- Save figures to `outputs/figures/`; don't hand-edit generated artifacts.

---

## 14. Working style / token rules

- **Caveman mode: ON.** Terse, code-first; minimal prose. Prefer diffs/patches over long explanations.
- `/compact` at notebook boundaries.
- Match the shared **uv / Makefile / ruff / ty / pytest** tooling used across the Dima806 projects
  (`feature_engineering_arena`, `data_leakage_101`, `prediction_intervals_arena`, `denmark_weather_arena`).

## 15. Do / Don't

**Do:** build the engine from scratch; assert against planted truth + a reference calendar; keep it CPU-only,
keyless, < 4 min/notebook; model weekly and aggregate up; align YoY by fiscal week; place holidays in fiscal space.

**Don't:** add GPU/paid/keyed/scraped dependencies; resample to monthly in a real model path; hard-code a
headline percentage; claim "never use monthly"; let a test eyeball a result it could assert.

---

## 16. Build status & environment (as built — 2026-12)

- **Green:** `make ci` (sync + lint + ty + **31 tests**) passes; `make notebooks` executes all six in
  ~45 s; `make generate` writes four CSVs to `data/` (522 weeks = FY2015–2024).
- **Outputs & image budget:** **16 figures** in `outputs/figures/*.png` (**hard cap 19**) and JSON in
  `outputs/tables/*.json`. Every notebook saves each figure as a **readable PNG** and each number/table as
  **JSON** via `src/visualisation.save_fig` / `save_json`. When adding figures, check legibility (titles
  not colliding, labels not overlapping, annotate one example not all) and keep the total ≤ 19.
- **Env realities:** venv is **Python 3.14**, **pandas 3.x** (use `'ME'`/`'W'` freq aliases; copy-on-write
  is on — avoid chained assignment), **ty 1.5**, **ruff 0.17**. One ty quirk: `mpl.rcParams.update` needs a
  `cast("dict[str, Any]", …)` (see `visualisation.py`). All optional extras install on CPU.
- **Import path:** `pythonpath = ["."]` in pytest config; each notebook has a repo-root bootstrap cell
  (nbconvert runs with cwd=`notebooks/`, so the cell walks up to the root and `os.chdir`s there).
- **Notebook builders** (nbformat scripts) live in the session scratchpad, **not committed**; the
  committed deliverables are the executed `.ipynb` files. Re-run via `make notebooks`.

## 17. Related Dima806 projects (siblings)

Linked with blurbs in `README.md`: **timeseries_101** (time-ordered-data basics) · **forecasting_arena**
(approaches head-to-head) · **denmark_weather_arena** (forecasting sibling, honest backtest) ·
**prediction_intervals_arena** (a forecast is a range) · **data_leakage_101** (fiscal-aware CV = temporal
CV done right) · **cv_arena** (how CV inflates scores) · **feature_engineering_arena** (calendar features).
