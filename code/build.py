import os
import json, datetime, html
import sys, os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from flows_section import section as flows_section
from tsmc_section import tsmc_section
R = json.load(open(os.path.join(os.environ["RPT"],"result.json")))
T = json.load(open(os.path.join(os.environ["RPT"],"takeaways.json")))
MAS = ["5", "10", "20", "60", "120", "240"]
WD = "一二三四五六日"
def dd(s): return datetime.date(int(s[:4]), int(s[4:6]), int(s[6:]))
D = dd(R["date"])
def f2(x): return f"{x:,.2f}"
def fp(x): return f"{x:+.2f}%"
def cls(x): return "up" if x > 0 else ("down" if x < 0 else "")
def md(s): return f"{int(s[4:6])}/{int(s[6:])}"

CSS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"base.css")).read()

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
                    f'<td class="r num">{b["above"]:,}／{b["total"]:,}</td><td class="r num">{b["pct"]:.2f}%</td><td class="r num {cls(gap)}">{gap:+.2f} 個百分點</td></tr>')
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

def trend_chart():
    dates = R["trend_dates"]; n = len(dates)
    W_, H_, l, r, t, b = 360, 220, 40, 8, 10, 26
    X = lambda i: l + (W_ - l - r) * i / (n - 1)
    Y = lambda v: t + (H_ - t - b) * (1 - v / 100)
    grid = "".join(f'<line x1="{l}" x2="{W_-r}" y1="{Y(g):.1f}" y2="{Y(g):.1f}" class="g{" mid" if g == 50 else ""}"/><text x="{l-6}" y="{Y(g)+4:.1f}" class="ax" text-anchor="end">{g}%</text>' for g in (0, 25, 50, 75, 100))
    xt = "".join(f'<text x="{X(i):.1f}" y="{H_-6}" class="ax" text-anchor="{an}">{md(dates[i])}</text>' for i, an in ((0, "start"), (n // 2, "middle"), (n - 1, "end")))
    svgs = []; legends = []
    for ma in MAS:
        paths = []
        for mk, c in (("上市", "tw"), ("上櫃", "tp")):
            s_ = R["trend"][mk][ma]
            pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(s_) if v is not None)
            paths.append(f'<polyline points="{pts}" class="ln {c}"/><circle cx="{X(n-1):.1f}" cy="{Y(s_[-1]):.1f}" r="4" class="pt {c}"/>')
        hid = "" if ma == "20" else " hidden"
        a, b_ = R["trend"]["上市"][ma], R["trend"]["上櫃"][ma]
        da, db = a[-1] - a[-2], b_[-1] - b_[-2]
        aria = f"{ma} 日線之上比例：上市由 {a[0]:.1f}% 變為 {a[-1]:.1f}%，上櫃由 {b_[0]:.1f}% 變為 {b_[-1]:.1f}%"
        svgs.append(f'<svg viewBox="0 0 {W_} {H_}" class="tchart" data-ma="{ma}" role="img" aria-label="{aria}"{hid}>{grid}{xt}{"".join(paths)}</svg>')
        legends.append(f'<div class="tleg" data-ma="{ma}"{hid}><span><i class="sw tw"></i>上市 <b class="num">{a[-1]:.1f}%</b> <small class="num {cls(da)}">較前一日 {da:+.1f} 個百分點</small></span>'
                       f'<span><i class="sw tp"></i>上櫃 <b class="num">{b_[-1]:.1f}%</b> <small class="num {cls(db)}">較前一日 {db:+.1f} 個百分點</small></span></div>')
    btn = "".join(f'<button type="button" data-ma="{ma}" aria-pressed="{"true" if ma == "20" else "false"}">{ma} 日</button>' for ma in MAS)
    return f'<div class="bars"><div class="mabtn" role="group" aria-label="選擇均線">{btn}</div>{"".join(legends)}{"".join(svgs)}<p class="src">縱軸為站上該均線的家數比例，虛線為 50%；按上方按鈕切換均線。</p></div>'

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

def index_card(name, o):
    chg = o["close"] - o["prev"]; pct = chg / o["prev"] * 100
    return f'''<article class="card"><div class="card-head"><span class="co">{name}</span><span class="tp num">{f2(o["close"])} <small class="{cls(chg)}">{chg:+,.2f}（{pct:+.2f}%）</small></span></div>
<div class="firm">站上 <strong class="num">{count_above(o)}</strong>／6 條均線</div>
{dev_bars(o)}
{ma_table(o, name)}</article>'''

def king_card(title, k):
    chg = k["close"] - k["prev"]; pct = chg / k["prev"] * 100
    return f'''<article class="card"><div class="card-head"><span class="co">{title}｜{html.escape(k["name"])}<span class="num">{k["code"]}</span></span><span class="tp num">{k["close"]:,.0f} 元 <small class="{cls(chg)}">{chg:+,.0f}（{pct:+.2f}%）</small></span></div>
<div class="firm"><span class="chip keep">{k["mkt"]}</span>站上 <strong class="num">{count_above(k)}</strong>／6 條均線</div>
{dev_bars(k)}
{ma_table(k, k["name"])}</article>'''

top5 = "".join(f'<tr><td>{i+1}. {html.escape(nm)} {c}</td><td>{mk}</td><td class="r num">{p:,.0f}</td></tr>' for i, (p, c, nm, mk) in enumerate(R["top5"]))
take = "".join(f"<li><div>{t}</div></li>" for t in T["points"])

page = f'''<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>台股均線多空廣度 {D.month:02d}/{D.day:02d}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;500;700&family=Noto+Serif+TC:wght@700;900&family=IBM+Plex+Mono:wght@500&display=swap">
<style>{CSS}</style></head><body>
<main>
<header class="mast"><div class="mast-top"><span class="edition">{D:%Y-%m-%d}（週{WD[D.weekday()]}）收盤 · 上市 {R["tw_n"]:,} 檔／上櫃 {R["tp_n"]:,} 檔</span>
<div class="sizer" role="group" aria-label="字級"><span>字級</span><button type="button" data-scale="0.9" aria-pressed="false">小</button><button type="button" data-scale="1" aria-pressed="true">中</button><button type="button" data-scale="1.15" aria-pressed="false">大</button><button type="button" data-scale="1.3" aria-pressed="false">特大</button></div></div>
<h1>台股均線多空廣度與資金流向</h1>
<p class="scope">上市、上櫃股票（排除 ETF、ETN、特別股、受益證券、存託憑證）站在 5／10／20／60／120／240 日均線之上的比例，各產業與次產業的成交額、成交占比與法人買賣超（估計），以及加權指數、櫃買指數、價格股王與股后、台積電的均線位置。台股慣例：<span class="up">紅＝線上／漲</span>、<span class="down">綠＝線下／跌</span></p>
</header>

<section aria-labelledby="s-key"><h2 id="s-key">重點結論</h2>
<p class="lead">{T["lead"]}</p>
<ol class="takeaways">{take}</ol>
<p class="callout small">{T["callout"]}</p></section>

<section aria-labelledby="s-br"><h2 id="s-br">站上均線比例：上市、上櫃對照 <span class="tag">近 20 個交易日</span></h2>
{trend_chart()}
<details class="calc"><summary>計算說明與各均線分母（{md(R["date"])} 收盤）</summary>
<div class="tbl-wrap"><table><thead><tr><th>均線</th><th class="r">上市 線上／有效家數</th><th class="r">上市比例</th><th class="r">上櫃 線上／有效家數</th><th class="r">上櫃比例</th><th class="r">上市減上櫃</th></tr></thead><tbody>
{breadth_table()}</tbody></table></div>
<p class="src">有效家數：最新交易日仍掛牌、且已累積足夠交易日可計算該均線的個股；掛牌未滿 N 日者不列入 N 日線統計，所以各均線的分母不同。收盤價高於均線才算線上；當日無成交沿用前一筆收盤價；均線未還原除權息。比例差以「個百分點」表示。</p>
</details>
</section>

{flows_section()}

<section aria-labelledby="s-ix"><h2 id="s-ix">大盤指數 <span class="tag">加權指數・櫃買指數</span></h2>
<div class="cards">{index_card("發行量加權股價指數", R["taiex"])}{index_card("櫃買指數", R["otc"])}</div>
</section>

{tsmc_section(dev_bars, ma_table, count_above)}

<section aria-labelledby="s-kg"><h2 id="s-kg">價格股王與股后 <span class="tag">上市＋上櫃普通股收盤價最高前兩名</span></h2>
<div class="cards">{king_card("股王", R["kings"][0])}{king_card("股后", R["kings"][1])}</div>
<div class="tbl-wrap"><table><thead><tr><th>收盤價前五名</th><th>市場</th><th class="r">收盤價（元）</th></tr></thead><tbody>{top5}</tbody></table></div>
</section>

<section aria-labelledby="s-m"><h2 id="s-m">計算方式與資料來源</h2>
<ul class="plain">
<li>均線：收盤價簡單移動平均（未還原除權息）；收盤價高於均線才算「線上」，等於均線算線下。當日無成交的個股沿用前一筆收盤價。</li>
<li>個股範圍：證券代號為 4 碼數字且不以 0 開頭的股票（含 KY 股），並排除名稱含「-DR」的臺灣存託憑證；等於排除 ETF（00 開頭）、ETN、特別股、受益證券、權證與存託憑證。</li>
<li>資金流向：成交額取自每日收盤行情的成交金額；成交占比＝族群成交額 ÷ 全市場成交額（%），兩個占比的差以「個百分點」表示；前五日合計占比＝前 5 個交易日（不含當日）族群成交額合計 ÷ 同期全市場成交額合計。三大法人買賣超用證交所「三大法人買賣超日報」與櫃買中心「三大法人買賣明細」的買賣超股數乘以當日收盤價估計，不是實際成交金額；外資含外資自營商，自營商含避險。</li><li>台積電影響指數點數＝前一日市值權重 × 台積電漲跌幅 × 前一日加權指數（估計）。本頁未做歷史回測，只描述當日數字與變化。</li>
<li>資料期間：上市 {dd(R["first_tw"]):%Y/%m/%d} 起 {R["ndays_tw"]} 個交易日、上櫃 {dd(R["first_tp"]):%Y/%m/%d} 起 {R["ndays_tp"]} 個交易日，至 {D:%Y/%m/%d}，全部數字以程式計算。</li>
</ul>
<ol class="sources">
<li><a href="https://www.twse.com.tw/zh/trading/historical/mi-index.html">臺灣證券交易所｜每日收盤行情（全部，不含權證、牛熊證）</a>，含發行量加權股價指數</li>
<li><a href="https://www.tpex.org.tw/zh-tw/mainboard/trading/info/pricing.html">證券櫃檯買賣中心｜上櫃股票每日收盤行情</a></li>
<li><a href="https://www.tpex.org.tw/zh-tw/indices/info/history.html">證券櫃檯買賣中心｜櫃買指數歷史資料</a></li>
<li><a href="https://www.twse.com.tw/zh/trading/foreign/t86.html">臺灣證券交易所｜三大法人買賣超日報</a>、<a href="https://www.tpex.org.tw/zh-tw/mainboard/trading/major-institutional/detail/day.html">證券櫃檯買賣中心｜三大法人買賣明細</a></li>
<li><a href="https://www.twse.com.tw/zh/trading/historical/stock-day.html">臺灣證券交易所｜個股日成交資訊（2330 台積電）</a></li>
<li><a href="https://ic.tpex.org.tw/">證券櫃檯買賣中心｜產業價值鏈資訊平台</a>（次產業分類）；產業別取自證交所、櫃買中心公開資料平台的上市、上櫃公司基本資料</li>
</ol>
</section>
<p class="foot">本頁為統計整理，不構成投資建議。資料截至 {D:%Y/%m/%d} 收盤。</p>
</main>
<script>
(function(){{
document.querySelectorAll('.tbl-wrap table').forEach(function(t){{var h=Array.prototype.map.call(t.querySelectorAll('thead th'),function(th){{return th.textContent.trim();}});t.querySelectorAll('tbody tr').forEach(function(tr){{Array.prototype.forEach.call(tr.children,function(td,i){{if(h[i])td.setAttribute('data-label',h[i]);}});}});}});
document.querySelectorAll('.mabtn button').forEach(function(b){{b.addEventListener('click',function(){{var m=b.dataset.ma;document.querySelectorAll('.mabtn button').forEach(function(x){{x.setAttribute('aria-pressed',x.dataset.ma===m?'true':'false');}});document.querySelectorAll('.tchart,.tleg').forEach(function(x){{x.hidden=x.dataset.ma!==m;}});}});}});
var root=document.documentElement;var buttons=Array.prototype.slice.call(document.querySelectorAll('.sizer button'));
function apply(s){{root.style.setProperty('--scale',s);buttons.forEach(function(b){{b.setAttribute('aria-pressed',b.dataset.scale===String(s)?'true':'false');}});}}
var saved=null;try{{saved=localStorage.getItem('tw-breadth-scale');}}catch(e){{}}
if(saved&&buttons.some(function(b){{return b.dataset.scale===saved;}}))apply(saved);
buttons.forEach(function(b){{b.addEventListener('click',function(){{apply(b.dataset.scale);try{{localStorage.setItem('tw-breadth-scale',b.dataset.scale);}}catch(e){{}}}});}});
}})();
</script></body></html>'''
open(os.path.join(os.environ["RPT"],"index.html"), "w").write(page)
print("ok", len(page))
