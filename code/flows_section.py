"""資金流向區塊（新版）：成交額、成交占比、法人買賣超估計金額分開呈現；占比差用「個百分點」。"""
import os, json, html, re
F = json.load(open(os.path.join(os.environ["RPT"], "flows_v2.json")))
D = F["dates"]


def md(s): return f"{int(s[4:6])}/{int(s[6:])}"
def cls(x): return "up" if x and x > 0 else ("down" if x and x < 0 else "")
def short(k): return re.sub(r"[（(].*?[)）]", "", k)
def e(s): return html.escape(str(s))
def nm(k): return "其他業" if k == "其他" else k
def seg_name(k):
    a, b = k.split("｜", 1); return short(b), a


DOM = F["dom"]
SCOPE = "上市＋上櫃普通股（排除 ETF、ETN、特別股、受益證券、存託憑證）"


def lead_txt(r, show_rest=True):
    if not r["lead"]:
        return "—"
    c, n, v = r["lead"]
    same = f'<span class="badge same" title="{e(DOM[c]["nm"])}是 {DOM[c]["rows"]} 列的最大個股">同檔×{DOM[c]["rows"]}</span>' if c in DOM else ""
    t = f'{e(n)} <span class="num {cls(v)}">{v:+,.2f}</span>{same}'
    if show_rest and r["rest"] is not None:
        t += f'，其餘 <span class="num {cls(r["rest"])}">{r["rest"]:+,.2f}</span>'
        if r["flip"]:
            t += '<span class="badge flip">扣除後方向翻轉</span>'
    return f'<span class="lt">{t}</span>'


def bars(rows, title, note=""):
    """rows: (標籤, 長條數值, 小字, 右側顯示文字, 右側顏色依據)；長條長度依絕對值，紅＝正、綠＝負。"""
    mx = max(abs(r[1]) for r in rows) or 1
    out = []
    for lab, v, sub, disp, cv in rows:
        w = abs(v) / mx * 100
        out.append(f'<div class="fr"><span class="lbl">{lab}<small>{sub}</small></span><div class="ftrack"><div class="fbar {"r" if v >= 0 else "l"}{" nb" if cv is None else ""}" style="width:{w:.2f}%"></div></div><span class="num fv {cls(cv)}">{disp}</span></div>')
    n = f'<p class="src">{note}</p>' if note else ""
    return f'<div class="fbars one"><h3>{title}</h3>{"".join(out)}{n}</div>'


def pp(x): return f'{x:+.2f}<small>個百分點</small>'


def section():
    ind = F["ind"]; it = F["inst_tot"]
    d0, d1 = md(D[-1]), md(D[-2]); p5 = f"{md(D[1])}–{md(D[-2])}"
    mchg = F["M0"] - F["M1"]
    # 產業圖：依今日成交額排序，前 12 名
    top = ind[:12]
    ind_bar = bars([(e(nm(r["k"])), r["T0"],
                     f'{r["T0"]:,.0f} 億，較昨日 <span class="{cls(r["dT"])}">{r["dT"]:+,.1f} 億</span>・占比 <span class="{cls(r["dp1"])}">{r["dp1"]:+.2f} 個百分點</span>',
                     f'{r["sh0"]:.2f}%', None) for r in top],
                   f"今日成交額前 12 大產業（長條＝成交額；右側＝今日占比）",
                   note=f"占比＝產業成交額 ÷ 全市場成交額；占比變化以「個百分點」表示。實際成交額的增減直接用兩天的產業成交額相減，與占比變化可能方向相反。")
    rows = []
    for i, r in enumerate(ind):
        if i == 12:
            rows.append("@@SPLIT@@")
        rows.append(
            f'<tr><td>{e(nm(r["k"]))}<span class="cnt num"> {r["n"]} 檔</span></td>'
            f'<td class="r num">{r["T0"]:,.2f}</td><td class="r num {cls(r["dT"])}">{r["dT"]:+,.2f}</td>'
            f'<td class="r num">{r["sh0"]:.2f}%</td><td class="r num">{r["sh1"]:.2f}%</td><td class="r num">{r["sh5"]:.2f}%</td>'
            f'<td class="r num {cls(r["inst"])}">{r["inst"]:+,.2f}</td><td class="r wide">{lead_txt(r)}</td></tr>')
    head = (f'<thead><tr><th>產業</th><th class="r">今日成交額（億元）</th><th class="r">較昨日增減（億元）</th>'
           f'<th class="r">今日占比</th><th class="r">昨日占比</th><th class="r">前五日合計占比</th><th class="r">今日法人買賣超估計（億元）</th>'
           f'<th class="r">法人金額最大個股（估計，億元）</th></tr></thead>')
    body = "".join(rows).split("@@SPLIT@@")
    tbl = (f'<div class="tbl-wrap"><table>{head}<tbody>{body[0]}</tbody></table></div>'
           + (f'<details class="calc"><summary>其餘 {len(ind) - 12} 個產業</summary><div class="tbl-wrap"><table>{head}<tbody>{body[1]}</tbody></table></div></details>' if len(body) > 1 else ""))
    _unused = (f'<div class="tbl-wrap"><table><thead><tr><th>產業</th><th class="r">今日成交額（億元）</th><th class="r">較昨日增減（億元）</th>'
           f'<th class="r">今日占比</th><th class="r">昨日占比</th><th class="r">前五日合計占比</th><th class="r">今日法人買賣超（估計，億元）</th>'
           f'<th class="r">法人金額最大個股（估計，億元）</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')
    L = F["lists"]

    def si(r):
        a, b = seg_name(r["k"])
        return (f'{e(a)}<span class="chain">（{e(b)}產業鏈）</span>', r["inst"],
                f'外資 {r["fi"]:+.1f}／投信 {r["tr"]:+.1f}／自營 {r["de"]:+.1f}・占該次產業成交 {r["ip"]:+.2f}%・最大個股 {lead_txt(r)}',
                f'{r["inst"]:+,.2f}<small>億（估計）</small>', r["inst"])

    def sp(r):
        a, b = seg_name(r["k"])
        return (f'{e(a)}<span class="chain">（{e(b)}產業鏈）</span>', r["dp5"],
                f'前五日合計 {r["sh5"]:.2f}%→今日 {r["sh0"]:.2f}%・成交額 {r["T0"]:,.1f} 億（較昨日 <span class="{cls(r["dT"])}">{r["dT"]:+,.1f}</span>）・平均漲跌 <span class="{cls(r["chg"])}">{r["chg"]:+.2f}%</span>・法人估計 <span class="{cls(r["inst"])}">{r["inst"]:+,.1f} 億</span>・最大個股 {lead_txt(r, False)}',
                pp(r["dp5"]), r["dp5"])

    dom_list = sorted(DOM.items(), key=lambda x: (-x[1]["rows"], x[0]))
    dom_txt = "、".join(f'{e(v["nm"])}（{v["rows"]} 列）' for c, v in dom_list if v["rows"] >= 3)
    dom_note = (f'<div class="note"><strong>同一檔個股主導多個榜單：</strong>{dom_txt}。同一家公司可同時屬於多個次產業，'
                f'它的買賣超會同時出現在這些榜單；標示「同檔×N」的列，數字主要是同一筆買賣，不代表這些產業同步轉向。</div>') if dom_txt else ""
    srow = lambda x: f'<tr><td>{e(x[2])} {x[1]}</td><td>{x[3]}</td><td class="r num {cls(x[0])}">{x[0]:+,.2f}</td><td class="r num {cls(x[4])}">{x[4]:+,.2f}</td><td class="r num {cls(x[5])}">{x[5]:+,.2f}</td><td class="r num {cls(x[6])}">{x[6]:+,.2f}</td><td class="r num {cls(x[7] or 0)}">{"—" if x[7] is None else format(x[7], "+.2f") + "%"}</td></tr>'
    shead = '<thead><tr><th>個股</th><th>市場</th><th class="r">三大法人（估計，億元）</th><th class="r">外資</th><th class="r">投信</th><th class="r">自營商</th><th class="r">當日漲跌</th></tr></thead>'
    return f'''<section aria-labelledby="s-fl"><h2 id="s-fl">資金流向：產業與次產業 <span class="tag">{d0} 單日</span></h2>
<div class="note">三種數字分開看：<strong>①成交額</strong>是實際成交金額（億元），增減直接用兩天相減；<strong>②成交占比</strong>是占全市場成交額的 %，兩個占比相減用「個百分點」；<strong>③法人買賣超（估計）</strong>是三大法人買賣超股數 × 當日收盤價，不是實際成交金額。全市場成交額縮小時，某族群占比提高，成交額仍可能減少。統計範圍：{SCOPE}。</div>
<div class="stats">
<div class="stat"><span class="k">全市場成交額</span><span class="v">{F["M0"]:,.0f} 億</span><span class="d">{d1} 為 {F["M1"]:,.0f} 億（<span class="{cls(mchg)}">{mchg:+,.0f} 億，{(F["M0"] / F["M1"] - 1) * 100:+.1f}%</span>）</span></div>
<div class="stat"><span class="k">三大法人合計（估計）</span><span class="v {cls(it[3])}">{it[3]:+,.2f} 億</span><span class="d">外資 {it[0]:+,.2f}／投信 {it[1]:+,.2f}／自營 {it[2]:+,.2f}</span></div>
<div class="stat"><span class="k">前五日（{p5}）日均成交額</span><span class="v">{F["MA5"]:,.0f} 億</span><span class="d">今日較日均 {(F["M0"] / F["MA5"] - 1) * 100:+.1f}%</span></div>
</div>
<h3>產業（證交所／櫃買中心官方產業別）</h3>
{ind_bar}
{tbl}
<p class="src">前五日合計占比＝{p5} 五日產業成交額合計 ÷ 同期全市場成交額合計（不含今天）。「法人金額最大個股」取法人買賣超估計金額絕對值最大的成分股；「其餘」為扣除它後其他成分股的合計，標「扣除後方向翻轉」代表產業整體方向是由這一檔決定。</p>
<h3>次產業（櫃買中心產業價值鏈分類）</h3>
{dom_note}
<div class="twocol">{bars([si(r) for r in L["si_top"]], "法人買超（估計）前 15 名次產業")}{bars([si(r) for r in L["si_bot"]], "法人賣超（估計）前 15 名次產業")}</div>
<div class="twocol">{bars([sp(r) for r in L["sp_up"]], "成交占比增加前 15 名次產業（今日 vs 前五日合計）")}{bars([sp(r) for r in L["sp_dn"]], "成交占比減少前 15 名次產業（今日 vs 前五日合計）")}</div>
<p class="src">次產業取自櫃買中心「產業價值鏈資訊平台」的環節（括號內為所屬產業鏈），只列成分 5 檔以上的環節，共 {F["nsegs"]} 個。一家公司可同時屬於多個環節，各環節數字不能相加。「占該次產業成交」＝法人買賣超估計金額 ÷ 該次產業當日成交額。</p>
<h3>法人買賣超（估計）最大的個股</h3>
<div class="twocol"><div class="tbl-wrap"><table>{shead}<tbody>{"".join(srow(x) for x in F["sbuy"])}</tbody></table></div><div class="tbl-wrap"><table>{shead}<tbody>{"".join(srow(x) for x in F["ssell"])}</tbody></table></div></div>
</section>'''
