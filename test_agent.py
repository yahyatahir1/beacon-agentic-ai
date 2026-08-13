from beacon.ai.agent import PortfolioAgent
from beacon.data.repository import PortfolioRepository

repository = PortfolioRepository()

agent = PortfolioAgent(
    repository=repository
)

result = agent.ask(
    "Which manager underperformed its benchmark "
    "by the widest margin in Q4, and by how much?"
)

print("\nANSWER:")
print(result.answer)

print("\nAGENT STEPS:")

for index, step in enumerate(
        result.steps,
        start=1,
):
    print(
        f"\nStep {index}: {step['tool']}"
    )
    print("Arguments:")
    print(step["arguments"])

    print("Result:")
    print(step["result"])
