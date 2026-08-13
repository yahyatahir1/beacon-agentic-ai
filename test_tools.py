from beacon.ai import ToolExecutor
from beacon.data.repository import PortfolioRepository

repository = PortfolioRepository()
tools = ToolExecutor(repository)

result = tools.execute(
    "calculate_percentage_difference",
    {
        "actual_pct": 20.8,
        "comparison_pct": 20.0,
    },
)

print(result)
