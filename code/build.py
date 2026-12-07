import os
import json, datetime, html
import sys, os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from flows_section import section as flows_section
from tsmc_section import tsmc_section
R = json.load(open(os.path.join(os.environ["RPT"],"result.json"), encoding="utf-8"))
T = json.load(open(os.path.join(os.environ["RPT"],"takeaways.json"), encoding="utf-8"))
_kp = os.path.join(os.environ["RPT"], "kline.json")
K = json.load(open(_kp, encoding="utf-8")) if os.path.exists(_kp) else None
MAS = ["5", "10", "20", "60", "120", "240"]
WD = "一二三四五六日"
def dd(s): return datetime.date(int(s[:4]), int(s[4:6]), int(s[6:]))
D = dd(R["date"])
def f2(x): return f"{x:,.2f}"
def fp(x): return f"{x:+.2f}%"
def cls(x): return "up" if x > 0 else ("down" if x < 0 else "")
def md(s): return f"{int(s[4:6])}/{int(s[6:])}"

CSS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"base.css"), encoding="utf-8").read()

def breadth_bars():
    out = []
    for n in MAS:
        a, b = R["tw"][n], R["tp"][n]
        out.append(f'''<div class="pair"><span class="lbl">{n} 日線</span>
<div class="pair-bars">
<div class="pb"><span class="mk">上市</span><div class="bar-track"><div class="bar tw" style="width:{a['pct']:.2f}%"></div><span class="bv num">{a['pct']:.1f}%</span></div></div>
<div class="pb"><span class="mk">上櫃</span><div class="bar-track"><div class="bar tp" style="width:{b['pct']:.2f}%"></div><span class="bv num">{b['pct']:.1f}%</span></div></div>
</div></div>''')
    return "\n".join(out)

def breadth_table():
    rows = []
    for n in MAS:
        a, b = R["tw"][n], R["tp"][n]
        gap = a["pct"] - b["pct"]
        rows.append(f'<tr><td>{n} 日線</td><td class="r num">{a["above"]:,}／{a["total"]:,}</td><td class="r num">{a["pct"]:.2f}%</td>'
                    f'<td class="r num">{b["above"]:,}／{b["total"]:,}</td><td class="r num">{b["pct"]:.2f}%</td><td class="r num {cls(gap)}">{gap:+.2f}</td></tr>')
    return "\n".join(rows)

def trend_block(mk):
    cards = []
    dates = R["trend_dates"]
    for n in MAS:
        s = R["trend"][mk][n]
        bars = []
        for i, (d, v) in enumerate(zip(dates, s)):
            if v is None: bars.append('<i class="nil"></i>'); continue
            last = " last" if i == len(s) - 1 else ""
            tone = " hot" if v >= 50 else ""
            bars.append(f'<i class="c{tone}{last}" style="height:{max(v,1.5):.1f}%" title="{md(d)}：{v:.1f}%"></i>')
        first = next(v for v in s if v is not None)
        chg = s[-1] - first
        cards.append(f'''<div class="spark"><div class="spark-head"><span>{n} 日線</span><span class="num">{s[-1]:.1f}%<small class="{cls(chg)}"> {chg:+.1f}</small></span></div>
<div class="cols" role="img" aria-label="{mk} {n} 日線之上比例，近 20 個交易日由 {first:.1f}% 變為 {s[-1]:.1f}%"><span class="mid"></span>{''.join(bars)}</div></div>''')
    return f'<h3>{mk}（{md(dates[0])}–{md(dates[-1])}）</h3><div class="sparks">' + "\n".join(cards) + "</div>"

def ma_table(obj, label):
    rows = []
    for n in MAS:
        m = obj[n]
        if m is None:
            rows.append(f'<tr><td>{n} 日線</td><td class="r num">—</td><td class="r num">—</td><td class="r">掛牌未滿 {n} 日</td></tr>'); continue
        chip = '<span class="chip raise">線上</span>' if m["above"] else '<span class="chip cut">線下</span>'
        rows.append(f'<tr><td>{n} 日線</td><td class="r num">{f2(m["ma"])}</td><td class="r num {cls(m["dev"])}">{fp(m["dev"])}</td><td class="r">{chip}</td></tr>')
    return f'''<div class="tbl-wrap"><table><thead><tr><th>{label}</th><th class="r">均線值</th><th class="r">收盤與均線乖離</th><th class="r">位置</th></tr></thead><tbody>
{''.join(rows)}</tbody></table></div>'''

def dev_bars(obj):
    vals = [abs(obj[n]["dev"]) for n in MAS if obj[n]]
    mx = max(vals) if vals else 1
    rows = []
    for n in MAS:
        m = obj[n]
        if not m: continue
        w = abs(m["dev"]) / mx * 50
        side = "right" if m["dev"] >= 0 else "left"
        rows.append(f'<div class="dv"><span class="lbl">{n} 日</span><div class="dv-track"><span class="axis"></span><div class="dv-bar {"red" if m["dev"]>=0 else "green"} {side}" style="width:{w:.2f}%"></div></div><span class="num dvv {cls(m["dev"])}">{fp(m["dev"])}</span></div>')
    return '<div class="devs">' + "".join(rows) + '<p class="src">中線為均線位置；向右（紅）代表收盤在均線之上，向左（綠）代表在均線之下。</p></div>'

def count_above(obj): return sum(1 for n in MAS if obj[n] and obj[n]["above"])

def kbar(b, unit, label):
    """本週／本月 K 棒：開高低收、漲跌、收盤在區間位置，以及 5／10／20 週（月）線位置。"""
    rng = b["h"] - b["l"] or 1
    lo = min(b["o"], b["c"]); hi = max(b["o"], b["c"])
    body_l = (lo - b["l"]) / rng * 100; body_w = max((hi - lo) / rng * 100, 0.8)
    tone = "red" if b["c"] >= b["o"] else "green"
    span = md(b["from"]) if b["from"] == b["to"] else f'{md(b["from"])}–{md(b["to"])}'
    chg = "" if b["chg"] is None else f'<small class="{cls(b["chg"])}">{b["chg"]:+,.2f}（{b["pct"]:+.2f}%）</small>'
    pos = "—" if b["pos"] is None else f'{b["pos"]:.1f}%'
    rows = []
    for n in ("5", "10", "20"):
        m = b["ma"][n]
        if m is None:
            rows.append(f'<tr><td>{n} {unit}線</td><td class="r num">—</td><td class="r num">—</td><td class="r">資料不足</td></tr>'); continue
        chip = '<span class="chip raise">線上</span>' if m["above"] else '<span class="chip cut">線下</span>'
        rows.append(f'<tr><td>{n} {unit}線</td><td class="r num">{f2(m["ma"])}</td><td class="r num {cls(m["dev"])}">{fp(m["dev"])}</td><td class="r">{chip}</td></tr>')
    return f'''<div class="kb"><div class="kb-head"><span>{label}<small>（{span}，進行中）</small></span><span class="num">{f2(b["c"])} {chg}</span></div>
<div class="kb-ohlc num"><span>開 {f2(b["o"])}</span><span>高 {f2(b["h"])}</span><span>低 {f2(b["l"])}</span><span>收 {f2(b["c"])}</span></div>
<div class="kb-range" role="img" aria-label="{label}收盤位於本{unit}高低區間的 {pos}"><span class="kb-wick"></span><span class="kb-body {tone}" style="left:{body_l:.2f}%;width:{body_w:.2f}%"></span><span class="kb-close" style="left:{(b["pos"] or 0):.2f}%"></span></div>
<div class="kb-axis num"><span>低 {f2(b["l"])}</span><span>收盤位於區間 <strong>{pos}</strong></span><span>高 {f2(b["h"])}</span></div>
<div class="tbl-wrap"><table><thead><tr><th>{label}</th><th class="r">均線值</th><th class="r">收盤與均線乖離</th><th class="r">位置</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div></div>'''

def kline_block(key):
    if not K or key not in K: return ""
    k = K[key]
    return f'<h4 class="kh">週K・月K 目前位置</h4><div class="kbs">{kbar(k["week"], "週", "本週K")}{kbar(k["month"], "月", "本月K")}</div>'

QWARN = -10.0
QALERT = -17.0
def qline_box(o):
    m = o.get("60")
    if not m: return ""
    d = m["dev"]; trig = d <= QALERT; warn = (not trig) and (d <= QWARN)
    th_w = m["ma"] * (1 + QWARN / 100); th_a = m["ma"] * (1 + QALERT / 100)
    if trig:
        msg = f'<strong>⚠ 已達極端門檻</strong>：乖離 {d:+.2f}% ≤ {QALERT:.0f}%，留意國安基金是否進場'
        box_cls = " on"
    elif warn:
        msg = f'<strong>⚠ 已進入 {QWARN:.0f}% 警戒區</strong>；跌到約 <span class="num">{th_a:,.0f}</span> 點觸發 {QALERT:.0f}% 極端門檻'
        box_cls = " warn"
    else:
        msg = f'未達 {QWARN:.0f}% 警戒／{QALERT:.0f}% 極端門檻（觸及約 <span class="num">{th_w:,.0f}</span>／<span class="num">{th_a:,.0f}</span> 點）'
        box_cls = ""
    return f'''<div class="qbox{box_cls}"><div class="qhead"><span>季線乖離率（60 日線）</span><span class="num qv {cls(d)}">{d:+.2f}%</span></div>
<div class="qsub">季線 <span class="num">{f2(m["ma"])}</span> 點・{msg}</div></div>'''

def fut_strip():
    ex = R.get("extra") or {}
    fut = ex.get("futures"); ng = ex.get("night")
    parts = []
    if fut and fut.get("foreign_oi") is not None:
        tr = f'／投信 {fut["trust_oi"]:+,}' if fut.get("trust_oi") is not None else ""
        de = f'／自營 {fut["dealer_oi"]:+,}' if fut.get("dealer_oi") is not None else ""
        tot = f'・合計 {fut["total_oi"]:+,} 口' if fut.get("total_oi") is not None else ""
        parts.append(f'<span>外資台指期淨未平倉 <strong class="num {cls(fut["foreign_oi"])}">{fut["foreign_oi"]:+,} 口</strong>（{fut["date"][4:6]}/{fut["date"][6:]}{tr}{de}{tot}）</span>')
    if ng and ng.get("change") is not None:
        pct = f', {html.escape(ng["pct"])}' if ng.get("pct") else ""
        nd = ng.get("date") or ""
        nd_s = f'{nd[4:6]}/{nd[6:]} ' if len(nd) == 8 else ""
        parts.append(f'<span>{nd_s}台指夜盤 <strong class="num {cls(ng["change"])}">{ng["last"]:,.0f}（{ng["change"]:+,.0f}{pct}）</strong></span>')
    return f'<div class="fut-strip">{"".join(parts)}</div>' if parts else ""

def ew_strip():
    ew = R.get("ew") or {}
    tw_ew, tp_ew = ew.get("tw"), ew.get("tp")
    if not (tw_ew and tp_ew): return ""
    ti_pct = (R["taiex"]["close"] / R["taiex"]["prev"] - 1) * 100
    ot_pct = (R["otc"]["close"] / R["otc"]["prev"] - 1) * 100
    return (f'<div class="strip"><span>等權重當日漲跌：上市 <strong class="num {cls(tw_ew["chg"])}">{tw_ew["chg"]:+.2f}%</strong>'
            f'（加權 {ti_pct:+.2f}%・漲 {tw_ew["up"]}/跌 {tw_ew["dn"]}）</span>'
            f'<span>上櫃 <strong class="num {cls(tp_ew["chg"])}">{tp_ew["chg"]:+.2f}%</strong>'
            f'（櫃買 {ot_pct:+.2f}%・漲 {tp_ew["up"]}/跌 {tp_ew["dn"]}）</span></div>')

def stock_badge(code):
    ex = R.get("extra") or {}
    c = str(code)
    if c in set(ex.get("punish") or []): return ' <span class="bdg lock">處置</span>'
    if c in set(ex.get("notice") or []): return ' <span class="bdg warn">注意</span>'
    return ''

def index_card(name, o, key=None):
    chg = o["close"] - o["prev"]; pct = chg / o["prev"] * 100
    return f'''<article class="card"><div class="card-head"><span class="co">{name}</span><span class="tp num">{f2(o["close"])} <small class="{cls(chg)}">{chg:+,.2f}（{pct:+.2f}%）</small></span></div>
<div class="firm">站上 <strong class="num">{count_above(o)}</strong>／6 條均線</div>
{qline_box(o) if key == "taiex" else ""}
{fut_strip() if key == "taiex" else ""}
{dev_bars(o)}
{ma_table(o, name)}{kline_block(key)}</article>'''

def king_card(title, k):
    chg = k["close"] - k["prev"]; pct = chg / k["prev"] * 100
    return f'''<article class="card"><div class="card-head"><span class="co">{title}｜{html.escape(k["name"])}<span class="num">{k["code"]}</span>{stock_badge(k["code"])}</span><span class="tp num">{k["close"]:,.0f} 元 <small class="{cls(chg)}">{chg:+,.0f}（{pct:+.2f}%）</small></span></div>
<div class="firm"><span class="chip keep">{k["mkt"]}</span>站上 <strong class="num">{count_above(k)}</strong>／6 條均線</div>
{dev_bars(k)}
{ma_table(k, k["name"])}</article>'''

top5 = "".join(f'<tr><td>{i+1}. {html.escape(nm)} {c}{stock_badge(c)}</td><td>{mk}</td><td class="r num">{p:,.0f}</td></tr>' for i, (p, c, nm, mk) in enumerate(R["top5"]))
take = "".join(f"<li><div>{t}</div></li>" for t in T["points"])
rg = T.get("regime") or {}
reg_html = f'<div class="regime-row"><span class="regime {rg.get("kind","")}">體制：{html.escape(rg.get("label",""))}</span><span class="regime-d">{html.escape(rg.get("desc",""))}</span></div>' if rg.get("label") else ""
al_cls = " warn" if T.get("alert_level") == "warn" else ""

page = f'''<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>台股均線多空廣度與資金流向 {D.month:02d}/{D.day:02d}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;500;700&family=Noto+Serif+TC:wght@700;900&family=IBM+Plex+Mono:wght@500&display=swap">
<style>{CSS}</style></head><body>
<main>
<header class="mast"><div class="mast-top"><span class="edition">{D:%Y-%m-%d}（週{WD[D.weekday()]}）收盤 · 上市 {R["tw_n"]:,} 檔／上櫃 {R["tp_n"]:,} 檔</span>
<div class="sizer" role="group" aria-label="字級"><span>字級</span><button type="button" data-scale="0.9" aria-pressed="false">小</button><button type="button" data-scale="1" aria-pressed="true">中</button><button type="button" data-scale="1.15" aria-pressed="false">大</button><button type="button" data-scale="1.3" aria-pressed="false">特大</button></div></div>
<h1>台股均線多空廣度與資金流向</h1>
<p class="scope">上市、上櫃股票（排除 ETF、ETN、特別股、受益證券、存託憑證）站在 5／10／20／60／120／240 日均線之上的比例，當日資金流進、流出的產業與次產業，以及加權指數、櫃買指數、價格股王與股后、台積電的均線位置。台股慣例：<span class="up">紅＝線上／漲</span>、<span class="down">綠＝線下／跌</span></p>
</header>

<section aria-labelledby="s-key"><h2 id="s-key">重點結論</h2>
{reg_html}
<p class="lead">{T["lead"]}</p>
{('<p class="qalert' + al_cls + '">⚠ ' + T["alert"] + '</p>') if T.get("alert") else ''}
<ol class="takeaways">{take}</ol>
<p class="callout">{T["callout"]}</p></section>

<section aria-labelledby="s-br"><h2 id="s-br">站上均線比例 <span class="tag">{md(R["date"])} 收盤</span></h2>
<div class="stats">
<div class="stat"><span class="k">上市 20 日線之上</span><span class="v">{R["tw"]["20"]["pct"]:.1f}%</span><span class="d num">{R["tw"]["20"]["above"]:,}／{R["tw"]["20"]["total"]:,} 檔</span></div>
<div class="stat"><span class="k">上櫃 20 日線之上</span><span class="v">{R["tp"]["20"]["pct"]:.1f}%</span><span class="d num">{R["tp"]["20"]["above"]:,}／{R["tp"]["20"]["total"]:,} 檔</span></div>
<div class="stat"><span class="k">上市／上櫃 240 日線之上</span><span class="v">{R["tw"]["240"]["pct"]:.1f}%／{R["tp"]["240"]["pct"]:.1f}%</span><span class="d">年線多空分界</span></div>
</div>
{ew_strip()}
<div class="bars"><h3>各均線之上的家數比例（%）</h3>
<div class="legend"><span><i class="sw tw"></i>上市</span><span><i class="sw tp"></i>上櫃</span><span><i class="sw half"></i>50% 參考線</span></div>
{breadth_bars()}
</div>
<div class="tbl-wrap"><table><thead><tr><th>均線</th><th class="r">上市 線上／有效家數</th><th class="r">上市比例</th><th class="r">上櫃 線上／有效家數</th><th class="r">上櫃比例</th><th class="r">上市減上櫃（百分點）</th></tr></thead><tbody>
{breadth_table()}</tbody></table></div>
<p class="src">有效家數：最新交易日仍掛牌、且已累積足夠交易日可計算該均線的個股；掛牌未滿 N 日者不列入 N 日線統計，所以各均線的分母不同。</p>
</section>

<section aria-labelledby="s-tr"><h2 id="s-tr">近 20 個交易日變化 <span class="tag">每根柱＝當日線上比例</span></h2>
{trend_block("上市")}
{trend_block("上櫃")}
<p class="src">柱高為 0–100%，虛線為 50%；紅柱代表過半個股站上該均線，橘框為最新一日。右上小字為 20 個交易日前到最新一日的變化（百分點）。</p>
</section>

{flows_section()}

<section aria-labelledby="s-ix"><h2 id="s-ix">大盤指數 <span class="tag">加權指數・櫃買指數</span></h2>
<div class="cards">{index_card("發行量加權股價指數", R["taiex"], "taiex")}{index_card("櫃買指數", R["otc"], "otc")}</div>
</section>

{tsmc_section(dev_bars, ma_table, count_above)}

<section aria-labelledby="s-kg"><h2 id="s-kg">價格股王與股后 <span class="tag">上市＋上櫃普通股收盤價最高前兩名</span></h2>
<div class="cards">{king_card("股王", R["kings"][0])}{king_card("股后", R["kings"][1])}</div>
<div class="tbl-wrap"><table><thead><tr><th>收盤價前五名</th><th>市場</th><th class="r">收盤價（元）</th></tr></thead><tbody>{top5}</tbody></table></div>
</section>

<section aria-labelledby="s-m"><h2 id="s-m">計算方式與資料來源</h2>
<ul class="plain">
<li>均線：收盤價簡單移動平均（未還原除權息）；收盤價高於均線才算「線上」，等於均線算線下。當日無成交的個股沿用前一筆收盤價。</li>
<li>季線乖離率：（加權指數收盤 − 60 日線）÷ 60 日線；採兩段式提醒：乖離 ≤ -10% 顯示第一階修正警戒、≤ -17% 顯示極端門檻警示（自訂門檻，提醒留意國安基金動向，非官方訊號）。</li>
<li>等權重當日漲跌：排除 ETF／DR 與缺值股後，計算上市、上櫃普通股當日漲跌幅之簡單算術平均，便於對照加權指數是否受權值股單獨拉抬。</li>
<li>週K、月K：以加權指數、櫃買指數每日開高低收合成，一週（週一至週五）或一個月為一根；本週、本月尚未結束，標示「進行中」。開盤＝期間第一個交易日開盤，最高、最低＝期間內最高、最低，收盤＝最新收盤；漲跌與前一根週K、月K收盤比較。「收盤位於區間」＝（收盤－期間最低）÷（期間最高－期間最低）。5／10／20 週線、月線＝最近 5／10／20 根週K、月K收盤（含本週、本月）的簡單平均。</li>
<li>個股範圍：證券代號為 4 碼數字且不以 0 開頭的股票（含 KY 股），並排除名稱含「-DR」的臺灣存託憑證；等於排除 ETF（00 開頭）、ETN、特別股、受益證券、權證與存託憑證。</li>
<li>資金流向：三大法人買賣超用證交所「三大法人買賣超日報」與櫃買中心「三大法人買賣明細」的買賣超股數乘以當日收盤價估算，不是實際成交金額；成交比重用每日收盤行情的成交金額計算。</li>
<li>資料期間：上市 {dd(R["first_tw"]):%Y/%m/%d} 起 {R["ndays_tw"]} 個交易日、上櫃 {dd(R["first_tp"]):%Y/%m/%d} 起 {R["ndays_tp"]} 個交易日，至 {D:%Y/%m/%d}，全部數字以程式計算。</li>
</ul>
<ol class="sources">
<li><a href="https://www.twse.com.tw/zh/trading/historical/mi-index.html">臺灣證券交易所｜每日收盤行情（全部，不含權證、牛熊證）</a>，含發行量加權股價指數</li>
<li><a href="https://www.tpex.org.tw/zh-tw/mainboard/trading/info/pricing.html">證券櫃檯買賣中心｜上櫃股票每日收盤行情</a></li>
<li><a href="https://www.tpex.org.tw/zh-tw/indices/info/history.html">證券櫃檯買賣中心｜櫃買指數歷史資料</a></li>
<li><a href="https://www.twse.com.tw/zh/indices/taiex/mi-5min-hist.html">臺灣證券交易所｜發行量加權股價指數歷史資料（開高低收）</a></li>
<li><a href="https://www.twse.com.tw/zh/trading/foreign/t86.html">臺灣證券交易所｜三大法人買賣超日報</a>、<a href="https://www.tpex.org.tw/zh-tw/mainboard/trading/major-institutional/detail/day.html">證券櫃檯買賣中心｜三大法人買賣明細</a></li>
<li><a href="https://www.twse.com.tw/zh/trading/historical/stock-day.html">臺灣證券交易所｜個股日成交資訊（2330 台積電）</a></li>
<li><a href="https://ic.tpex.org.tw/">證券櫃檯買賣中心｜產業價值鏈資訊平台</a>（次產業分類）；產業別取自證交所、櫃買中心公開資料平台的上市、上櫃公司基本資料</li>
<li><a href="https://openapi.taifex.com.tw/">臺灣期貨交易所 OpenAPI</a>（三大法人臺股期貨未平倉）與證交所／櫃買中心注意與處置有價證券公告</li>
</ol>
</section>
<p class="foot">本頁為統計整理，不構成投資建議。資料截至 {D:%Y/%m/%d} 收盤。</p>
</main>
<script>
(function(){{
document.querySelectorAll('.tbl-wrap table').forEach(function(t){{var h=Array.prototype.map.call(t.querySelectorAll('thead th'),function(th){{return th.textContent.trim();}});t.querySelectorAll('tbody tr').forEach(function(tr){{Array.prototype.forEach.call(tr.children,function(td,i){{if(h[i])td.setAttribute('data-label',h[i]);}});}});}});
var root=document.documentElement;var buttons=Array.prototype.slice.call(document.querySelectorAll('.sizer button'));
function apply(s){{root.style.setProperty('--scale',s);buttons.forEach(function(b){{b.setAttribute('aria-pressed',b.dataset.scale===String(s)?'true':'false');}});}}
var saved=null;try{{saved=localStorage.getItem('tw-breadth-scale');}}catch(e){{}}
if(saved&&buttons.some(function(b){{return b.dataset.scale===saved;}}))apply(saved);
buttons.forEach(function(b){{b.addEventListener('click',function(){{apply(b.dataset.scale);try{{localStorage.setItem('tw-breadth-scale',b.dataset.scale);}}catch(e){{}}}});}});
}})();
</script></body></html>'''
open(os.path.join(os.environ["RPT"],"index.html"), "w", encoding="utf-8").write(page)
print("ok", len(page))
