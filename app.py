"""
투자 커맨드 센터 v4.0
실시간 가격 + 큐레이션된 분석 하이브리드
- data.yaml: 분석/테시스/킬조건 (Claude가 업데이트)
- yfinance/FRED/CNN: 실시간 가격/매크로 (자동)
- streamlit-autorefresh: 5분마다 자동 갱신
"""

import os

_CERT = "C:/ProgramData/cacert.pem"
if os.path.exists(_CERT):
    os.environ["CURL_CA_BUNDLE"] = _CERT
    os.environ["SSL_CERT_FILE"] = _CERT
    os.environ["REQUESTS_CA_BUNDLE"] = _CERT

import streamlit as st
import yaml
import requests
from datetime import datetime, date, timezone, timedelta
from pathlib import Path

try:
    import yfinance as yf

    YF_OK = True
except ImportError:
    YF_OK = False

try:
    from streamlit_autorefresh import st_autorefresh

    AR_OK = True
except ImportError:
    AR_OK = False

# ── 페이지 설정 ──
st.set_page_config(
    page_title="커맨드 센터",
    page_icon="🚦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── 5분마다 자동 새로고침 ──
if AR_OK:
    st_autorefresh(interval=5 * 60 * 1000, key="auto_refresh")

# ── 데이터 로드 ──
DATA_PATH = Path(__file__).parent / "data.yaml"
CONF_PATH = Path(__file__).parent / "config.yaml"
KST = timezone(timedelta(hours=9))


@st.cache_data(ttl=60)
def load_yaml(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


data = load_yaml(str(DATA_PATH))
conf = load_yaml(str(CONF_PATH))


# ══════════════════════════════════════════════
# 실시간 데이터 페처
# ══════════════════════════════════════════════
@st.cache_data(ttl=300)
def fetch_prices():
    """yfinance로 실시간 시세 조회 (5분 캐시)"""
    if not YF_OK:
        return {}, {}
    tmap = {
        "TSLA": "TSLA",
        "IREN": "IREN",
        "VIX": "^VIX",
        "WTI": "CL=F",
        "SP500": "^GSPC",
        "USDKRW": "KRW=X",
        "TNX": "^TNX",
    }
    prices, chg = {}, {}
    try:
        df = yf.download(list(tmap.values()), period="5d", progress=False)
        if df.empty:
            return {}, {}
        for key, sym in tmap.items():
            try:
                col = df["Close"][sym].dropna()
                if len(col) >= 1:
                    prices[key] = round(float(col.iloc[-1]), 2)
                if len(col) >= 2:
                    prev = float(col.iloc[-2])
                    chg[key] = round((prices[key] - prev) / prev * 100, 2)
                else:
                    chg[key] = 0.0
            except Exception:
                pass
    except Exception:
        pass
    # TNX: Yahoo sometimes returns ×10 (42.5 = 4.25%)
    if "TNX" in prices and prices["TNX"] > 20:
        prices["TNX"] = round(prices["TNX"] / 10, 2)
    return prices, chg


@st.cache_data(ttl=600)
def fetch_fear_greed():
    """CNN Fear & Greed Index (10분 캐시)"""
    try:
        r = requests.get(
            "https://production.dataviz.cnn.io/index/fearandgreed/graphdata",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5,
        )
        if r.ok:
            d = r.json()
            s = d.get("fear_and_greed", {}).get("score")
            t = d.get("fear_and_greed", {}).get("rating", "")
            if s is not None:
                return round(s), t
    except Exception:
        pass
    return None, None


@st.cache_data(ttl=600)
def fetch_hy_spread(api_key):
    """FRED HY 스프레드 (10분 캐시)"""
    if not api_key:
        return None
    try:
        r = requests.get(
            "https://api.stlouisfed.org/fred/series/observations",
            params={
                "series_id": "BAMLH0A0HYM2",
                "api_key": api_key,
                "sort_order": "desc",
                "limit": "1",
                "file_type": "json",
            },
            timeout=5,
        )
        if r.ok:
            obs = r.json().get("observations", [])
            if obs and obs[0]["value"] != ".":
                return round(float(obs[0]["value"]) * 100)
    except Exception:
        pass
    return None


# ── 데이터 가져오기 ──
prices, chg = fetch_prices()
fg_score, fg_text = fetch_fear_greed()
try:
    fred_key = st.secrets["FRED_API_KEY"]
except (KeyError, FileNotFoundError):
    fred_key = conf.get("fred_api_key", "")
hy_bp = fetch_hy_spread(fred_key)
is_live = bool(prices)
now_kst = datetime.now(KST).strftime("%m/%d %H:%M KST")

# ── 실시간 값 (fallback: data.yaml) ──
tsla_p = prices.get("TSLA", data["stocks"]["TSLA"]["price"])
iren_p = prices.get("IREN", data["stocks"]["IREN"]["price"])
vix_v = prices.get("VIX", data["signals"]["items"]["vix"]["current"])
wti_v = prices.get("WTI", 101)
sp500_v = prices.get("SP500", data["signals"]["items"]["sp500"]["current"])
usdkrw_v = prices.get("USDKRW", 1510)
tnx_v = prices.get("TNX", 4.2)
fg_v = fg_score if fg_score is not None else data["signals"]["items"]["fear_greed"]["current"]
hy_v = hy_bp if hy_bp is not None else data["signals"]["items"]["hy_spread"]["current"]

# ── 포트폴리오 계산 ──
pf = conf.get("portfolio", {})
tsla_sh = pf.get("tsla", {}).get("shares", 839)
tsla_cb = pf.get("tsla", {}).get("cost_basis", 223.88)
iren_sh = pf.get("iren", {}).get("shares", 870)
iren_cb = pf.get("iren", {}).get("cost_basis", 39.35)
loan_krw = pf.get("loan_krw", 40000000)

tsla_val = tsla_sh * tsla_p
iren_val = iren_sh * iren_p
total_usd = tsla_val + iren_val
total_krw = total_usd * usdkrw_v
net_krw = total_krw - loan_krw
tsla_pnl = (tsla_p - tsla_cb) / tsla_cb * 100
iren_pnl = (iren_p - iren_cb) / iren_cb * 100
total_pnl = (total_usd - (tsla_sh * tsla_cb + iren_sh * iren_cb)) / (
    tsla_sh * tsla_cb + iren_sh * iren_cb
) * 100


# ── 헬퍼 ──
def pnl_color(v):
    return "#4ade80" if v >= 0 else "#f87171"


def pnl_arrow(v):
    return "▲" if v >= 0 else "▼"


def chg_html(key):
    """일일 변동 HTML"""
    c = chg.get(key)
    if c is None:
        return ""
    color = pnl_color(c)
    arrow = pnl_arrow(c)
    return f'<span style="color:{color}; font-size:0.78rem; font-weight:600;">{arrow} {c:+.1f}%</span>'


def fmt_krw(v):
    """억원 단위"""
    eok = v / 100_000_000
    return f"{eok:.2f}억"


def fmt_usd(v):
    if v >= 1_000_000:
        return f"${v/1_000_000:.1f}M"
    if v >= 1_000:
        return f"${v/1_000:.1f}K"
    return f"${v:.0f}"


BADGE_CLS = {"감내": "badge-g", "경계": "badge-y", "손절검토": "badge-r"}
RSK_CLS = {"감내": "rsk-g", "경계": "rsk-y", "손절검토": "rsk-r"}


def calc_progress(sig):
    c, t, b = sig["current"], sig["threshold"], sig["baseline"]
    if sig["direction"] == "above":
        d = t - b
        return max(0.0, min(1.0, (c - b) / d)) if d > 0 else 0.0
    d = b - t
    return max(0.0, min(1.0, (b - c) / d)) if d > 0 else 0.0


def is_triggered(sig):
    if sig["direction"] == "above":
        return sig["current"] >= sig["threshold"]
    return sig["current"] <= sig["threshold"]


def bar_color(pct):
    if pct < 0.4:
        return "#4ade80"
    if pct < 0.7:
        return "#facc15"
    return "#f87171"


def d_day(date_str):
    d = (datetime.strptime(date_str, "%Y-%m-%d").date() - date.today()).days
    if d > 0:
        return f"D-{d}"
    if d == 0:
        return "D-Day"
    return f"D+{abs(d)}"


# ══════════════════════════════════════════════
# CSS
# ══════════════════════════════════════════════
st.markdown(
    """
<style>
    .stApp {
        background: linear-gradient(135deg, #0a0a14 0%, #0e1117 100%);
    }
    .main .block-container {
        padding-top: 1rem;
        max-width: 1200px;
    }
    #MainMenu, footer, header { visibility: hidden; }

    .sec-hdr {
        font-size: 1.05rem;
        font-weight: 700;
        color: #cbd5e1;
        margin-bottom: 0.7rem;
    }

    /* 라이브 뱃지 */
    .live-dot {
        display: inline-block;
        width: 8px; height: 8px;
        border-radius: 50%;
        margin-right: 5px;
        animation: pulse 2s infinite;
    }
    .live-dot-on { background: #4ade80; }
    .live-dot-off { background: #f87171; }
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.4; }
    }

    /* 포트폴리오 바 */
    .pf-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: rgba(15, 23, 42, 0.9);
        border: 1px solid #1e293b;
        border-radius: 12px;
        padding: 0.8rem 1.5rem;
        margin-bottom: 0.8rem;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
    .pf-item { text-align: center; min-width: 100px; }
    .pf-label {
        color: #475569;
        font-size: 0.6rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .pf-value {
        font-size: 1.05rem;
        font-weight: 700;
        color: #e2e8f0;
    }
    .pf-sub { font-size: 0.75rem; }
    .pf-up { color: #4ade80; }
    .pf-down { color: #f87171; }
    .pf-divider {
        width: 1px;
        height: 35px;
        background: #1e293b;
    }

    /* 변화 로그 */
    .cl-item {
        color: #94a3b8;
        font-size: 0.85rem;
        padding: 0.25rem 0 0.25rem 0.8rem;
        border-left: 2px solid #1e293b;
        margin-bottom: 0.2rem;
    }
    .cl-date { color: #475569; font-weight: 600; }

    /* 종목 카드 */
    .stk-card {
        background: rgba(15, 23, 42, 0.9);
        border: 1px solid #1e293b;
        border-radius: 12px;
        padding: 1.2rem;
    }
    .stk-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 0.3rem;
    }
    .stk-ticker { font-size: 1.3rem; font-weight: 800; color: #e2e8f0; }
    .stk-price-row {
        display: flex;
        align-items: baseline;
        gap: 0.5rem;
        margin-bottom: 0.5rem;
    }
    .stk-price { font-size: 1.3rem; font-weight: 700; color: #e2e8f0; }
    .stk-pnl {
        display: flex;
        gap: 0.8rem;
        padding: 0.4rem 0.6rem;
        background: rgba(30, 41, 59, 0.5);
        border-radius: 8px;
        margin-bottom: 0.5rem;
    }
    .stk-pnl-item { font-size: 0.78rem; }
    .stk-pnl-label { color: #475569; }
    .badge {
        display: inline-block;
        padding: 0.15rem 0.6rem;
        border-radius: 20px;
        font-size: 0.73rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
    }
    .badge-g { background: rgba(34,197,94,0.12); color: #4ade80; border: 1px solid rgba(34,197,94,0.25); }
    .badge-y { background: rgba(234,179,8,0.12); color: #facc15; border: 1px solid rgba(234,179,8,0.25); }
    .badge-r { background: rgba(239,68,68,0.12); color: #f87171; border: 1px solid rgba(239,68,68,0.25); }
    .stk-lbl {
        color: #475569;
        font-size: 0.7rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-top: 0.6rem;
        margin-bottom: 0.2rem;
    }
    .stk-thesis { color: #cbd5e1; font-size: 0.85rem; line-height: 1.5; }
    .stk-kill { color: #fca5a5; font-size: 0.8rem; padding-left: 0.4rem; line-height: 1.7; }
    .stk-risk { color: #94a3b8; font-size: 0.8rem; padding-left: 0.4rem; line-height: 1.7; }
    .stk-cat {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-top: 0.6rem;
        padding: 0.45rem 0.7rem;
        background: rgba(59,130,246,0.07);
        border: 1px solid rgba(59,130,246,0.18);
        border-radius: 8px;
    }
    .cat-name { color: #93c5fd; font-size: 0.83rem; font-weight: 600; }
    .cat-dday { color: #60a5fa; font-size: 0.88rem; font-weight: 700; }

    /* 리스크 맵 */
    .rsk-card {
        background: rgba(15, 23, 42, 0.6);
        border-radius: 10px;
        padding: 0.7rem 1rem;
        margin-bottom: 0.4rem;
        border-left: 3px solid;
    }
    .rsk-g { border-left-color: #4ade80; }
    .rsk-y { border-left-color: #facc15; }
    .rsk-r { border-left-color: #f87171; }
    .rsk-trig { color: #e2e8f0; font-weight: 700; font-size: 0.88rem; }
    .rsk-imp { color: #94a3b8; font-size: 0.8rem; margin-top: 0.15rem; }
    .rsk-stat { color: #475569; font-size: 0.75rem; margin-top: 0.15rem; }
    .sub-lbl {
        color: #64748b;
        font-size: 0.72rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 0.3rem;
    }
    .exp-row { display: flex; justify-content: space-between; font-size: 0.8rem; }
    .exp-name { color: #94a3b8; }
    .exp-pct { color: #475569; }
    .exp-bg { height: 5px; background: #1e293b; border-radius: 3px; margin-top: 0.2rem; }
    .exp-fill { height: 100%; background: linear-gradient(90deg, #3b82f6, #8b5cf6); border-radius: 3px; }

    /* 컨텍스트 */
    .macro-row { display: flex; flex-wrap: wrap; gap: 0.4rem; }
    .macro-pill {
        background: rgba(15, 23, 42, 0.8);
        border: 1px solid #1e293b;
        border-radius: 8px;
        padding: 0.4rem 0.8rem;
    }
    .macro-k { color: #475569; font-size: 0.65rem; text-transform: uppercase; }
    .macro-v { color: #e2e8f0; font-size: 0.92rem; font-weight: 700; }
    .macro-chg { font-size: 0.72rem; font-weight: 600; }
    .geo-sum { color: #fbbf24; font-size: 0.88rem; font-weight: 600; margin: 0.7rem 0 0.3rem; }
    .ctx-item { color: #94a3b8; font-size: 0.83rem; padding-left: 0.4rem; line-height: 1.7; }

    /* 시그널 */
    .tl { text-align: center; padding: 0.8rem; border-radius: 12px; margin-bottom: 0.8rem; }
    .tl-g {
        background: linear-gradient(135deg, rgba(34,197,94,0.06), rgba(34,197,94,0.12));
        border: 2px solid rgba(34,197,94,0.25);
    }
    .tl-y {
        background: linear-gradient(135deg, rgba(234,179,8,0.06), rgba(234,179,8,0.12));
        border: 2px solid rgba(234,179,8,0.25);
    }
    .tl-r {
        background: linear-gradient(135deg, rgba(239,68,68,0.06), rgba(239,68,68,0.12));
        border: 2px solid rgba(239,68,68,0.25);
    }
    .tl-icon { font-size: 1.8rem; }
    .tl-txt { font-size: 1.15rem; font-weight: 800; margin-top: 0.2rem; }
    .tl-g .tl-txt { color: #4ade80; }
    .tl-y .tl-txt { color: #facc15; }
    .tl-r .tl-txt { color: #f87171; }
    .tl-sub { color: #475569; font-size: 0.82rem; }

    .sig-row { display: flex; align-items: center; padding: 0.4rem 0; gap: 0.7rem; }
    .sig-lbl { color: #94a3b8; font-size: 0.83rem; min-width: 150px; white-space: nowrap; }
    .sig-bg { flex: 1; height: 7px; background: #1e293b; border-radius: 4px; overflow: hidden; }
    .sig-fill { height: 100%; border-radius: 4px; }
    .sig-val { color: #475569; font-size: 0.78rem; min-width: 100px; text-align: right; white-space: nowrap; }

    .evt-row { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-top: 0.7rem; }
    .evt-chip {
        background: rgba(15, 23, 42, 0.8);
        border: 1px solid #1e293b;
        border-radius: 8px;
        padding: 0.35rem 0.7rem;
        font-size: 0.8rem;
        color: #94a3b8;
    }
    .evt-d { color: #60a5fa; font-weight: 700; margin-right: 0.3rem; }
    .evt-urgent { border-color: rgba(239,68,68,0.3); }

    @media (max-width: 768px) {
        .pf-bar { padding: 0.6rem 0.8rem; }
        .pf-item { min-width: 70px; }
        .pf-value { font-size: 0.88rem; }
        .sig-lbl { min-width: 110px; font-size: 0.76rem; }
        .sig-val { min-width: 80px; font-size: 0.72rem; }
    }
</style>
""",
    unsafe_allow_html=True,
)

# ══════════════════════════════════════════════
# 레이아웃
# ══════════════════════════════════════════════

# ── 헤더 ──
live_cls = "live-dot-on" if is_live else "live-dot-off"
live_txt = "LIVE" if is_live else "OFFLINE"
st.markdown(
    f"""
<div style="display:flex; justify-content:space-between; align-items:center;">
    <div style="display:flex; align-items:center; gap:0.6rem;">
        <span style="font-size:1.4rem; font-weight:800; color:#e2e8f0;">커맨드 센터</span>
        <span style="display:flex; align-items:center; font-size:0.72rem; color:{'#4ade80' if is_live else '#f87171'}; font-weight:600;">
            <span class="live-dot {live_cls}"></span>{live_txt}
        </span>
    </div>
    <div style="text-align:right;">
        <div style="color:#475569; font-size:0.75rem;">{now_kst} {'(5분 자동갱신)' if AR_OK else ''}</div>
        <div style="color:#334155; font-size:0.65rem;">분석: {data['meta']['last_updated']}</div>
    </div>
</div>""",
    unsafe_allow_html=True,
)

# ── 포트폴리오 바 ──
pnl_c = pnl_color(total_pnl)
tsla_c = pnl_color(tsla_pnl)
iren_c = pnl_color(iren_pnl)
st.markdown(
    f"""
<div class="pf-bar">
    <div class="pf-item">
        <div class="pf-label">TOTAL</div>
        <div class="pf-value">{fmt_krw(total_krw)}</div>
        <div class="pf-sub" style="color:{pnl_c};">{pnl_arrow(total_pnl)} {total_pnl:+.1f}%</div>
    </div>
    <div class="pf-divider"></div>
    <div class="pf-item">
        <div class="pf-label">TSLA</div>
        <div class="pf-value">{fmt_usd(tsla_val)}</div>
        <div class="pf-sub" style="color:{tsla_c};">{pnl_arrow(tsla_pnl)} {tsla_pnl:+.1f}%</div>
    </div>
    <div class="pf-divider"></div>
    <div class="pf-item">
        <div class="pf-label">IREN</div>
        <div class="pf-value">{fmt_usd(iren_val)}</div>
        <div class="pf-sub" style="color:{iren_c};">{pnl_arrow(iren_pnl)} {iren_pnl:+.1f}%</div>
    </div>
    <div class="pf-divider"></div>
    <div class="pf-item">
        <div class="pf-label">NET (대출 차감)</div>
        <div class="pf-value">{fmt_krw(net_krw)}</div>
        <div class="pf-sub" style="color:#475569;">USD/KRW {usdkrw_v:,.0f}</div>
    </div>
</div>""",
    unsafe_allow_html=True,
)
st.divider()

# ── 1. 종목별 카드 ──
st.markdown('<div class="sec-hdr">종목별</div>', unsafe_allow_html=True)
stocks = data["stocks"]
cols = st.columns(len(stocks))

live_prices = {"TSLA": tsla_p, "IREN": iren_p}
stock_pnls = {"TSLA": tsla_pnl, "IREN": iren_pnl}
stock_vals = {"TSLA": tsla_val, "IREN": iren_val}
stock_shares = {"TSLA": tsla_sh, "IREN": iren_sh}
stock_costs = {"TSLA": tsla_cb, "IREN": iren_cb}

for col, (ticker, info) in zip(cols, stocks.items()):
    with col:
        p = live_prices.get(ticker, info["price"])
        pnl = stock_pnls.get(ticker, 0)
        val = stock_vals.get(ticker, 0)
        sh = stock_shares.get(ticker, 0)
        cb = stock_costs.get(ticker, 0)
        dd = d_day(info["catalyst"]["date"])
        bcls = BADGE_CLS.get(info["risk_level"], "badge-g")
        pc = pnl_color(pnl)
        day_chg = chg_html(ticker)
        kills = "".join(
            f'<div class="stk-kill">- {k}</div>' for k in info["kill_conditions"]
        )
        risks = "".join(
            f'<div class="stk-risk">- {r}</div>' for r in info["risks_accepted"]
        )
        unrealized = p * sh - cb * sh

        st.markdown(
            f"""
<div class="stk-card" style="border-top:3px solid {info['color']};">
    <div class="stk-top">
        <span class="stk-ticker">{ticker}</span>
        <span class="badge {bcls}">{info['risk_level']}</span>
    </div>
    <div class="stk-price-row">
        <span class="stk-price">${p:,.2f}</span>
        {day_chg}
    </div>
    <div class="stk-pnl">
        <span class="stk-pnl-item"><span class="stk-pnl-label">평단</span> ${cb:.2f}</span>
        <span class="stk-pnl-item" style="color:{pc};">{pnl_arrow(pnl)} {pnl:+.1f}%</span>
        <span class="stk-pnl-item"><span class="stk-pnl-label">평가</span> {fmt_usd(val)}</span>
    </div>
    <div class="stk-lbl">테시스</div>
    <div class="stk-thesis">{info['thesis']}</div>
    <div class="stk-lbl">킬 조건</div>
    {kills}
    <div class="stk-lbl">감내 중인 리스크</div>
    {risks}
    <div class="stk-cat">
        <span class="cat-name">{info['catalyst']['name']}</span>
        <span class="cat-dday">{dd}</span>
    </div>
</div>""",
            unsafe_allow_html=True,
        )
st.divider()

# ── 2. 시그널 센터 ──
st.markdown('<div class="sec-hdr">시그널 센터</div>', unsafe_allow_html=True)

# 시그널 current 값을 실시간으로 오버라이드
signals = data["signals"]["items"]
signals["vix"]["current"] = vix_v
signals["hy_spread"]["current"] = hy_v
signals["sp500"]["current"] = sp500_v
signals["fear_greed"]["current"] = fg_v

n_trig = sum(1 for s in signals.values() if is_triggered(s))
n_close = sum(
    1 for s in signals.values() if calc_progress(s) >= 0.67 and not is_triggered(s)
)

if n_trig >= 3:
    tl_cls, tl_ic, tl_txt, tl_sub = (
        "tl-r",
        "",
        "실행",
        f"{n_trig}/5 발동 - 사전 규칙에 따라 행동",
    )
elif n_trig >= 1 or n_close >= 1:
    tl_cls, tl_ic, tl_txt, tl_sub = (
        "tl-y",
        "",
        "경계",
        f"{n_trig}/5 발동, {n_close}개 근접 - 모니터링 강화",
    )
else:
    tl_cls, tl_ic, tl_txt, tl_sub = (
        "tl-g",
        "",
        "행동 불필요",
        "0/5 발동 - 닫고 하루 살기",
    )

st.markdown(
    f"""
<div class="tl {tl_cls}">
    <div class="tl-icon">{tl_ic}</div>
    <div class="tl-txt">{tl_txt}</div>
    <div class="tl-sub">{tl_sub}</div>
</div>""",
    unsafe_allow_html=True,
)

for key, sig in signals.items():
    pct = calc_progress(sig)
    color = bar_color(pct)
    if key == "hormuz":
        val = f"{int(sig['current'])}/{int(sig['threshold'])} 조건"
    elif key == "sp500":
        val = f"{sig['current']:,.0f} / {sig['threshold']:,.0f}"
    elif key == "hy_spread":
        val = f"{sig['current']:,.0f} / {sig['threshold']:,.0f}bp"
    elif key == "vix":
        val = f"{sig['current']:.1f} / {sig['threshold']}"
    elif key == "fear_greed":
        fg_label = ""
        if fg_text:
            fg_label = f" ({fg_text})"
        val = f"{sig['current']:.0f}{fg_label} / {sig['threshold']}"
    elif sig["direction"] == "below":
        val = f"{sig['current']} -> {sig['threshold']}"
    else:
        val = f"{sig['current']}/{sig['threshold']}"

    st.markdown(
        f"""
<div class="sig-row">
    <div class="sig-lbl">{sig['label']}</div>
    <div class="sig-bg"><div class="sig-fill" style="width:{pct*100:.1f}%; background:{color};"></div></div>
    <div class="sig-val">{pct*100:.0f}% ({val})</div>
</div>""",
        unsafe_allow_html=True,
    )

# 이벤트 카운트다운
evt = (
    '<div class="evt-row">'
    + "".join(
        f'<div class="evt-chip{"  evt-urgent" if (datetime.strptime(e["date"], "%Y-%m-%d").date() - date.today()).days <= 7 else ""}">'
        f'<span class="evt-d">{d_day(e["date"])}</span> {e["name"]}</div>'
        for e in data["events"]
    )
    + "</div>"
)
st.markdown(evt, unsafe_allow_html=True)
st.divider()

# ── 3. 컨텍스트 ──
st.markdown('<div class="sec-hdr">컨텍스트</div>', unsafe_allow_html=True)

# 매크로 pill을 실시간 값으로 오버라이드
live_macro = {
    "VIX": (f"{vix_v:.1f}", chg.get("VIX")),
    "WTI": (f"${wti_v:.0f}", chg.get("WTI")),
    "USD/KRW": (f"{usdkrw_v:,.0f}", chg.get("USDKRW")),
    "F&G": (f"{fg_v:.0f}" + (f" ({fg_text})" if fg_text else ""), None),
    "10Y": (f"{tnx_v:.2f}%", chg.get("TNX")),
    "HY Spread": (f"{hy_v:,.0f}bp", None),
    "S&P 500": (f"{sp500_v:,.0f}", chg.get("SP500")),
}

macro_html = '<div class="macro-row">'
for label, (value, change) in live_macro.items():
    chg_span = ""
    if change is not None:
        c_color = pnl_color(change)
        chg_span = f'<span class="macro-chg" style="color:{c_color};"> {change:+.1f}%</span>'
    macro_html += f'<div class="macro-pill"><div class="macro-k">{label}</div><div class="macro-v">{value}{chg_span}</div></div>'
macro_html += "</div>"
st.markdown(macro_html, unsafe_allow_html=True)

geo = data["context"]["geopolitics"]
st.markdown(
    f'<div class="geo-sum">{geo["summary"]}</div>', unsafe_allow_html=True
)
st.markdown(
    "".join(f'<div class="ctx-item">- {d}</div>' for d in geo["details"]),
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="sub-lbl" style="margin-top:0.6rem;">산업</div>',
    unsafe_allow_html=True,
)
st.markdown(
    "".join(f'<div class="ctx-item">- {i}</div>' for i in data["context"]["industry"]),
    unsafe_allow_html=True,
)
st.divider()

# ── 4. 리스크 맵 ──
st.markdown('<div class="sec-hdr">리스크 맵</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-lbl">상관 리스크</div>', unsafe_allow_html=True
)

for corr in data["risk_map"]["correlations"]:
    cls = RSK_CLS.get(corr["level"], "rsk-g")
    st.markdown(
        f"""
<div class="rsk-card {cls}">
    <div class="rsk-trig">{corr['trigger']}</div>
    <div class="rsk-imp">{corr['impact']}</div>
    <div class="rsk-stat">현재: {corr['status']}</div>
</div>""",
        unsafe_allow_html=True,
    )

st.markdown(
    '<div class="sub-lbl" style="margin-top:0.6rem;">섹터 노출</div>',
    unsafe_allow_html=True,
)
for name, pct in data["risk_map"]["sector_exposure"].items():
    st.markdown(
        f"""
<div class="exp-row"><span class="exp-name">{name}</span><span class="exp-pct">{pct}%</span></div>
<div class="exp-bg"><div class="exp-fill" style="width:{pct}%;"></div></div>""",
        unsafe_allow_html=True,
    )
st.divider()

# ── 5. 변화 로그 ──
st.markdown('<div class="sec-hdr">변화 로그</div>', unsafe_allow_html=True)
cl = "".join(
    f'<div class="cl-item"><span class="cl-date">{i["date"]}</span> - {i["text"]}</div>'
    for i in data["changelog"][:5]
)
st.markdown(cl, unsafe_allow_html=True)
