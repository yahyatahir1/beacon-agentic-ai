import pandas as pd
import plotly.express as px
import streamlit as st

from beacon.data.repository import QUARTER_ORDER


def render_allocation(
        asset_allocation: pd.DataFrame,
) -> None:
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
