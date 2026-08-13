import pandas as pd
import plotly.express as px
import streamlit as st

from beacon.data.repository import QUARTER_ORDER


def render_research(
        attribution_detail: pd.DataFrame,
        attribution_summary: pd.DataFrame,
) -> None:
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
