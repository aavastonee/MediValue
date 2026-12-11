# MediValue | Quantitative Healthcare Equity Research

MediValue is an interactive Streamlit research platform that makes quantitative financial analysis more accessible. It combines valuation, earnings quality and financial vulnerability indicators to screen healthcare equities for potential warning signs, compare companies and evaluate historical relationships between financial risk and subsequent returns.

**[Launch MediValue](https://medivalue-h6gpzahjwpbpekgwx6qtpg.streamlit.app/)**

## Project objective

Inspired by Wesley Gray and Tobias Carlisle's *Quantitative Value*, MediValue applies systematic, rules-based analysis to reduce reliance on subjective judgments. Its original composite risk score is a research indicator, not a proprietary formula from the book or a validated prediction of stock performance.

## Expanded research universe

| Measure | Previous version | Updated version |
|---|---:|---:|
| Financial screening tickers | 348 | 553 |
| Scorable tickers at default weights | 320 | 469 |
| Historical financial records | 1,645 | 2,494 |

The historical backtesting dataset contains 329 distinct tickers and 2,433 holding-period observations. It is a separate, smaller sample, not a backtest of all 553 tickers. Tickers may represent multiple share classes of the same issuer. Counts depend on the stored datasets and selected controls.

## Features

- Customizable industry, market capitalization and valuation filters.
- Weighted financial risk rankings and individual company research.
- Historical profitability and cash-flow charts and comparisons of up to five tickers.
- Searchable healthcare company directory.
- Advanced valuation, profitability, liquidity, leverage and efficiency ratios.
- Multi-factor screening with user-defined thresholds.
- Altman Z'' financial distress screening and modified fundamental strength scoring.
- Historical benchmark comparisons, return distributions, rank correlations and outlier sensitivity analysis.
- Industry summaries, data coverage reports and downloadable CSV results.

## Quantitative methodology

### Composite risk score

| Component | Default weight | Inputs |
|---|---:|---|
| Relative valuation | 40% | Positive P/E, P/B and EV/EBITDA multiples |
| Earnings quality | 35% | Accruals and negative free cash flow flag |
| Financial vulnerability | 25% | Asset growth, debt/assets, inverse ROA and net loss flag |

Continuous inputs are ranked within industry peer groups with at least five valid observations. Component averages require minimum available inputs; the composite requires every positively weighted component. Weights are normalized by their sum. Higher scores indicate more relative warning signs, not a probability of loss.

### Advanced financial indicators

| Indicator | Calculation |
|---|---|
| Accruals | (Net income − operating cash flow) / average assets |
| ROA | Net income / average assets |
| Earnings yield | Net income / market capitalization |
| Enterprise yield | Operating income / approximate enterprise value |
| Free cash flow yield | Free cash flow / approximate enterprise value |
| Gross profitability | Gross profit / total assets |
| Debt to assets | Total debt / total assets |
| Asset growth | Ending assets / prior-year assets − 1 |
| ROC proxy | EBIT / (debt + equity − cash) |

Approximate enterprise value is market capitalization plus debt minus cash. Additional indicators include opening-asset ROA, cash-flow ratios, margins, liquidity, asset turnover and ROC volatility. Missing inputs and unsuitable denominators are excluded rather than treated as zero.

### Financial distress and fundamental strength

The non-manufacturing Altman Z'' model is calculated as:

`Z'' = 6.56(WC/TA) + 3.26(RE/TA) + 6.72(EBIT/TA) + 1.05(BE/TL)`

WC is working capital, TA total assets, RE retained earnings, BE book equity and TL total liabilities. Scores below 1.1 fall in the conventional distress zone, 1.1–2.6 in the grey zone and above 2.6 in the conventional safe zone. These labels do not establish actual bankruptcy probabilities or safety.

The modified eight-point fundamental score is inspired by Piotroski's F-score. It evaluates positive ROA, positive operating cash flow, improving ROA, cash flow exceeding earnings, declining total-debt ratio, improving liquidity, improving gross margin and improving asset turnover. Equity issuance is omitted and total debt substitutes for long-term debt. It is therefore not the original nine-point F-score. Complete scores require all eight signals. Both models are supplemental and do not change the composite score.

## Historical backtesting

Historical accounting risk scores use accruals, asset growth, debt/assets, ROA, free cash flow and net income. Subsequent returns are evaluated over 3, 6 and 12 months against XLV and SPY, using an estimated 120-day financial reporting delay. The historical score does not replicate the full current valuation-weighted composite.

The dashboard reports group means and medians, benchmark outperformance rates, quartiles, dispersion, Spearman rank correlation and sensitivity to extreme realized returns.

### Illustrative six-month results

For the displayed XLV comparison, the lower-risk median return was 12.35%, versus 10.11% for the high-risk group, a difference of 2.24 percentage points. The Spearman correlation was approximately 0.027, indicating little monotonic association with benchmark-relative returns.

| Sample | Observations | Mean return | Median return |
|---|---:|---:|---:|
| Full | 920 | 30.91% | 14.25% |
| Trim 1% from each tail | 900 | 25.83% | 14.25% |
| Trim 5% from each tail | 828 | 21.12% | 14.25% |

The falling mean and unchanged median illustrate sensitivity to extreme observations. These exploratory results do not establish predictive effectiveness. Trimming realized returns is a retrospective diagnostic, not a trading rule.

## Data sources and limitations

Market snapshots and annual financial statements come from Yahoo Finance via yfinance. SEC information supported initial ticker discovery, not independent validation of all financial fields. The application uses stored CSV datasets rather than guaranteed live prices.

- Financial statement and market snapshot dates may differ; currency alignment and industry classifications are not independently verified.
- Missing data, restatements and reconstructed revenue can affect coverage and comparability.
- Small peer groups and pre-revenue biotechnology firms present special valuation challenges.
- Backtesting may contain survivorship and selection bias, estimated reporting dates and repeated or overlapping observations.
- Transaction costs, borrowing costs and currency adjustments are not modeled.
- Newly added tickers and supplemental distress models have not been independently backtested.

## Getting started

Open the live application above. Use the sidebar to select industries and scoring weights, then explore the research sections and adjust their controls. CSV downloads allow further analysis outside the application.

To run locally, clone the repository, install the dependencies in `requirements.txt`, retain the bundled CSV files beside `app.py`, and run:

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Technology

Python · Streamlit · pandas · NumPy · Altair · yfinance · GitHub

## Academic context

Developed for quantitative financial research coursework. Conceptual references include Gray and Carlisle's *Quantitative Value* (2012), Altman's financial distress research and Piotroski's fundamental analysis research (2000).

**Disclaimer:** MediValue is an educational research tool. Its scores are not investment recommendations, and historical results do not guarantee future performance.
