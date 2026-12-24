"""Fiscal-calendar arena — an interactive tour of the four showpieces.

Run with ``make run`` (or ``uv run streamlit run app/streamlit_app.py``). Every
tab is driven by the same from-scratch engine and planted-truth generator in
``src/``.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from src.calendar.align import fiscal_week_yoy, period_total_yoy
from src.calendar.map import fiscal_frame, to_fiscal
from src.calendar.weeks import is_53_week_year
from src.config import WEEKDAYS, CalendarConfig, Settings, get_settings
from src.evaluation.comparison import run_arena
from src.evaluation.decompose import seasonality_strength
from src.models.calendar_month import CalendarMonthModel
from src.models.fiscal_weekly import FiscalWeeklyModel
from src.synthetic.generate import generate
from src.visualisation import CALENDAR, FISCAL, TRUTH, apply_style

apply_style()
st.set_page_config(page_title="Fiscal Calendar Arena", page_icon="📅", layout="wide")


def sidebar_calendar() -> CalendarConfig:
    st.sidebar.header("Fiscal calendar")
    pattern = st.sidebar.selectbox("Pattern", ["4-5-4", "4-4-5", "5-4-4"], index=0)
    week_start = st.sidebar.selectbox("Week starts on", list(WEEKDAYS), index=6)
    anchor_month = st.sidebar.number_input("Year-end anchor month", 1, 12, 1)
    anchor_day = st.sidebar.number_input("Year-end anchor day", 1, 31, 31)
    return CalendarConfig(
        pattern=pattern, week_start=week_start, anchor_month=anchor_month, anchor_day=anchor_day
    )


@st.cache_data(show_spinner=False)
def make_series(kind: str, pattern: str, amplitude: float | None = None) -> pd.DataFrame:
    base = get_settings()
    cfg = Settings(calendar=CalendarConfig(pattern=pattern), generation=base.generation)
    return generate(kind, settings=cfg, amplitude=amplitude)


def tab_calendar_explorer(cal: CalendarConfig) -> None:
    st.subheader("1 · Calendar explorer")
    st.write("Map any Gregorian date into fiscal space, and see which years carry a 53rd week.")
    col1, col2 = st.columns([1, 2])
    with col1:
        day = st.date_input("Pick a date", value=pd.Timestamp("2023-12-25"))
        fd = to_fiscal(day, cal)
        st.metric("Fiscal year", fd.fiscal_year)
        st.metric(
            "Quarter / period / week",
            f"Q{fd.fiscal_quarter} · P{fd.fiscal_period} · W{fd.fiscal_week}",
        )
        st.caption("Weeks of the chosen year:")
    with col2:
        years = list(range(2001, 2041))
        flags = ["53 weeks" if is_53_week_year(fy, cal) else "52 weeks" for fy in years]
        table = pd.DataFrame({"fiscal_year": years, "length": flags})
        fifty_three = table[table["length"] == "53 weeks"]["fiscal_year"].tolist()
        st.write(f"**53-week years 2001–2040:** {fifty_three}")
        frame = fiscal_frame(fd.fiscal_year, fd.fiscal_year, cal)
        st.dataframe(
            frame[["fiscal_quarter", "fiscal_period", "fiscal_week", "weeks_in_period"]].head(53),
            height=240,
        )


def tab_phantom(cal: CalendarConfig) -> None:
    st.subheader("2 · Phantom seasonality")
    st.write("Flat weekly demand, aggregated to months. Toggle how you aggregate.")
    mode = st.radio(
        "Aggregation", ["fiscal-month totals", "per-week average (normalized)"], horizontal=True
    )
    flat = make_series("flat", cal.pattern)
    per = (
        flat.reset_index()
        .groupby(["fiscal_year", "fiscal_period"], as_index=False)
        .agg(
            total=("true_demand", "sum"),
            weeks=("fiscal_week", "size"),
            start=("week_start", "min"),
        )
    )
    per["per_week"] = per["total"] / per["weeks"]
    col = "total" if mode.startswith("fiscal") else "per_week"
    cv = seasonality_strength(per[col])
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(per["start"], per[col], marker="o", ms=4, color=CALENDAR if col == "total" else FISCAL)
    ax.set_ylabel(mode)
    ax.set_title(f"apparent seasonality (CV) = {cv:.1%}")
    st.pyplot(fig)
    st.info(
        "The 'seasonality' is pure arithmetic — it vanishes the moment you divide by weeks-in-period."
    )


def tab_yoy(cal: CalendarConfig) -> None:
    st.subheader("3 · Year-over-year aligner")
    st.write(
        "A flat series spanning a 53-week year: compare period-index YoY with fiscal-week YoY."
    )
    flat = make_series("flat", cal.pattern)
    quarter = period_total_yoy(flat, "true_demand", "fiscal_quarter")
    starts = (
        flat.reset_index()
        .groupby(["fiscal_year", "fiscal_quarter"])["week_start"]
        .min()
        .reset_index()
    )
    quarter = quarter.merge(starts, on=["fiscal_year", "fiscal_quarter"])
    weekly = fiscal_week_yoy(flat, "true_demand")
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.axhline(0, color=TRUTH, lw=1)
    ax.plot(
        quarter["week_start"],
        100 * quarter["yoy"],
        marker="o",
        color=CALENDAR,
        label="by period index",
    )
    ax.plot(flat.index, 100 * weekly["yoy"], color=FISCAL, lw=2, label="aligned by fiscal week")
    ax.set_ylabel("reported YoY (%)")
    ax.legend(loc="upper left")
    st.pyplot(fig)
    st.info(
        f"The phantom swing peaks at ±{100 * quarter['yoy'].abs().max():.1f}% on demand that never changed."
    )


@st.cache_data(show_spinner=True)
def arena_table(pattern: str, amplitude: float) -> pd.DataFrame:
    series = make_series("seasonal", pattern, amplitude=amplitude)
    return run_arena(series, holdout_fy=2024)


def tab_arena(cal: CalendarConfig) -> None:
    st.subheader("4 · Forecast arena")
    st.write(
        "Forecast a seasonal series (holdout FY2024) and score every model against the planted truth."
    )
    amplitude = st.slider("Seasonal amplitude", 0.1, 0.6, 0.4, 0.05)
    series = make_series("seasonal", cal.pattern, amplitude=amplitude)
    table = arena_table(cal.pattern, amplitude)
    st.dataframe(table.style.format("{:.3f}"))

    train = series[series.fiscal_year < 2024]
    test = series[series.fiscal_year == 2024]
    p_cm = CalendarMonthModel(method="ets").fit(train, "demand").predict_weeks(test)
    p_fw = FiscalWeeklyModel().fit(train, "demand").predict(test)
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(test.index, test["true_demand"], color=TRUTH, lw=3, label="planted truth")
    ax.plot(test.index, p_cm, color=CALENDAR, lw=1.8, label="calendar-month model")
    ax.plot(test.index, p_fw, color=FISCAL, lw=1.8, label="fiscal-weekly model")
    ax.set_ylabel("weekly demand")
    ax.legend(loc="upper center", ncol=3, fontsize=8)
    st.pyplot(fig)
    best = table["rmse"].idxmin()
    st.success(f"Best model vs truth: **{best}** (RMSE {table.loc[best, 'rmse']:.1f}).")


def main() -> None:
    st.title("📅 Fiscal Calendar Arena")
    st.caption(
        "Your forecast is comparing 4 weeks to 5 and calling it seasonality. "
        "Everything below is measured against planted truth."
    )
    cal = sidebar_calendar()
    st.sidebar.markdown("---")
    st.sidebar.caption(
        f"Pattern **{cal.pattern}**, weeks start **{cal.week_start}**, "
        f"year-end nearest **{cal.anchor_month}/{cal.anchor_day}**."
    )
    tabs = st.tabs(["Calendar explorer", "Phantom seasonality", "YoY aligner", "Forecast arena"])
    with tabs[0]:
        tab_calendar_explorer(cal)
    with tabs[1]:
        tab_phantom(cal)
    with tabs[2]:
        tab_yoy(cal)
    with tabs[3]:
        tab_arena(cal)


main()
