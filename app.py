import pandas as pd
import streamlit as st

from beacon.ai.agent import PortfolioAgent
from beacon.data.repository import (
    PortfolioRepository,
    QUARTER_ORDER,
    QUARTERLY_WORKBOOKS,
)
from beacon.ui.ai import render_ai
from beacon.ui.allocation import render_allocation
from beacon.ui.managers import render_managers
from beacon.ui.overview import render_overview
from beacon.ui.performance import render_performance
from beacon.ui.research import render_research
from beacon.ui.sidebar import render_sidebar

st.set_page_config(
    page_title="Beacon Capital Analytics",
    page_icon="📊",
    layout="wide",
)


# ---------------------------------------------------------
# Shared resources and AI resources
# ---------------------------------------------------------

@st.cache_resource
def get_repository() -> PortfolioRepository:
    return PortfolioRepository()


@st.cache_resource
def get_agent() -> PortfolioAgent:
    return PortfolioAgent(
        repository=get_repository()
    )


repository = get_repository()

fund_summary = repository.fund_summary
asset_allocation = repository.asset_allocation
manager_detail = repository.manager_detail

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

# Payments and fees are already negative in the source resources.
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

render_sidebar(
    QUARTERLY_WORKBOOKS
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
    ai_tab,
) = st.tabs(
    [
        "Overview",
        "Performance & AUM",
        "Asset Allocation",
        "Research",
        "Managers",
        "Ask Beacon AI",
    ],
    width="stretch",
)

# =========================================================
# OVERVIEW TAB
# =========================================================

with overview_tab:
    render_overview(
        fund_summary=fund_summary,
        aum_view=aum_view,
    )

# =========================================================
# PERFORMANCE & AUM TAB
# =========================================================

with performance_tab:
    render_performance(
        performance_view=performance_view,
        aum_view=aum_view,
    )

# =========================================================
# ASSET ALLOCATION TAB
# =========================================================

with allocation_tab:
    render_allocation(
        asset_allocation=asset_allocation,
    )

# =========================================================
# RESEARCH TAB
# =========================================================

with research_tab:
    render_research(
        attribution_detail=attribution_detail,
        attribution_summary=attribution_summary,
    )

# =========================================================
# MANAGERS TAB
# =========================================================

with managers_tab:
    render_managers(
        manager_detail=manager_detail,
    )

# =========================================================
# BEACON AI TAB
# =========================================================

with ai_tab:
    render_ai(
        agent=get_agent(),
    )
