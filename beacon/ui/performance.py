import pandas as pd
import streamlit as st


def render_performance(
        performance_view: pd.DataFrame,
        aum_view: pd.DataFrame,
) -> None:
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
