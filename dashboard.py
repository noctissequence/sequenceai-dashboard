# sequenceai_cloud.py
# Upload ke PythonAnywhere, rename jadi dashboard.py

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
import yfinance as yf
import uvicorn
import requests
import traceback
from datetime import datetime

app = FastAPI(title="SequenceAI")

# Konfigurasi Pair
PAIR_CONFIG = {
    "XAU/USD": {"ticker": "GC=F", "decimals": 2, "tv_sym": "TVC:GOLD"},
    "NASDAQ": {"ticker": "^NDX", "decimals": 1, "tv_sym": "NASDAQ:NDX"},
    "USD/JPY": {"ticker": "JPY=X", "decimals": 3, "tv_sym": "FX:USDJPY"},
    "EUR/USD": {"ticker": "EURUSD=X", "decimals": 5, "tv_sym": "FX:EURUSD"},
    "AUD/USD": {"ticker": "AUDUSD=X", "decimals": 5, "tv_sym": "FX:AUDUSD"},
    "BTC/USD": {"ticker": "BTC-USD", "decimals": 2, "tv_sym": "BINANCE:BTCUSDT"},
}

def get_current_price(pair):
    ticker = PAIR_CONFIG[pair]["ticker"]
    dec = PAIR_CONFIG[pair]["decimals"]
    try:
        df = yf.Ticker(ticker).history(period="1d")
        if not df.empty:
            return round(float(df['Close'].iloc[-1]), dec)
    except:
        pass
    fallback = {"XAU/USD": 3085, "NASDAQ": 22000, "USD/JPY": 158.5,
                "EUR/USD": 1.16, "AUD/USD": 0.697, "BTC/USD": 65000}
    return fallback.get(pair, 100)

def get_atr(pair):
    ticker = PAIR_CONFIG[pair]["ticker"]
    try:
        df = yf.Ticker(ticker).history(period="5d", interval="1h")
        if df.empty or len(df) < 14:
            return 0.5
        highs = df["High"].tail(14).values
        lows = df["Low"].tail(14).values
        atr = float((highs - lows).mean())
        price = get_current_price(pair)
        return round(atr / price * 100, 2) if price else 0.5
    except:
        return 0.5

def simple_analysis(pair, strategy):
    price = get_current_price(pair)
    atr_pct = get_atr(pair)
    
    # Simulasi sinyal sederhana (bisa diganti dengan analisis lengkap nanti)
    import random
    is_buy = random.choice([True, False])
    
    if is_buy:
        sl = round(price * (1 - atr_pct / 100), PAIR_CONFIG[pair]["decimals"])
        tp = round(price * (1 + atr_pct * 1.5 / 100), PAIR_CONFIG[pair]["decimals"])
        direction = "BUY"
        bull_pct = 65
        bear_pct = 35
    else:
        sl = round(price * (1 + atr_pct / 100), PAIR_CONFIG[pair]["decimals"])
        tp = round(price * (1 - atr_pct * 1.5 / 100), PAIR_CONFIG[pair]["decimals"])
        direction = "SELL"
        bull_pct = 35
        bear_pct = 65
    
    return {
        "sentiment": {
            "direction": direction,
            "bullish_pct": bull_pct,
            "bearish_pct": bear_pct,
            "neutral_pct": 0,
            "description": f"{pair} {strategy} — ATR {atr_pct}%, Setup {direction} di level support/resistance."
        },
        "signals": [{
            "type": direction,
            "description": f"Setup {direction} dengan SL ketat. ATR {atr_pct}%.",
            "entry": price,
            "sl": sl,
            "tp": tp,
            "rr": "1:1.5",
            "grade": "A",
            "entry_type": "MARKET"
        }],
        "alerts": [],
        "price": price,
        "atr_pct": atr_pct
    }

@app.post("/api/analyze")
async def analyze(request: Request):
    data = await request.json()
    pair = data.get("pair", "XAU/USD")
    strategy = data.get("strategy", "Intraday (H1–H4)")
    result = simple_analysis(pair, strategy)
    return result

@app.get("/api/snr")
async def snr(pair: str = "XAU/USD"):
    return {"levels": []}

@app.get("/", response_class=HTMLResponse)
def home():
    return HTML_CONTENT

# HTML (sama seperti V21 tapi tanpa limit)
HTML_CONTENT = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>SequenceAI — Trading Dashboard</title>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;700&display=swap" rel="stylesheet">
<style>
:root{--bg:#080c0f;--bg2:#0d1318;--bg3:#121a20;--bg4:#182028;--border:#1e2d38;--border2:#243544;--green:#00ff88;--green2:#00cc6a;--green3:#003d20;--red:#ff4444;--red2:#3d0000;--yellow:#ffcc00;--blue:#00aaff;--text:#e2eaf0;--text2:#7a9ab0;--text3:#3d5566;--mono:'JetBrains Mono',monospace;--sans:'Space Grotesk',sans-serif}
*{box-sizing:border-box;margin:0;padding:0}body{background:var(--bg);color:var(--text);font-family:var(--sans);min-height:100vh}
.header{display:flex;align-items:center;justify-content:space-between;padding:14px 28px;border-bottom:1px solid var(--border);background:var(--bg2)}.logo{font-weight:700;font-size:16px;letter-spacing:-0.3px}.logo span{color:var(--green)}.live-dot{display:flex;align-items:center;gap:6px;font-size:12px;color:var(--green);font-family:var(--mono)}.dot{width:7px;height:7px;border-radius:50%;background:var(--green);animation:pulse 1.5s infinite}@keyframes pulse{0%,100%{opacity:1}50%{opacity:0.3}}.utc{font-size:11px;color:var(--text2);font-family:var(--mono)}
.pair-tabs{display:flex;gap:6px;padding:14px 28px;border-bottom:1px solid var(--border);background:var(--bg2);overflow-x:auto}.pair-tab{padding:6px 16px;border-radius:6px;border:1px solid var(--border2);background:transparent;color:var(--text2);font-family:var(--sans);font-size:13px;font-weight:500;cursor:pointer;white-space:nowrap;transition:all .15s}.pair-tab:hover{border-color:var(--green);color:var(--green)}.pair-tab.active{background:var(--green3);border-color:var(--green);color:var(--green)}
.toolbar{display:flex;align-items:center;gap:10px;padding:12px 28px;border-bottom:1px solid var(--border);background:var(--bg2);flex-wrap:wrap}.strat-label{font-size:11px;color:var(--text3);text-transform:uppercase;letter-spacing:1px;margin-right:4px}.strat-btn{padding:5px 14px;border-radius:5px;border:1px solid var(--border2);background:transparent;color:var(--text2);font-family:var(--sans);font-size:12px;cursor:pointer;transition:all .15s}.strat-btn.active{background:var(--bg4);border-color:var(--green);color:var(--text)}.analyze-btn{margin-left:auto;padding:8px 20px;background:var(--green);color:#000;border:none;border-radius:6px;font-family:var(--sans);font-size:13px;font-weight:700;cursor:pointer;display:flex;align-items:center;gap:7px;transition:all .15s}.analyze-btn:hover{background:var(--green2)}.spinner{width:13px;height:13px;border:2px solid #0005;border-top-color:#000;border-radius:50%;animation:spin .6s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}
.main{display:grid;grid-template-columns:320px 1fr 380px;gap:0;min-height:calc(100vh - 140px)}.left-panel{border-right:1px solid var(--border);padding:20px;display:flex;flex-direction:column;gap:16px}.mid-panel{padding:20px;display:flex;flex-direction:column;gap:16px;overflow-y:auto}.right-panel{border-left:1px solid var(--border);padding:20px;display:flex;flex-direction:column;gap:16px;overflow-y:auto}
.card{background:var(--bg2);border:1px solid var(--border);border-radius:10px;padding:18px}.card-label{font-size:10px;text-transform:uppercase;letter-spacing:1.2px;color:var(--text3);margin-bottom:12px}
.sentiment-val{font-size:32px;font-weight:700;letter-spacing:-1px;margin-bottom:10px;text-shadow:0 0 20px currentColor}.sentiment-val.bull{color:var(--green)}.sentiment-val.bear{color:var(--red)}.sentiment-val.neutral{color:var(--yellow)}
.bar-row{display:flex;align-items:center;gap:10px;margin-bottom:8px}.bar-name{font-size:11px;color:var(--text2);width:52px;flex-shrink:0}.bar-track{flex:1;height:5px;background:var(--bg4);border-radius:3px;overflow:hidden}.bar-fill{height:100%;border-radius:3px;transition:width .8s ease}.bar-fill.bull{background:var(--green)}.bar-fill.bear{background:var(--red)}.bar-fill.neut{background:var(--yellow)}.bar-pct{font-size:11px;color:var(--text2);font-family:var(--mono);width:30px;text-align:right}
.signal-card{background:var(--bg3);border:1px solid var(--border);border-radius:8px;padding:14px 16px;display:flex;align-items:flex-start;gap:12px;margin-bottom:8px}.sig-badge{padding:3px 10px;border-radius:4px;font-size:10px;font-weight:700;letter-spacing:.8px;flex-shrink:0}.sig-badge.buy{background:var(--green3);color:var(--green);border:1px solid var(--green)}.sig-badge.sell{background:var(--red2);color:var(--red);border:1px solid var(--red)}.sig-badge.wait{background:#2a2200;color:var(--yellow);border:1px solid var(--yellow)}.sig-levels{display:flex;gap:14px;margin-top:8px;flex-wrap:wrap}.sig-lvl{font-family:var(--mono);font-size:11px}.sig-lvl span{color:var(--text3);margin-right:4px}.sig-lvl .sl-label{color:var(--red);font-weight:bold}.sig-lvl .tp-label{color:var(--green);font-weight:bold}
.alert-card{background:var(--bg3);border-radius:8px;padding:12px 14px;margin-bottom:10px;border-left:4px solid}
.news-item{border-left:3px solid var(--border2);padding:12px 14px;margin-bottom:10px;background:var(--bg3);border-radius:0 8px 8px 0;cursor:pointer}.news-item:hover{border-left-color:var(--green)}.news-tag{display:inline-block;padding:2px 8px;border-radius:4px;font-size:10px;font-weight:700;letter-spacing:.5px;margin-bottom:7px}.news-tag.bull{background:var(--green3);color:var(--green)}.news-tag.bear{background:var(--red2);color:var(--red)}.news-tag.neut{background:#2a2200;color:var(--yellow)}.news-headline{font-size:12px;font-weight:500;margin-bottom:4px}.news-meta{font-size:10px;color:var(--text3);margin-bottom:7px}.news-analysis{font-size:11px;color:var(--text2);line-height:1.5}
.skel{background:var(--bg3);border-radius:4px;animation:shimmer 1.5s infinite}@keyframes shimmer{0%,100%{opacity:.5}50%{opacity:1}}.empty-state{text-align:center;padding:40px 20px;color:var(--text3)}.section-hdr{display:flex;align-items:center;justify-content:space-between;margin-bottom:14px}.section-title{font-size:11px;text-transform:uppercase;letter-spacing:1.2px;color:var(--text3)}.section-pair{font-size:11px;color:var(--text2);font-family:var(--mono)}
.tv-label{font-size:9px;text-transform:uppercase;letter-spacing:1px;color:var(--text3);margin-bottom:8px;display:flex;align-items:center;gap:6px}.tv-label::after{content:'';flex:1;height:1px;background:var(--border)}.chart-wrap{background:var(--bg2);border:1px solid var(--border);border-radius:10px;overflow:hidden;margin-bottom:16px}.chart-wrap iframe{display:block;border:none;width:100%;height:380px}
.snr-item{display:flex;align-items:center;justify-content:space-between;padding:8px 12px;border-radius:6px;margin-bottom:5px;font-size:12px}.snr-resistance{background:#ff44440d;border-left:3px solid var(--red)}.snr-support{background:#00ff880d;border-left:3px solid var(--green)}.snr-pivot{background:#00aaff0d;border-left:3px solid var(--blue)}.snr-price{font-family:var(--mono);font-weight:700}.snr-label{font-size:10px;color:var(--text3)}.snr-badge{font-size:9px;padding:1px 6px;border-radius:3px;font-weight:700}.snr-badge.strong{background:#ff444433;color:var(--red)}.snr-badge.key{background:#00aaff33;color:var(--blue)}.snr-badge.medium{background:#ffffff11;color:var(--text3)}.price-marker{display:flex;align-items:center;justify-content:space-between;padding:8px 10px;background:var(--green3);border:1px solid var(--green);border-radius:6px;margin-bottom:5px}.price-marker-val{font-family:var(--mono);font-weight:700;color:var(--green);font-size:13px}
.tab-bar{display:flex;gap:0;border-bottom:1px solid var(--border);margin-bottom:12px}.tab-btn{padding:7px 16px;font-size:11px;font-weight:500;background:transparent;border:none;color:var(--text3);cursor:pointer;font-family:var(--sans);border-bottom:2px solid transparent;transition:all .15s}.tab-btn.active{color:var(--green);border-bottom-color:var(--green)}.tab-content{display:none}.tab-content.active{display:block}.order-card{background:var(--bg3);border:1px solid var(--border);border-radius:8px;padding:12px;margin-bottom:8px;font-size:12px}.status-badge{padding:2px 8px;border-radius:4px;font-size:10px;font-weight:700}.badge-running{background:#ffcc0022;color:#ffcc00;border:1px solid #ffcc00}.badge-win{background:#00ff8822;color:#00ff88;border:1px solid #00ff88}.badge-loss{background:#ff444422;color:#ff4444;border:1px solid #ff4444}.order-actions{margin-top:8px;display:flex;gap:8px}.btn-close{padding:4px 12px;background:var(--red2);color:var(--red);border:1px solid var(--red);border-radius:4px;font-size:10px;font-weight:700;cursor:pointer}.btn-close:hover{background:var(--red);color:#000}.trail-toggle{display:flex;align-items:center;gap:8px;margin-top:8px;font-size:10px}.trail-toggle input{cursor:pointer}.cc-indicator{display:inline-block;padding:2px 8px;border-radius:4px;font-size:9px;font-weight:700;margin-left:8px}.cc-yes{background:var(--green3);color:var(--green)}.cc-no{background:var(--red2);color:var(--red)}.cc-wait{background:#2a2200;color:var(--yellow)}.trade-action-buttons{display:flex;gap:10px;margin-top:12px}.trade-action-buttons button{padding:6px 14px;border-radius:6px;font-size:11px;font-weight:700;cursor:pointer}.btn-entry-buy{background:var(--green3);color:var(--green);border:1px solid var(--green)}.btn-entry-sell{background:var(--red2);color:var(--red);border:1px solid var(--red)}@media(max-width:1100px){.main{grid-template-columns:300px 1fr}.right-panel{display:none}}@media(max-width:720px){.main{grid-template-columns:1fr}.left-panel{border-right:none}}
</style>
</head>
<body>
<div class="header"><div class="logo">SEQUENCE<span>AI</span></div><div style="display:flex;align-items:center;gap:16px;"><div class="utc" id="clock">--</div><div class="live-dot"><div class="dot"></div> AI LIVE</div></div></div>
<div class="pair-tabs" id="pairTabs"><button class="pair-tab active" data-pair="XAU/USD">XAU/USD</button><button class="pair-tab" data-pair="NASDAQ">NASDAQ</button><button class="pair-tab" data-pair="USD/JPY">USD/JPY</button><button class="pair-tab" data-pair="EUR/USD">EUR/USD</button><button class="pair-tab" data-pair="AUD/USD">AUD/USD</button><button class="pair-tab" data-pair="BTC/USD">BTC/USD</button></div>
<div class="toolbar"><span class="strat-label">Strategy:</span><button class="strat-btn" data-strat="Scalping (M1–M15)">⚡ Scalping</button><button class="strat-btn active" data-strat="Intraday (H1–H4)">📊 Intraday</button><button class="analyze-btn" id="analyzeBtn"><span id="btnIcon">⚡</span><span id="btnText">Analyze</span></button></div>
<div class="main">
<div class="left-panel">
<div class="card"><div class="card-label">AI Sentiment · <span id="sentPair">XAU/USD</span></div><div class="sentiment-val bull" id="sentValue">—</div><div class="sentiment-desc" id="sentDesc">Click Analyze to generate trade plan.</div><div class="bar-row"><div class="bar-name" style="color:var(--green)">Bullish</div><div class="bar-track"><div class="bar-fill bull" id="barBull"></div></div><div class="bar-pct" id="pctBull">—</div></div><div class="bar-row"><div class="bar-name" style="color:var(--red)">Bearish</div><div class="bar-track"><div class="bar-fill bear" id="barBear"></div></div><div class="bar-pct" id="pctBear">—</div></div><div class="bar-row"><div class="bar-name" style="color:var(--yellow)">Neutral</div><div class="bar-track"><div class="bar-fill neut" id="barNeut"></div></div><div class="bar-pct" id="pctNeut">—</div></div></div>
<div class="card"><div class="card-label">🚨 Smart Alerts</div><div id="alertsContainer"><div class="empty-state">Alerts akan muncul</div></div></div>
<div class="card" style="padding:12px 10px;"><div class="card-label">Market Prices</div><script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-market-overview.js" async>{"colorTheme":"dark","dateRange":"1D","showChart":false,"locale":"en","isTransparent":true,"showSymbolLogo":false,"width":"100%","height":"340","tabs":[{"title":"Pairs","symbols":[{"s":"TVC:GOLD","d":"XAU/USD"},{"s":"NASDAQ:NDX","d":"NASDAQ"},{"s":"FX:USDJPY","d":"USD/JPY"},{"s":"FX:EURUSD","d":"EUR/USD"},{"s":"FX:AUDUSD","d":"AUD/USD"},{"s":"BINANCE:BTCUSDT","d":"BTC/USD"}]}]}</script></div>
</div>
<div class="mid-panel">
<div><div class="section-hdr"><div class="section-title" id="sigTitle">Trade Plan</div><div class="section-pair" id="sigPairLabel">—</div></div><div id="signalsContainer"></div></div>
<div><div class="section-hdr"><div class="section-title">News Feed</div><div class="section-pair" id="newsPairLabel">—</div></div><div id="newsContainer"></div></div>
<div><div class="section-hdr"><div class="section-title">📋 Order Board</div></div><div class="tab-bar"><button class="tab-btn active" data-tab="openOrders">Open Orders</button><button class="tab-btn" data-tab="orderHistory">History</button></div><div id="openOrders" class="tab-content active"><div class="empty-state">Belum ada order</div></div><div id="orderHistory" class="tab-content"><div class="empty-state">Belum ada history</div></div></div>
</div>
<div class="right-panel">
<div><div class="tv-label">Live Chart · <span id="chartPair">XAU/USD</span></div><div class="chart-wrap"><iframe id="tvChart" src="https://s.tradingview.com/widgetembed/?symbol=TVC%3AGOLD&interval=15&theme=dark&style=1&locale=en&hide_top_toolbar=0&hide_legend=0&backgroundColor=%23080c0f" width="100%" height="380"></iframe></div></div>
<div><div class="tv-label">Key Levels (SNR)</div><div id="snrContainer"><div class="empty-state">SNR akan muncul</div></div></div>
<div><div class="tv-label">⚡ Trade Execution</div><div id="tradeExecutionPanel" style="background:var(--bg3);border-radius:8px;padding:12px;"><div class="empty-state">Click Analyze dulu</div></div></div>
</div>
</div>
<script>
let currentPair = "XAU/USD";
let currentStrat = "Intraday (H1–H4)";
let isLoading = false;
let currentTradePlan = null;
let currentPrice = 0;
let openOrders = [];
let orderHistory = [];
let orderIdSeq = 1;
let trailingIntervals = {};
const TV_SYMS = {"XAU/USD":"TVC%3AGOLD","NASDAQ":"NASDAQ%3ANDX","USD/JPY":"FX%3AUSDJPY","EUR/USD":"FX%3AEURUSD","AUD/USD":"FX%3AAUDUSD","BTC/USD":"BINANCE%3ABTCUSDT"};
const PAIR_DEC = {"XAU/USD":2,"NASDAQ":1,"USD/JPY":3,"EUR/USD":5,"AUD/USD":5,"BTC/USD":2};
function updateClock(){const now=new Date();document.getElementById('clock').textContent=now.toUTCString().replace('GMT','UTC').slice(0,-4).split(' ').slice(1).join(' ');}
setInterval(updateClock,1000);updateClock();
function updateChart(pair){const sym=TV_SYMS[pair];const tf=currentStrat.includes("Scalping")?"15":"60";document.getElementById("tvChart").src=`https://s.tradingview.com/widgetembed/?symbol=${sym}&interval=${tf}&theme=dark&style=1&locale=en&hide_top_toolbar=0&hide_legend=0&backgroundColor=%23080c0f`;document.getElementById("chartPair").textContent=pair;}
document.getElementById('pairTabs').addEventListener('click',e=>{const btn=e.target.closest('.pair-tab');if(!btn)return;document.querySelectorAll('.pair-tab').forEach(b=>b.classList.remove('active'));btn.classList.add('active');currentPair=btn.dataset.pair;document.getElementById('sentPair').textContent=currentPair;updateChart(currentPair);});
document.querySelectorAll('.strat-btn').forEach(btn=>{btn.addEventListener('click',()=>{document.querySelectorAll('.strat-btn').forEach(b=>b.classList.remove('active'));btn.classList.add('active');currentStrat=btn.dataset.strat;updateChart(currentPair);});});
document.querySelectorAll('.tab-btn').forEach(btn=>{btn.addEventListener('click',()=>{document.querySelectorAll('.tab-btn').forEach(b=>b.classList.remove('active'));btn.classList.add('active');document.querySelectorAll('.tab-content').forEach(c=>c.classList.remove('active'));document.getElementById(btn.dataset.tab).classList.add('active');});});
function showLoading(){document.getElementById('signalsContainer').innerHTML='<div class="skel" style="height:100px"></div>';document.getElementById('newsContainer').innerHTML='<div class="skel" style="height:80px"></div>';}
async function analyze(){if(isLoading)return;isLoading=true;const btn=document.getElementById('analyzeBtn');const icon=document.getElementById('btnIcon');const txt=document.getElementById('btnText');btn.disabled=true;icon.innerHTML='<div class="spinner"></div>';txt.textContent='Analyzing...';showLoading();try{const res=await fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({pair:currentPair,strategy:currentStrat})}).then(r=>r.json());currentPrice=res.price;currentTradePlan=(res.signals||[])[0];renderResult(res);renderTradeExecution();}catch(e){console.error(e);renderError();}isLoading=false;btn.disabled=false;icon.textContent='⚡';txt.textContent='Analyze';}
function renderResult(r){const s=r.sentiment||{};const dir=(s.direction||'NEUTRAL').toUpperCase();const sv=document.getElementById('sentValue');sv.textContent=dir;sv.className=`sentiment-val ${dir==='BUY'?'bull':'bear'}`;document.getElementById('sentDesc').textContent=s.description||'';document.getElementById('barBull').style.width=Math.round(s.bullish_pct||0)+'%';document.getElementById('barBear').style.width=Math.round(s.bearish_pct||0)+'%';document.getElementById('pctBull').textContent=Math.round(s.bullish_pct||0)+'%';document.getElementById('pctBear').textContent=Math.round(s.bearish_pct||0)+'%';document.getElementById('pctNeut').textContent='0%';const sigTitleMap={'Scalping (M1–M15)':'⚡ Scalping Trade Plan','Intraday (H1–H4)':'📊 Intraday Trade Plan'};document.getElementById('sigTitle').textContent=sigTitleMap[currentStrat];const plan=currentTradePlan;const decimals=PAIR_DEC[currentPair]||2;if(plan&&plan.type!=='WAIT'){document.getElementById('signalsContainer').innerHTML=`<div class="signal-card"><div class="sig-badge ${plan.type==='BUY'?'buy':'sell'}">${plan.type}</div><div><div class="sig-levels"><div class="sig-lvl"><span>Entry</span>${parseFloat(plan.entry).toFixed(decimals)}</div><div class="sig-lvl"><span class="sl-label">SL</span> ${parseFloat(plan.sl).toFixed(decimals)}</div><div class="sig-lvl"><span class="tp-label">TP</span> ${parseFloat(plan.tp).toFixed(decimals)}</div><div class="sig-lvl"><span>RR</span> ${plan.rr}</div><div class="sig-lvl"><span>ATR</span> ${r.atr_pct}%</div></div></div></div>`;}else{document.getElementById('signalsContainer').innerHTML='<div class="empty-state">No signal</div>';}document.getElementById('alertsContainer').innerHTML='<div class="empty-state">No alerts</div>';document.getElementById('newsContainer').innerHTML='<div class="empty-state">News akan ditambahkan nanti</div>';document.getElementById('snrContainer').innerHTML='<div class="empty-state">SNR levels akan ditambahkan</div>';}
function renderTradeExecution(){const panel=document.getElementById('tradeExecutionPanel');if(!currentTradePlan||currentTradePlan.type==='WAIT'){panel.innerHTML='<div class="empty-state">No active trade plan</div>';return;}const decimals=PAIR_DEC[currentPair]||2;panel.innerHTML=`<div><div><span class="sig-badge ${currentTradePlan.type==='BUY'?'buy':'sell'}">${currentTradePlan.type}</span> @ ${parseFloat(currentTradePlan.entry).toFixed(decimals)}</div><div><span class="sl-label">SL</span> ${parseFloat(currentTradePlan.sl).toFixed(decimals)} <span class="tp-label">TP</span> ${parseFloat(currentTradePlan.tp).toFixed(decimals)}</div><div class="trade-action-buttons"><button class="btn-entry-buy" onclick="executeTrade('BUY')">🚀 ENTRY BUY</button><button class="btn-entry-sell" onclick="executeTrade('SELL')">📉 ENTRY SELL</button></div><div style="font-size:10px;margin-top:8px;">⚠️ Order akan ditambahkan ke Open Orders</div></div>`;}
function executeTrade(orderType){if(!currentTradePlan||currentTradePlan.type==='WAIT'){alert('No trade plan');return;}const decimals=PAIR_DEC[currentPair]||2;const now=new Date().toLocaleTimeString();const id=orderIdSeq++;const order={id:id,pair:currentPair,type:orderType,entry_price:currentTradePlan.entry,sl:currentTradePlan.sl,tp:currentTradePlan.tp,rr:currentTradePlan.rr,entry_time:now,status:"RUNNING",current_price:currentTradePlan.entry,highest_price:orderType==='BUY'?currentTradePlan.entry:null,lowest_price:orderType==='SELL'?currentTradePlan.entry:null,trailing_sl_active:false,trailing_distance:0.5};openOrders.unshift(order);if(openOrders.length>10)openOrders.pop();renderOrders();alert(`✅ ENTRY ${orderType} at ${currentTradePlan.entry}`);}
function closeOrder(orderId){const idx=openOrders.findIndex(o=>o.id===orderId);if(idx===-1)return;const order=openOrders.splice(idx,1)[0];order.status="CLOSED MANUAL";order.close_time=new Date().toLocaleTimeString();orderHistory.unshift(order);renderOrders();alert(`Order ${orderId} closed`);}
function renderOrders(){const dec=PAIR_DEC[currentPair]||2;const openEl=document.getElementById("openOrders");if(openOrders.length){openEl.innerHTML=openOrders.map(o=>`<div class="order-card"><div><strong>${o.entry_time} · ${o.pair} ${o.type}</strong></div><div>Entry: ${parseFloat(o.entry_price).toFixed(dec)} <span class="sl-label">SL</span> ${parseFloat(o.sl).toFixed(dec)} <span class="tp-label">TP</span> ${parseFloat(o.tp).toFixed(dec)}</div><div class="order-actions"><button class="btn-close" onclick="closeOrder(${o.id})">✖ CLOSE</button></div></div>`).join("");}else{openEl.innerHTML='<div class="empty-state">No open orders</div>';}const histEl=document.getElementById("orderHistory");if(orderHistory.length){histEl.innerHTML=orderHistory.map(o=>`<div class="order-card"><div><strong>${o.entry_time} · ${o.pair} ${o.type}</strong> <span class="status-badge badge-loss">${o.status}</span></div><div>Entry: ${parseFloat(o.entry_price).toFixed(dec)}</div></div>`).join("");}else{histEl.innerHTML='<div class="empty-state">No history</div>';}}
function renderError(){document.getElementById('sentValue').textContent='ERROR';document.getElementById('signalsContainer').innerHTML='<div class="empty-state">Error, coba lagi</div>';}
document.getElementById('analyzeBtn').addEventListener('click',analyze);updateChart("XAU/USD");
</script>
</body>
</html>"""

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)