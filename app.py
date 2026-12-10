import streamlit as st
import pandas as pd
import numpy as np
from pathlib import Path

st.set_page_config(page_title='MediValue | Healthcare Screener', page_icon='🩺', layout='wide')
BASE=Path(__file__).resolve().parent

@st.cache_data
def load():
    market=pd.read_csv(BASE/'medivalue_market_data.csv')
    latest=pd.read_csv(BASE/'medivalue_latest_financials.csv')
    history=pd.read_csv(BASE/'medivalue_financial_ratios.csv')
    latest['Fiscal_End']=pd.to_datetime(latest['Fiscal_End'],errors='coerce')
    history['Fiscal_End']=pd.to_datetime(history['Fiscal_End'],errors='coerce')
    merged=market.merge(latest,on='Ticker',how='left',suffixes=('_Market',''))
    for c in ['Accruals','Asset_Growth','Debt_to_Assets','ROA','Free_Cash_Flow','PE_Ratio','Price_to_Book','EV_to_EBITDA','Market_Cap']:
        merged[c]=pd.to_numeric(merged[c],errors='coerce')
    return merged,history

df,hist=load()
st.title('🩺 MediValue')
st.markdown("""
### Welcome to MediValue!

MediValue is an interactive stock screening tool that helps users explore healthcare companies and identify potential financial warning signs. It analyzes financial performance, valuation ratios, and industry comparisons to generate SELL-risk scores.

**How to use MediValue:** Start by using the sidebar to filter industries and adjust the importance of different financial factors. Explore the rankings, investigate individual companies, and compare up to five stocks side by side. Historical financial data and charts provide additional insight into company performance over time.
""")
st.info(
    "MediValue is a research screening tool, not investment advice. "
    "SELL-risk scores identify companies for further investigation, "
    "not automatic recommendations to sell. Financial data may be "
    "incomplete or outdated."
)
st.sidebar.header('Screening controls')
industries=sorted(df['Industry'].dropna().unique().tolist())
selected=st.sidebar.multiselect('Industries',industries,default=industries)
min_cap=st.sidebar.number_input('Minimum market capitalization ($ millions)',min_value=0,value=0,step=100)
require_valuation=st.sidebar.checkbox('Require valid positive valuation multiple',value=False)
st.sidebar.subheader('Scoring weights')
w_valuation=st.sidebar.slider('Relative valuation',0,100,40,5)
w_quality=st.sidebar.slider('Earnings quality',0,100,35,5)
w_risk=st.sidebar.slider('Financial vulnerability',0,100,25,5)
if w_valuation+w_quality+w_risk==0:
    st.error('Select at least one positive weight.');st.stop()

# Within-industry percentile scores; higher values indicate higher cost or greater concern.
# For valuation, negative/nonpositive multiples are excluded, not treated as cheap.
# At least five valid peer observations required for an industry metric.
def within_peer_percentile(frame, column, higher_is_worse=True):
    s=pd.to_numeric(frame[column],errors='coerce')
    valid=s.notna() & np.isfinite(s)
    out=pd.Series(np.nan,index=frame.index,dtype=float)
    for _,indices in frame[valid].groupby('Industry').groups.items():
        v=s.loc[indices]
        if len(v)<5: continue
        ranks=v.rank(pct=True,ascending=higher_is_worse)
        # ascending=True: high raw values -> high percentile; ascending=False: low -> high
        out.loc[indices]=ranks*100
    return out

for metric in ['PE_Ratio','Price_to_Book','EV_to_EBITDA']:
    df[metric+'_valid']=df[metric].where(df[metric]>0)
for metric in ['PE_Ratio_valid','Price_to_Book_valid','EV_to_EBITDA_valid','Accruals','Asset_Growth','Debt_to_Assets']:
    df[metric+'_pct']=within_peer_percentile(df,metric,True)
df['ROA_pct']=within_peer_percentile(df,'ROA',False)
# Loss and negative cash-flow flags apply only if underlying values are observed.
df['Loss_Flag']=np.where(df['Net_Income'].notna(),np.where(df['Net_Income']<0,100.,0.),np.nan)
df['FCF_Flag']=np.where(df['Free_Cash_Flow'].notna(),np.where(df['Free_Cash_Flow']<0,100.,0.),np.nan)

def avg_with_min(frame,cols,min_count):
    vals=frame[cols]
    result=vals.mean(axis=1,skipna=True)
    return result.where(vals.notna().sum(axis=1)>=min_count)

df['Valuation_Score']=avg_with_min(df,['PE_Ratio_valid_pct','Price_to_Book_valid_pct','EV_to_EBITDA_valid_pct'],1)
df['Quality_Score']=avg_with_min(df,['Accruals_pct','FCF_Flag'],1)
df['Vulnerability_Score']=avg_with_min(df,['Asset_Growth_pct','Debt_to_Assets_pct','ROA_pct','Loss_Flag'],2)

components={'Valuation_Score':w_valuation,'Quality_Score':w_quality,'Vulnerability_Score':w_risk}
active={k:w for k,w in components.items() if w>0}
# Require ALL selected components; never silently redistribute missing component weights.
df['Eligible']=df[list(active)].notna().all(axis=1)
df['SELL_Risk_Score']=np.nan
if active:
    df.loc[df['Eligible'],'SELL_Risk_Score']=sum(df.loc[df['Eligible'],k]*w for k,w in active.items())/sum(active.values())

view=df[df['Industry'].isin(selected)&(df['Market_Cap']>=min_cap*1e6)].copy()
if require_valuation:
    view=view[view['Valuation_Score'].notna()]

c1,c2,c3,c4=st.columns(4)
c1.metric('Companies in universe',len(df))
c2.metric('Matching filters',len(view))
c3.metric('Fully scorable',int(view['Eligible'].sum()))
c4.metric('Historical records',len(hist))

st.subheader('Potential SELL-risk candidates')
st.caption('Higher scores mean more expensive relative valuation and/or greater financial vulnerability under the selected weights. Percentiles compare companies within Yahoo Finance industry classifications; groups need ≥5 valid peers per metric.')
scored=view[view['Eligible']].sort_values('SELL_Risk_Score',ascending=False)
cols=['Ticker','Company','Industry','Fiscal_End','SELL_Risk_Score','Valuation_Score','Quality_Score','Vulnerability_Score','PE_Ratio','Price_to_Book','EV_to_EBITDA','Accruals','ROA','Debt_to_Assets']

# Improve the appearance of the rankings table
table_display = scored[cols].copy()

table_display = table_display.rename(columns={
    "SELL_Risk_Score": "SELL Risk Score",
    "Valuation_Score": "Valuation Score",
    "Quality_Score": "Earnings Quality Score",
    "Vulnerability_Score": "Financial Vulnerability Score",
    "PE_Ratio": "P/E Ratio",
    "Price_to_Book": "Price to Book",
    "EV_to_EBITDA": "EV/EBITDA",
    "Debt_to_Assets": "Debt to Assets"
})


formats = {
    "SELL Risk Score": "{:.1f}",
    "Valuation Score": "{:.1f}",
    "Earnings Quality Score": "{:.1f}",
    "Financial Vulnerability Score": "{:.1f}",
    "P/E Ratio": "{:.2f}",
    "Price to Book": "{:.2f}",
    "EV/EBITDA": "{:.2f}",
    "Accruals": "{:.2%}",
    "ROA": "{:.2%}",
    "Debt to Assets": "{:.2%}"
}

formats = {
    col: fmt for col, fmt in formats.items()
    if col in table_display.columns
}
table_display["Fiscal_End"] = pd.to_datetime(table_display["Fiscal_End"], errors="coerce").dt.strftime("%Y-%m-%d")
table_display = table_display.replace("None", pd.NA)
st.dataframe(
    table_display.style.format(formats, na_rep="N/A"),
    use_container_width=True,
    hide_index=True
)


st.download_button('Download filtered rankings',data=scored[cols].to_csv(index=False).encode(),file_name='medivalue_rankings.csv',mime='text/csv')

st.subheader('Investigate a company')
options=sorted(view['Ticker'].dropna().tolist())
if options:
    ticker=st.selectbox('Company ticker',options,index=0)
    item=view[view['Ticker']==ticker].iloc[0]
    
   
    risk_score = item['SELL_Risk_Score']

    if pd.notna(risk_score):
        if risk_score >= 75:
            risk_label = "HIGH RISK"
            risk_title = "Elevated SELL Risk"
            risk_description = "Further investigation recommended."
            color = "#C94E0C"
            background = "#FFF3EA"
            border = "#FFD4B8"
        elif risk_score >= 40:
            risk_label = "MODERATE"
            risk_title = "Moderate SELL Risk"
            risk_description = "Mixed financial indicators."
            color = "#A66A00"
            background = "#FFF8E5"
            border = "#F4DEA4"
        else:
            risk_label = "LOWER RISK"
            risk_title = "Lower Relative SELL Risk"
            risk_description = "Fewer warning signals detected."
            color = "#087F83"
            background = "#EAF8F7"
            border = "#B5E2DF"
    else:
            risk_label = "NO SCORE"
            risk_title = "Insufficient Data"
            risk_description = "Risk score unavailable."
            color = "#64748B"
            background = "#F1F5F9"
            border = "#CBD5E1"

    st.markdown(
    f"""
    <div style="display:flex;align-items:center;gap:18px;
                background:{background};border:1px solid {border};
                border-radius:18px;padding:16px 20px;margin:16px 0;">
        <div style="border-radius:999px;background:{border};
                    color:{color};font-weight:800;text-align:center;
                    padding:17px 12px;min-width:92px;">
            {risk_label}
        </div>
        <div>
            <div style="font-size:21px;font-weight:700;color:{color};">
                {risk_title}
            </div>
            <div style="color:#475569;font-size:15px;">
                {risk_description}
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True
    )
 
    st.markdown(f"**{item['Company']} ({ticker})** · {item['Industry']}")
    a,b,c,d=st.columns(4)
    a.metric('Combined SELL-risk score', f"{item['SELL_Risk_Score']:.1f}/100" if pd.notna(item['SELL_Risk_Score']) else 'Insufficient data')
    b.metric('Relative valuation', f"{item['Valuation_Score']:.1f}" if pd.notna(item['Valuation_Score']) else 'N/A')
    c.metric('Earnings quality risk', f"{item['Quality_Score']:.1f}" if pd.notna(item['Quality_Score']) else 'N/A')
    d.metric('Financial vulnerability', f"{item['Vulnerability_Score']:.1f}" if pd.notna(item['Vulnerability_Score']) else 'N/A')

    st.info(
            "How to interpret these scores: Higher scores indicate "
            "greater potential SELL risk, not a confirmed SELL recommendation. "
            "Relative Valuation measures how expensive a company appears "
            "compared with industry peers. Earnings Quality examines how "
            "well reported profits are supported by cash flow. Financial "
            "Vulnerability considers financial weaknesses such as debt "
            "and losses. Review the underlying financial data before "
            "drawing conclusions."
        )
    reasons=[]
    if pd.notna(item['Valuation_Score']) and item['Valuation_Score']>=75: reasons.append('High positive valuation multiples relative to industry peers')
    if pd.notna(item['Accruals']) and item['Accruals']>0: reasons.append('Net income exceeds operating cash flow relative to average assets')
    if pd.notna(item['Free_Cash_Flow']) and item['Free_Cash_Flow']<0: reasons.append('Negative free cash flow in the latest fiscal period')
    if pd.notna(item['Net_Income']) and item['Net_Income']<0: reasons.append('Reported net loss')
    if pd.notna(item['Debt_to_Assets']) and item['Debt_to_Assets']>.5: reasons.append('Debt exceeds half of reported assets')
    if reasons:
        st.markdown('**Signals to investigate:** '+ '; '.join(reasons)+'.')
    else:
        st.markdown('No predefined warning flags detected; review the underlying financial statements and peer context.')
        # Evidence-based short-candidate assessment
    if pd.notna(risk_score):
        if risk_score >= 75:
            st.warning(
                f"**Investment thesis — Potential SHORT candidate:** "
                f"{item['Company']} has a SELL-risk score of {risk_score:.1f}/100. "
                f"The model identifies elevated relative valuation, earnings-quality "
                f"and/or financial vulnerability concerns. "
                f"Key evidence: {('; '.join(reasons)) if reasons else 'elevated composite risk indicators'}. "
                f"This supports further short-side research, not an automatic trade."
            )
        elif risk_score >= 40:
            st.info(
                f"**Investment thesis — WATCHLIST:** "
                f"{item['Company']} scores {risk_score:.1f}/100, indicating "
                f"mixed valuation and financial-risk signals. "
                f"Further research is needed before forming a short thesis."
            )
        else:
            st.success(
                f"**Investment thesis — Lower relative short priority:** "
                f"{item['Company']} scores {risk_score:.1f}/100. "
                f"The model currently identifies fewer relative warning signals."
            )
    else:
        st.info(
            "**Investment thesis — Insufficient data:** "
            "The available financial information does not support a complete assessment."
        )
    h=hist[hist['Ticker']==ticker].sort_values('Fiscal_End').copy()
    if not h.empty:
        st.markdown('**Historical profitability and cash flow**')
        h=h.set_index('Fiscal_End')
        st.line_chart(h[['Net_Income','Operating_Cash_Flow','Free_Cash_Flow']].apply(pd.to_numeric,errors='coerce'))
        st.markdown('**Annual balance sheet and income statement**')

        historical_display = h.reset_index()[[
            'Fiscal_End', 'Revenue', 'Total_Assets', 'Total_Debt',
            'Net_Income', 'Operating_Cash_Flow', 'Accruals',
            'ROA', 'Asset_Growth'
        ]].copy()
        historical_display = historical_display.replace("None", pd.NA)
        historical_display = historical_display.dropna(
            subset=[
                "Revenue", "Total_Assets", "Total_Debt",
                "Net_Income", "Operating_Cash_Flow",
                "Accruals", "ROA", "Asset_Growth"
            ],
            how="all"
        )
        historical_display['Fiscal_End'] = pd.to_datetime(
            historical_display['Fiscal_End'], errors='coerce'
        ).dt.strftime('%Y-%m-%d')

        historical_display = historical_display.rename(columns={
            'Fiscal_End': 'Fiscal Year End',
            'Total_Assets': 'Total Assets',
            'Total_Debt': 'Total Debt',
            'Net_Income': 'Net Income',
            'Operating_Cash_Flow': 'Operating Cash Flow',
            'Asset_Growth': 'Asset Growth'
        })
        historical_display = historical_display.replace({None: pd.NA, "None": pd.NA})
        st.dataframe(
            historical_display.style.format({
                'Revenue': '{:,.0f}',
                'Total Assets': '{:,.0f}',
                'Total Debt': '{:,.0f}',
                'Net Income': '{:,.0f}',
                'Operating Cash Flow': '{:,.0f}',
                'Accruals': '{:.2%}',
                'ROA': '{:.2%}',
                'Asset Growth': '{:.2%}'
            }, na_rep='N/A'),
            use_container_width=True,
            hide_index=True
        )

st.subheader("Compare companies")

st.caption(
    "Compare up to five healthcare stocks and rank them "
    "using your preferred financial indicator."
)

comparisons = st.multiselect(
    "Select up to 5 tickers",
    options,
    max_selections=5
)

rank_by = st.selectbox(
    "Rank companies by",
    [
        "SELL Risk Score",
        "P/E Ratio",
        "Price to Book",
        "EV/EBITDA",
        "ROA",
        "Debt to Assets",
        "Accruals",
        "Free Cash Flow"
    ]
)

rank_order = st.radio(
    "Ranking order",
    ["Highest first", "Lowest first"],
    horizontal=True
)

st.info(
    f"Ranking by **{rank_by}** — **{rank_order.lower()}**. "
    "Missing values appear last. Higher values do not "
    "always indicate better investments."
)
if comparisons:
    
    comparison_display = view[view['Ticker'].isin(comparisons)][['Ticker', 'Industry', 'SELL_Risk_Score', 'PE_Ratio', 'Price_to_Book', 'EV_to_EBITDA', 'Accruals', 'ROA', 'Debt_to_Assets', 'Free_Cash_Flow']].copy()
    comparison_display = comparison_display.replace(
        ["None", "nan", "NaN", ""], float("nan")
    )
    comparison_display = comparison_display.rename(columns={
        'SELL_Risk_Score': 'SELL Risk Score',
        'PE_Ratio': 'P/E Ratio',
        'Price_to_Book': 'Price to Book',
        'EV_to_EBITDA': 'EV/EBITDA',
        'Debt_to_Assets': 'Debt to Assets',
        'Free_Cash_Flow': 'Free Cash Flow'
    })
    comparison_display[rank_by] = pd.to_numeric(
        comparison_display[rank_by],
        errors="coerce"
    )

    comparison_display = comparison_display.sort_values(
        by=rank_by,
        ascending=(rank_order == "Lowest first"),
        na_position="last"
    )
    st.dataframe(
        comparison_display.style.format({
            'SELL Risk Score': '{:.1f}',
            'P/E Ratio': '{:.2f}',
            'Price to Book': '{:.2f}',
            'EV/EBITDA': '{:.2f}',
            'Accruals': '{:.2%}',
            'ROA': '{:.2%}',
            'Debt to Assets': '{:.2%}',
            'Free Cash Flow': '{:,.0f}'
        }, na_rep='N/A'),
        use_container_width=True,
        hide_index=True
    )

with st.expander('Methodology, assumptions and limitations',expanded=False):
    st.markdown('''
**Connection to Quantitative Value:** MediValue is inspired by Gray and Carlisle's *Quantitative Value* approach, which emphasizes systematic, rules-based financial analysis to reduce behavioural bias in investment decisions. The screener combines relative valuation measures with earnings-quality and financial-vulnerability indicators to identify healthcare companies that warrant further investigation. Unlike the book's broader stock-selection framework, MediValue is designed specifically to screen for potential SELL-risk candidates rather than identify undervalued stocks to purchase. Its composite scores are original screening indicators, not the book's proprietary formulas or validated predictions of future stock performance.

**Sources:** Yahoo Finance via yfinance, using downloaded market snapshot and annual financial statement data. The data files are bundled with this app. The SEC was used for initial ticker discovery, not for validating every Yahoo accounting field.

**Financial ratios:** Accruals = (net income − operating cash flow) / average assets; ROA = net income / average assets; asset growth = assets / prior-year assets − 1; debt-to-assets = total debt / total assets; free cash flow = operating cash flow − absolute capital expenditures. Annual changes require fiscal dates roughly 330–400 days apart.

**Score:** For each metric, rank valid observations within the Yahoo industry peer group (at least five peers). Higher positive P/E, P/B and EV/EBITDA mean more expensive valuation. Negative or zero multiples are excluded from valuation scoring rather than interpreted as bargains. Quality combines accruals and negative-FCF flag. Vulnerability combines asset growth, debt/assets, inverse ROA, and loss flag. Component scores are averages of available signals, subject to minimum counts. The weighted composite uses the three sidebar weights and is only computed when every positively weighted component is available. Scores are relative screens, not calibrated probabilities of stock decline.

**Cautions:** Some companies have no meaningful P/E, no revenue, negative equity, or missing historical statements. Summary market fields and annual statement dates may not align; Yahoo Finance may restate or revise data. Subsector peers vary in business model, especially pre-revenue biotechnology. Industry percentile comparisons can be unstable for small groups. Stock valuation is not proof of overpricing, and SELL-risk flags are not investment recommendations. Before any real investment decision, verify filings, fiscal dates, share classes, and current market prices.
''')
    st.write('Market-data fields present:', ', '.join(pd.read_csv(BASE/'medivalue_market_data.csv',nrows=0).columns))



# ==========================================
# MEDIVALUE - EXPANDED COMPANY EXPLORER
# ==========================================

from pathlib import Path

st.divider()
st.header("Healthcare Company Explorer")

database_path = Path(__file__).parent / "MediValue_Expanded_Company_Database.csv"

if database_path.exists():

    companies = pd.read_csv(database_path)

    companies.columns = companies.columns.str.strip()

    companies = companies.dropna(subset=["Ticker"])
    companies = companies.drop_duplicates(subset=["Ticker"])

    col1, col2, col3 = st.columns(3)

    col1.metric("Companies", len(companies))
    col2.metric("United States", (companies["Region"] == "US").sum())
    col3.metric("Canada", (companies["Region"] == "CA").sum())

    search = st.text_input(
        "Search company name or ticker",
        key="expanded_company_search"
    )

    filtered = companies.copy()

    if search:
        matches = (
            filtered["Company"].fillna("").str.contains(
                search, case=False, regex=False
            )
            | filtered["Ticker"].fillna("").str.contains(
                search, case=False, regex=False
            )
        )
        filtered = filtered[matches]

    regions = sorted(companies["Region"].dropna().unique())

    selected_regions = st.multiselect(
        "Country",
        options=regions,
        default=regions,
        key="expanded_company_region"
    )

    filtered = filtered[
        filtered["Region"].isin(selected_regions)
    ]

    st.write(f"Found {len(filtered)} matching companies.")

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download search results",
        filtered.to_csv(index=False).encode("utf-8"),
        "MediValue_Search_Results.csv",
        "text/csv"
    )

else:
    st.error(f"Database not found: {database_path}")



# ==========================================
# MEDIVALUE - HISTORICAL BACKTESTING
# ==========================================

st.divider()
st.header("Historical Backtesting & Model Validation")

st.caption(
    "Explore the relationship between historical "
    "financial risk scores and subsequent stock returns."
)

backtest_path = BASE / "medivalue_expanded_backtest.csv"

if backtest_path.exists():

    bt = pd.read_csv(backtest_path)

    st.subheader("Backtesting Controls")

    holding_period = st.radio(
        "Select holding period",
        [3, 6, 12],
        index=1,
        horizontal=True,
        format_func=lambda x: f"{x} months",
        key="bt_holding_period"
    )

    benchmark = st.selectbox(
        "Select benchmark",
        ["XLV", "SPY"],
        key="bt_benchmark"
    )

    bt_view = bt[
        bt["Holding_Period"] == holding_period
    ].copy()

    benchmark_col = f"{benchmark}_Return"
    excess_col = f"Excess_Return_{benchmark}"

    a, b, c, d = st.columns(4)

    a.metric(
        "Companies Tested",
        bt_view["Ticker"].nunique()
    )

    b.metric(
        "Historical Observations",
        len(bt_view)
    )

    c.metric(
        "Average Return",
        f"{bt_view['Future_Return'].mean():.2%}"
    )

    d.metric(
        "Median Return",
        f"{bt_view['Future_Return'].median():.2%}"
    )

    st.subheader("Historical Performance by Risk Group")

    risk_summary = bt_view.groupby(
        "Risk_Group"
    ).agg(
        Observations=("Ticker", "count"),
        Companies=("Ticker", "nunique"),
        Average_Return=("Future_Return", "mean"),
        Median_Return=("Future_Return", "median"),
        Benchmark_Return=(benchmark_col, "mean"),
        Excess_Return=(excess_col, "mean"),
        Return_Dispersion=("Future_Return", "std")
    )

    risk_summary = risk_summary.reindex(
        ["Lower Risk", "Moderate Risk", "High Risk"]
    )

    chart_data = risk_summary[
        [
            "Average_Return",
            "Median_Return",
            "Benchmark_Return"
        ]
    ].mul(100)

    chart_data.columns = [
        "Average Return (%)",
        "Median Return (%)",
        f"{benchmark} Return (%)"
    ]

    st.bar_chart(chart_data)

    st.dataframe(
        risk_summary.style.format({
            "Observations": "{:.0f}",
            "Companies": "{:.0f}",
            "Average_Return": "{:.2%}",
            "Median_Return": "{:.2%}",
            "Benchmark_Return": "{:.2%}",
            "Excess_Return": "{:.2%}",
            "Return_Dispersion": "{:.2%}"
        }, na_rep="N/A"),
        use_container_width=True
    )

    st.subheader("Predictive Relationship")

    correlation = bt_view[
        ["Risk_Score", excess_col]
    ].corr(method="spearman").iloc[0, 1]

    st.metric(
        "Spearman Rank Correlation",
        f"{correlation:.3f}"
    )

    st.scatter_chart(
        bt_view,
        x="Risk_Score",
        y=excess_col,
        color="Risk_Group"
    )

    if pd.isna(correlation):
        st.info(
            "Insufficient data to calculate correlation."
        )
    elif correlation < -0.1:
        st.info(
            "Higher historical risk scores were "
            "associated with weaker relative returns. "
            "Further validation is required."
        )
    elif correlation > 0.1:
        st.warning(
            "Higher historical risk scores were "
            "associated with stronger relative returns, "
            "contrary to the intended hypothesis."
        )
    else:
        st.info(
            "The historical results show little "
            "association between risk scores "
            "and subsequent relative returns."
        )

    st.subheader("Historical Company Research")

    bt_ticker = st.selectbox(
        "Explore historical company results",
        sorted(bt_view["Ticker"].dropna().unique()),
        key="bt_company"
    )

    company_results = bt_view[
        bt_view["Ticker"] == bt_ticker
    ]

    st.dataframe(
        company_results,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Extreme Return Observations")

    st.caption(
        "Unusually large returns may influence averages "
        "and require independent verification."
    )

    st.dataframe(
        bt_view.nlargest(10, "Future_Return")[
            [
                "Ticker",
                "Formation_Date",
                "Risk_Group",
                "Risk_Score",
                "Future_Return"
            ]
        ].style.format({
            "Risk_Score": "{:.2f}",
            "Future_Return": "{:.2%}"
        }),
        use_container_width=True,
        hide_index=True
    )

    with st.expander("Backtesting Methodology and Limitations"):

        st.markdown("""
        **Methodology**

        Historical financial risk scores are calculated
        using accruals, asset growth, debt-to-assets,
        return on assets, free cash flow and net income.

        Subsequent returns are evaluated over three,
        six and twelve months against XLV and SPY.

        **Limitations**

        - Historical reporting dates are estimated
          using a 120-day reporting delay.
        - Historical scores do not reproduce the
          complete current MediValue valuation model.
        - Survivorship and selection bias may exist.
        - Extreme returns can distort averages.
        - Repeated observations are not independent.
        - Canadian currency differences are not adjusted.
        - Benchmarks represent US markets.
        - Historical statements may contain restatements.
        - Results are exploratory and do not establish
          predictive accuracy.

        This dashboard is intended for educational
        financial research, not investment advice.
        """)

    st.download_button(
        "Download Historical Backtesting Results",
        bt_view.to_csv(index=False).encode("utf-8"),
        "MediValue_Backtesting_Results.csv",
        "text/csv",
        key="bt_download"
    )

else:
    st.info(
        "Historical backtesting data is not available."
    )

# ==========================================
# MEDIVALUE - PROFESSIONAL WEBSITE STYLING
# ==========================================

st.markdown("""
<style>

.stApp {
    background-color: #F5F7FA;
    color: #172B4D;
}

[data-testid="stSidebar"] {
    background-color: #10243D;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label {
    color: #FFFFFF;
}

[data-testid="stMetric"] {
    background-color: #FFFFFF;
    border: 1px solid #DCE3EC;
    padding: 20px;
    border-radius: 12px;
    box-shadow: 0 3px 10px rgba(0,0,0,0.04);
}

[data-testid="stMetricValue"] {
    color: #17365D;
    font-weight: 700;
}

h1, h2, h3 {
    color: #17365D;
    font-weight: 700;
    letter-spacing: -0.5px;
}

[data-testid="stDataFrame"] {
    border: 1px solid #DCE3EC;
    border-radius: 10px;
}

.stDownloadButton button,
.stButton button {
    background-color: #17365D;
    color: white;
    border: none;
    border-radius: 8px;
    font-weight: 600;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}

</style>
""", unsafe_allow_html=True)

# ==========================================
# MEDIVALUE - RESEARCH PLATFORM OVERVIEW
# ==========================================

st.sidebar.divider()
st.sidebar.header("Platform Overview")

st.sidebar.metric(
    "Financial Screening Universe",
    df["Ticker"].nunique()
)

st.sidebar.metric(
    "Historical Financial Records",
    len(hist)
)

directory_file = BASE / "MediValue_Expanded_Company_Database.csv"

if directory_file.exists():
    directory_data = pd.read_csv(directory_file)

    st.sidebar.metric(
        "Company Directory",
        directory_data["Ticker"].nunique()
    )

backtest_file = BASE / "medivalue_expanded_backtest.csv"

if backtest_file.exists():
    backtest_data = pd.read_csv(backtest_file)

    st.sidebar.metric(
        "Backtested Companies",
        backtest_data["Ticker"].nunique()
    )

    st.sidebar.metric(
        "Backtesting Observations",
        len(backtest_data)
    )

st.sidebar.divider()

st.sidebar.caption(
    "MediValue | Quantitative Healthcare Equity Research"
)

st.sidebar.caption(
    "Designed for educational financial research."
)

# ==========================================
# MEDIVALUE - DATA QUALITY DASHBOARD
# ==========================================

st.divider()
st.header("Financial Data Quality")

st.caption(
    "Evaluate the completeness and coverage "
    "of MediValue's financial datasets."
)

quality_metrics = [
    "PE_Ratio",
    "Price_to_Book",
    "EV_to_EBITDA",
    "Accruals",
    "ROA",
    "Debt_to_Assets",
    "Free_Cash_Flow",
    "Market_Cap",
    "Net_Income",
    "Asset_Growth"
]

quality_results = []

for metric in quality_metrics:

    if metric in df.columns:

        valid = df[metric].notna().sum()

        quality_results.append({
            "Financial Metric": metric.replace("_", " "),
            "Available Records": valid,
            "Missing Records": len(df) - valid,
            "Coverage (%)": valid / len(df) * 100
        })

quality_table = pd.DataFrame(quality_results)

if not quality_table.empty:

    q1, q2, q3 = st.columns(3)

    q1.metric(
        "Average Data Coverage",
        f"{quality_table['Coverage (%)'].mean():.1f}%"
    )

    q2.metric(
        "Financial Metrics Tracked",
        len(quality_table)
    )

    q3.metric(
        "Fully Scorable Companies",
        int(df["Eligible"].sum())
    )

    
    import altair as alt

    coverage_chart = alt.Chart(quality_table).mark_bar(
        cornerRadiusEnd=5,
        size=18
    ).encode(
        x=alt.X(
            "Coverage (%):Q",
            title="Data Coverage (%)",
            scale=alt.Scale(domain=[0, 100])
        ),
        y=alt.Y(
            "Financial Metric:N",
            sort="-x",
            title=None
        ),
        color=alt.condition(
            alt.datum["Coverage (%)"] < 50,
            alt.value("#B99455"),
            alt.value("#284B70")
        ),
        tooltip=[
            "Financial Metric",
            alt.Tooltip("Coverage (%):Q", format=".1f"),
            "Available Records",
            "Missing Records"
        ]
    ).properties(
        height=320
    ).configure_view(
        stroke=None
    ).configure_axis(
        labelFontSize=12,
        titleFontSize=12,
        gridColor="#E9EDF3",
        domain=False
    )

    st.altair_chart(
        coverage_chart,
        use_container_width=True
    )


    st.dataframe(
        quality_table.style.format({
            "Coverage (%)": "{:.1f}%"
        }),
        use_container_width=True,
        hide_index=True
    )

st.info(
    "Data coverage measures the availability of "
    "financial information, not its accuracy."
)

# ==========================================
# MEDIVALUE - HEALTHCARE INDUSTRY ANALYSIS
# ==========================================

st.divider()
st.header("Healthcare Industry Overview")

industry_summary = df.groupby("Industry").agg(
    Companies=("Ticker", "nunique"),
    Median_Risk_Score=("SELL_Risk_Score", "median"),
    Median_ROA=("ROA", "median"),
    Median_Debt_to_Assets=("Debt_to_Assets", "median"),
    Median_Market_Cap=("Market_Cap", "median")
).reset_index()

industry_summary = industry_summary.sort_values(
    "Companies",
    ascending=False
)

st.subheader("Company Distribution by Industry")

st.bar_chart(
    industry_summary.set_index("Industry")["Companies"]
)

st.subheader("Industry Financial Characteristics")

st.dataframe(
    industry_summary.style.format({
        "Median_Risk_Score": "{:.1f}",
        "Median_ROA": "{:.2%}",
        "Median_Debt_to_Assets": "{:.2%}",
        "Median_Market_Cap": "${:,.0f}"
    }, na_rep="N/A"),
    use_container_width=True,
    hide_index=True
)

st.caption(
    "Industry statistics reflect the current dataset "
    "and selected scoring weights."
)

# ==========================================
# MEDIVALUE - GLOBAL PREMIUM DESIGN
# ==========================================

import altair as alt
import inspect

# Professional colour palette
MV_NAVY = "#17365D"
MV_BLUE = "#7695B5"
MV_GOLD = "#B99455"
MV_GREY = "#A0AEC0"
MV_TEAL = "#527D80"

MV_PALETTE = [
    MV_NAVY,
    MV_BLUE,
    MV_GOLD,
    MV_GREY,
    MV_TEAL
]

# Global Altair chart theme
def medivalue_chart_theme():
    return {
        "config": {
            "background": "#FFFFFF",
            "font": "Arial",
            "view": {
                "stroke": None
            },
            "axis": {
                "labelColor": "#64748B",
                "titleColor": "#334155",
                "labelFontSize": 11,
                "titleFontSize": 12,
                "labelAngle": 0,
                "gridColor": "#E8EDF3",
                "gridOpacity": 0.8,
                "domain": False,
                "tickColor": "#CBD5E1"
            },
            "legend": {
                "labelFontSize": 11,
                "labelColor": "#475569",
                "titleColor": "#17365D",
                "orient": "bottom",
                "symbolSize": 80
            },
            "title": {
                "fontSize": 15,
                "color": "#17365D",
                "anchor": "start"
            },
            "range": {
                "category": MV_PALETTE
            },
            "bar": {
                "cornerRadiusEnd": 4
            },
            "line": {
                "strokeWidth": 2.5
            },
            "point": {
                "size": 35,
                "opacity": 0.55,
                "filled": True
            }
        }
    }

alt.themes.register(
    "medivalue_premium",
    medivalue_chart_theme
)

alt.themes.enable("medivalue_premium")


# ==========================================
# AUTOMATIC CHART STYLING
# ==========================================

# Preserve original Streamlit chart functions
if not hasattr(st, "_mv_original_bar_chart"):
    st._mv_original_bar_chart = st.bar_chart
    st._mv_original_line_chart = st.line_chart
    st._mv_original_scatter_chart = st.scatter_chart


def mv_chart_options(original, args, kwargs, options):

    signature = inspect.signature(original)
    supplied = signature.bind_partial(*args, **kwargs)

    for key, value in options.items():
        if key in signature.parameters:
            if key not in supplied.arguments:
                kwargs[key] = value

    return kwargs


# Redesigned bar charts
def mv_bar_chart(*args, **kwargs):

    data = args[0] if args else kwargs.get("data")

    # Special horizontal data coverage chart
    if (
        isinstance(data, pd.DataFrame)
        and "Coverage (%)" in data.columns
        and len(data.columns) == 1
    ):

        coverage = data.reset_index()
        category = coverage.columns[0]

        chart = alt.Chart(coverage).mark_bar(
            size=17,
            cornerRadiusEnd=4
        ).encode(
            x=alt.X(
                "Coverage (%):Q",
                title="Data Coverage (%)",
                scale=alt.Scale(domain=[0, 100])
            ),
            y=alt.Y(
                field=category,
                type="nominal",
                sort="-x",
                title=None
            ),
            color=alt.condition(
                alt.datum["Coverage (%)"] < 50,
                alt.value(MV_GOLD),
                alt.value(MV_NAVY)
            ),
            tooltip=[
                alt.Tooltip(
                    field=category,
                    type="nominal"
                ),
                alt.Tooltip(
                    "Coverage (%):Q",
                    format=".1f"
                )
            ]
        ).properties(height=320)

        return st.altair_chart(
            chart,
            use_container_width=True,
            theme=None
        )

    kwargs = mv_chart_options(
        st._mv_original_bar_chart,
        args,
        kwargs,
        {
            "height": 300,
            "stack": False
        }
    )

    return st._mv_original_bar_chart(
        *args,
        **kwargs
    )


# Redesigned line charts
def mv_line_chart(*args, **kwargs):

    kwargs = mv_chart_options(
        st._mv_original_line_chart,
        args,
        kwargs,
        {"height": 300}
    )

    return st._mv_original_line_chart(
        *args,
        **kwargs
    )


# Redesigned scatter plots
def mv_scatter_chart(*args, **kwargs):

    kwargs = mv_chart_options(
        st._mv_original_scatter_chart,
        args,
        kwargs,
        {
            "height": 320,
            "size": 35
        }
    )

    return st._mv_original_scatter_chart(
        *args,
        **kwargs
    )


st.bar_chart = mv_bar_chart
st.line_chart = mv_line_chart
st.scatter_chart = mv_scatter_chart


# ==========================================
# GLOBAL WEBSITE APPEARANCE
# ==========================================

st.markdown("""
<style>

.stApp {
    background-color: #F5F7FA;
}

.block-container {
    max-width: 1300px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

h1 {
    color: #17365D !important;
    font-size: 2.2rem !important;
    letter-spacing: -1px;
}

h2 {
    color: #17365D !important;
    font-size: 1.5rem !important;
    font-weight: 650 !important;
}

h3 {
    color: #334155 !important;
    font-size: 1.1rem !important;
}

[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 16px 20px;
    box-shadow: none;
}

[data-testid="stMetricValue"] {
    color: #17365D;
    font-size: 1.9rem !important;
    font-weight: 650;
}

[data-testid="stMetricLabel"] {
    font-size: 0.85rem !important;
}

[data-testid="stVegaLiteChart"] {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 16px;
}

[data-testid="stDataFrame"] {
    border: 1px solid #E2E8F0;
    border-radius: 8px;
}

[data-testid="stAlert"] {
    border-radius: 8px;
}

hr {
    border-color: #E2E8F0;
}

</style>
""", unsafe_allow_html=True)

# ==========================================
# MEDIVALUE - PREMIUM CASH FLOW CHART
# ==========================================

import altair as alt
import pandas as pd

if not hasattr(st, "_mv_cashflow_original"):
    st._mv_cashflow_original = st.line_chart


def mv_premium_line_chart(*args, **kwargs):

    data = args[0] if args else kwargs.get("data")

    financial_columns = [
        "Free_Cash_Flow",
        "Net_Income",
        "Operating_Cash_Flow"
    ]

    if isinstance(data, pd.DataFrame):

        available = [
            col for col in financial_columns
            if col in data.columns
        ]

        if len(available) >= 2:

            chart_data = data[available].copy()
            chart_data = chart_data.reset_index()

            date_column = chart_data.columns[0]

            chart_data[date_column] = pd.to_datetime(
                chart_data[date_column],
                errors="coerce"
            )

            chart_data = chart_data.dropna(
                subset=[date_column]
            )

            if not chart_data.empty:

                chart_data["Fiscal Year"] = (
                    chart_data[date_column]
                    .dt.year.astype(str)
                )

                chart_data = chart_data.rename(
                    columns={
                        "Free_Cash_Flow": "Free cash flow",
                        "Net_Income": "Net income",
                        "Operating_Cash_Flow": "Operating cash flow"
                    }
                )

                chart_data = chart_data.melt(
                    id_vars=["Fiscal Year"],
                    value_vars=[
                        col.replace("_", " ").capitalize()
                        for col in available
                    ],
                    var_name="Financial Metric",
                    value_name="Amount"
                )

                chart_data["Amount"] = pd.to_numeric(
                    chart_data["Amount"],
                    errors="coerce"
                )

                chart = alt.Chart(chart_data).mark_line(
                    strokeWidth=2.5,
                    point=alt.OverlayMarkDef(
                        filled=True,
                        size=55
                    )
                ).encode(

                    x=alt.X(
                        "Fiscal Year:O",
                        title=None,
                        axis=alt.Axis(labelAngle=0)
                    ),

                    y=alt.Y(
                        "Amount:Q",
                        title="Financial amount",
                        axis=alt.Axis(format="~s")
                    ),

                    color=alt.Color(
                        "Financial Metric:N",
                        scale=alt.Scale(
                            domain=[
                                "Free cash flow",
                                "Net income",
                                "Operating cash flow"
                            ],
                            range=[
                                "#17365D",
                                "#7695B5",
                                "#B99455"
                            ]
                        ),
                        legend=alt.Legend(
                            title=None,
                            orient="bottom"
                        )
                    ),

                    tooltip=[
                        "Fiscal Year",
                        "Financial Metric",
                        alt.Tooltip(
                            "Amount:Q",
                            format=",.0f"
                        )
                    ]

                ).properties(
                    height=280
                ).configure_view(
                    stroke=None
                ).configure_axis(
                    gridColor="#E8EDF3",
                    labelColor="#64748B",
                    labelFontSize=12,
                    titleFontSize=12,
                    domain=False
                ).configure_legend(
                    labelFontSize=12
                )

                return st.altair_chart(
                    chart,
                    use_container_width=True,
                    theme=None
                )

    return st._mv_cashflow_original(
        *args,
        **kwargs
    )


st.line_chart = mv_premium_line_chart

# ==========================================
# MEDIVALUE - SIDEBAR TEXT COLOUR FIX
# ==========================================

st.markdown("""
<style>

/* Sidebar headings and subtitles */

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] h4,
[data-testid="stSidebar"] h5,
[data-testid="stSidebar"] h6 {
    color: #64748B !important;
    font-weight: 600 !important;
}

/* Sidebar control labels */

[data-testid="stSidebar"] label,
[data-testid="stSidebar"] label p,
[data-testid="stSidebar"] label span {
    color: #64748B !important;
}

/* Sidebar descriptions and captions */

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
    color: #64748B !important;
}

/* Sidebar metric labels */

[data-testid="stSidebar"] [data-testid="stMetricLabel"] {
    color: #64748B !important;
}

/* Maintain readable metric values */

[data-testid="stSidebar"] [data-testid="stMetricValue"] {
    color: #334155 !important;
}

</style>
""", unsafe_allow_html=True)

# MEDIVALUE - ICE GREY SIDEBAR HEADINGS

st.markdown("""
<style>

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] h4,
[data-testid="stSidebar"] h5,
[data-testid="stSidebar"] h6,
[data-testid="stSidebar"] h1 span,
[data-testid="stSidebar"] h2 span,
[data-testid="stSidebar"] h3 span {
    color: #E2E8F0 !important;
}

</style>
""", unsafe_allow_html=True)

# ==========================================
# MEDIVALUE - COMPLETE SIDEBAR REDESIGN
# ==========================================

st.markdown("""
<style>

/* Ice-grey sidebar background */

section[data-testid="stSidebar"],
section[data-testid="stSidebar"] > div,
[data-testid="stSidebarContent"] {
    background-color: #F8FAFC !important;
    color: #334155 !important;
}

/* Sidebar border */

section[data-testid="stSidebar"] {
    border-right: 1px solid #E2E8F0 !important;
}

/* Headings */

section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] h4,
section[data-testid="stSidebar"] h1 span,
section[data-testid="stSidebar"] h2 span,
section[data-testid="stSidebar"] h3 span {
    color: #334155 !important;
    font-weight: 600 !important;
}

/* Readable labels */

section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] label p,
section[data-testid="stSidebar"] span {
    color: #475569 !important;
}

/* Replace red industry selection tags */

section[data-testid="stSidebar"] [data-baseweb="tag"] {
    background-color: #E3EBED !important;
    border: 1px solid #D1DFE2 !important;
    border-radius: 5px !important;
}

section[data-testid="stSidebar"] [data-baseweb="tag"] span {
    color: #365F66 !important;
    font-weight: 500 !important;
}

section[data-testid="stSidebar"] [data-baseweb="tag"] svg {
    fill: #365F66 !important;
    color: #365F66 !important;
}

/* Input boxes */

section[data-testid="stSidebar"] [data-baseweb="select"] > div,
section[data-testid="stSidebar"] [data-baseweb="input"],
section[data-testid="stSidebar"] input {
    background-color: #FFFFFF !important;
    color: #334155 !important;
    border-radius: 6px !important;
}

/* Slider handles */

section[data-testid="stSidebar"] [role="slider"] {
    background-color: #457B83 !important;
    border-color: #457B83 !important;
    box-shadow: none !important;
}

/* Slider values */

section[data-testid="stSidebar"] 
[data-testid="stSlider"] 
[data-testid="stThumbValue"] {
    color: #457B83 !important;
}

/* Checkboxes */

section[data-testid="stSidebar"] 
[data-baseweb="checkbox"] 
input:checked + div {
    background-color: #457B83 !important;
    border-color: #457B83 !important;
}

/* Sidebar metric cards */

section[data-testid="stSidebar"] 
[data-testid="stMetric"] {
    background-color: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 6px !important;
    box-shadow: none !important;
}

section[data-testid="stSidebar"] 
[data-testid="stMetricValue"] {
    color: #334155 !important;
}

/* Remove bright decorative header line */

[data-testid="stDecoration"] {
    background: #457B83 !important;
}

/* Sidebar separators */

section[data-testid="stSidebar"] hr {
    border-color: #E2E8F0 !important;
}

</style>
""", unsafe_allow_html=True)

# ==========================================
# MEDIVALUE - FINAL CLINICAL COLOUR SCHEME
# ==========================================

st.markdown("""
<style>

/* Main background */

.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
    background-color: #EDF2F6 !important;
    color: #243746 !important;
}

[data-testid="stHeader"] {
    background-color: #EDF2F6 !important;
}

/* Sidebar */

[data-testid="stSidebar"],
[data-testid="stSidebar"] > div,
[data-testid="stSidebarContent"] {
    background-color: #DDE5EC !important;
    color: #243746 !important;
}

[data-testid="stSidebar"] {
    border-right: 1px solid #C5D2DD !important;
}

/* Headings and labels */

h1, h2, h3, h4,
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] h4 {
    color: #243746 !important;
}

[data-testid="stSidebar"] label,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span {
    color: #34495E !important;
}

/* Remove red selection tags */

[data-testid="stAppViewContainer"]
[data-baseweb="tag"],
[data-testid="stSidebar"]
[data-baseweb="tag"],
[data-baseweb="tag"] {
    background-color: #527D80 !important;
    border-color: #527D80 !important;
    color: #FFFFFF !important;
    border-radius: 5px !important;
}

[data-testid="stSidebar"]
[data-baseweb="tag"] span,
[data-baseweb="tag"] span {
    color: #FFFFFF !important;
}

[data-baseweb="tag"] svg {
    fill: #FFFFFF !important;
    color: #FFFFFF !important;
}

/* Slider handles */

[data-baseweb="slider"] [role="slider"] {
    background-color: #527D80 !important;
    border-color: #527D80 !important;
    box-shadow: none !important;
}

[data-testid="stThumbValue"] {
    color: #34495E !important;
}

/* Financial cards and charts */

[data-testid="stMetric"],
[data-testid="stVegaLiteChart"],
[data-testid="stPlotlyChart"],
[data-testid="stDataFrame"],
[data-testid="stExpander"] {
    background-color: #F8FAFC !important;
    border: 1px solid #CDD8E1 !important;
    border-radius: 7px !important;
    box-shadow: none !important;
}

[data-testid="stMetricValue"] {
    color: #243746 !important;
}

/* Buttons */

.stButton button,
.stDownloadButton button {
    background-color: #527D80 !important;
    border-color: #527D80 !important;
    color: #FFFFFF !important;
    border-radius: 5px !important;
}

.stButton button:hover,
.stDownloadButton button:hover {
    background-color: #3D6265 !important;
}

/* Input fields */

[data-baseweb="select"] > div,
[data-baseweb="input"] {
    background-color: #F8FAFC !important;
    border-color: #BAC9D4 !important;
}

/* Header accent */

[data-testid="stDecoration"] {
    background: #527D80 !important;
}

</style>
""", unsafe_allow_html=True)
