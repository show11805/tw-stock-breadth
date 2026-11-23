#!/usr/bin/env python3
"""發布前檢查：資料合理性 + 版面（390／1280 寬、字級特大、無 JS 錯誤、無水平捲動、深色底）。
用法：python3 validate.py 工作資料夾 ；全部通過印出 ALL OK，否則以結束碼 1 離開。"""
import sys, json, os
W = sys.argv[1]
R = json.load(open(f"{W}/result.json")); F = json.load(open(f"{W}/flows_v2.json")); T = json.load(open(f"{W}/tsmc.json"))
err = []
if not (900 <= R["tw_n"] <= 1300): err.append(f"上市檔數異常 {R['tw_n']}")
if not (700 <= R["tp_n"] <= 1100): err.append(f"上櫃檔數異常 {R['tp_n']}")
if R["ndays_tw"] < 260 or R["ndays_tp"] < 260: err.append("歷史交易日不足 260 天")
for k in ("tw", "tp"):
    for n, v in R[k].items():
        if not (0 <= v["pct"] <= 100) or v["total"] < 500: err.append(f"{k} {n} 日線統計異常 {v}")
if T["inst"][-1]["d"] != R["date"]: err.append("台積電法人資料日期不是本日")
if T["recent"][-1]["d"] != R["date"]: err.append("台積電行情日期不是本日")
if len(F["ind"]) < 30: err.append("產業數不足")
if F["M0"] <= 0: err.append("全市場成交金額為零")
# 交易日一致：頁首、上市行情、上櫃行情、三大法人、加權與櫃買指數都必須是同一天
if os.path.exists(f"{W}/dates_check.json"):
    DC = json.load(open(f"{W}/dates_check.json")); SH = json.load(open(f"{W}/shell_result.json"))
    want = R["date"]
    got = dict(DC, otc_end=SH["end"], flows_end=json.load(open(f"{W}/flows_v2.json"))["dates"][-1])
    bad = {k: v for k, v in got.items() if v != want}
    if bad: err.append(f"交易日不一致（頁首 {want}）：{bad}")
else:
    err.append("缺少 dates_check.json，無法核對交易日")
# 同日重跑不重複寫入：快取日期必須唯一且遞增
cache = sys.argv[2] if len(sys.argv) > 2 else None
if cache and os.path.exists(cache):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cache_io
    ks = cache_io.load(cache)[0].keys(); ks = list(ks)
    if len(ks) != len(set(ks)) or ks != sorted(ks): err.append("快取交易日重複或順序錯誤")
F2 = json.load(open(f"{W}/flows_v2.json"))
if abs(sum(r["dp1"] for r in F2["ind"])) > 1: err.append("產業占比變化加總偏離零")
html = open(f"{W}/index.html", encoding="utf-8").read()
if "流進" in html or "流出" in html: err.append("頁面仍有「流進／流出」用語")
import re as _re
if _re.search(r"法人[^<]{0,6}買賣超(?![^<]{0,8}估計)", html) and "（估計）" not in html: err.append("法人金額未標「估計」")
title_date = f"{R['date'][4:6]}/{R['date'][6:]}"
if f"<title>台股均線多空廣度 {title_date}</title>" not in html: err.append("頁首標題日期與資料日期不一致")
if "NaN" in html or "None" in html or "undefined" in html: err.append("頁面出現 NaN／None／undefined")
try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w in (390, 1280):
            pg = b.new_page(viewport={"width": w, "height": 900}); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto("file://" + os.path.abspath(f"{W}/index.html")); pg.wait_for_timeout(500)
            for sc in ("1", "1.3"):
                pg.click(f'button[data-scale="{sc}"]'); pg.wait_for_timeout(200)
                sw, over, bg = pg.evaluate('''()=>{const d=document.documentElement;let o=0;document.querySelectorAll('main *').forEach(e=>{if(e.closest('thead'))return;const r=e.getBoundingClientRect();if(r.width&&r.right>d.clientWidth+1)o++});return [d.scrollWidth-d.clientWidth,o,getComputedStyle(document.body).backgroundColor]}''')
                if sw > 0 or over: err.append(f"{w}px 字級 {sc} 有水平溢出（{sw}px，{over} 個元素）")
                if bg != "rgb(14, 19, 25)": err.append(f"{w}px 背景不是深色 {bg}")
            if errs: err.append(f"{w}px JS 錯誤：{errs[:2]}")
        b.close()
except ImportError:
    print("（未安裝 playwright，略過版面檢查；可用 pip install playwright --break-system-packages && playwright install chromium）")
if err:
    print("FAILED"); [print("-", e) for e in err]; sys.exit(1)
print("ALL OK")
