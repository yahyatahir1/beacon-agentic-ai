from beacon.data.repository import PortfolioRepository

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "name": "get_asset_allocation",
        "description": (
            "Retrieve actual allocation, policy target and "
            "variance for a fund, quarter and asset class."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "fund": {
                    "type": "string",
                    "description": (
                        "Fund code, for example BLE."
                    ),
                },
                "quarter": {
                    "type": "string",
                    "enum": ["Q1", "Q2", "Q3", "Q4"],
                },
                "asset_class": {
                    "type": "string",
                    "description": (
                        "Asset class such as Private Equity."
                    ),
                },
            },
            "required": [
                "fund",
                "quarter",
                "asset_class",
            ],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "get_fund_performance",
        "description": (
            "Retrieve quarterly and FYTD fund performance, "
            "benchmark performance, excess return and AUM."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "fund": {
                    "type": "string",
                    "description": (
                        "Fund code, for example BLE."
                    ),
                },
                "quarter": {
                    "type": "string",
                    "enum": ["Q1", "Q2", "Q3", "Q4"],
                },
            },
            "required": [
                "fund",
                "quarter",
            ],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "get_manager_performance",
        "description": (
            "Retrieve manager returns and their corresponding "
            "asset-class benchmark returns for a quarter."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "quarter": {
                    "type": "string",
                    "enum": ["Q1", "Q2", "Q3", "Q4"],
                },
                "fund": {
                    "type": ["string", "null"],
                    "description": (
                        "Optional fund code. Use null when "
                        "the question refers to all funds."
                    ),
                },
            },
            "required": [
                "quarter",
                "fund",
            ],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "calculate_percentage_difference",
        "description": (
            "Calculate the difference between two percentage "
            "values and return both percentage points and "
            "basis points."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "actual_pct": {
                    "type": "number",
                },
                "comparison_pct": {
                    "type": "number",
                },
            },
            "required": [
                "actual_pct",
                "comparison_pct",
            ],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "rank_manager_relative_performance",
        "description": (
            "Compare managers with their benchmarks and rank "
            "them from worst relative performance to best."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "records": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "manager": {
                                "type": "string",
                            },
                            "fund": {
                                "type": "string",
                            },
                            "manager_return_pct": {
                                "type": "number",
                            },
                            "benchmark_return_pct": {
                                "type": "number",
                            },
                        },
                        "required": [
                            "manager",
                            "fund",
                            "manager_return_pct",
                            "benchmark_return_pct",
                        ],
                        "additionalProperties": False,
                    },
                }
            },
            "required": ["records"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "get_portfolio_metadata",
        "description": (
            "Return the available funds, quarters and asset "
            "classes in the portfolio dataset. Use this when "
            "a question contains an unfamiliar or ambiguous "
            "fund or asset class."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
    },
]


class ToolExecutor:

    def __init__(
            self,
            repository: PortfolioRepository,
    ):
        self.repository = repository

    def execute(
            self,
            tool_name: str,
            arguments: dict,
    ):

        if tool_name == "get_asset_allocation":
            return self.repository.get_asset_allocation(
                fund=arguments["fund"],
                quarter=arguments["quarter"],
                asset_class=arguments["asset_class"],
            )

        if tool_name == "get_fund_performance":
            return self.repository.get_fund_performance(
                fund=arguments["fund"],
                quarter=arguments["quarter"],
            )

        if tool_name == "get_manager_performance":
            return self.repository.get_manager_performance(
                quarter=arguments["quarter"],
                fund=arguments["fund"],
            )

        if tool_name == "calculate_percentage_difference":
            return self._calculate_percentage_difference(
                actual_pct=arguments["actual_pct"],
                comparison_pct=arguments[
                    "comparison_pct"
                ],
            )

        if tool_name == "rank_manager_relative_performance":
            return self._rank_manager_relative_performance(
                records=arguments["records"]
            )

        if tool_name == "get_portfolio_metadata":
            return self._get_portfolio_metadata()

        raise ValueError(
            f"Unknown tool: {tool_name}"
        )

    @staticmethod
    def _calculate_percentage_difference(
            actual_pct: float,
            comparison_pct: float,
    ) -> dict:

        difference = actual_pct - comparison_pct

        return {
            "actual_pct": actual_pct,
            "comparison_pct": comparison_pct,
            "difference_percentage_points": round(
                difference,
                4,
            ),
            "difference_basis_points": round(
                difference * 100,
                2,
            ),
            "direction": (
                "above"
                if difference > 0
                else "below"
                if difference < 0
                else "equal"
            ),
        }

    @staticmethod
    def _rank_manager_relative_performance(
            records: list[dict],
    ) -> dict:

        ranked = []

        for record in records:
            difference = (
                    record["manager_return_pct"]
                    - record["benchmark_return_pct"]
            )

            ranked.append(
                {
                    **record,
                    "relative_performance_percentage_points":
                        round(difference, 4),
                    "relative_performance_basis_points":
                        round(
                            difference * 100,
                            2,
                        ),
                }
            )

        ranked.sort(
            key=lambda item: item[
                "relative_performance_percentage_points"
            ]
        )

        underperformers = [
            record
            for record in ranked
            if record[
                   "relative_performance_percentage_points"
               ] < 0
        ]

        return {
            "ranked_results": ranked,
            "widest_underperformer": (
                underperformers[0]
                if underperformers
                else None
            ),
        }

    def _get_portfolio_metadata(self) -> dict:

        funds = (
            self.repository.fund_summary[
                ["FundCode", "FundName"]
            ]
            .drop_duplicates()
            .to_dict("records")
        )

        asset_classes = sorted(
            self.repository.asset_allocation[
                "AssetClassLevel1"
            ]
            .dropna()
            .unique()
            .tolist()
        )

        quarters = sorted(
            self.repository.fund_summary[
                "Quarter"
            ]
            .dropna()
            .unique()
            .tolist()
        )

        return {
            "funds": funds,
            "quarters": quarters,
            "asset_classes": asset_classes,
        }
