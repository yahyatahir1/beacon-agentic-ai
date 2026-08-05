from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Beacon Capital Analytics",
    page_icon="📊",
    layout="wide",
)

# Location of the Excel workbook
data_file = Path("data/raw/20260630_FYTD.xlsx")

# Stop the application with a clear message if the workbook is missing
if not data_file.exists():
    st.error(f"Workbook not found: {data_file}")
    st.stop()

# Load the required worksheets
fund_summary = pd.read_excel(
    data_file,
    sheet_name="Fund_Summary",
)

asset_allocation = pd.read_excel(
    data_file,
    sheet_name="Asset_Allocation",
)

manager_detail = pd.read_excel(
    data_file,
    sheet_name="Manager_Detail",
)

st.title("Beacon Capital Stewardship")
st.subheader("FY2026 Fund Reporting")

# ---------------------------------------------------------
# Quarterly fund performance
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
        "PolicyBenchmarkQTDReturnPct": "Benchmark Return (%)",
        "ExcessQTDReturnBps": "Excess Return (bps)",
    }
)

st.subheader("Quarterly Fund Performance")

st.caption(
    "Market values are shown in USD millions. "
    "Excess returns are shown in basis points."
)

st.dataframe(
    performance_view,
    hide_index=True,
    use_container_width=True,
    column_config={
        "Ending AUM ($M)": st.column_config.NumberColumn(
            format="$%.2f"
        ),
        "Fund Return (%)": st.column_config.NumberColumn(
            format="%.3f%%"
        ),
        "Benchmark Return (%)": st.column_config.NumberColumn(
            format="%.3f%%"
        ),
        "Excess Return (bps)": st.column_config.NumberColumn(
            format="%.1f"
        ),
    },
)

# ---------------------------------------------------------
# AUM roll-forward
# ---------------------------------------------------------

st.divider()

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

# Payments and fees are already negative in the workbook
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

aum_view["Reconciled"] = aum_view["Difference"].abs() <= 0.01

aum_view = aum_view.rename(
    columns={
        "FundName": "Fund",
        "BeginningMarketValue": "Beginning AUM ($M)",
        "Contributions_or_Gifts": "Contributions / Gifts ($M)",
        "BenefitPayments_or_Distributions": (
            "Payments / Distributions ($M)"
        ),
        "AdminFees": "Admin Fees ($M)",
        "InvestmentManagementFees": "Investment Fees ($M)",
        "InvestmentGainLoss": "Investment Gain / Loss ($M)",
        "EndingMarketValue": "Reported Ending AUM ($M)",
        "CalculatedNetCashFlow": "Net Cash Flow ($M)",
        "CalculatedEndingAUM": "Calculated Ending AUM ($M)",
        "Difference": "Difference ($M)",
    }
)

st.subheader("Quarterly AUM Roll-Forward")

st.caption(
    "Beginning AUM plus net cash flow and investment gain or loss "
    "should equal reported ending AUM. Values are in USD millions."
)

st.dataframe(
    aum_view,
    hide_index=True,
    use_container_width=True,
    column_config={
        "Beginning AUM ($M)": st.column_config.NumberColumn(
            format="$%.2f"
        ),
        "Contributions / Gifts ($M)": st.column_config.NumberColumn(
            format="$%.2f"
        ),
        "Payments / Distributions ($M)": (
            st.column_config.NumberColumn(format="$%.2f")
        ),
        "Admin Fees ($M)": st.column_config.NumberColumn(
            format="$%.2f"
        ),
        "Investment Fees ($M)": st.column_config.NumberColumn(
            format="$%.2f"
        ),
        "Net Cash Flow ($M)": st.column_config.NumberColumn(
            format="$%.2f"
        ),
        "Investment Gain / Loss ($M)": (
            st.column_config.NumberColumn(format="$%.2f")
        ),
        "Reported Ending AUM ($M)": (
            st.column_config.NumberColumn(format="$%.2f")
        ),
        "Calculated Ending AUM ($M)": (
            st.column_config.NumberColumn(format="$%.2f")
        ),
        "Difference ($M)": st.column_config.NumberColumn(
            format="$%.2f"
        ),
        "Reconciled": st.column_config.CheckboxColumn(),
    },
)

# ---------------------------------------------------------
# Asset allocation versus policy target
# ---------------------------------------------------------

st.divider()

asset_allocation["AllocationStatus"] = asset_allocation[
    "VarianceToTargetPct"
].apply(
    lambda variance: (
        "Overweight"
        if variance > 0
        else "Underweight"
        if variance < 0
        else "On target"
    )
)

allocation_view = asset_allocation[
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
        "AssetClassLevel0": "Asset Category",
        "AssetClassLevel1": "Asset Class",
        "EndingMarketValue": "Ending Market Value ($M)",
        "PctOfFundTotal": "Actual Allocation (%)",
        "PolicyTargetPct": "Policy Target (%)",
        "VarianceToTargetPct": "Drift from Target (%)",
        "AllocationStatus": "Position",
    }
)

st.subheader("Asset Allocation Versus Policy Target")

st.caption(
    "Positive drift means the asset class is overweight. "
    "Negative drift means it is underweight."
)

st.dataframe(
    allocation_view,
    hide_index=True,
    use_container_width=True,
    column_config={
        "Ending Market Value ($M)": (
            st.column_config.NumberColumn(format="$%.2f")
        ),
        "Actual Allocation (%)": (
            st.column_config.NumberColumn(format="%.2f%%")
        ),
        "Policy Target (%)": (
            st.column_config.NumberColumn(format="%.2f%%")
        ),
        "Drift from Target (%)": (
            st.column_config.NumberColumn(format="%+.2f%%")
        ),
    },
)

# ---------------------------------------------------------
# Manager-level detail
# ---------------------------------------------------------

st.divider()

st.subheader("Manager-Level Detail")

st.caption(
    "Review manager market values, asset-class exposure and "
    "quarterly and fiscal-year-to-date performance."
)

fund_filter_column, quarter_filter_column = st.columns(2)

with fund_filter_column:
    selected_fund = st.selectbox(
        "Select fund",
        options=[
            "All",
            *sorted(
                manager_detail[
                    "FundName"
                ].dropna().unique().tolist()
            ),
        ],
        key="manager_fund_filter",
    )

with quarter_filter_column:
    selected_quarter = st.selectbox(
        "Select quarter",
        options=[
            "All",
            *sorted(
                manager_detail[
                    "Quarter"
                ].dropna().unique().tolist()
            ),
        ],
        key="manager_quarter_filter",
    )

# Begin with all manager records
filtered_manager_detail = manager_detail.copy()

if selected_fund != "All":
    filtered_manager_detail = filtered_manager_detail[
        filtered_manager_detail["FundName"] == selected_fund
        ]

if selected_quarter != "All":
    filtered_manager_detail = filtered_manager_detail[
        filtered_manager_detail["Quarter"] == selected_quarter
        ]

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
        "AssetClassLevel1": "Asset Class",
        "ManagerName": "Manager",
        "VehicleType": "Vehicle Type",
        "MarketValue": "Market Value ($M)",
        "PctOfAssetClass": "Share of Asset Class (%)",
        "QTDReturnPct": "Quarterly Return (%)",
        "FYTDReturnPct": "FYTD Return (%)",
    }
)

st.dataframe(
    manager_view,
    hide_index=True,
    use_container_width=True,
    column_config={
        "Market Value ($M)": st.column_config.NumberColumn(
            format="$%.2f"
        ),
        "Share of Asset Class (%)": (
            st.column_config.NumberColumn(format="%.2f%%")
        ),
        "Quarterly Return (%)": st.column_config.NumberColumn(
            format="%.3f%%"
        ),
        "FYTD Return (%)": st.column_config.NumberColumn(
            format="%.3f%%"
        ),
    },
)
