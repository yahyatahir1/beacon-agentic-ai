import pandas as pd
import plotly.express as px
import streamlit as st

from beacon.data.repository import QUARTER_ORDER


def render_managers(
        manager_detail: pd.DataFrame,
) -> None:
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
