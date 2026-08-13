import pandas as pd
import plotly.express as px
import streamlit as st

from beacon.data.repository import QUARTER_ORDER


def render_overview(
        fund_summary: pd.DataFrame,
        aum_view: pd.DataFrame,
) -> None:
    st.subheader(
        "Executive Summary — FY2026 Year End"
    )

    q4_summary = fund_summary[
        fund_summary["Quarter"] == "Q4"
        ].copy()

    fund_columns = st.columns(
        len(q4_summary)
    )

    for column, (_, fund) in zip(
            fund_columns,
            q4_summary.iterrows(),
    ):
        with column:
            st.markdown(
                f"#### {fund['FundName']}"
            )

            st.metric(
                label="Ending AUM",
                value=(
                    f"${fund['EndingMarketValue']:,.0f}M"
                ),
                border=True,
            )

            st.metric(
                label="FY2026 Return",
                value=(
                    f"{fund['FYTDReturnPct']:.2f}%"
                ),
                delta=(
                    f"{fund['ExcessFYTDReturnBps']:+.1f} "
                    "bps vs benchmark"
                ),
                border=True,
            )

            st.metric(
                label="Policy Benchmark",
                value=(
                    f"{fund['PolicyBenchmarkFYTDReturnPct']:.2f}%"
                ),
                border=True,
            )

    st.divider()

    chart_column_1, chart_column_2 = st.columns(2)

    with chart_column_1:
        st.markdown("#### AUM Trend")

        aum_chart = px.line(
            fund_summary,
            x="Quarter",
            y="EndingMarketValue",
            color="FundName",
            markers=True,
            category_orders={
                "Quarter": QUARTER_ORDER
            },
            labels={
                "Quarter": "Quarter",
                "EndingMarketValue": (
                    "Ending AUM ($M)"
                ),
                "FundName": "Fund",
            },
        )

        aum_chart.update_layout(
            margin=dict(
                l=10,
                r=10,
                t=20,
                b=10,
            ),
            legend_title_text="",
        )

        st.plotly_chart(
            aum_chart,
            width="stretch",
        )

    with chart_column_2:
        st.markdown(
            "#### Excess Return by Quarter"
        )

        excess_chart = px.bar(
            fund_summary,
            x="Quarter",
            y="ExcessQTDReturnBps",
            color="FundName",
            barmode="group",
            category_orders={
                "Quarter": QUARTER_ORDER
            },
            labels={
                "Quarter": "Quarter",
                "ExcessQTDReturnBps": (
                    "Excess Return (bps)"
                ),
                "FundName": "Fund",
            },
        )

        excess_chart.update_layout(
            margin=dict(
                l=10,
                r=10,
                t=20,
                b=10,
            ),
            legend_title_text="",
        )

        st.plotly_chart(
            excess_chart,
            width="stretch",
        )

    if aum_view["Reconciled"].all():
        st.success(
            "AUM reconciliation passed for all "
            "funds and quarters."
        )
    else:
        st.warning(
            "One or more AUM rows failed reconciliation."
        )
