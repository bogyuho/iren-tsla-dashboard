"""
IREN & TSLA 투자 대시보드
실행: streamlit run app.py
"""

import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from datetime import datetime, timedelta
import html as html_mod
import requests
from xml.etree import ElementTree

# ──────────────────────────────────────────────
# 페이지 설정
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="IREN & TSLA 대시보드",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ──────────────────────────────────────────────
# 커스텀 CSS
# ──────────────────────────────────────────────
st.markdown("""
<style>
    /* 전체 배경 */
    .stApp {
        background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 50%, #16213e 100%);
    }

    /* 메인 컨테이너 */
    .main .block-container {
        padding-top: 1.5rem;
        max-width: 1400px;
    }

    /* 헤더 */
    .dashboard-header {
        text-align: center;
        padding: 0.5rem 0 1.5rem 0;
    }
    .dashboard-header h1 {
        background: linear-gradient(90deg, #00d2ff, #7b2ff7);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.2rem;
        font-weight: 800;
        margin-bottom: 0.2rem;
    }
    .dashboard-header p {
        color: #8892b0;
        font-size: 0.9rem;
    }

    /* 주가 카드 */
    .stock-card {
        background: linear-gradient(145deg, #1e1e30, #252540);
        border: 1px solid #2a2a4a;
        border-radius: 16px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 4px 20px rgba(0,0,0,0.3);
        transition: transform 0.2s, box-shadow 0.2s;
    }
    .stock-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 30px rgba(123,47,247,0.15);
    }
    .stock-card .ticker {
        font-size: 1.1rem;
        font-weight: 700;
        color: #e6e6ff;
        letter-spacing: 1px;
    }
    .stock-card .company {
        font-size: 0.8rem;
        color: #8892b0;
        margin-bottom: 0.8rem;
    }
    .stock-card .price {
        font-size: 2.2rem;
        font-weight: 800;
        color: #ffffff;
    }
    .stock-card .change-up {
        color: #00e676;
        font-size: 1.1rem;
        font-weight: 600;
    }
    .stock-card .change-down {
        color: #ff5252;
        font-size: 1.1rem;
        font-weight: 600;
    }

    /* 지표 카드 */
    .metric-card {
        background: rgba(30, 30, 48, 0.7);
        border: 1px solid #2a2a4a;
        border-radius: 12px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.6rem;
    }
    .metric-card .label {
        font-size: 0.75rem;
        color: #8892b0;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .metric-card .value {
        font-size: 1.2rem;
        font-weight: 700;
        color: #e6e6ff;
    }

    /* 뉴스 카드 */
    .news-item {
        background: rgba(30, 30, 48, 0.5);
        border-left: 3px solid #7b2ff7;
        border-radius: 0 10px 10px 0;
        padding: 0.8rem 1rem;
        margin-bottom: 0.5rem;
        transition: background 0.2s;
    }
    .news-item:hover {
        background: rgba(40, 40, 68, 0.7);
    }
    .news-item a {
        color: #c8c8ff;
        text-decoration: none;
        font-size: 0.9rem;
        font-weight: 500;
    }
    .news-item .news-time {
        color: #6a6a9a;
        font-size: 0.75rem;
    }

    /* 시그널 뱃지 */
    .signal-bullish {
        display: inline-block;
        background: rgba(0, 230, 118, 0.15);
        color: #00e676;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        border: 1px solid rgba(0, 230, 118, 0.3);
    }
    .signal-bearish {
        display: inline-block;
        background: rgba(255, 82, 82, 0.15);
        color: #ff5252;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        border: 1px solid rgba(255, 82, 82, 0.3);
    }
    .signal-neutral {
        display: inline-block;
        background: rgba(255, 215, 0, 0.15);
        color: #ffd700;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        border: 1px solid rgba(255, 215, 0, 0.3);
    }

    /* 섹션 제목 */
    .section-title {
        color: #c8c8ff;
        font-size: 1.1rem;
        font-weight: 700;
        margin: 1.2rem 0 0.8rem 0;
        padding-bottom: 0.4rem;
        border-bottom: 1px solid #2a2a4a;
    }

    /* 로보택시 링크 카드 */
    .robotaxi-card {
        background: linear-gradient(145deg, #1a2a1a, #1e3e1e);
        border: 1px solid #2a4a2a;
        border-radius: 16px;
        padding: 1.2rem;
        text-align: center;
        margin-bottom: 1rem;
    }
    .robotaxi-card a {
        color: #00e676;
        font-size: 1rem;
        font-weight: 600;
        text-decoration: none;
    }

    /* BTC 카드 */
    .btc-card {
        background: linear-gradient(145deg, #2a1a00, #3e2a00);
        border: 1px solid #4a3a1a;
        border-radius: 16px;
        padding: 1.2rem;
        margin-bottom: 1rem;
    }

    /* Streamlit 기본 요소 숨기기 */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    /* 탭 스타일 */
    .stTabs [data-baseweb="tab-list"] {
        gap: 2px;
        background: rgba(30, 30, 48, 0.5);
        border-radius: 10px;
        padding: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        color: #8892b0;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background: rgba(123, 47, 247, 0.2);
        color: #c8c8ff;
    }
</style>
""", unsafe_allow_html=True)


# ──────────────────────────────────────────────
# 데이터 로딩 (캐시)
# ──────────────────────────────────────────────
@st.cache_data(ttl=300)
def load_stock_data(ticker, period="6mo"):
    """주가 데이터 + 기술 지표 계산"""
    stock = yf.Ticker(ticker)
    hist = stock.history(period=period)
    if hist.empty:
        return None, None

    # 이동평균선
    hist["MA50"] = hist["Close"].rolling(50).mean()
    hist["MA200"] = hist["Close"].rolling(200).mean()
    hist["MA20"] = hist["Close"].rolling(20).mean()

    # RSI (14일)
    delta = hist["Close"].diff()
    gain = delta.where(delta > 0, 0).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / loss
    hist["RSI"] = 100 - (100 / (1 + rs))

    # MACD
    ema12 = hist["Close"].ewm(span=12, adjust=False).mean()
    ema26 = hist["Close"].ewm(span=26, adjust=False).mean()
    hist["MACD"] = ema12 - ema26
    hist["MACD_Signal"] = hist["MACD"].ewm(span=9, adjust=False).mean()
    hist["MACD_Hist"] = hist["MACD"] - hist["MACD_Signal"]

    # 볼린저 밴드
    hist["BB_Mid"] = hist["MA20"]
    hist["BB_Upper"] = hist["BB_Mid"] + 2 * hist["Close"].rolling(20).std()
    hist["BB_Lower"] = hist["BB_Mid"] - 2 * hist["Close"].rolling(20).std()

    # 거래량 이동평균
    hist["Vol_MA20"] = hist["Volume"].rolling(20).mean()

    info = stock.info
    return hist, info


@st.cache_data(ttl=300)
def load_btc_data():
    """비트코인 데이터"""
    btc = yf.Ticker("BTC-USD")
    hist = btc.history(period="5d")
    info = btc.info
    return hist, info


@st.cache_data(ttl=600)
def load_news(ticker):
    """Yahoo Finance RSS 뉴스"""
    url = f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={ticker}&region=US&lang=en-US"
    try:
        resp = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        root = ElementTree.fromstring(resp.content)
        items = []
        for item in root.findall(".//item")[:8]:
            title = item.findtext("title", "")
            link = item.findtext("link", "")
            pub = item.findtext("pubDate", "")
            items.append({"title": title, "link": link, "pubDate": pub})
        return items
    except Exception:
        return []


# ──────────────────────────────────────────────
# 헬퍼 함수
# ──────────────────────────────────────────────
def fmt_num(n, prefix="", suffix="", decimals=2):
    """숫자 포맷팅"""
    if n is None or (isinstance(n, float) and pd.isna(n)):
        return "N/A"
    if abs(n) >= 1e12:
        return f"{prefix}{n/1e12:.{decimals}f}T{suffix}"
    if abs(n) >= 1e9:
        return f"{prefix}{n/1e9:.{decimals}f}B{suffix}"
    if abs(n) >= 1e6:
        return f"{prefix}{n/1e6:.{decimals}f}M{suffix}"
    return f"{prefix}{n:,.{decimals}f}{suffix}"


def get_ma_signal(hist):
    """MA 크로스 시그널 판단"""
    if hist is None or len(hist) < 200:
        return "neutral", "데이터 부족"

    last = hist.iloc[-1]
    ma50 = last.get("MA50")
    ma200 = last.get("MA200")
    price = last["Close"]

    if pd.isna(ma50) or pd.isna(ma200):
        return "neutral", "MA 계산 중"

    # 골든크로스 / 데드크로스 체크 (최근 5일)
    recent = hist.tail(5)
    ma50_recent = recent["MA50"]
    ma200_recent = recent["MA200"]

    if ma50_recent.iloc[-1] > ma200_recent.iloc[-1] and ma50_recent.iloc[0] <= ma200_recent.iloc[0]:
        return "bullish", "골든크로스 발생!"

    if ma50_recent.iloc[-1] < ma200_recent.iloc[-1] and ma50_recent.iloc[0] >= ma200_recent.iloc[0]:
        return "bearish", "데드크로스 발생!"

    if price > ma50 > ma200:
        return "bullish", "상승 추세 (가격 > 50MA > 200MA)"
    elif price < ma50 < ma200:
        return "bearish", "하락 추세 (가격 < 50MA < 200MA)"
    elif price > ma200 and price < ma50:
        return "neutral", "조정 구간 (200MA 위, 50MA 아래)"
    else:
        return "neutral", "횡보 구간"


def get_rsi_signal(rsi_val):
    """RSI 시그널"""
    if pd.isna(rsi_val):
        return "neutral", "N/A"
    if rsi_val >= 70:
        return "bearish", f"과매수 ({rsi_val:.0f})"
    elif rsi_val <= 30:
        return "bullish", f"과매도 ({rsi_val:.0f})"
    else:
        return "neutral", f"중립 ({rsi_val:.0f})"


def get_volume_signal(hist):
    """거래량 시그널"""
    if hist is None or len(hist) < 20:
        return "neutral", "데이터 부족"

    last_vol = hist["Volume"].iloc[-1]
    avg_vol = hist["Vol_MA20"].iloc[-1]

    if pd.isna(avg_vol) or avg_vol == 0:
        return "neutral", "N/A"

    ratio = last_vol / avg_vol
    if ratio > 1.5:
        return "bullish" if hist["Close"].iloc[-1] > hist["Close"].iloc[-2] else "bearish", f"거래량 폭증 ({ratio:.1f}x)"
    elif ratio > 1.2:
        return "neutral", f"거래량 증가 ({ratio:.1f}x)"
    elif ratio < 0.5:
        return "neutral", f"거래량 감소 ({ratio:.1f}x)"
    else:
        return "neutral", f"보통 ({ratio:.1f}x)"


def render_signal_badge(signal_type, text):
    """시그널 뱃지 HTML"""
    return f'<span class="signal-{signal_type}">{text}</span>'


def render_stock_card(ticker, name, price, change, change_pct):
    """주가 카드 렌더링"""
    change_class = "change-up" if change >= 0 else "change-down"
    arrow = "▲" if change >= 0 else "▼"
    sign = "+" if change >= 0 else ""
    safe_name = html_mod.escape(str(name))

    return f"""
    <div class="stock-card">
        <div class="ticker">{html_mod.escape(str(ticker))}</div>
        <div class="company">{safe_name}</div>
        <div class="price">${price:,.2f}</div>
        <div class="{change_class}">
            {arrow} {sign}{change:,.2f} ({sign}{change_pct:.2f}%)
        </div>
    </div>
    """


def render_metric(label, value):
    """지표 카드 렌더링"""
    return f"""
    <div class="metric-card">
        <div class="label">{label}</div>
        <div class="value">{value}</div>
    </div>
    """


def create_chart(hist, ticker, show_bb=False):
    """캔들스틱 + MA + 거래량 차트"""
    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.55, 0.25, 0.20],
        subplot_titles=None,
    )

    # 캔들스틱
    fig.add_trace(
        go.Candlestick(
            x=hist.index,
            open=hist["Open"],
            high=hist["High"],
            low=hist["Low"],
            close=hist["Close"],
            name="가격",
            increasing_line_color="#00e676",
            decreasing_line_color="#ff5252",
            increasing_fillcolor="#00e676",
            decreasing_fillcolor="#ff5252",
        ),
        row=1, col=1,
    )

    # MA50
    fig.add_trace(
        go.Scatter(
            x=hist.index, y=hist["MA50"],
            name="50일 MA",
            line=dict(color="#ffd700", width=1.5),
        ),
        row=1, col=1,
    )

    # MA200
    fig.add_trace(
        go.Scatter(
            x=hist.index, y=hist["MA200"],
            name="200일 MA",
            line=dict(color="#ff6b6b", width=1.5),
        ),
        row=1, col=1,
    )

    # 볼린저 밴드
    if show_bb:
        fig.add_trace(
            go.Scatter(
                x=hist.index, y=hist["BB_Upper"],
                name="BB 상단",
                line=dict(color="rgba(123,47,247,0.3)", width=1, dash="dot"),
            ),
            row=1, col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=hist.index, y=hist["BB_Lower"],
                name="BB 하단",
                line=dict(color="rgba(123,47,247,0.3)", width=1, dash="dot"),
                fill="tonexty",
                fillcolor="rgba(123,47,247,0.05)",
            ),
            row=1, col=1,
        )

    # 거래량
    colors = ["#00e676" if c >= o else "#ff5252"
              for c, o in zip(hist["Close"], hist["Open"])]
    fig.add_trace(
        go.Bar(
            x=hist.index, y=hist["Volume"],
            name="거래량",
            marker_color=colors,
            opacity=0.7,
        ),
        row=2, col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=hist.index, y=hist["Vol_MA20"],
            name="20일 평균",
            line=dict(color="#ffd700", width=1),
        ),
        row=2, col=1,
    )

    # RSI
    fig.add_trace(
        go.Scatter(
            x=hist.index, y=hist["RSI"],
            name="RSI",
            line=dict(color="#00d2ff", width=1.5),
        ),
        row=3, col=1,
    )
    fig.add_hline(y=70, line_dash="dash", line_color="#ff5252",
                  opacity=0.5, row=3, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color="#00e676",
                  opacity=0.5, row=3, col=1)

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,15,26,0.8)",
        height=620,
        margin=dict(l=0, r=0, t=30, b=0),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=10, color="#8892b0"),
        ),
        xaxis_rangeslider_visible=False,
        yaxis=dict(title=None, gridcolor="rgba(42,42,74,0.5)"),
        yaxis2=dict(title=None, gridcolor="rgba(42,42,74,0.5)"),
        yaxis3=dict(title=None, gridcolor="rgba(42,42,74,0.5)",
                    range=[0, 100]),
        xaxis3=dict(gridcolor="rgba(42,42,74,0.5)"),
    )

    # x축 주말 갭 제거
    fig.update_xaxes(
        rangebreaks=[dict(bounds=["sat", "mon"])],
        gridcolor="rgba(42,42,74,0.3)",
    )

    return fig


# ──────────────────────────────────────────────
# 메인 대시보드
# ──────────────────────────────────────────────

# 헤더
st.markdown("""
<div class="dashboard-header">
    <h1>IREN & TSLA 투자 대시보드</h1>
    <p>실시간 주가 · 기술적 분석 · 뉴스 · 시그널</p>
</div>
""", unsafe_allow_html=True)

# 데이터 로딩
with st.spinner("데이터 로딩 중..."):
    iren_hist, iren_info = load_stock_data("IREN", period="1y")
    tsla_hist, tsla_info = load_stock_data("TSLA", period="1y")
    btc_hist, btc_info = load_btc_data()
    iren_news = load_news("IREN")
    tsla_news = load_news("TSLA")

# ──── 상단: 주가 카드 (3열) ────
col1, col2, col3 = st.columns([1, 1, 1])

with col1:
    if iren_info:
        price = iren_info.get("currentPrice") or iren_info.get("regularMarketPrice", 0)
        prev = iren_info.get("previousClose") or iren_info.get("regularMarketPreviousClose", 0)
        change = price - prev if prev else 0
        pct = (change / prev * 100) if prev else 0
        st.markdown(render_stock_card(
            "IREN", iren_info.get("shortName", "IREN Ltd"),
            price, change, pct
        ), unsafe_allow_html=True)

with col2:
    if tsla_info:
        price = tsla_info.get("currentPrice") or tsla_info.get("regularMarketPrice", 0)
        prev = tsla_info.get("previousClose") or tsla_info.get("regularMarketPreviousClose", 0)
        change = price - prev if prev else 0
        pct = (change / prev * 100) if prev else 0
        st.markdown(render_stock_card(
            "TSLA", tsla_info.get("shortName", "Tesla, Inc."),
            price, change, pct
        ), unsafe_allow_html=True)

with col3:
    if btc_info:
        price = btc_info.get("regularMarketPrice", 0) or (
            btc_hist["Close"].iloc[-1] if btc_hist is not None and len(btc_hist) > 0 else 0
        )
        prev = btc_info.get("previousClose") or btc_info.get("regularMarketPreviousClose", 0)
        change = price - prev if prev else 0
        pct = (change / prev * 100) if prev else 0
        st.markdown(f"""
        <div class="btc-card">
            <div class="stock-card" style="background:transparent;border:none;padding:0;box-shadow:none;">
                <div class="ticker">BTC-USD</div>
                <div class="company">Bitcoin (IREN 연동)</div>
                <div class="price">${price:,.0f}</div>
                <div class="{'change-up' if change >= 0 else 'change-down'}">
                    {'▲' if change >= 0 else '▼'} {'+'if change >= 0 else ''}{change:,.0f} ({'+'if change >= 0 else ''}{pct:.2f}%)
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

# ──── 시그널 요약 ────
st.markdown('<div class="section-title">📡 시그널 요약</div>', unsafe_allow_html=True)

sig_col1, sig_col2 = st.columns(2)

with sig_col1:
    st.markdown("**IREN**", unsafe_allow_html=True)
    if iren_hist is not None:
        ma_sig, ma_txt = get_ma_signal(iren_hist)
        rsi_sig, rsi_txt = get_rsi_signal(iren_hist["RSI"].iloc[-1])
        vol_sig, vol_txt = get_volume_signal(iren_hist)
        st.markdown(
            f"- MA 추세: {render_signal_badge(ma_sig, ma_txt)}<br>"
            f"- RSI: {render_signal_badge(rsi_sig, rsi_txt)}<br>"
            f"- 거래량: {render_signal_badge(vol_sig, vol_txt)}",
            unsafe_allow_html=True,
        )

with sig_col2:
    st.markdown("**TSLA**", unsafe_allow_html=True)
    if tsla_hist is not None:
        ma_sig, ma_txt = get_ma_signal(tsla_hist)
        rsi_sig, rsi_txt = get_rsi_signal(tsla_hist["RSI"].iloc[-1])
        vol_sig, vol_txt = get_volume_signal(tsla_hist)
        st.markdown(
            f"- MA 추세: {render_signal_badge(ma_sig, ma_txt)}<br>"
            f"- RSI: {render_signal_badge(rsi_sig, rsi_txt)}<br>"
            f"- 거래량: {render_signal_badge(vol_sig, vol_txt)}",
            unsafe_allow_html=True,
        )

# ──── 차트 탭 ────
st.markdown('<div class="section-title">📈 기술적 분석</div>', unsafe_allow_html=True)

chart_tab1, chart_tab2 = st.tabs(["IREN", "TSLA"])

with chart_tab1:
    if iren_hist is not None:
        show_bb_iren = st.checkbox("볼린저 밴드", key="bb_iren")
        fig = create_chart(iren_hist.tail(120), "IREN", show_bb=show_bb_iren)
        st.plotly_chart(fig, use_container_width=True)

with chart_tab2:
    if tsla_hist is not None:
        show_bb_tsla = st.checkbox("볼린저 밴드", key="bb_tsla")
        fig = create_chart(tsla_hist.tail(120), "TSLA", show_bb=show_bb_tsla)
        st.plotly_chart(fig, use_container_width=True)

# ──── 핵심 지표 (리스트 형식) ────
st.markdown('<div class="section-title">📊 핵심 지표</div>', unsafe_allow_html=True)

met_col1, met_col2 = st.columns(2)

with met_col1:
    st.markdown("**IREN**")
    if iren_info:
        st.markdown(render_metric("시가총액", fmt_num(iren_info.get("marketCap"), prefix="$")), unsafe_allow_html=True)
        st.markdown(render_metric("P/E (Forward)", fmt_num(iren_info.get("forwardPE"), decimals=1) + "x" if iren_info.get("forwardPE") else "N/A"), unsafe_allow_html=True)
        st.markdown(render_metric("EV/EBITDA", fmt_num(iren_info.get("enterpriseToEbitda"), decimals=1) + "x" if iren_info.get("enterpriseToEbitda") else "N/A"), unsafe_allow_html=True)
        hi52 = iren_info.get("fiftyTwoWeekHigh", 0)
        lo52 = iren_info.get("fiftyTwoWeekLow", 0)
        st.markdown(render_metric("52주 레인지", f"${lo52:,.2f} — ${hi52:,.2f}"), unsafe_allow_html=True)
        avg_vol = iren_info.get("averageVolume")
        st.markdown(render_metric("평균 거래량", fmt_num(avg_vol) if avg_vol else "N/A"), unsafe_allow_html=True)
        beta = iren_info.get("beta")
        st.markdown(render_metric("베타", f"{beta:.2f}" if beta else "N/A"), unsafe_allow_html=True)

with met_col2:
    st.markdown("**TSLA**")
    if tsla_info:
        st.markdown(render_metric("시가총액", fmt_num(tsla_info.get("marketCap"), prefix="$")), unsafe_allow_html=True)
        st.markdown(render_metric("P/E (Forward)", fmt_num(tsla_info.get("forwardPE"), decimals=1) + "x" if tsla_info.get("forwardPE") else "N/A"), unsafe_allow_html=True)
        st.markdown(render_metric("EV/EBITDA", fmt_num(tsla_info.get("enterpriseToEbitda"), decimals=1) + "x" if tsla_info.get("enterpriseToEbitda") else "N/A"), unsafe_allow_html=True)
        hi52 = tsla_info.get("fiftyTwoWeekHigh", 0)
        lo52 = tsla_info.get("fiftyTwoWeekLow", 0)
        st.markdown(render_metric("52주 레인지", f"${lo52:,.2f} — ${hi52:,.2f}"), unsafe_allow_html=True)
        avg_vol = tsla_info.get("averageVolume")
        st.markdown(render_metric("평균 거래량", fmt_num(avg_vol) if avg_vol else "N/A"), unsafe_allow_html=True)
        beta = tsla_info.get("beta")
        st.markdown(render_metric("베타", f"{beta:.2f}" if beta else "N/A"), unsafe_allow_html=True)

# ──── 뉴스 ────
st.markdown('<div class="section-title">📰 최신 뉴스</div>', unsafe_allow_html=True)

news_col1, news_col2 = st.columns(2)

with news_col1:
    st.markdown("**IREN**")
    if iren_news:
        for item in iren_news[:6]:
            pub = html_mod.escape(item["pubDate"][:16]) if item["pubDate"] else ""
            safe_title = html_mod.escape(item["title"])
            safe_link = html_mod.escape(item["link"])
            st.markdown(
                f'<div class="news-item">'
                f'<a href="{safe_link}" target="_blank">{safe_title}</a><br>'
                f'<span class="news-time">{pub}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
    else:
        st.markdown("뉴스를 불러올 수 없습니다.", unsafe_allow_html=True)

with news_col2:
    st.markdown("**TSLA**")
    if tsla_news:
        for item in tsla_news[:6]:
            pub = html_mod.escape(item["pubDate"][:16]) if item["pubDate"] else ""
            safe_title = html_mod.escape(item["title"])
            safe_link = html_mod.escape(item["link"])
            st.markdown(
                f'<div class="news-item">'
                f'<a href="{safe_link}" target="_blank">{safe_title}</a><br>'
                f'<span class="news-time">{pub}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
    else:
        st.markdown("뉴스를 불러올 수 없습니다.", unsafe_allow_html=True)

# ──── 로보택시 트래커 ────
st.markdown('<div class="section-title">🚕 로보택시 트래커</div>', unsafe_allow_html=True)
st.markdown("""
<div class="robotaxi-card">
    <div style="font-size:1.5rem; margin-bottom:0.5rem;">🤖🚗</div>
    <a href="https://robotaxitracker.com" target="_blank">
        robotaxitracker.com 바로가기 →
    </a>
    <div style="color:#8892b0; font-size:0.8rem; margin-top:0.5rem;">
        테슬라 로보택시 실시간 진행상황 추적
    </div>
</div>
""", unsafe_allow_html=True)

# ──── 푸터 ────
now = datetime.now().strftime("%Y-%m-%d %H:%M")
st.markdown(f"""
<div style="text-align:center; color:#4a4a6a; font-size:0.75rem; padding:2rem 0 1rem 0;">
    마지막 업데이트: {now} · 데이터: Yahoo Finance · 5분 캐시
    <br>투자 판단의 책임은 본인에게 있습니다
</div>
""", unsafe_allow_html=True)
