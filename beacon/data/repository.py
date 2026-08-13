from pathlib import Path

import pandas as pd
from openpyxl.utils import get_column_letter

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIRECTORY = PROJECT_ROOT / "resources" / "raw"

QUARTER_ORDER = ["Q1", "Q2", "Q3", "Q4"]

QUARTERLY_WORKBOOKS = {
    "Q1": DATA_DIRECTORY / "20250930_FYTD.xlsx",
    "Q2": DATA_DIRECTORY / "20251231_FYTD.xlsx",
    "Q3": DATA_DIRECTORY / "20260331_FYTD.xlsx",
    "Q4": DATA_DIRECTORY / "20260630_FYTD.xlsx",
}


class PortfolioRepository:

    def __init__(self):
        self._validate_workbooks()

        self.fund_summary = self.load_quarterly_sheet(
            "Fund_Summary"
        )

        self.asset_allocation = self.load_quarterly_sheet(
            "Asset_Allocation"
        )

        self.manager_detail = self.load_quarterly_sheet(
            "Manager_Detail"
        )

    def _validate_workbooks(self) -> None:
        missing_workbooks = [
            workbook.name
            for workbook in QUARTERLY_WORKBOOKS.values()
            if not workbook.exists()
        ]

        if missing_workbooks:
            raise FileNotFoundError(
                "Missing workbook(s): "
                + ", ".join(missing_workbooks)
            )

    def load_quarterly_sheet(
            self,
            sheet_name: str,
    ) -> pd.DataFrame:

        quarterly_data = []

        for quarter, workbook in QUARTERLY_WORKBOOKS.items():
            dataframe = pd.read_excel(
                workbook,
                sheet_name=sheet_name,
            )

            # Excel row 1 contains the headers,
            # therefore dataframe index 0 = Excel row 2.
            dataframe["_SourceRow"] = dataframe.index + 2

            quarter_data = dataframe[
                dataframe["Quarter"] == quarter
                ].copy()

            quarter_data["_SourceWorkbook"] = workbook.name
            quarter_data["_SourceSheet"] = sheet_name

            quarterly_data.append(quarter_data)

        return pd.concat(
            quarterly_data,
            ignore_index=True,
        )

    @staticmethod
    def get_source_cell(
            dataframe: pd.DataFrame,
            row: pd.Series,
            column_name: str,
    ) -> str:

        column_index = (
                dataframe.columns.get_loc(column_name) + 1
        )

        column_letter = get_column_letter(
            column_index
        )

        return (
            f"{column_letter}"
            f"{int(row['_SourceRow'])}"
        )

    def get_asset_allocation(
            self,
            fund: str,
            quarter: str,
            asset_class: str,
    ) -> list[dict]:

        matches = self.asset_allocation[
            (
                    self.asset_allocation["FundCode"]
                    .str.casefold()
                    == fund.casefold()
            )
            & (
                    self.asset_allocation["Quarter"]
                    .str.casefold()
                    == quarter.casefold()
            )
            & (
                    self.asset_allocation["AssetClassLevel1"]
                    .str.casefold()
                    == asset_class.casefold()
            )
            ]

        results = []

        for _, row in matches.iterrows():
            results.append(
                {
                    "fund": row["FundCode"],
                    "fund_name": row["FundName"],
                    "quarter": row["Quarter"],
                    "asset_class": row[
                        "AssetClassLevel1"
                    ],
                    "actual_allocation_pct": row[
                        "PctOfFundTotal"
                    ],
                    "policy_target_pct": row[
                        "PolicyTargetPct"
                    ],
                    "variance_to_target_pct": row[
                        "VarianceToTargetPct"
                    ],
                    "source": {
                        "workbook": row[
                            "_SourceWorkbook"
                        ],
                        "sheet": row[
                            "_SourceSheet"
                        ],
                        "row": int(
                            row["_SourceRow"]
                        ),
                        "cells": {
                            "actual_allocation_pct":
                                self.get_source_cell(
                                    self.asset_allocation,
                                    row,
                                    "PctOfFundTotal",
                                ),
                            "policy_target_pct":
                                self.get_source_cell(
                                    self.asset_allocation,
                                    row,
                                    "PolicyTargetPct",
                                ),
                            "variance_to_target_pct":
                                self.get_source_cell(
                                    self.asset_allocation,
                                    row,
                                    "VarianceToTargetPct",
                                ),
                        },
                    },
                }
            )

        return results

    def get_fund_performance(
            self,
            fund: str,
            quarter: str,
    ) -> list[dict]:

        matches = self.fund_summary[
            (
                    self.fund_summary["FundCode"]
                    .str.casefold()
                    == fund.casefold()
            )
            & (
                    self.fund_summary["Quarter"]
                    .str.casefold()
                    == quarter.casefold()
            )
            ]

        results = []

        for _, row in matches.iterrows():
            results.append(
                {
                    "fund": row["FundCode"],
                    "fund_name": row["FundName"],
                    "quarter": row["Quarter"],
                    "ending_market_value": row[
                        "EndingMarketValue"
                    ],
                    "qtd_return_pct": row[
                        "QTDReturnPct"
                    ],
                    "benchmark_qtd_return_pct": row[
                        "PolicyBenchmarkQTDReturnPct"
                    ],
                    "excess_qtd_return_bps": row[
                        "ExcessQTDReturnBps"
                    ],
                    "fytd_return_pct": row[
                        "FYTDReturnPct"
                    ],
                    "benchmark_fytd_return_pct": row[
                        "PolicyBenchmarkFYTDReturnPct"
                    ],
                    "excess_fytd_return_bps": row[
                        "ExcessFYTDReturnBps"
                    ],
                    "source": {
                        "workbook": row[
                            "_SourceWorkbook"
                        ],
                        "sheet": row[
                            "_SourceSheet"
                        ],
                        "row": int(
                            row["_SourceRow"]
                        ),
                        "cells": {
                            "ending_market_value":
                                self.get_source_cell(
                                    self.fund_summary,
                                    row,
                                    "EndingMarketValue",
                                ),
                            "qtd_return_pct":
                                self.get_source_cell(
                                    self.fund_summary,
                                    row,
                                    "QTDReturnPct",
                                ),
                            "benchmark_qtd_return_pct":
                                self.get_source_cell(
                                    self.fund_summary,
                                    row,
                                    "PolicyBenchmarkQTDReturnPct",
                                ),
                            "excess_qtd_return_bps":
                                self.get_source_cell(
                                    self.fund_summary,
                                    row,
                                    "ExcessQTDReturnBps",
                                ),
                            "fytd_return_pct":
                                self.get_source_cell(
                                    self.fund_summary,
                                    row,
                                    "FYTDReturnPct",
                                ),
                            "benchmark_fytd_return_pct":
                                self.get_source_cell(
                                    self.fund_summary,
                                    row,
                                    "PolicyBenchmarkFYTDReturnPct",
                                ),
                            "excess_fytd_return_bps":
                                self.get_source_cell(
                                    self.fund_summary,
                                    row,
                                    "ExcessFYTDReturnBps",
                                ),
                        },
                    },
                }
            )

        return results

    def get_manager_performance(
            self,
            quarter: str,
            fund: str | None = None,
    ) -> list[dict]:

        matches = self.manager_detail[
            self.manager_detail["Quarter"]
            .str.casefold()
            == quarter.casefold()
            ]

        if fund:
            matches = matches[
                matches["FundCode"]
                .str.casefold()
                == fund.casefold()
                ]

        results = []

        for _, row in matches.iterrows():

            benchmark_matches = self.asset_allocation[
                (
                        self.asset_allocation["FundCode"]
                        .str.casefold()
                        == str(row["FundCode"]).casefold()
                )
                & (
                        self.asset_allocation["Quarter"]
                        .str.casefold()
                        == str(row["Quarter"]).casefold()
                )
                & (
                        self.asset_allocation["AssetClassLevel1"]
                        .str.casefold()
                        == str(row["AssetClassLevel1"]).casefold()
                )
                ]

            benchmark_return = None
            benchmark_source = None

            if not benchmark_matches.empty:
                benchmark_row = benchmark_matches.iloc[0]

                benchmark_return = float(
                    benchmark_row["BenchmarkQTDReturnPct"]
                )

                benchmark_source = {
                    "workbook": benchmark_row[
                        "_SourceWorkbook"
                    ],
                    "sheet": benchmark_row[
                        "_SourceSheet"
                    ],
                    "row": int(
                        benchmark_row["_SourceRow"]
                    ),
                    "cell": self.get_source_cell(
                        self.asset_allocation,
                        benchmark_row,
                        "BenchmarkQTDReturnPct",
                    ),
                }

            results.append(
                {
                    "fund": row["FundCode"],
                    "fund_name": row["FundName"],
                    "quarter": row["Quarter"],
                    "asset_class": row[
                        "AssetClassLevel1"
                    ],
                    "manager": row["ManagerName"],
                    "vehicle_type": row["VehicleType"],
                    "market_value": row["MarketValue"],
                    "pct_of_asset_class": row[
                        "PctOfAssetClass"
                    ],
                    "qtd_return_pct": row[
                        "QTDReturnPct"
                    ],
                    "fytd_return_pct": row[
                        "FYTDReturnPct"
                    ],
                    "benchmark_qtd_return_pct":
                        benchmark_return,
                    "source": {
                        "manager": {
                            "workbook": row[
                                "_SourceWorkbook"
                            ],
                            "sheet": row[
                                "_SourceSheet"
                            ],
                            "row": int(
                                row["_SourceRow"]
                            ),
                            "qtd_return_cell":
                                self.get_source_cell(
                                    self.manager_detail,
                                    row,
                                    "QTDReturnPct",
                                ),
                        },
                        "benchmark": benchmark_source,
                    },
                }
            )

        return results
