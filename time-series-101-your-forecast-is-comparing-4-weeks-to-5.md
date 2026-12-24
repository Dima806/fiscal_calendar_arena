# Time Series 101: Your Forecast Compares 4 Weeks to 5

I planted flat demand, then watched it grow a 25 percent monthly swing and a 7.7 percent boom that were never there. The gap is the calendar, not the demand.

You have built this forecast. You pulled a few years of sales history, resampled it to monthly totals because that is how the business reports, and fit a seasonal model, which hunts for a repeating within-year pattern and projects it forward. It found a clean quarterly cycle, and someone explained it with a shopper-behavior story. The chart looked right. The story was wrong: the pattern was not demand.

Most large retailers do not run on the Gregorian calendar; the 4-5-4 structure is the published retail standard. Plenty of manufacturers and finance teams do not either. They run on a fiscal calendar, commonly a 4-4-5 or 4-5-4 structure: a month is a whole number of weeks, four or five; a quarter is exactly thirteen weeks; a year is fifty-two weeks. Because fifty-two weeks is a bit over a day short of a solar year, an entire 53rd week is inserted every five or six years to keep the calendar anchored. That is the calendar the business reports and sets its targets in. The default workflow ignores it.

**Forecast on calendar months and you are summing demand over periods of different length and calling the difference seasonality. Compare this year to last by date across a 53-week year and you are lining up mismatched weeks and reading the gap as growth.**

To show it in exact numbers, I built a small arena where I set the truth myself. A planted-truth generator produces weekly demand with known seasonality, trend, holiday lifts and noise on a configurable fiscal calendar, so I can measure the artifact, the false pattern the method invents, against the real demand. At the center is a fiscal-calendar engine written from scratch. It runs on two CPU cores, no GPU, every dependency free and keyless; every number below comes from a notebook, and the headline claims are checked by the tests.

## The calendar most of your data actually lives on

Start with the engine. It maps any date to its fiscal week, month, quarter and year, and works out which years need a 53rd week. A fiscal month is four or five whole weeks. A quarter is three months, thirteen weeks in a normal year. In a 53-week year the extra week lands on the last month, so that year's final quarter stretches to fourteen.

![nb01_month_lengths.png](outputs/figures/nb01_month_lengths.png)

Now the 53rd week. Fifty-two weeks is 364 days, the solar year about 365.25, so the fiscal year end drifts about a day and a quarter earlier each year until a whole week pulls it back. I did not hard code which years those are. The engine computes them from the anchor rule, and they match the published National Retail Federation calendar exactly: 2006, 2012, 2017, 2023, 2028 and 2034.

## Flat demand, fake seasonality

Take the cleanest case: a store whose true demand is identical every week, no seasonality at all, on a 4-5-4 calendar. The weekly line is flat, a little noise on top, nothing underneath.

![nb02_flat_truth.png](outputs/figures/nb02_flat_truth.png)

Now roll it up to monthly totals. A pattern appears, strong and regular, every third month standing a quarter taller than its neighbors.

![nb02_phantom_appears.png](outputs/figures/nb02_phantom_appears.png)

**There is no seasonality in that store.** A five-week month holds five weeks of the same demand and a four-week month holds four, so the five-week month is exactly 25 percent larger. Even on the planted truth, with no noise at all, the month totals swing with a coefficient of variation of about 11 percent (their spread as a share of their average). Hand that to a seasonal model and it learns a confident quarterly cycle. The pattern is arithmetic: you built it by summing over periods of unequal length.

The fix is simple. Divide each monthly total by its number of weeks, or carry weeks-per-period as a regressor (an extra input for the model), and the per-week average is flat again: on the planted truth, a coefficient of variation of zero.

![nb02_phantom_fix.png](outputs/figures/nb02_phantom_fix.png)

## The 53rd week breaks year over year

Year over year, this quarter against the same quarter last year, is the comparison executives care about most, and the calendar breaks it hardest. Let the flat series run across a 53-week year and look at quarterly totals. Three quarters sit at thirteen weeks; the fourth quarter of the 53-week year carries fourteen.

Report it the way every dashboard does, and a fourteen-week quarter against a thirteen-week one reads one week in thirteen higher, about 7.7 percent, a boom on demand that never moved. The next year it reverts to thirteen weeks and gives back an offsetting 7 percent bust, thirteen weeks now measured against fourteen.

The right comparison is equal selling time: align by fiscal week, week one against week one, week fifty-two against week fifty-two, and in a 53-week year comparing that extra week against last year's week fifty-two rather than letting it shift everything after it. Do that and the year-over-year line is flat, on the planted truth to machine precision. On real, noisy data, fiscal-week alignment removes the calendar artifact while leaving the genuine week-to-week noise.

![nb03_yoy_fixed.png](outputs/figures/nb03_yoy_fixed.png)

The orange line is what the business would have reported; the blue line is what actually happened. **Same demand, different calendar.**

## Forecasting on the right grain

The payoff is a real forecast. I generated a seasonal series, held out the fiscal year after the 53-week year, where date alignment runs a full week off all year, and put four approaches against the truth.

![nb04_forecasts.png](outputs/figures/nb04_forecasts.png)

The calendar-month model, the default everyone builds, forecasts monthly totals that carry the phantom seasonality, then spreads them back across weeks, so its path wobbles away from the truth. The fiscal-weekly model, built on the weekly grain (the time unit you model at) with the calendar as regressors, tracks the truth almost exactly.

![nb04_arena_metrics.png](outputs/figures/nb04_arena_metrics.png)

Against the truth, the fiscal-weekly model lands at a root-mean-square error of 2.7 (roughly how far a typical forecast misses, lower is better); the calendar-month default lands at 143. Just moving to the weekly grain already beats it: a date-aligned naive baseline, last year's same-week number with nothing fitted, scores 50.9. Aligning those weeks by fiscal week cuts it again, to 18.8. Fitting a model on top reaches 2.7. **You cannot out-model a wrong time axis.** Getting the axis right does most of the work.

One backtest is not evidence, so I rolled the origin one fiscal year at a time, training only on earlier years: temporal cross-validation that never lets training peek at the future.

![nb04_backtest.png](outputs/figures/nb04_backtest.png)

The fiscal-weekly model wins in every year. The date-aligned baseline is fine in ordinary years, then jumps in the year right after the 53-week year, exactly where the misalignment bites.

## Holidays that will not sit still

One more place the calendar hides: the year's biggest demand events. A holiday lands in a different fiscal week most years. Fixed-date holidays drift about a week and jump a full week around each 53-week year. Moving feasts like Easter are worse: over the span I generated, Good Friday wandered across 24 days and landed in four different fiscal weeks.

![nb05_easter_wander.png](outputs/figures/nb05_easter_wander.png)

Key a holiday to a calendar date, or a fixed fiscal week, and its spike smears across the wrong periods. Key it to the fiscal week it fell in and the model catches it. On a holiday-driven series, holdout error against the truth fell from 234 when the holiday was ignored to 2 when it was placed where it belonged.

![nb05_holiday_forecast.png](outputs/figures/nb05_holiday_forecast.png)

## What to actually do

Put the three failures on one page and the advice is obvious.

![nb06_scoreboard.png](outputs/figures/nb06_scoreboard.png)

Find out what calendar the business runs on before you model anything. Forecast at the weekly grain and aggregate up; do not resample to calendar months in a model path. Carry period length, trading days and a 53-week flag as regressors, so the model knows a long month from a short one. Align year over year by fiscal week. Place holidays in the fiscal week they fall in. Backtest with rolling origins that respect the fiscal year so the evaluation does not leak.

None of this needs a heavy library. With the engine the project ships, here is the comparison both ways, one call each:

```python
from src.calendar.align import period_total_yoy, fiscal_week_yoy

period_total_yoy(sales, "units", grain="fiscal_quarter")  # dashboard number: +7.7% at a 53-week year
fiscal_week_yoy(sales, "units")                            # honest number: flat on flat demand
```

And do not overcorrect into "never use monthly." The artifact is arithmetic; it enters whenever you sum demand over periods of unequal length. A purely operational daily series with no fiscal reporting can stay Gregorian, but keep it daily, or carry days-per-month if you roll it up: Gregorian months are unequal too, 28 to 31 days, and summing to them brings back a milder version of the bug. The rule is to carry period length at whatever grain you roll up to, not to ban a grain.

One honest caveat. The holdout errors (2.7 against 143, the baselines at 18.8 and 50.9) and the 234-to-2 holiday gain scale with the demand, noise and holiday lift I planted and are measured against a noise-free truth, so read them as a demonstration, not the gain you will get. What does not depend on those choices is the arithmetic. A five-week month is 25 percent longer, five over four, than a four-week one. One extra week is one part in thirteen, 7.7 percent, of a quarter. The 11 percent swing sits here too: on flat demand the 4-5-4 month-length pattern sets it, regardless of the demand level. And fiscal-week alignment beats date alignment with nothing fitted. **That holds for every 4-5-4 calendar, whatever the demand underneath.**

## Run it yourself

The whole project is keyless, open-source, and runs in a free two-core Codespace: the engine, the planted-truth generator, six notebooks, a Streamlit app, and tests on every headline number.

https://github.com/Dima806/fiscal_calendar_arena

A few companion projects.

What time-ordered data does differently:

https://github.com/Dima806/timeseries_101

Forecasting approaches, head to head:

https://github.com/Dima806/forecasting_arena

The model is fine; the forecast is the problem:

https://github.com/Dima806/denmark_weather_arena

A point forecast turned into an honest range:

https://github.com/Dima806/prediction_intervals_arena

The same backtest leak in an ordinary pipeline:

https://github.com/Dima806/data_leakage_101

Five ways cross-validation inflates a score:

https://github.com/Dima806/cv_arena

Calendar features, the ones everyone gets wrong:

https://github.com/Dima806/feature_engineering_arena

Tags: Data Science, Forecasting, Time Series, Retail, Machine Learning

## References

1. National Retail Federation, The NRF 4-5-4 Calendar (the retail fiscal-calendar standard this project implements)
2. Hyndman and Athanasopoulos, Forecasting: Principles and Practice, 3rd ed. (2021), OTexts
3. Bell and Hillmer, Modeling Time Series with Calendar Variation (1983), Journal of the American Statistical Association
4. Taylor and Letham, Forecasting at Scale (2018), The American Statistician, on holidays and custom seasonality
