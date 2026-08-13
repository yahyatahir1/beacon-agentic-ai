import streamlit as st
from openai import RateLimitError

from beacon.ai.agent import PortfolioAgent


def render_agent_steps(
        steps: list[dict],
) -> None:
    if not steps:
        st.caption(
            "No data tools were required."
        )
        return

    for index, step in enumerate(
            steps,
            start=1,
    ):
        st.markdown(
            f"**Step {index}:** `{step['tool']}`"
        )

        st.markdown("**Arguments**")
        st.json(
            step["arguments"]
        )

        st.markdown("**Tool result**")
        st.json(
            step["result"]
        )

        if index < len(steps):
            st.divider()


def render_ai(
        agent: PortfolioAgent,
) -> None:
    st.subheader("Ask Beacon AI")

    st.caption(
        "Ask questions about fund performance, "
        "asset allocation and manager performance "
        "using the FY2026 source workbooks."
    )

    st.info(
        "Beacon AI autonomously chooses data and calculation "
        "tools, executes them against the portfolio data, "
        "and grounds material figures in workbook references."
    )

    if st.button(
            "Clear conversation",
            key="clear_beacon_ai",
    ):
        st.session_state.ai_messages = []
        st.rerun()

    if "ai_messages" not in st.session_state:
        st.session_state.ai_messages = []

    for message in st.session_state.ai_messages:

        with st.chat_message(
                message["role"]
        ):
            st.markdown(
                message["content"]
            )

            if message.get("steps"):
                with st.expander(
                        "View agent activity"
                ):
                    render_agent_steps(
                        message["steps"]
                    )

    question = st.chat_input(
        "Ask a question about the portfolio...",
        key="beacon_ai_question",
    )

    if not question:
        return

    st.session_state.ai_messages.append(
        {
            "role": "user",
            "content": question,
        }
    )

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):

        with st.spinner(
                "Analysing portfolio data..."
        ):

            try:
                result = agent.ask(
                    question
                )

                st.markdown(
                    result.answer
                )

                if result.steps:
                    with st.expander(
                            "View agent activity"
                    ):
                        render_agent_steps(
                            result.steps
                        )

                st.session_state.ai_messages.append(
                    {
                        "role": "assistant",
                        "content": result.answer,
                        "steps": result.steps,
                    }
                )

            except RateLimitError:
                st.warning(
                    "The OpenAI API request rate limit "
                    "has been reached. Submit the question "
                    "again after the request window resets."
                )

            except Exception as error:
                st.error(
                    "Beacon AI could not complete "
                    "the request."
                )

                with st.expander(
                        "Technical details"
                ):
                    st.code(
                        str(error)
                    )
