import json

from openai import OpenAI

from beacon.ai.prompts import SYSTEM_PROMPT
from beacon.ai.tools import (
    TOOL_DEFINITIONS,
    ToolExecutor,
)
from beacon.data.repository import PortfolioRepository


class AgentResult:

    def __init__(
            self,
            answer: str,
            steps: list[dict],
    ):
        self.answer = answer
        self.steps = steps


class PortfolioAgent:
    MAX_STEPS = 8

    def __init__(
            self,
            repository: PortfolioRepository,
            model: str = "gpt-5.6",
    ):
        self.client = OpenAI()
        self.model = model
        self.tool_executor = ToolExecutor(
            repository
        )

    def ask(
            self,
            question: str,
    ) -> AgentResult:

        input_messages = [
            {
                "role": "user",
                "content": question,
            }
        ]

        agent_steps = []

        for _ in range(self.MAX_STEPS):

            response = self.client.responses.create(
                model=self.model,
                instructions=SYSTEM_PROMPT,
                input=input_messages,
                tools=TOOL_DEFINITIONS,
                tool_choice="auto",
            )

            input_messages += response.output

            tool_calls = [
                item
                for item in response.output
                if item.type == "function_call"
            ]

            if not tool_calls:
                return AgentResult(
                    answer=response.output_text,
                    steps=agent_steps,
                )

            for tool_call in tool_calls:
                arguments = json.loads(
                    tool_call.arguments
                )

                result = self.tool_executor.execute(
                    tool_name=tool_call.name,
                    arguments=arguments,
                )

                agent_steps.append(
                    {
                        "tool": tool_call.name,
                        "arguments": arguments,
                        "result": result,
                    }
                )

                input_messages.append(
                    {
                        "type": "function_call_output",
                        "call_id": tool_call.call_id,
                        "output": json.dumps(
                            result,
                            default=self._json_default,
                        ),
                    }
                )

        return AgentResult(
            answer=(
                "I could not complete the analysis within "
                "the permitted number of tool steps."
            ),
            steps=agent_steps,
        )

    @staticmethod
    def _json_default(value):

        if hasattr(value, "item"):
            return value.item()

        return str(value)
