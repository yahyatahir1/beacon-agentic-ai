## Prerequisites

Before running the application, ensure you have:

- Python 3.12+
- pip
- The four FY2026 source Excel workbooks in data/raw/
- An OpenAI API key with available API credit

--- 

# Beacon Capital Analytics

A Streamlit-based investment analytics application for Beacon Capital's FY2026 quarterly portfolio data.

The project turns four quarterly Excel workbooks into:

1. A standard reporting layer for fund performance, AUM, asset allocation and manager detail;
2. A research layer that decomposes excess return into allocation and selection effects; and
3. An agentic natural-language interface that can autonomously query the underlying data, perform calculations and return grounded answers with workbook-level provenance.

---

## Assessment Coverage

### 4.1 Reporting Layer

The reporting layer combines the four FY2026 quarterly workbooks into a consistent full-year view.

It includes:

* fund-level quarterly performance
* policy benchmark performance
* excess return
* ending AUM
* quarterly AUM roll-forward and reconciliation
* actual asset allocation versus policy target
* allocation drift / overweight / underweight status
* manager-level holdings and performance
* views across Q1, Q2, Q3 and Q4

The dashboard is designed as an executive investment reporting view that a CIO could use to review the year.

### 4.2 Research Layer

The research layer focuses on explaining what drove each fund's excess return.

Quarterly excess return is decomposed into:

* **Allocation effect** — whether being overweight or underweight an asset class relative to policy added or detracted value.
* **Selection effect** — whether the actual asset-class portfolio outperformed or underperformed its asset-class benchmark.

Beginning-of-quarter market values are used to calculate actual starting weights so that end-of-quarter market movements are not used to explain the same quarter's return.

The application also:

* reconciles calculated allocation + selection effects to reported excess return;
* identifies the largest asset-class contributor;
* identifies the largest asset-class detractor; and
* presents quarterly and asset-class attribution views.

Small reconciliation differences are expected from rounding.

### 4.3 Agentic AI Layer

The natural-language interface is implemented as a custom tool-calling agent loop using the OpenAI Responses API.

No agent framework such as LangChain, LangGraph or CrewAI is used.

The model is not given the entire workbook in a static prompt. Instead, it is given a set of controlled tools and decides which tools is it needs to call in order to answer the user's question.

The application then:

1. sends the user's question and available tool definitions to the model
2. receives the model's requested tool call
3. executes that tool against the real portfolio data
4. sends the tool result back to the model
5. allows the model to choose another tool if further work is required
6. returns a final answer grounded in the retrieved data

This allows the workflow to take multiple autonomous steps rather than being limited to a single LLM call.

---

## Architecture

```text
                         ┌─────────────────────┐
                         │     Streamlit UI    │
                         │   Ask Beacon AI     │
                         └──────────┬──────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │   PortfolioAgent    │
                         │  OpenAI Responses   │
                         │      API loop       │
                         └──────────┬──────────┘
                                    │
                          chooses tool(s)
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │    ToolExecutor     │
                         ├─────────────────────┤
                         │ allocation lookup   │
                         │ fund performance    │
                         │ manager performance │
                         │ calculations        │
                         │ ranking             │
                         │ metadata            │
                         └──────────┬──────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │ PortfolioRepository │
                         └──────────┬──────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │ FY2026 Excel files  │
                         └─────────────────────┘
```

The same `PortfolioRepository` is used by both the Streamlit reporting layer and the AI tools, so the AI and dashboard operate on the same underlying data.

---

## Data Sources

The application reads four cumulative FYTD source workbooks:

| Quarter | Workbook             |
| ------- | -------------------- |
| Q1      | `20250930_FYTD.xlsx` |
| Q2      | `20251231_FYTD.xlsx` |
| Q3      | `20260331_FYTD.xlsx` |
| Q4      | `20260630_FYTD.xlsx` |

The main source sheets used are:

* `Fund_Summary`
* `Asset_Allocation`
* `Manager_Detail`

Each workbook is filtered to its corresponding quarter before the four quarters are combined into the full-year dataset.

---

## Workbook Provenance

A key design requirement is that AI answers are traceable back to the source files.

When data is loaded, each row is enriched with:

* source workbook
* source worksheet
* original excel row number

The repository can then derive exact source cells for returned values

For example, the question:

> What was BLE's Private Equity allocation versus its policy target in Q3?

produces:

* Actual allocation: **20.8%**
* Policy target: **20.0%**
* Difference: **+0.8 percentage points / +80 bps**

with provenance:

```text
Workbook: 20260331_FYTD.xlsx
Sheet:    Asset_Allocation
Actual:   I50
Target:   J50
Variance: K50
```

This means material figures in an AI answer can be independently verified directly in the workbook.

---

## Agent Tools

Beacon AI currently exposes the following controlled tools to the model.

### `get_asset_allocation`

Retrieves actual allocation, policy target and variance for a given fund, quarter and asset class.

### `get_fund_performance`

Retrieves fund return, policy benchmark return, excess return, FYTD return and ending market value.

### `get_manager_performance`

Retrieves manager performance for a quarter.

Manager returns come from `Manager_Detail`, while the corresponding asset-class benchmark is matched from `Asset_Allocation`.

This allows the agent to compare each manager with the relevant benchmark while retaining provenance for both figures.

### `calculate_percentage_difference`

Performs deterministic percentage comparisons in Python.

It returns:

* percentage-point difference;
* basis-point difference; and
* whether the value is above, below or equal to the comparison value.

Important calculations are therefore not left to the language model.

### `rank_manager_relative_performance`

Calculates each manager's return relative to its benchmark and ranks the results from worst to best.

### `get_portfolio_metadata`

Returns the available funds, quarters and asset classes.

This supports entity resolution and sensible handling of questions that contain unknown or ambiguous values.

---




## Running the Application

### 1. Create and activate a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure the OpenAI API key

Set the API key as an environment variable:

```bash
export OPENAI_API_KEY="your-api-key"
```


You can verify that Python can see it with:

```bash
python -c "import os; print(bool(os.getenv('OPENAI_API_KEY')))"
```

This should print:

```text
True
```

### 4. Start Streamlit

```bash
streamlit run app.py
```

---

## Example Questions for Beacon AI

Try:

* `What was BLE's Private Equity allocation versus its policy target in Q3?`
* `What was BPT's Q2 return and excess return?`
* `Did BLE outperform its benchmark in Q4?`
* `Which manager underperformed its benchmark by the widest margin in Q4, and by how much?`
* `Which manager outperformed its benchmark the most in Q4?`
* `Which managers underperformed their benchmarks in Q4?`
* `What was BLE's Public Equity allocation in Q4?`
* `What funds and asset classes are available in the dataset?`

---

## Design Decisions

### Why a custom tool-calling loop?

The assessment focuses on reasoning about agent design rather than selecting a particular framework.

A lightweight custom loop was chosen because it:

* makes every agent step explicit
* keeps the architecture easy to explain and debug
* avoids unnecessary framework abstraction
* gives direct control over tool execution
* makes provenance straightforward to retain
* clearly demonstrates autonomous multi step behaviour

### Why deterministic Python tools?

The language model is used for:

* understanding the question
* choosing the next action
* interpreting tool results
* writing the final answer

Python is used for:

* workbook access
* filtering
* calculations
* ranking
* source tracking

This reduces the risk of arithmetic errors and hallucinated portfolio values.
