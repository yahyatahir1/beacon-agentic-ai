from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Beacon Capital Analytics",
    page_icon="📊",
    layout="wide",
)

QUARTER_ORDER = ["Q1", "Q2", "Q3", "Q4"]

# ---------------------------------------------------------
# Load quarterly source workbooks
# ---------------------------------------------------------

data_directory = Path("data/raw")

quarterly_workbooks = {
    "Q1": data_directory / "20250930_FYTD.xlsx",
    "Q2": data_directory / "20251231_FYTD.xlsx",
    "Q3": data_directory / "20260331_FYTD.xlsx",
    "Q4": data_directory / "20260630_FYTD.xlsx",
}

missing_workbooks = [
    workbook.name
    for workbook in quarterly_workbooks.values()
    if not workbook.exists()
]

if missing_workbooks:
    st.error(
        "Missing workbook(s): "
        + ", ".join(missing_workbooks)
    )
    st.stop()


def load_quarterly_sheet(sheet_name: str) -> pd.DataFrame:
    """
    Load one quarter from each cumulative FYTD workbook
    and combine them into a single full-year dataset.
    """

    quarterly_data = []

    for quarter, workbook in quarterly_workbooks.items():
        dataframe = pd.read_excel(
            workbook,
            sheet_name=sheet_name,
        )

        quarter_data = dataframe[
            dataframe["Quarter"] == quarter
            ].copy()

        quarter_data["SourceWorkbook"] = workbook.name
        quarterly_data.append(quarter_data)

    return pd.concat(
        quarterly_data,
        ignore_index=True,
    )


fund_summary = load_quarterly_sheet(
    "Fund_Summary"
)

asset_allocation = load_quarterly_sheet(
    "Asset_Allocation"
)

manager_detail = load_quarterly_sheet(
    "Manager_Detail"
)

# ---------------------------------------------------------
# Prepare fund performance view
# ---------------------------------------------------------

performance_view = fund_summary[
    [
        "Quarter",
        "FundName",
        "EndingMarketValue",
        "QTDReturnPct",
        "PolicyBenchmarkQTDReturnPct",
        "ExcessQTDReturnBps",
    ]
].copy()

performance_view = performance_view.rename(
    columns={
        "FundName": "Fund",
        "EndingMarketValue": "Ending AUM ($M)",
        "QTDReturnPct": "Fund Return (%)",
        "PolicyBenchmarkQTDReturnPct": (
            "Benchmark Return (%)"
        ),
        "ExcessQTDReturnBps": "Excess Return (bps)",
    }
)

# ---------------------------------------------------------
# Prepare AUM roll-forward
# ---------------------------------------------------------

aum_view = fund_summary[
    [
        "Quarter",
        "FundName",
        "BeginningMarketValue",
        "Contributions_or_Gifts",
        "BenefitPayments_or_Distributions",
        "AdminFees",
        "InvestmentManagementFees",
        "InvestmentGainLoss",
        "EndingMarketValue",
    ]
].copy()

# Payments and fees are already negative in the source data.
aum_view["CalculatedNetCashFlow"] = (
        aum_view["Contributions_or_Gifts"]
        + aum_view["BenefitPayments_or_Distributions"]
        + aum_view["AdminFees"]
        + aum_view["InvestmentManagementFees"]
)

aum_view["CalculatedEndingAUM"] = (
        aum_view["BeginningMarketValue"]
        + aum_view["CalculatedNetCashFlow"]
        + aum_view["InvestmentGainLoss"]
).round(2)

aum_view["Difference"] = (
        aum_view["CalculatedEndingAUM"]
        - aum_view["EndingMarketValue"]
).round(2)

aum_view["Reconciled"] = (
        aum_view["Difference"].abs() <= 0.01
)

aum_view = aum_view.rename(
    columns={
        "FundName": "Fund",
        "BeginningMarketValue": "Beginning AUM ($M)",
        "Contributions_or_Gifts": (
            "Contributions / Gifts ($M)"
        ),
        "BenefitPayments_or_Distributions": (
            "Payments / Distributions ($M)"
        ),
        "AdminFees": "Admin Fees ($M)",
        "InvestmentManagementFees": (
            "Investment Fees ($M)"
        ),
        "InvestmentGainLoss": (
            "Investment Gain / Loss ($M)"
        ),
        "EndingMarketValue": (
            "Reported Ending AUM ($M)"
        ),
        "CalculatedNetCashFlow": (
            "Net Cash Flow ($M)"
        ),
        "CalculatedEndingAUM": (
            "Calculated Ending AUM ($M)"
        ),
        "Difference": "Difference ($M)",
    }
)

# ---------------------------------------------------------
# Prepare asset allocation
# ---------------------------------------------------------

asset_allocation["AllocationStatus"] = (
    asset_allocation["VarianceToTargetPct"].apply(
        lambda variance: (
            "Overweight"
            if variance > 0
            else "Underweight"
            if variance < 0
            else "On target"
        )
    )
)


# ---------------------------------------------------------
# Prepare performance attribution
# ---------------------------------------------------------

def calculate_attribution(
        asset_allocation_data: pd.DataFrame,
        fund_summary_data: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Split quarterly excess return into allocation and
    selection effects.

    Actual starting weights are calculated from beginning
    market values so that end-of-quarter market movements
    are not used to explain the same quarter's return.
    """

    attribution = asset_allocation_data.copy()

    attribution["ActualStartWeight"] = (
            attribution["BeginningMarketValue"]
            / attribution.groupby(
        ["FundCode", "Quarter"]
    )["BeginningMarketValue"].transform("sum")
    )

    attribution["PolicyWeight"] = (
            attribution["PolicyTargetPct"] / 100
    )

    attribution["AssetReturn"] = (
            attribution["QTDReturnPct"] / 100
    )

    attribution["AssetBenchmarkReturn"] = (
            attribution["BenchmarkQTDReturnPct"] / 100
    )

    fund_benchmark = fund_summary_data[
        [
            "FundCode",
            "Quarter",
            "PolicyBenchmarkQTDReturnPct",
            "ExcessQTDReturnBps",
        ]
    ].copy()

    fund_benchmark["PolicyBenchmarkReturn"] = (
            fund_benchmark["PolicyBenchmarkQTDReturnPct"]
            / 100
    )

    attribution = attribution.merge(
        fund_benchmark,
        on=["FundCode", "Quarter"],
        how="left",
    )

    # Allocation effect:
    # Did being overweight or underweight an asset class
    # help relative to the policy benchmark?
    attribution["AllocationEffectBps"] = (
            (
                    attribution["ActualStartWeight"]
                    - attribution["PolicyWeight"]
            )
            * (
                    attribution["AssetBenchmarkReturn"]
                    - attribution["PolicyBenchmarkReturn"]
            )
            * 10_000
    )

    # Selection effect:
    # Did the actual asset-class portfolio outperform
    # its own asset-class benchmark?
    attribution["SelectionEffectBps"] = (
            attribution["ActualStartWeight"]
            * (
                    attribution["AssetReturn"]
                    - attribution["AssetBenchmarkReturn"]
            )
            * 10_000
    )

    attribution["TotalEffectBps"] = (
            attribution["AllocationEffectBps"]
            + attribution["SelectionEffectBps"]
    )

    summary = (
        attribution.groupby(
            ["FundCode", "FundName", "Quarter"],
            as_index=False,
        )[
            [
                "AllocationEffectBps",
                "SelectionEffectBps",
                "TotalEffectBps",
            ]
        ]
        .sum()
    )

    reported_excess = fund_summary_data[
        [
            "FundCode",
            "Quarter",
            "ExcessQTDReturnBps",
        ]
    ].copy()

    summary = summary.merge(
        reported_excess,
        on=["FundCode", "Quarter"],
        how="left",
    )

    summary["ReconciliationDifferenceBps"] = (
            summary["TotalEffectBps"]
            - summary["ExcessQTDReturnBps"]
    )

    summary["QuarterOrder"] = (
        summary["Quarter"].map(
            {
                quarter: index
                for index, quarter in enumerate(
                QUARTER_ORDER,
                start=1,
            )
            }
        )
    )

    summary = summary.sort_values(
        ["FundCode", "QuarterOrder"]
    )

    return attribution, summary


attribution_detail, attribution_summary = (
    calculate_attribution(
        asset_allocation,
        fund_summary,
    )
)

# ---------------------------------------------------------
# Sidebar
# ---------------------------------------------------------

with st.sidebar:
    st.header("Beacon Capital")
    st.caption("FY2026 reporting dashboard")

    st.divider()

    st.subheader("Data Sources")

    for quarter, workbook in quarterly_workbooks.items():
        st.write(
            f"**{quarter}:** {workbook.name}"
        )

    st.caption(
        "Each quarter is sourced from its corresponding "
        "FYTD workbook."
    )

# ---------------------------------------------------------
# Page header
# ---------------------------------------------------------

st.title("Beacon Capital Stewardship")

st.caption(
    "FY2026 executive investment reporting | "
    "1 July 2025 – 30 June 2026"
)

(
    overview_tab,
    performance_tab,
    allocation_tab,
    research_tab,
    managers_tab,
) = st.tabs(
    [
        "Overview",
        "Performance & AUM",
        "Asset Allocation",
        "Research",
        "Managers",
    ],
    width="stretch",
)

# =========================================================
# OVERVIEW TAB
# =========================================================

with overview_tab:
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

    chart_column_1, chart_column_2 = (
        st.columns(2)
    )

    # -----------------------------------------------------
    # AUM trend chart
    # -----------------------------------------------------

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

    # -----------------------------------------------------
    # Excess return chart
    # -----------------------------------------------------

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

    # -----------------------------------------------------
    # Reconciliation status
    # -----------------------------------------------------

    if aum_view["Reconciled"].all():
        st.success(
            "AUM reconciliation passed for all "
            "funds and quarters."
        )
    else:
        st.warning(
            "One or more AUM rows failed reconciliation."
        )

# =========================================================
# PERFORMANCE & AUM TAB
# =========================================================

with performance_tab:
    st.subheader(
        "Quarterly Fund Performance"
    )

    st.caption(
        "Quarterly fund performance versus the policy "
        "benchmark. Market values are shown in USD millions."
    )

    st.dataframe(
        performance_view,
        hide_index=True,
        width="stretch",
        column_config={
            "Ending AUM ($M)": (
                st.column_config.NumberColumn(
                    format="$%.2f"
                )
            ),
            "Fund Return (%)": (
                st.column_config.NumberColumn(
                    format="%.3f%%"
                )
            ),
            "Benchmark Return (%)": (
                st.column_config.NumberColumn(
                    format="%.3f%%"
                )
            ),
            "Excess Return (bps)": (
                st.column_config.NumberColumn(
                    format="%.1f"
                )
            ),
        },
    )

    st.divider()

    st.subheader(
        "Quarterly AUM Roll-Forward"
    )

    st.caption(
        "Beginning AUM plus net cash flow and "
        "investment gain or loss should equal "
        "reported ending AUM."
    )

    st.dataframe(
        aum_view,
        hide_index=True,
        width="stretch",
        column_config={
            "Beginning AUM ($M)": (
                st.column_config.NumberColumn(
                    format="$%.2f"
                )
            ),
            "Contributions / Gifts ($M)": (
                st.column_config.NumberColumn(
                    format="$%.2f"
                )
            ),
            "Payments / Distributions ($M)": (
                st.column_config.NumberColumn(
                    format="$%.2f"
                )
            ),
            "Admin Fees ($M)": (
                st.column_config.NumberColumn(
                    format="$%.2f"
                )
            ),
            "Investment Fees ($M)": (
                st.column_config.NumberColumn(
                    format="$%.2f"
                )
            ),
            "Net Cash Flow ($M)": (
                st.column_config.NumberColumn(
                    format="$%.2f"
                )
            ),
            "Investment Gain / Loss ($M)": (
                st.column_config.NumberColumn(
                    format="$%.2f"
                )
            ),
            "Reported Ending AUM ($M)": (
                st.column_config.NumberColumn(
                    format="$%.2f"
                )
            ),
            "Calculated Ending AUM ($M)": (
                st.column_config.NumberColumn(
                    format="$%.2f"
                )
            ),
            "Difference ($M)": (
                st.column_config.NumberColumn(
                    format="$%.2f"
                )
            ),
            "Reconciled": (
                st.column_config.CheckboxColumn()
            ),
        },
    )

# =========================================================
# ASSET ALLOCATION TAB
# =========================================================

with allocation_tab:
    st.subheader(
        "Asset Allocation Versus Policy Target"
    )

    allocation_filter_1, allocation_filter_2 = (
        st.columns(2)
    )

    allocation_funds = sorted(
        asset_allocation[
            "FundName"
        ].dropna().unique().tolist()
    )

    with allocation_filter_1:
        selected_allocation_fund = (
            st.selectbox(
                "Fund",
                options=allocation_funds,
                key="allocation_fund_filter",
            )
        )

    with allocation_filter_2:
        selected_allocation_quarter = (
            st.selectbox(
                "Quarter",
                options=QUARTER_ORDER,
                index=3,
                key="allocation_quarter_filter",
            )
        )

    filtered_allocation = asset_allocation[
        (
                asset_allocation["FundName"]
                == selected_allocation_fund
        )
        & (
                asset_allocation["Quarter"]
                == selected_allocation_quarter
        )
        ].copy()

    # -----------------------------------------------------
    # Allocation chart
    # -----------------------------------------------------

    allocation_chart_data = (
        filtered_allocation[
            [
                "AssetClassLevel1",
                "PctOfFundTotal",
                "PolicyTargetPct",
            ]
        ].melt(
            id_vars="AssetClassLevel1",
            var_name="AllocationType",
            value_name="AllocationPct",
        )
    )

    allocation_chart_data[
        "AllocationType"
    ] = allocation_chart_data[
        "AllocationType"
    ].replace(
        {
            "PctOfFundTotal": "Actual",
            "PolicyTargetPct": "Policy Target",
        }
    )

    allocation_chart = px.bar(
        allocation_chart_data,
        x="AssetClassLevel1",
        y="AllocationPct",
        color="AllocationType",
        barmode="group",
        labels={
            "AssetClassLevel1": "Asset Class",
            "AllocationPct": "Allocation (%)",
            "AllocationType": "",
        },
    )

    allocation_chart.update_layout(
        margin=dict(
            l=10,
            r=10,
            t=20,
            b=10,
        ),
        legend_title_text="",
    )

    st.plotly_chart(
        allocation_chart,
        width="stretch",
    )

    # -----------------------------------------------------
    # Allocation table
    # -----------------------------------------------------

    allocation_view = filtered_allocation[
        [
            "Quarter",
            "FundName",
            "AssetClassLevel0",
            "AssetClassLevel1",
            "EndingMarketValue",
            "PctOfFundTotal",
            "PolicyTargetPct",
            "VarianceToTargetPct",
            "AllocationStatus",
        ]
    ].copy()

    allocation_view = allocation_view.rename(
        columns={
            "FundName": "Fund",
            "AssetClassLevel0": (
                "Asset Category"
            ),
            "AssetClassLevel1": (
                "Asset Class"
            ),
            "EndingMarketValue": (
                "Ending Market Value ($M)"
            ),
            "PctOfFundTotal": (
                "Actual Allocation (%)"
            ),
            "PolicyTargetPct": (
                "Policy Target (%)"
            ),
            "VarianceToTargetPct": (
                "Drift from Target (%)"
            ),
            "AllocationStatus": "Position",
        }
    )

    st.caption(
        "Positive drift indicates an overweight "
        "position; negative drift indicates an "
        "underweight position."
    )

    st.dataframe(
        allocation_view,
        hide_index=True,
        width="stretch",
        column_config={
            "Ending Market Value ($M)": (
                st.column_config.NumberColumn(
                    format="$%.2f"
                )
            ),
            "Actual Allocation (%)": (
                st.column_config.NumberColumn(
                    format="%.2f%%"
                )
            ),
            "Policy Target (%)": (
                st.column_config.NumberColumn(
                    format="%.2f%%"
                )
            ),
            "Drift from Target (%)": (
                st.column_config.NumberColumn(
                    format="%+.2f%%"
                )
            ),
        },
    )

# =========================================================
# RESEARCH TAB
# =========================================================

with research_tab:
    st.subheader(
        "Research — Performance Attribution"
    )

    st.caption(
        "Quarterly excess return is decomposed into "
        "allocation and selection effects. Positive values "
        "added value versus policy; negative values "
        "detracted."
    )

    with st.expander(
            "How to read performance attribution"
    ):
        st.markdown(
            """
            **Allocation effect** asks whether the fund
            benefited from being overweight or underweight
            an asset class relative to its policy target.

            **Selection effect** asks whether the actual
            asset-class portfolio beat or lagged its own
            benchmark.

            Together, the two effects should approximately
            reconcile to the fund's reported excess return.
            Small differences are expected from rounding.
            """
        )

    research_filter_1, research_filter_2 = (
        st.columns(2)
    )

    research_funds = sorted(
        attribution_summary[
            "FundName"
        ].dropna().unique().tolist()
    )

    with research_filter_1:
        selected_research_fund = st.selectbox(
            "Fund",
            options=research_funds,
            key="research_fund_filter",
        )

    with research_filter_2:
        selected_research_quarter = st.selectbox(
            "Quarter for asset-class detail",
            options=QUARTER_ORDER,
            index=3,
            key="research_quarter_filter",
        )

    fund_attribution = attribution_summary[
        attribution_summary["FundName"]
        == selected_research_fund
        ].copy()

    selected_quarter_summary = fund_attribution[
        fund_attribution["Quarter"]
        == selected_research_quarter
        ].iloc[0]

    metric_1, metric_2, metric_3 = st.columns(3)

    with metric_1:
        st.metric(
            label=(
                f"{selected_research_quarter} "
                "Reported Excess Return"
            ),
            value=(
                f"{selected_quarter_summary['ExcessQTDReturnBps']:+.1f} bps"
            ),
            border=True,
        )

    with metric_2:
        st.metric(
            label="Allocation Effect",
            value=(
                f"{selected_quarter_summary['AllocationEffectBps']:+.1f} bps"
            ),
            border=True,
        )

    with metric_3:
        st.metric(
            label="Selection Effect",
            value=(
                f"{selected_quarter_summary['SelectionEffectBps']:+.1f} bps"
            ),
            border=True,
        )

    st.divider()

    st.markdown(
        "#### Quarterly Sources of Excess Return"
    )

    attribution_chart_data = fund_attribution.melt(
        id_vars=[
            "Quarter",
            "QuarterOrder",
        ],
        value_vars=[
            "AllocationEffectBps",
            "SelectionEffectBps",
        ],
        var_name="Effect",
        value_name="BasisPoints",
    )

    attribution_chart_data["Effect"] = (
        attribution_chart_data["Effect"].replace(
            {
                "AllocationEffectBps": "Allocation",
                "SelectionEffectBps": "Selection",
            }
        )
    )

    attribution_chart_data = (
        attribution_chart_data.sort_values(
            "QuarterOrder"
        )
    )

    attribution_chart = px.bar(
        attribution_chart_data,
        x="Quarter",
        y="BasisPoints",
        color="Effect",
        barmode="relative",
        category_orders={
            "Quarter": QUARTER_ORDER
        },
        labels={
            "Quarter": "",
            "BasisPoints": "Contribution (bps)",
            "Effect": "",
        },
        color_discrete_map={
            "Allocation": "#4C78A8",
            "Selection": "#59A14F",
        },
    )

    attribution_chart.add_hline(
        y=0,
        line_width=1,
        line_color="grey",
    )

    attribution_chart.update_layout(
        margin=dict(
            l=10,
            r=10,
            t=20,
            b=10,
        ),
        legend_title_text="",
    )

    st.plotly_chart(
        attribution_chart,
        width="stretch",
    )

    # -----------------------------------------------------
    # Quarterly attribution reconciliation
    # -----------------------------------------------------

    attribution_summary_view = fund_attribution[
        [
            "Quarter",
            "AllocationEffectBps",
            "SelectionEffectBps",
            "TotalEffectBps",
            "ExcessQTDReturnBps",
            "ReconciliationDifferenceBps",
        ]
    ].copy()

    attribution_summary_view = (
        attribution_summary_view.rename(
            columns={
                "AllocationEffectBps": (
                    "Allocation Effect (bps)"
                ),
                "SelectionEffectBps": (
                    "Selection Effect (bps)"
                ),
                "TotalEffectBps": (
                    "Calculated Excess (bps)"
                ),
                "ExcessQTDReturnBps": (
                    "Reported Excess (bps)"
                ),
                "ReconciliationDifferenceBps": (
                    "Difference (bps)"
                ),
            }
        )
    )

    st.dataframe(
        attribution_summary_view,
        hide_index=True,
        width="stretch",
        column_config={
            "Allocation Effect (bps)": (
                st.column_config.NumberColumn(
                    format="%+.2f"
                )
            ),
            "Selection Effect (bps)": (
                st.column_config.NumberColumn(
                    format="%+.2f"
                )
            ),
            "Calculated Excess (bps)": (
                st.column_config.NumberColumn(
                    format="%+.2f"
                )
            ),
            "Reported Excess (bps)": (
                st.column_config.NumberColumn(
                    format="%+.1f"
                )
            ),
            "Difference (bps)": (
                st.column_config.NumberColumn(
                    format="%+.3f"
                )
            ),
        },
    )

    max_reconciliation_difference = (
        fund_attribution[
            "ReconciliationDifferenceBps"
        ].abs().max()
    )

    if max_reconciliation_difference <= 0.10:
        st.success(
            "Attribution reconciliation passed. "
            "Calculated allocation + selection effects "
            "match reported excess return to within "
            "0.10 bps."
        )
    else:
        st.warning(
            "Attribution does not fully reconcile to "
            "reported excess return. Review the "
            "underlying weights and return fields."
        )

    # -----------------------------------------------------
    # Asset-class attribution detail
    # -----------------------------------------------------

    st.divider()

    st.markdown(
        f"#### {selected_research_quarter} "
        "Asset-Class Attribution"
    )

    quarter_attribution = attribution_detail[
        (
                attribution_detail["FundName"]
                == selected_research_fund
        )
        & (
                attribution_detail["Quarter"]
                == selected_research_quarter
        )
        ].copy()

    quarter_attribution["ActualStartPct"] = (
            quarter_attribution["ActualStartWeight"]
            * 100
    )

    quarter_attribution["PolicyWeightPct"] = (
            quarter_attribution["PolicyWeight"]
            * 100
    )

    quarter_attribution = (
        quarter_attribution.sort_values(
            "TotalEffectBps",
            ascending=False,
        )
    )

    top_contributor = quarter_attribution.iloc[0]
    top_detractor = quarter_attribution.iloc[-1]

    insight_1, insight_2 = st.columns(2)

    with insight_1:
        st.metric(
            label="Largest Contributor",
            value=top_contributor[
                "AssetClassLevel1"
            ],
            delta=(
                f"{top_contributor['TotalEffectBps']:+.1f} bps"
            ),
            border=True,
        )

    with insight_2:
        st.metric(
            label="Largest Detractor",
            value=top_detractor[
                "AssetClassLevel1"
            ],
            delta=(
                f"{top_detractor['TotalEffectBps']:+.1f} bps"
            ),
            border=True,
        )

    asset_class_chart_data = (
        quarter_attribution[
            [
                "AssetClassLevel1",
                "AllocationEffectBps",
                "SelectionEffectBps",
            ]
        ].melt(
            id_vars="AssetClassLevel1",
            var_name="Effect",
            value_name="BasisPoints",
        )
    )

    asset_class_chart_data["Effect"] = (
        asset_class_chart_data["Effect"].replace(
            {
                "AllocationEffectBps": "Allocation",
                "SelectionEffectBps": "Selection",
            }
        )
    )

    asset_class_chart = px.bar(
        asset_class_chart_data,
        x="AssetClassLevel1",
        y="BasisPoints",
        color="Effect",
        barmode="relative",
        labels={
            "AssetClassLevel1": "Asset Class",
            "BasisPoints": "Contribution (bps)",
            "Effect": "",
        },
        color_discrete_map={
            "Allocation": "#4C78A8",
            "Selection": "#59A14F",
        },
    )

    asset_class_chart.add_hline(
        y=0,
        line_width=1,
        line_color="grey",
    )

    asset_class_chart.update_layout(
        margin=dict(
            l=10,
            r=10,
            t=20,
            b=10,
        ),
        legend_title_text="",
    )

    st.plotly_chart(
        asset_class_chart,
        width="stretch",
    )

    asset_class_view = quarter_attribution[
        [
            "AssetClassLevel1",
            "ActualStartPct",
            "PolicyWeightPct",
            "BenchmarkQTDReturnPct",
            "QTDReturnPct",
            "AllocationEffectBps",
            "SelectionEffectBps",
            "TotalEffectBps",
        ]
    ].copy()

    asset_class_view = asset_class_view.rename(
        columns={
            "AssetClassLevel1": "Asset Class",
            "ActualStartPct": (
                "Starting Allocation (%)"
            ),
            "PolicyWeightPct": (
                "Policy Target (%)"
            ),
            "BenchmarkQTDReturnPct": (
                "Benchmark Return (%)"
            ),
            "QTDReturnPct": (
                "Asset Class Return (%)"
            ),
            "AllocationEffectBps": (
                "Allocation Effect (bps)"
            ),
            "SelectionEffectBps": (
                "Selection Effect (bps)"
            ),
            "TotalEffectBps": (
                "Total Effect (bps)"
            ),
        }
    )

    st.dataframe(
        asset_class_view,
        hide_index=True,
        width="stretch",
        column_config={
            "Starting Allocation (%)": (
                st.column_config.NumberColumn(
                    format="%.2f%%"
                )
            ),
            "Policy Target (%)": (
                st.column_config.NumberColumn(
                    format="%.2f%%"
                )
            ),
            "Benchmark Return (%)": (
                st.column_config.NumberColumn(
                    format="%.3f%%"
                )
            ),
            "Asset Class Return (%)": (
                st.column_config.NumberColumn(
                    format="%.3f%%"
                )
            ),
            "Allocation Effect (bps)": (
                st.column_config.NumberColumn(
                    format="%+.2f"
                )
            ),
            "Selection Effect (bps)": (
                st.column_config.NumberColumn(
                    format="%+.2f"
                )
            ),
            "Total Effect (bps)": (
                st.column_config.NumberColumn(
                    format="%+.2f"
                )
            ),
        },
    )

# =========================================================
# MANAGERS TAB
# =========================================================

with managers_tab:
    st.subheader(
        "Manager-Level Detail"
    )

    manager_filter_1, manager_filter_2 = (
        st.columns(2)
    )

    manager_funds = sorted(
        manager_detail[
            "FundName"
        ].dropna().unique().tolist()
    )

    with manager_filter_1:
        selected_manager_fund = (
            st.selectbox(
                "Fund",
                options=manager_funds,
                key="manager_fund_filter",
            )
        )

    with manager_filter_2:
        selected_manager_quarter = (
            st.selectbox(
                "Quarter",
                options=QUARTER_ORDER,
                index=3,
                key="manager_quarter_filter",
            )
        )

    filtered_manager_detail = manager_detail[
        (
                manager_detail["FundName"]
                == selected_manager_fund
        )
        & (
                manager_detail["Quarter"]
                == selected_manager_quarter
        )
        ].copy()

    # -----------------------------------------------------
    # Manager performance chart
    # -----------------------------------------------------

    manager_chart_data = (
        filtered_manager_detail.sort_values(
            "QTDReturnPct",
            ascending=True,
        )
    )

    manager_chart = px.bar(
        manager_chart_data,
        x="QTDReturnPct",
        y="ManagerName",
        color="AssetClassLevel1",
        orientation="h",
        labels={
            "QTDReturnPct": (
                "Quarterly Return (%)"
            ),
            "ManagerName": "Manager",
            "AssetClassLevel1": (
                "Asset Class"
            ),
        },
    )

    manager_chart.update_layout(
        height=max(
            450,
            len(manager_chart_data) * 32,
        ),
        margin=dict(
            l=10,
            r=10,
            t=20,
            b=10,
        ),
        legend_title_text="Asset Class",
    )

    st.plotly_chart(
        manager_chart,
        width="stretch",
    )

    # -----------------------------------------------------
    # Manager table
    # -----------------------------------------------------

    manager_view = filtered_manager_detail[
        [
            "Quarter",
            "FundName",
            "AssetClassLevel1",
            "ManagerName",
            "VehicleType",
            "MarketValue",
            "PctOfAssetClass",
            "QTDReturnPct",
            "FYTDReturnPct",
        ]
    ].copy()

    manager_view = manager_view.rename(
        columns={
            "FundName": "Fund",
            "AssetClassLevel1": (
                "Asset Class"
            ),
            "ManagerName": "Manager",
            "VehicleType": "Vehicle Type",
            "MarketValue": (
                "Market Value ($M)"
            ),
            "PctOfAssetClass": (
                "Share of Asset Class (%)"
            ),
            "QTDReturnPct": (
                "Quarterly Return (%)"
            ),
            "FYTDReturnPct": (
                "FYTD Return (%)"
            ),
        }
    )

    st.dataframe(
        manager_view,
        hide_index=True,
        width="stretch",
        column_config={
            "Market Value ($M)": (
                st.column_config.NumberColumn(
                    format="$%.2f"
                )
            ),
            "Share of Asset Class (%)": (
                st.column_config.NumberColumn(
                    format="%.2f%%"
                )
            ),
            "Quarterly Return (%)": (
                st.column_config.NumberColumn(
                    format="%.3f%%"
                )
            ),
            "FYTD Return (%)": (
                st.column_config.NumberColumn(
                    format="%.3f%%"
                )
            ),
        },
    )
