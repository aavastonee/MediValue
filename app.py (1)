import streamlit as st
import pandas as pd
import numpy as np
import altair as alt
from pathlib import Path

st.set_page_config(page_title='MediValue | Healthcare Screener', page_icon='🩺', layout='wide')
BASE=Path(__file__).resolve().parent

# Unified clinical design
st.markdown("""
<style>
.block-container {max-width: 1500px; padding-top: 2.5rem; padding-bottom: 3rem;}
[data-testid="stSidebar"] {border-right: 1px solid #B9C9D2;}
[data-testid="stMetric"] {background: #F5F8FA; border: 1px solid #C7D5DD; border-radius: 8px; padding: 16px;}
[data-testid="stMetricValue"] {font-weight: 650; font-size: 1.85rem;}
[data-testid="stSidebar"] [data-testid="stMetric"] {background: #D5E1E8;}
[data-testid="stDataFrame"] {border: 1px solid #C7D5DD; border-radius: 8px;}
[data-testid="stVegaLiteChart"] {background: #F5F8FA; border: 1px solid #C7D5DD; border-radius: 8px; padding: 12px;}
[data-testid="stMultiSelect"] [data-baseweb="tag"], [data-testid="stMultiSelect"] span[data-baseweb="tag"] {background: #416F76 !important; color: #FFFFFF !important;}
[data-testid="stMultiSelect"] [data-baseweb="tag"] span {color: #FFFFFF !important;}
[data-testid="stMultiSelect"] [data-baseweb="tag"] svg {color: #FFFFFF !important; fill: #FFFFFF !important;}
h1,h2,h3 {letter-spacing: -0.025em;}
</style>
""", unsafe_allow_html=True)

MV_COLORS = ["#416F76", "#233F58", "#8298AC"]

def mv_chart(chart):
    return chart.configure(background="#F5F8FA", view=alt.ViewConfig(stroke=None), axis=alt.AxisConfig(labelColor="#34495E", titleColor="#34495E", gridColor="#DCE5EB", domain=False, labelFontSize=12), legend=alt.LegendConfig(orient="bottom", labelColor="#34495E", titleColor="#34495E"))



def load():
    market=pd.read_csv(BASE/'medivalue_market_data.csv')
    latest=pd.read_csv(BASE/'medivalue_latest_financials.csv')
    history=pd.read_csv(BASE/'medivalue_financial_ratios.csv')
    latest['Fiscal_End']=pd.to_datetime(latest['Fiscal_End'],errors='coerce')
    history['Fiscal_End']=pd.to_datetime(history['Fiscal_End'],errors='coerce')
    merged=market.merge(latest,on='Ticker',how='left',suffixes=('_Market',''))
    for c in ['Accruals','Asset_Growth','Debt_to_Assets','ROA','Free_Cash_Flow','PE_Ratio','Price_to_Book','EV_to_EBITDA','Market_Cap']:
        merged[c]=pd.to_numeric(merged[c],errors='coerce')
    merged['Data_Source'] = 'Original market and financial snapshot'
    extra_path = BASE / 'medivalue_advanced_latest.csv'
    if extra_path.exists():
        extra = pd.read_csv(extra_path)
        extra['Fiscal_End'] = pd.to_datetime(extra['Fiscal_End'], errors='coerce')
        extra = extra.dropna(subset=['Ticker']).sort_values('Fiscal_End').drop_duplicates('Ticker', keep='last')
        extra = extra[~extra['Ticker'].isin(merged['Ticker'])].copy()
        meta_path = BASE / 'medivalue_expanded_metadata.csv'
        if meta_path.exists():
            extra = extra.merge(pd.read_csv(meta_path).drop_duplicates('Ticker'), on='Ticker', how='left')
        market_path = BASE / 'medivalue_expanded_market.csv'
        if market_path.exists():
            new_market = pd.read_csv(market_path).drop_duplicates('Ticker').set_index('Ticker')
            for c in new_market.columns:
                incoming = extra['Ticker'].map(new_market[c])
                extra[c] = incoming.combine_first(extra[c]) if c in extra else incoming
            extra['Data_Source'] = np.where(extra['Market_Cap'].notna(), 'Expanded market and financial snapshot', 'Expanded financial statements only')
            if c not in extra: extra[c] = np.nan
        extra['Company'] = extra['Company'].fillna(extra['Ticker'])
        extra['Industry'] = extra['Industry'].fillna('Unclassified')
        extra['Previous_Assets'] = extra['Previous_Total_Assets']
        if 'Data_Source' not in extra: extra['Data_Source'] = 'Expanded financial statements only'
        merged = pd.concat([merged, extra], ignore_index=True, sort=False)
        hp = BASE / 'medivalue_advanced_ratios.csv'
        if hp.exists():
            eh = pd.read_csv(hp)
            eh['Fiscal_End'] = pd.to_datetime(eh['Fiscal_End'], errors='coerce')
            history = pd.concat([history, eh[eh['Ticker'].isin(extra['Ticker'])]], ignore_index=True).drop_duplicates(['Ticker','Fiscal_End'])
    for c in ['PE_Ratio','Price_to_Book','EV_to_EBITDA','Market_Cap']:
        merged[c] = pd.to_numeric(merged[c], errors='coerce')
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

view=df[df['Industry'].isin(selected)&((df['Market_Cap']>=min_cap*1e6) | (df['Market_Cap'].isna() & (min_cap==0)))].copy()
if require_valuation:
    view=view[view['Valuation_Score'].notna()]

c1,c2,c3,c4=st.columns(4)
c1.metric('Tickers in financial universe',len(df))
c2.metric('Matching filters',len(view))
c3.metric('Fully scorable',int(view['Eligible'].sum()))
c4.metric('Historical records',len(hist))

st.caption("The expanded universe includes additional financial statements and Yahoo Finance market data. Complete risk scores are calculated where sufficient inputs are available. Missing values remain N/A. Market data and industry classifications are not independently verified. Multiple tickers may represent the same issuer.")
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
        cash = h[['Net_Income','Operating_Cash_Flow','Free_Cash_Flow']].apply(pd.to_numeric, errors='coerce').rename(columns={'Net_Income':'Net income','Operating_Cash_Flow':'Operating cash flow','Free_Cash_Flow':'Free cash flow'}).reset_index().melt(id_vars='Fiscal_End', var_name='Metric', value_name='Amount').dropna(subset=['Fiscal_End','Amount'])
        cash_chart = alt.Chart(cash).mark_line(point=True, strokeWidth=2.5).encode(
            x=alt.X('Fiscal_End:T', title='Fiscal year end', axis=alt.Axis(format='%Y', tickCount=5)),
            y=alt.Y('Amount:Q', title='Reported financial amount', axis=alt.Axis(format='~s')),
            color=alt.Color('Metric:N', scale=alt.Scale(domain=['Net income','Operating cash flow','Free cash flow'], range=MV_COLORS), legend=alt.Legend(title=None)),
            tooltip=[alt.Tooltip('Fiscal_End:T', format='%Y-%m-%d'), 'Metric:N', alt.Tooltip('Amount:Q', format=',.0f')]
        ).properties(height=300)
        st.altair_chart(mv_chart(cash_chart), use_container_width=True, theme=None)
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

    group_data = chart_data.reset_index().melt(id_vars='Risk_Group', var_name='Measure', value_name='Return')
    group_chart = alt.Chart(group_data).mark_bar(cornerRadiusEnd=3).encode(
        x=alt.X('Risk_Group:N', title=None, sort=['Lower Risk','Moderate Risk','High Risk'], axis=alt.Axis(labelAngle=0)),
        xOffset='Measure:N', y=alt.Y('Return:Q', title='Return (%)'),
        color=alt.Color('Measure:N', scale=alt.Scale(range=MV_COLORS), legend=alt.Legend(title=None)),
        tooltip=['Risk_Group:N','Measure:N',alt.Tooltip('Return:Q',format='.2f')]
    ).properties(height=300)
    st.altair_chart(mv_chart(group_chart), use_container_width=True, theme=None)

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

    scatter = alt.Chart(bt_view).mark_circle(size=35, opacity=0.45).encode(
        x=alt.X('Risk_Score:Q', title='Historical risk score', scale=alt.Scale(domain=[0,100])),
        y=alt.Y(field=excess_col, type='quantitative', title=f'Excess return vs {benchmark}', axis=alt.Axis(format='.0%')),
        color=alt.Color('Risk_Group:N', scale=alt.Scale(domain=['Lower Risk','Moderate Risk','High Risk'], range=['#8298AC','#416F76','#233F58']), legend=alt.Legend(title=None)),
        tooltip=['Ticker:N','Risk_Group:N',alt.Tooltip('Risk_Score:Q',format='.1f'),alt.Tooltip(field=excess_col,type='quantitative',format='.1%')]
    ).properties(height=320).interactive()
    st.altair_chart(mv_chart(scatter), use_container_width=True, theme=None)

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
            alt.value("#8298AC"),
            alt.value("#416F76")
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
        coverage_chart.configure(background="#F5F8FA"),
        theme=None,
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

industry_chart = alt.Chart(industry_summary).mark_bar(color="#416F76", cornerRadiusEnd=4).encode(
    x=alt.X('Companies:Q', title='Companies'), y=alt.Y('Industry:N', sort='-x', title=None), tooltip=['Industry:N','Companies:Q']
).properties(height=alt.Step(25))
st.altair_chart(mv_chart(industry_chart), use_container_width=True, theme=None)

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


# Course-aligned supplemental research ratios (not part of existing risk score).
st.divider()
st.header('Advanced Financial Ratios')
st.caption('Supplemental ACCT 3343 research indicators. These do not change the existing SELL-risk score.')

def mv_safe_ratio(numerator, denominator):
    n = pd.to_numeric(numerator, errors='coerce')
    d = pd.to_numeric(denominator, errors='coerce')
    return (n / d.where(d > 0)).replace([np.inf, -np.inf], np.nan)

advanced = df.copy()
advanced['Approximate enterprise value'] = advanced['Market_Cap'] + advanced['Total_Debt'] - advanced['Cash']
ratio_specs = {
    'Earnings yield': ('Net_Income', 'Market_Cap'),
    'Enterprise yield': ('Operating_Income', 'Approximate enterprise value'),
    'Free cash flow yield': ('Free_Cash_Flow', 'Approximate enterprise value'),
    'ROA (opening assets)': ('Net_Income', 'Previous_Assets'),
    'CFO / opening assets': ('Operating_Cash_Flow', 'Previous_Assets'),
    'Liabilities / assets': ('Total_Liabilities', 'Total_Assets'),
    'Operating margin': ('Operating_Income', 'Revenue'),
    'ROE (ending equity)': ('Net_Income', 'Stockholders_Equity'),
    'Revenue growth': ('Revenue', 'Previous_Revenue'),
}
for label, (numerator, denominator) in ratio_specs.items():
    advanced[label] = mv_safe_ratio(advanced[numerator], advanced[denominator])
advanced['Revenue growth'] -= 1
if 'Financial_Currency' in advanced and 'Currency' in advanced:
    expanded_rows = advanced['Data_Source'].str.startswith('Expanded', na=False)
    aligned = advanced['Financial_Currency'].notna() & advanced['Currency'].notna() & advanced['Financial_Currency'].eq(advanced['Currency'])
    advanced.loc[expanded_rows & ~aligned, ['Earnings yield','Enterprise yield','Free cash flow yield']] = np.nan
advanced['Cash conversion'] = pd.to_numeric(advanced['Cash_Conversion'], errors='coerce').replace([np.inf, -np.inf], np.nan)
extra_ratios = {'Gross profitability':'Gross_Profitability','Gross margin':'Gross_Margin','ROC proxy':'ROC_Proxy','ROC volatility':'ROC_Volatility','Current ratio':'Current_Ratio','Quick ratio':'Quick_Ratio','Interest coverage':'Interest_Coverage','Net profit margin':'Net_Profit_Margin','FCF margin':'FCF_Margin','Debt / equity':'Debt_to_Equity','Asset turnover':'Asset_Turnover','Retained earnings / assets':'Retained_Earnings_to_Assets'}
for label, col in extra_ratios.items():
    advanced[label] = pd.to_numeric(advanced.get(col, pd.Series(np.nan,index=advanced.index)),errors='coerce')
ratio_names = list(ratio_specs) + ['Cash conversion'] + list(extra_ratios)
# Avoid implying currency consistency where financial statement currency is unverified.
st.info('Valuation yields are indicative estimates using the stored market-cap snapshot and annual financial statements. Enterprise value approximates market cap + debt − cash; lease coverage, currency alignment and date alignment are not independently verified. These estimates are not point-in-time backtest inputs.')
advanced = advanced[advanced['Ticker'].isin(view['Ticker'])].copy()
if advanced.empty:
    st.warning('No companies match the current industry and market-cap filters.')
else:
    ratio_choice = st.selectbox('Research indicator', ratio_names, key='mv_advanced_ratio')
    direction = st.radio('Sort direction', ['Highest first', 'Lowest first'], horizontal=True, key='mv_advanced_sort')
    query = st.text_input('Search advanced ratios by company or ticker', key='mv_advanced_search')
    shown = advanced[advanced['Ticker'].astype(str).str.contains(query, case=False, regex=False) | advanced['Company'].astype(str).str.contains(query, case=False, regex=False)]
    shown = shown.sort_values(ratio_choice, ascending=direction == 'Lowest first', na_position='last')
    st.metric('Companies with available selected ratio', f'{shown[ratio_choice].notna().sum()} / {len(shown)}')
    columns = ['Ticker', 'Company', 'Industry', 'Fiscal_End'] + ratio_names
    formats = {name: '{:.2%}' for name in ratio_names}
    for label in ['Cash conversion','Current ratio','Quick ratio','Interest coverage','Debt / equity','Asset turnover']: formats[label] = '{:.2f}x'
    formats['Fiscal_End'] = '{:%Y-%m-%d}'
    st.dataframe(shown[columns].style.format(formats, na_rep='N/A'), use_container_width=True, hide_index=True)
    st.download_button('Download advanced ratios CSV', shown[columns].to_csv(index=False), 'medivalue_advanced_ratios.csv', 'text/csv', key='mv_advanced_download')
    coverage = pd.DataFrame({'Indicator': ratio_names, 'Available': [advanced[x].notna().sum() for x in ratio_names]})
    coverage['Coverage'] = coverage['Available'] / len(advanced)
    with st.expander('Ratio definitions and data coverage'):
        st.dataframe(coverage.style.format({'Coverage': '{:.1%}'}), hide_index=True, use_container_width=True)
        for label, (numerator, denominator) in ratio_specs.items():
            formula = f'{numerator.replace("_", " ")} / {denominator.replace("_", " ")}'
            if label == 'Revenue growth': formula += ' − 1'
            st.write(f'**{label}:** {formula}')
        st.write('**Cash conversion:** operating cash flow / net income, as stored in the original dataset.')
        st.caption('Missing inputs and nonpositive denominators are shown as N/A. Operating income is used as an EBIT proxy. Gross-profit ratios and three-observation ROC volatility are available for some expanded tickers. ROC proxy = EBIT / (debt + equity − cash). Reconstructed revenue is gross profit + cost of revenue; it is not independently verified. Short-term accruals, SNOA and full distress models require additional verified inputs.')

# ============================================================
# MEDIVALUE — ADVANCED MULTI-FACTOR SCREENER
# ============================================================

st.divider()
st.header("Advanced Multi-Factor Screener")

st.caption(
    "Screen healthcare companies using customizable "
    "valuation, profitability and financial risk criteria."
)

screen = advanced.copy()

filter_options = {
    "P/E Ratio": "PE_Ratio",
    "Price to Book": "Price_to_Book",
    "EV/EBITDA": "EV_to_EBITDA",
    "Return on Assets": "ROA",
    "Debt to Assets": "Debt_to_Assets",
    "Asset Growth": "Asset_Growth",
    "Accruals": "Accruals",
    "Earnings Yield": "Earnings yield",
    "Enterprise Yield": "Enterprise yield",
    "Free Cash Flow Yield": "Free cash flow yield",
    "Operating Margin": "Operating margin",
    "Return on Equity": "ROE (ending equity)",
    "Revenue Growth": "Revenue growth",
    "Cash Conversion": "Cash conversion",
    "Liabilities to Assets": "Liabilities / assets",
    "Cash Flow to Opening Assets": "CFO / opening assets",
    "SELL Risk Score": "SELL_Risk_Score"
}

filter_options.update({label: label for label in extra_ratios})
filter_options = {
    label: column
    for label, column in filter_options.items()
    if column in screen.columns
}

chosen_filters = st.multiselect(
    "Select financial screening criteria",
    list(filter_options.keys()),
    key="mv_multifactor_filters"
)

with st.expander("Customize screening thresholds", expanded=True):

    for label in chosen_filters:

        column = filter_options[label]

        values = pd.to_numeric(
            screen[column], errors="coerce"
        ).replace([np.inf, -np.inf], np.nan)

        valid = values.dropna()

        if valid.empty:
            st.warning(f"No available data for {label}.")
            screen = screen.iloc[0:0]
            continue

        left, right = st.columns(2)

        with left:
            operator = st.selectbox(
                f"{label} condition",
                ["Greater than or equal to",
                 "Less than or equal to"],
                key=f"mv_operator_{column}"
            )

        with right:
            threshold = st.number_input(
                f"{label} threshold",
                value=float(valid.median()),
                format="%.4f",
                key=f"mv_threshold_{column}"
            )

        if operator == "Greater than or equal to":
            screen = screen[values >= threshold]
        else:
            screen = screen[values <= threshold]

    st.caption(
        "Percentage ratios are entered as decimals: "
        "0.10 represents 10%. Missing values are excluded "
        "when a filter is applied."
    )

c1, c2 = st.columns(2)

with c1:
    positive_earnings = st.checkbox(
        "Require positive net income",
        key="mv_positive_earnings"
    )

    positive_fcf = st.checkbox(
        "Require positive free cash flow",
        key="mv_positive_fcf"
    )

with c2:
    complete_score = st.checkbox(
        "Require complete risk score",
        key="mv_complete_score"
    )

    negative_earnings = st.checkbox(
        "Show loss-making companies only",
        key="mv_negative_earnings"
    )

if positive_earnings:
    screen = screen[screen["Net_Income"] > 0]

if positive_fcf:
    screen = screen[screen["Free_Cash_Flow"] > 0]

if complete_score:
    screen = screen[screen["Eligible"].fillna(False)]

if negative_earnings:
    screen = screen[screen["Net_Income"] < 0]

st.divider()

a, b, c = st.columns(3)

a.metric("Screening Universe", len(advanced))
b.metric("Matching Companies", len(screen))
c.metric("Active Ratio Filters", len(chosen_filters))

if screen.empty:

    st.warning(
        "No companies match the selected criteria. "
        "Adjust your screening thresholds."
    )

else:

    sort_label = st.selectbox(
        "Rank results by",
        list(filter_options.keys()),
        key="mv_screen_sort"
    )

    sort_direction = st.radio(
        "Ranking direction",
        ["Highest first", "Lowest first"],
        horizontal=True,
        key="mv_screen_direction"
    )

    sort_column = filter_options[sort_label]

    screen = screen.sort_values(
        sort_column,
        ascending=(sort_direction == "Lowest first"),
        na_position="last"
    )

    display_columns = list(dict.fromkeys(
        ["Ticker", "Company", "Industry", "SELL_Risk_Score"]
        + [filter_options[x] for x in chosen_filters]
        + [sort_column]
    ))

    st.dataframe(
        screen[display_columns],
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download Screening Results",
        screen.to_csv(index=False),
        "medivalue_screening_results.csv",
        "text/csv",
        key="mv_multifactor_download"
    )

    st.subheader("Financial Factor Comparison")

    plot_data = screen[
        ["Ticker", "Company", sort_column]
    ].dropna().head(15)

    if not plot_data.empty:

        chart = alt.Chart(plot_data).mark_bar(
            color="#527D80",
            cornerRadiusEnd=4
        ).encode(
            x=alt.X(
                f"{sort_column}:Q",
                title=sort_label
            ),
            y=alt.Y(
                "Ticker:N",
                sort=(
                    "-x" if sort_direction == "Highest first"
                    else "x"
                ),
                title="Company"
            ),
            tooltip=[
                "Ticker:N",
                "Company:N",
                alt.Tooltip(
                    f"{sort_column}:Q",
                    format=".4f"
                )
            ]
        ).properties(
            height=420,
            title=f"Screening Results — {sort_label}"
        )

        st.altair_chart(
            mv_chart(chart),
            use_container_width=True
        )

    st.caption(
        "Results reflect the selected financial criteria, "
        "not a forecast of future stock performance."
    )

# ==================================================
# MEDIVALUE - FINANCIAL DISTRESS ANALYSIS
# ==================================================

st.divider()
st.header("Financial Distress & Fundamental Strength")

st.caption(
    "Explore established quantitative accounting models "
    "for financial distress and fundamental strength."
)

model_data = hist.copy()

required = [
    "Revenue", "Net_Income", "Total_Assets",
    "Total_Liabilities", "Stockholders_Equity",
    "Current_Assets", "Current_Liabilities",
    "Retained_Earnings", "EBIT", "Gross_Profit",
    "Operating_Cash_Flow", "Total_Debt"
]

for column in required:
    if column not in model_data.columns:
        model_data[column] = np.nan

    model_data[column] = pd.to_numeric(
        model_data[column], errors="coerce"
    )

model_data["Fiscal_End"] = pd.to_datetime(
    model_data["Fiscal_End"], errors="coerce"
)

model_data = model_data.dropna(
    subset=["Fiscal_End", "Ticker"]
).drop_duplicates(["Ticker", "Fiscal_End"])

model_data = model_data.sort_values(
    ["Ticker", "Fiscal_End"]
)

def model_ratio(a, b):
    return (a / b.where(b > 0)).replace(
        [np.inf, -np.inf], np.nan
    )

# ALTMAN Z'' SCORE

x1 = model_ratio(
    model_data["Current_Assets"]
    - model_data["Current_Liabilities"],
    model_data["Total_Assets"]
)

x2 = model_ratio(
    model_data["Retained_Earnings"],
    model_data["Total_Assets"]
)

x3 = model_ratio(
    model_data["EBIT"],
    model_data["Total_Assets"]
)

x4 = model_ratio(
    model_data["Stockholders_Equity"],
    model_data["Total_Liabilities"]
)

model_data["Altman_Z"] = (
    6.56 * x1
    + 3.26 * x2
    + 6.72 * x3
    + 1.05 * x4
)

model_data["Distress_Zone"] = np.select(
    [
        model_data["Altman_Z"].isna(),
        model_data["Altman_Z"] < 1.1,
        model_data["Altman_Z"] <= 2.6
    ],
    [
        "Insufficient data",
        "Distress zone",
        "Grey zone"
    ],
    default="Safe zone"
)

# PIOTROSKI FUNDAMENTAL SIGNALS

group = model_data.groupby("Ticker")

previous_date = group["Fiscal_End"].shift(1)

annual_gap = (
    model_data["Fiscal_End"] - previous_date
).dt.days.between(330, 400)

opening_assets = group["Total_Assets"].shift(1)

average_assets = (
    model_data["Total_Assets"] + opening_assets
) / 2

model_data["F_ROA"] = model_ratio(
    model_data["Net_Income"], opening_assets
).where(annual_gap)

model_data["F_CFO"] = model_ratio(
    model_data["Operating_Cash_Flow"],
    opening_assets
).where(annual_gap)

model_data["F_Leverage"] = model_ratio(
    model_data["Total_Debt"], average_assets
).where(annual_gap)

model_data["F_Liquidity"] = model_ratio(
    model_data["Current_Assets"],
    model_data["Current_Liabilities"]
)

model_data["F_Margin"] = model_ratio(
    model_data["Gross_Profit"],
    model_data["Revenue"]
)

model_data["F_Turnover"] = model_ratio(
    model_data["Revenue"], opening_assets
).where(annual_gap)

def signal(a, b, greater=True):
    valid = a.notna() & b.notna()
    result = a.gt(b) if greater else a.lt(b)
    return result.astype(float).where(valid)

zero = pd.Series(0.0, index=model_data.index)

signals = pd.DataFrame(index=model_data.index)

signals["Positive ROA"] = signal(
    model_data["F_ROA"], zero
)

signals["Positive operating cash flow"] = signal(
    model_data["F_CFO"], zero
)

signals["Improving ROA"] = signal(
    model_data["F_ROA"],
    group["F_ROA"].shift(1)
).where(annual_gap)

signals["Cash flow exceeds earnings"] = signal(
    model_data["F_CFO"],
    model_data["F_ROA"]
)

signals["Declining total debt ratio"] = signal(
    model_data["F_Leverage"],
    group["F_Leverage"].shift(1),
    greater=False
).where(annual_gap)

signals["Improving liquidity"] = signal(
    model_data["F_Liquidity"],
    group["F_Liquidity"].shift(1)
).where(annual_gap)

signals["Improving gross margin"] = signal(
    model_data["F_Margin"],
    group["F_Margin"].shift(1)
).where(annual_gap)

signals["Improving asset turnover"] = signal(
    model_data["F_Turnover"],
    group["F_Turnover"].shift(1)
).where(annual_gap)

model_data["Available_Signals"] = (
    signals.notna().sum(axis=1)
)

model_data["Fundamental_Score"] = (
    signals.sum(axis=1, min_count=8)
)

# LATEST COMPANY RESULTS

models = model_data.groupby("Ticker").tail(1).copy()

names = df[
    ["Ticker", "Company", "Industry"]
].drop_duplicates("Ticker")

models = models.drop(
    columns=["Company", "Industry"],
    errors="ignore"
).merge(names, on="Ticker", how="left")

models = models[
    models["Industry"].isin(selected)
]

a, b, c = st.columns(3)

a.metric(
    "Altman Z'' Coverage",
    int(models["Altman_Z"].notna().sum())
)

b.metric(
    "Distress Zone Tickers",
    int((models["Distress_Zone"] == "Distress zone").sum())
)

c.metric(
    "Complete Fundamental Scores",
    int(models["Fundamental_Score"].notna().sum())
)

model_choice = st.selectbox(
    "Select analytical model",
    [
        "Altman Z'' Score",
        "Modified Fundamental Score"
    ],
    key="mv_distress_model"
)

if model_choice == "Altman Z'' Score":
    metric = "Altman_Z"
    ascending = True
else:
    metric = "Fundamental_Score"
    ascending = False

results = models.sort_values(
    metric,
    ascending=ascending,
    na_position="last"
)

show_available = st.checkbox(
    "Show complete model results only",
    value=True,
    key="mv_model_available"
)

if show_available:
    results = results[results[metric].notna()]

columns = [
    "Ticker", "Company", "Industry",
    "Fiscal_End", "Altman_Z",
    "Distress_Zone", "Fundamental_Score",
    "Available_Signals"
]

st.dataframe(
    results[columns].style.format({
        "Altman_Z": "{:.2f}",
        "Fundamental_Score": "{:.0f}",
        "Fiscal_End": "{:%Y-%m-%d}"
    }, na_rep="N/A"),
    use_container_width=True,
    hide_index=True
)

chart_data = results[
    ["Ticker", metric]
].dropna().head(15)

if not chart_data.empty:

    chart = alt.Chart(chart_data).mark_bar(
        color="#416F76",
        cornerRadiusEnd=4
    ).encode(
        x=alt.X(
            field=metric,
            type="quantitative",
            title=model_choice
        ),
        y=alt.Y(
            "Ticker:N",
            sort="x" if ascending else "-x",
            title=None
        ),
        tooltip=[
            "Ticker:N",
            alt.Tooltip(
                field=metric,
                type="quantitative",
                format=".2f"
            )
        ]
    ).properties(height=380)

    st.altair_chart(
        mv_chart(chart),
        use_container_width=True,
        theme=None
    )

with st.expander("Model methodology and limitations"):

    st.markdown("""
    **Altman Z''-score**

    Z'' = 6.56 X1 + 3.26 X2 + 6.72 X3 + 1.05 X4

    - X1: Working capital / total assets
    - X2: Retained earnings / total assets
    - X3: EBIT / total assets
    - X4: Book equity / total liabilities

    Interpretation:

    - Below 1.1: Distress zone
    - 1.1 to 2.6: Grey zone
    - Above 2.6: Safe zone

    These classifications are screening indicators,
    not bankruptcy probabilities.

    **Modified Fundamental Score (0–8)**

    Inspired by the Piotroski F-score, this model
    examines eight profitability, liquidity,
    leverage and operating efficiency signals.

    The equity issuance signal is omitted because
    verified historical issuance data is unavailable.
    Total debt is used as a leverage proxy.

    This is therefore not the original nine-point
    Piotroski F-score.

    **Limitations**

    Missing inputs are not treated as zero.
    Complete scores require all model inputs.
    Healthcare and biotechnology business models
    may differ from the populations used to
    develop these models.

    These models are supplemental research tools
    and do not alter the existing composite score.
    """)

st.download_button(
    "Download Financial Model Results",
    results[columns].to_csv(index=False),
    "medivalue_financial_models.csv",
    "text/csv",
    key="mv_model_download"
)

# ==================================================
# MEDIVALUE - ADVANCED BACKTEST VALIDATION
# ==================================================

st.divider()
st.header("Advanced Backtesting & Sensitivity Analysis")

st.caption(
    "Evaluate the historical effectiveness, robustness "
    "and limitations of MediValue's financial risk model."
)

validation_path = BASE / "medivalue_expanded_backtest.csv"

if validation_path.exists():

    validation = pd.read_csv(validation_path)

    period = st.radio(
        "Investment holding period",
        [3, 6, 12],
        index=1,
        horizontal=True,
        format_func=lambda x: f"{x} months",
        key="validation_period"
    )

    benchmark_choice = st.selectbox(
        "Comparison benchmark",
        ["XLV", "SPY"],
        key="validation_benchmark"
    )

    treatment = st.selectbox(
        "Treatment of extreme returns",
        [
            "Include all observations",
            "Exclude bottom and top 1%",
            "Exclude bottom and top 5%"
        ],
        key="validation_outliers"
    )

    excess = f"Excess_Return_{benchmark_choice}"
    benchmark_return = f"{benchmark_choice}_Return"

    sample = validation[
        validation["Holding_Period"] == period
    ].copy()

    for column in [
        "Future_Return", "Risk_Score",
        excess, benchmark_return
    ]:
        sample[column] = pd.to_numeric(
            sample[column], errors="coerce"
        )

    sample = sample.replace(
        [np.inf, -np.inf], np.nan
    )

    sample = sample.dropna(
        subset=[
            "Future_Return", "Risk_Score",
            excess, benchmark_return, "Risk_Group"
        ]
    )

    original_sample = sample.copy()

    if treatment != "Include all observations":

        cutoff = (
            0.01 if treatment ==
            "Exclude bottom and top 1%"
            else 0.05
        )

        lower = sample["Future_Return"].quantile(cutoff)
        upper = sample["Future_Return"].quantile(1-cutoff)

        sample = sample[
            sample["Future_Return"].between(lower, upper)
        ].copy()

    if sample.empty:

        st.warning("Insufficient historical observations.")

    else:

        sample["Outperformed"] = sample[excess] > 0
        sample["Positive_Return"] = sample["Future_Return"] > 0

        correlation = sample[
            ["Risk_Score", excess]
        ].corr(method="spearman").iloc[0, 1]

        # ------------------------------------------
        # PERFORMANCE METRICS
        # ------------------------------------------

        st.subheader("Historical Model Performance")

        a, b, c, d = st.columns(4)

        a.metric(
            "Observations",
            f"{len(sample):,}"
        )

        b.metric(
            "Unique Tickers",
            sample["Ticker"].nunique()
        )

        c.metric(
            "Benchmark Outperformance",
            f"{sample['Outperformed'].mean():.1%}"
        )

        d.metric(
            "Rank Correlation",
            f"{correlation:.3f}"
            if pd.notna(correlation) else "N/A"
        )

        # ------------------------------------------
        # RISK GROUP ANALYSIS
        # ------------------------------------------

        st.subheader("Risk Group Performance")

        performance = sample.groupby("Risk_Group").agg(
            Observations=("Ticker", "size"),
            Unique_Tickers=("Ticker", "nunique"),
            Mean_Return=("Future_Return", "mean"),
            Median_Return=("Future_Return", "median"),
            Mean_Excess_Return=(excess, "mean"),
            Median_Excess_Return=(excess, "median"),
            Outperformance_Rate=("Outperformed", "mean"),
            Positive_Return_Rate=("Positive_Return", "mean"),
            Return_Dispersion=("Future_Return", "std"),
            Lower_Quartile=(
                "Future_Return",
                lambda x: x.quantile(0.25)
            ),
            Upper_Quartile=(
                "Future_Return",
                lambda x: x.quantile(0.75)
            )
        ).reindex([
            "Lower Risk",
            "Moderate Risk",
            "High Risk"
        ])

        percentage_columns = [
            "Mean_Return",
            "Median_Return",
            "Mean_Excess_Return",
            "Median_Excess_Return",
            "Outperformance_Rate",
            "Positive_Return_Rate",
            "Return_Dispersion",
            "Lower_Quartile",
            "Upper_Quartile"
        ]

        formatting = {
            col: "{:.2%}"
            for col in percentage_columns
        }

        formatting.update({
            "Observations": "{:.0f}",
            "Unique_Tickers": "{:.0f}"
        })

        st.dataframe(
            performance.style.format(
                formatting, na_rep="N/A"
            ),
            use_container_width=True
        )

        # ------------------------------------------
        # BENCHMARK OUTPERFORMANCE CHART
        # ------------------------------------------

        st.subheader("Benchmark Outperformance Rate")

        chart_data = performance.reset_index()

        chart = alt.Chart(chart_data).mark_bar(
            cornerRadiusEnd=4,
            size=42
        ).encode(
            x=alt.X(
                "Risk_Group:N",
                sort=[
                    "Lower Risk",
                    "Moderate Risk",
                    "High Risk"
                ],
                title=None,
                axis=alt.Axis(labelAngle=0)
            ),
            y=alt.Y(
                "Outperformance_Rate:Q",
                title="Benchmark outperformance",
                axis=alt.Axis(format=".0%"),
                scale=alt.Scale(domain=[0, 1])
            ),
            color=alt.Color(
                "Risk_Group:N",
                scale=alt.Scale(
                    domain=[
                        "Lower Risk",
                        "Moderate Risk",
                        "High Risk"
                    ],
                    range=[
                        "#8298AC",
                        "#416F76",
                        "#233F58"
                    ]
                ),
                legend=None
            ),
            tooltip=[
                "Risk_Group:N",
                alt.Tooltip(
                    "Outperformance_Rate:Q",
                    format=".1%"
                ),
                "Observations:Q"
            ]
        ).properties(height=300)

        st.altair_chart(
            mv_chart(chart),
            use_container_width=True,
            theme=None
        )

        # ------------------------------------------
        # RETURN DISTRIBUTION
        # ------------------------------------------

        st.subheader("Historical Return Distribution")

        distribution = alt.Chart(sample).mark_boxplot(
            extent=1.5,
            size=45
        ).encode(
            x=alt.X(
                "Risk_Group:N",
                sort=[
                    "Lower Risk",
                    "Moderate Risk",
                    "High Risk"
                ],
                title=None,
                axis=alt.Axis(labelAngle=0)
            ),
            y=alt.Y(
                "Future_Return:Q",
                title="Subsequent return",
                axis=alt.Axis(format=".0%")
            ),
            color=alt.Color(
                "Risk_Group:N",
                scale=alt.Scale(
                    domain=[
                        "Lower Risk",
                        "Moderate Risk",
                        "High Risk"
                    ],
                    range=[
                        "#8298AC",
                        "#416F76",
                        "#233F58"
                    ]
                ),
                legend=None
            )
        ).properties(height=350)

        st.altair_chart(
            mv_chart(distribution),
            use_container_width=True,
            theme=None
        )

        st.caption(
            "Boxes represent the middle 50% of returns. "
            "The central line represents the median. "
            "Points beyond the whiskers represent "
            "potential outliers."
        )

        # ------------------------------------------
        # RISK GROUP PERFORMANCE SPREAD
        # ------------------------------------------

        st.subheader("Risk Group Performance Spread")

        low = performance.loc[
            "Lower Risk", "Median_Return"
        ]

        high = performance.loc[
            "High Risk", "Median_Return"
        ]

        spread = low - high

        a, b, c = st.columns(3)

        a.metric(
            "Lower Risk Median",
            f"{low:.2%}" if pd.notna(low) else "N/A"
        )

        b.metric(
            "High Risk Median",
            f"{high:.2%}" if pd.notna(high) else "N/A"
        )

        c.metric(
            "Median Return Spread",
            f"{spread*100:.2f} pp"
            if pd.notna(spread) else "N/A"
        )

        st.caption(
            "Spread = lower-risk median return minus "
            "high-risk median return. This is a descriptive "
            "comparison, not a simulated trading strategy."
        )

        # ------------------------------------------
        # AUTOMATED MODEL INTERPRETATION
        # ------------------------------------------

        st.subheader("Quantitative Model Interpretation")

        if pd.isna(correlation):

            st.info(
                "Insufficient observations to evaluate "
                "the predictive relationship."
            )

        elif correlation < -0.10:

            st.info(
                f"The Spearman correlation is "
                f"{correlation:.3f}. Higher financial risk "
                "scores were associated with weaker "
                "subsequent benchmark-relative returns. "
                "The direction supports the screening "
                "hypothesis, but further validation "
                "is required."
            )

        elif correlation > 0.10:

            st.info(
                f"The Spearman correlation is "
                f"{correlation:.3f}. Higher financial risk "
                "scores were associated with stronger "
                "subsequent benchmark-relative returns. "
                "This contradicts the intended screening "
                "hypothesis for the selected sample."
            )

        else:

            st.info(
                f"The Spearman correlation is "
                f"{correlation:.3f}, indicating little "
                "monotonic association between financial "
                "risk scores and subsequent relative "
                "returns. Predictive effectiveness "
                "has not been established."
            )

        if pd.notna(spread):

            if spread > 0:

                st.write(
                    f"Lower-risk observations achieved a "
                    f"median return {spread*100:.2f} "
                    "percentage points higher than "
                    "high-risk observations."
                )

            elif spread < 0:

                st.write(
                    f"High-risk observations achieved a "
                    f"median return {abs(spread)*100:.2f} "
                    "percentage points higher than "
                    "lower-risk observations."
                )

            else:

                st.write(
                    "The two risk groups had identical "
                    "median returns."
                )

        # ------------------------------------------
        # SENSITIVITY ANALYSIS
        # ------------------------------------------

        st.subheader("Outlier Sensitivity Analysis")

        sensitivity_results = []

        for cutoff in [0, 0.01, 0.05]:

            test = original_sample.copy()

            if cutoff > 0:

                lower = test["Future_Return"].quantile(
                    cutoff
                )

                upper = test["Future_Return"].quantile(
                    1-cutoff
                )

                test = test[
                    test["Future_Return"].between(
                        lower, upper
                    )
                ]

            corr = test[
                ["Risk_Score", excess]
            ].corr(method="spearman").iloc[0, 1]

            sensitivity_results.append({
                "Treatment": (
                    "Full sample" if cutoff == 0
                    else f"Trim {cutoff:.0%} from each tail"
                ),
                "Observations": len(test),
                "Mean Return": test["Future_Return"].mean(),
                "Median Return": test["Future_Return"].median(),
                "Mean Excess Return": test[excess].mean(),
                "Spearman Correlation": corr
            })

        sensitivity = pd.DataFrame(
            sensitivity_results
        )

        st.dataframe(
            sensitivity.style.format({
                "Mean Return": "{:.2%}",
                "Median Return": "{:.2%}",
                "Mean Excess Return": "{:.2%}",
                "Spearman Correlation": "{:.3f}"
            }, na_rep="N/A"),
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "Sensitivity analysis examines whether "
            "conclusions change when extreme realized "
            "returns are excluded. Trimming is an "
            "ex-post diagnostic, not a tradable rule."
        )

        # ------------------------------------------
        # METHODOLOGY
        # ------------------------------------------

        with st.expander(
            "Advanced Backtesting Methodology"
        ):

            st.markdown("""
            **Spearman rank correlation**

            Measures the direction and strength of a
            monotonic relationship between historical
            risk scores and subsequent excess returns.

            **Benchmark outperformance rate**

            Number of observations with positive excess
            returns divided by total valid observations.

            **Median return spread**

            Lower-risk median return minus high-risk
            median return.

            **Sensitivity analysis**

            Compares the full historical sample with
            samples excluding the most extreme 1%
            and 5% of observations from each tail.

            **Research limitations**

            - Historical financial availability dates
              are estimated using a 120-day delay.
            - Survivorship and selection bias may exist.
            - Financial statements may be restated.
            - Repeated company observations are not
              statistically independent.
            - Transaction costs, borrowing costs and
              currency adjustments are not included.
            - The historical model does not replicate
              the complete current composite score.
            - Newly added financial models and tickers
              have not been independently backtested.
            - Correlation interpretation thresholds
              are descriptive, not significance tests.
            - Historical associations do not establish
              future predictive effectiveness.

            Results are intended for educational
            quantitative financial research.
            """)

        st.download_button(
            "Download Advanced Backtest Results",
            sample.to_csv(index=False),
            "medivalue_validation_results.csv",
            "text/csv",
            key="validation_download"
        )

else:

    st.info("Historical backtesting dataset unavailable.")

# ==================================================
# MEDIVALUE - ADVANCED BACKTEST VALIDATION
# ==================================================

st.divider()
st.header("Advanced Backtesting & Sensitivity Analysis")

st.caption(
    "Evaluate the historical effectiveness, robustness "
    "and limitations of MediValue's financial risk model."
)

validation_path = BASE / "medivalue_expanded_backtest.csv"

if validation_path.exists():

    validation = pd.read_csv(validation_path)

    period = st.radio(
        "Investment holding period",
        [3, 6, 12],
        index=1,
        horizontal=True,
        format_func=lambda x: f"{x} months",
        key="validation_period"
    )

    benchmark_choice = st.selectbox(
        "Comparison benchmark",
        ["XLV", "SPY"],
        key="validation_benchmark"
    )

    treatment = st.selectbox(
        "Treatment of extreme returns",
        [
            "Include all observations",
            "Exclude bottom and top 1%",
            "Exclude bottom and top 5%"
        ],
        key="validation_outliers"
    )

    excess = f"Excess_Return_{benchmark_choice}"
    benchmark_return = f"{benchmark_choice}_Return"

    sample = validation[
        validation["Holding_Period"] == period
    ].copy()

    for column in [
        "Future_Return", "Risk_Score",
        excess, benchmark_return
    ]:
        sample[column] = pd.to_numeric(
            sample[column], errors="coerce"
        )

    sample = sample.replace(
        [np.inf, -np.inf], np.nan
    )

    sample = sample.dropna(
        subset=[
            "Future_Return", "Risk_Score",
            excess, benchmark_return, "Risk_Group"
        ]
    )

    original_sample = sample.copy()

    if treatment != "Include all observations":

        cutoff = (
            0.01 if treatment ==
            "Exclude bottom and top 1%"
            else 0.05
        )

        lower = sample["Future_Return"].quantile(cutoff)
        upper = sample["Future_Return"].quantile(1-cutoff)

        sample = sample[
            sample["Future_Return"].between(lower, upper)
        ].copy()

    if sample.empty:

        st.warning("Insufficient historical observations.")

    else:

        sample["Outperformed"] = sample[excess] > 0
        sample["Positive_Return"] = sample["Future_Return"] > 0

        correlation = sample[
            ["Risk_Score", excess]
        ].corr(method="spearman").iloc[0, 1]

        # ------------------------------------------
        # PERFORMANCE METRICS
        # ------------------------------------------

        st.subheader("Historical Model Performance")

        a, b, c, d = st.columns(4)

        a.metric(
            "Observations",
            f"{len(sample):,}"
        )

        b.metric(
            "Unique Tickers",
            sample["Ticker"].nunique()
        )

        c.metric(
            "Benchmark Outperformance",
            f"{sample['Outperformed'].mean():.1%}"
        )

        d.metric(
            "Rank Correlation",
            f"{correlation:.3f}"
            if pd.notna(correlation) else "N/A"
        )

        # ------------------------------------------
        # RISK GROUP ANALYSIS
        # ------------------------------------------

        st.subheader("Risk Group Performance")

        performance = sample.groupby("Risk_Group").agg(
            Observations=("Ticker", "size"),
            Unique_Tickers=("Ticker", "nunique"),
            Mean_Return=("Future_Return", "mean"),
            Median_Return=("Future_Return", "median"),
            Mean_Excess_Return=(excess, "mean"),
            Median_Excess_Return=(excess, "median"),
            Outperformance_Rate=("Outperformed", "mean"),
            Positive_Return_Rate=("Positive_Return", "mean"),
            Return_Dispersion=("Future_Return", "std"),
            Lower_Quartile=(
                "Future_Return",
                lambda x: x.quantile(0.25)
            ),
            Upper_Quartile=(
                "Future_Return",
                lambda x: x.quantile(0.75)
            )
        ).reindex([
            "Lower Risk",
            "Moderate Risk",
            "High Risk"
        ])

        percentage_columns = [
            "Mean_Return",
            "Median_Return",
            "Mean_Excess_Return",
            "Median_Excess_Return",
            "Outperformance_Rate",
            "Positive_Return_Rate",
            "Return_Dispersion",
            "Lower_Quartile",
            "Upper_Quartile"
        ]

        formatting = {
            col: "{:.2%}"
            for col in percentage_columns
        }

        formatting.update({
            "Observations": "{:.0f}",
            "Unique_Tickers": "{:.0f}"
        })

        st.dataframe(
            performance.style.format(
                formatting, na_rep="N/A"
            ),
            use_container_width=True
        )

        # ------------------------------------------
        # BENCHMARK OUTPERFORMANCE CHART
        # ------------------------------------------

        st.subheader("Benchmark Outperformance Rate")

        chart_data = performance.reset_index()

        chart = alt.Chart(chart_data).mark_bar(
            cornerRadiusEnd=4,
            size=42
        ).encode(
            x=alt.X(
                "Risk_Group:N",
                sort=[
                    "Lower Risk",
                    "Moderate Risk",
                    "High Risk"
                ],
                title=None,
                axis=alt.Axis(labelAngle=0)
            ),
            y=alt.Y(
                "Outperformance_Rate:Q",
                title="Benchmark outperformance",
                axis=alt.Axis(format=".0%"),
                scale=alt.Scale(domain=[0, 1])
            ),
            color=alt.Color(
                "Risk_Group:N",
                scale=alt.Scale(
                    domain=[
                        "Lower Risk",
                        "Moderate Risk",
                        "High Risk"
                    ],
                    range=[
                        "#8298AC",
                        "#416F76",
                        "#233F58"
                    ]
                ),
                legend=None
            ),
            tooltip=[
                "Risk_Group:N",
                alt.Tooltip(
                    "Outperformance_Rate:Q",
                    format=".1%"
                ),
                "Observations:Q"
            ]
        ).properties(height=300)

        st.altair_chart(
            mv_chart(chart),
            use_container_width=True,
            theme=None
        )

        # ------------------------------------------
        # RETURN DISTRIBUTION
        # ------------------------------------------

        st.subheader("Historical Return Distribution")

        distribution = alt.Chart(sample).mark_boxplot(
            extent=1.5,
            size=45
        ).encode(
            x=alt.X(
                "Risk_Group:N",
                sort=[
                    "Lower Risk",
                    "Moderate Risk",
                    "High Risk"
                ],
                title=None,
                axis=alt.Axis(labelAngle=0)
            ),
            y=alt.Y(
                "Future_Return:Q",
                title="Subsequent return",
                axis=alt.Axis(format=".0%")
            ),
            color=alt.Color(
                "Risk_Group:N",
                scale=alt.Scale(
                    domain=[
                        "Lower Risk",
                        "Moderate Risk",
                        "High Risk"
                    ],
                    range=[
                        "#8298AC",
                        "#416F76",
                        "#233F58"
                    ]
                ),
                legend=None
            )
        ).properties(height=350)

        st.altair_chart(
            mv_chart(distribution),
            use_container_width=True,
            theme=None
        )

        st.caption(
            "Boxes represent the middle 50% of returns. "
            "The central line represents the median. "
            "Points beyond the whiskers represent "
            "potential outliers."
        )

        # ------------------------------------------
        # RISK GROUP PERFORMANCE SPREAD
        # ------------------------------------------

        st.subheader("Risk Group Performance Spread")

        low = performance.loc[
            "Lower Risk", "Median_Return"
        ]

        high = performance.loc[
            "High Risk", "Median_Return"
        ]

        spread = low - high

        a, b, c = st.columns(3)

        a.metric(
            "Lower Risk Median",
            f"{low:.2%}" if pd.notna(low) else "N/A"
        )

        b.metric(
            "High Risk Median",
            f"{high:.2%}" if pd.notna(high) else "N/A"
        )

        c.metric(
            "Median Return Spread",
            f"{spread*100:.2f} pp"
            if pd.notna(spread) else "N/A"
        )

        st.caption(
            "Spread = lower-risk median return minus "
            "high-risk median return. This is a descriptive "
            "comparison, not a simulated trading strategy."
        )

        # ------------------------------------------
        # AUTOMATED MODEL INTERPRETATION
        # ------------------------------------------

        st.subheader("Quantitative Model Interpretation")

        if pd.isna(correlation):

            st.info(
                "Insufficient observations to evaluate "
                "the predictive relationship."
            )

        elif correlation < -0.10:

            st.info(
                f"The Spearman correlation is "
                f"{correlation:.3f}. Higher financial risk "
                "scores were associated with weaker "
                "subsequent benchmark-relative returns. "
                "The direction supports the screening "
                "hypothesis, but further validation "
                "is required."
            )

        elif correlation > 0.10:

            st.info(
                f"The Spearman correlation is "
                f"{correlation:.3f}. Higher financial risk "
                "scores were associated with stronger "
                "subsequent benchmark-relative returns. "
                "This contradicts the intended screening "
                "hypothesis for the selected sample."
            )

        else:

            st.info(
                f"The Spearman correlation is "
                f"{correlation:.3f}, indicating little "
                "monotonic association between financial "
                "risk scores and subsequent relative "
                "returns. Predictive effectiveness "
                "has not been established."
            )

        if pd.notna(spread):

            if spread > 0:

                st.write(
                    f"Lower-risk observations achieved a "
                    f"median return {spread*100:.2f} "
                    "percentage points higher than "
                    "high-risk observations."
                )

            elif spread < 0:

                st.write(
                    f"High-risk observations achieved a "
                    f"median return {abs(spread)*100:.2f} "
                    "percentage points higher than "
                    "lower-risk observations."
                )

            else:

                st.write(
                    "The two risk groups had identical "
                    "median returns."
                )

        # ------------------------------------------
        # SENSITIVITY ANALYSIS
        # ------------------------------------------

        st.subheader("Outlier Sensitivity Analysis")

        sensitivity_results = []

        for cutoff in [0, 0.01, 0.05]:

            test = original_sample.copy()

            if cutoff > 0:

                lower = test["Future_Return"].quantile(
                    cutoff
                )

                upper = test["Future_Return"].quantile(
                    1-cutoff
                )

                test = test[
                    test["Future_Return"].between(
                        lower, upper
                    )
                ]

            corr = test[
                ["Risk_Score", excess]
            ].corr(method="spearman").iloc[0, 1]

            sensitivity_results.append({
                "Treatment": (
                    "Full sample" if cutoff == 0
                    else f"Trim {cutoff:.0%} from each tail"
                ),
                "Observations": len(test),
                "Mean Return": test["Future_Return"].mean(),
                "Median Return": test["Future_Return"].median(),
                "Mean Excess Return": test[excess].mean(),
                "Spearman Correlation": corr
            })

        sensitivity = pd.DataFrame(
            sensitivity_results
        )

        st.dataframe(
            sensitivity.style.format({
                "Mean Return": "{:.2%}",
                "Median Return": "{:.2%}",
                "Mean Excess Return": "{:.2%}",
                "Spearman Correlation": "{:.3f}"
            }, na_rep="N/A"),
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "Sensitivity analysis examines whether "
            "conclusions change when extreme realized "
            "returns are excluded. Trimming is an "
            "ex-post diagnostic, not a tradable rule."
        )

        # ------------------------------------------
        # METHODOLOGY
        # ------------------------------------------

        with st.expander(
            "Advanced Backtesting Methodology"
        ):

            st.markdown("""
            **Spearman rank correlation**

            Measures the direction and strength of a
            monotonic relationship between historical
            risk scores and subsequent excess returns.

            **Benchmark outperformance rate**

            Number of observations with positive excess
            returns divided by total valid observations.

            **Median return spread**

            Lower-risk median return minus high-risk
            median return.

            **Sensitivity analysis**

            Compares the full historical sample with
            samples excluding the most extreme 1%
            and 5% of observations from each tail.

            **Research limitations**

            - Historical financial availability dates
              are estimated using a 120-day delay.
            - Survivorship and selection bias may exist.
            - Financial statements may be restated.
            - Repeated company observations are not
              statistically independent.
            - Transaction costs, borrowing costs and
              currency adjustments are not included.
            - The historical model does not replicate
              the complete current composite score.
            - Newly added financial models and tickers
              have not been independently backtested.
            - Correlation interpretation thresholds
              are descriptive, not significance tests.
            - Historical associations do not establish
              future predictive effectiveness.

            Results are intended for educational
            quantitative financial research.
            """)

        st.download_button(
            "Download Advanced Backtest Results",
            sample.to_csv(index=False),
            "medivalue_validation_results.csv",
            "text/csv",
            key="validation_download"
        )

else:

    st.info("Historical backtesting dataset unavailable.")
