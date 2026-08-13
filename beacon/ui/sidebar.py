from pathlib import Path

import streamlit as st


def render_sidebar(
        quarterly_workbooks: dict[str, Path],
) -> None:
    with st.sidebar:
        st.header("Beacon Capital")

        st.caption(
            "FY2026 reporting dashboard"
        )

        st.divider()

        st.subheader("Data Sources")

        for quarter, workbook in (
                quarterly_workbooks.items()
        ):
            st.write(
                f"**{quarter}:** {workbook.name}"
            )

        st.caption(
            "Each quarter is sourced from its "
            "corresponding FYTD workbook."
        )
