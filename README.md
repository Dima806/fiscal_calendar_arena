# fiscal_calendar_arena

**Time Series 101 — your forecast is comparing 4 weeks to 5 and calling it seasonality.**

Most of retail, manufacturing and finance does **not** run on the Gregorian calendar. It runs on a
**4-4-5 / 4-5-4** *fiscal* calendar, where a "month" is a whole number of **weeks** (4 or 5), a quarter
is exactly **13 weeks**, a year is **52 weeks**, and roughly every 5–6 years a **53rd week** is inserted
to stay anchored. The ordinary forecasting move — *resample to monthly and fit* — quietly assumes
Gregorian months and breaks in two measurable ways. This project builds the fiscal-calendar engine
**from scratch**, plants demand whose truth is **known exactly**, and proves each claim against it.

Everything is free, open-source, keyless and CPU-only. It runs in a 2-CPU / 8 GB GitHub Codespace.

---

## The two bugs, measured against planted truth

**1 · Phantom seasonality.** Take demand that is **dead flat** every week and roll it up to monthly
totals. A 4-week fiscal month has 25% less selling time than a 5-week one, so a strong, regular
"seasonality" appears — on demand that never moved. It is arithmetic, not behavior, and it vanishes the
instant you divide by weeks-in-period.

![Phantom seasonality on flat demand](outputs/figures/nb02_phantom_appears.png)

**2 · Broken year-over-year.** Compare "this quarter vs last quarter" around a 53-week year and the
14-week quarter posts a phantom **+7.7%** boom, then a matching bust the year after — again on flat
demand. Align by **fiscal week** and the line is flat, as the truth always was.

![The 53rd week breaks year-over-year](outputs/figures/nb03_naive_yoy.png)

**The fix forecasts.** Model at the **weekly** grain with calendar regressors (period length, trading
days, a 53-week flag), align year-over-year by fiscal week, place holidays in fiscal space, and backtest
with fiscal-aware rolling origins. Against the planted truth, the fiscal-weekly model beats the
calendar-month default decisively.

![Fiscal-weekly vs calendar-month forecast](outputs/figures/nb04_forecasts.png)

---

## Key results (all asserted in `tests/`)

| Claim | Result |
|---|---|
| 53-week-year detection | Matches the published **NRF** calendar exactly: 2006, 2012, 2017, 2023, 2028, 2034 |
| Every quarter is 13 weeks | Holds for 4-4-5 / 4-5-4 / 5-4-4 (Q4 → 14 weeks in a 53-week year) |
| Phantom seasonality | Flat demand → **11% CV** in monthly totals; **0%** after per-week normalization |
| Broken year-over-year | Date/period YoY swings **±7.7%** at a 53-week year; fiscal-week YoY is flat to machine precision |
| Fiscal beats calendar | On a seasonal holdout: RMSE **2.7** (fiscal-weekly) vs **143** (calendar-month), vs the truth |
| Holiday placement | A moving feast (Good Friday) lands in the correct fiscal week each year, across 4 of them |

---

## Quickstart

```bash
make setup       # install uv if needed, create the venv, register a Jupyter kernel
make generate    # write the planted-truth series to data/
make test        # 31 assertions pin every headline claim
make notebooks   # execute all six notebooks (~45s total; each < 4 min)
make run         # launch the Streamlit app on :8501
make ci          # sync + lint (ruff + ty) + test — the gate
```

See `make help` for every target.

## Notebooks

| # | Notebook | What it shows |
|---|---|---|
| 01 | `the_calendar_you_forgot` | Build the engine; a fiscal month is 4 or 5 weeks, a quarter is 13; find the 53-week years |
| 02 | `the_phantom_seasonality` | **Showpiece 1** — flat demand invents monthly seasonality; period length removes it |
| 03 | `the_53rd_week_and_broken_yoy` | **Showpiece 2** — the 53rd week breaks YoY; fiscal-week alignment fixes it |
| 04 | `forecasting_on_the_right_grain` | Calendar-month vs fiscal-weekly model; fiscal-aware rolling-origin backtest |
| 05 | `holidays_that_wont_sit_still` | Fixed and moving holidays drift across fiscal weeks; place them where they fall |
| 06 | `what_to_actually_do` | The honest framework — and when the Gregorian calendar is genuinely fine |

Each notebook saves its figures as PNGs under `outputs/figures/` and its numbers/tables as JSON under
`outputs/tables/`.

## The engine (`src/calendar/`)

A from-scratch, dependency-light engine, validated against a reference calendar:

- `weeks.py` — 52/53-week logic, year-end anchoring, ISO 8601 week-date.
- `fiscal.py` — 4-4-5 / 4-5-4 / 5-4-4 month grouping inside 13-week quarters.
- `map.py` — `to_fiscal` / `to_gregorian` (round-trip inverses) and the per-week `fiscal_frame`.
- `align.py` — fiscal-week year-over-year, the naive period-index YoY it replaces, and a plain date YoY.

On top sit calendar features, a holiday-to-fiscal-week mapper, the planted-truth generator, two models
(`calendar_month`, `fiscal_weekly`) plus two seasonal-naive baselines, a fiscal-aware backtester, and
the arena harness.

## Streamlit app

Four interactive tabs on the same engine: a **calendar explorer**, the **phantom-seasonality** toggle, a
**year-over-year aligner**, and a **forecast arena** scored against the truth. Launch with `make run`.

## Tech stack

Python 3.11+, managed with **uv**. `numpy`, `scipy`, `pandas`, `statsmodels`, `scikit-learn`, `xgboost`,
`holidays` (keyless), `matplotlib`, `plotly`, `streamlit`, `pydantic`. Optional `prophet` /
`statsforecast` cross-checks. Dev: `pytest`, `ruff`, `ty`, Jupyter. No GPU, no API keys, no scraping.

## Related projects

Part of the [Dima806](https://github.com/Dima806) "arena / 101" series. The most relevant neighbours:

- [**timeseries_101**](https://github.com/Dima806/timeseries_101) — the properties that make time-ordered data different from every other dataset.
- [**forecasting_arena**](https://github.com/Dima806/forecasting_arena) — a head-to-head comparison of several forecasting approaches across datasets.
- [**denmark_weather_arena**](https://github.com/Dima806/denmark_weather_arena) — the forecasting sibling: a real keyless API with synthetic targets of known truth, and an honest backtest.
- [**prediction_intervals_arena**](https://github.com/Dima806/prediction_intervals_arena) — five ways to put an honest uncertainty range on a forecast (a forecast is a range, not a point).
- [**data_leakage_101**](https://github.com/Dima806/data_leakage_101) — leakage planted on purpose; the fiscal-aware backtest here is its temporal cross-validation done right.
- [**cv_arena**](https://github.com/Dima806/cv_arena) — the five ways cross-validation silently inflates your score, including splitting temporal data at random.
- [**feature_engineering_arena**](https://github.com/Dima806/feature_engineering_arena) — feature transforms incl. calendar decomposition and cyclical encoding; calendar features are the ones everyone gets wrong.

## License

[Apache-2.0](LICENSE).
