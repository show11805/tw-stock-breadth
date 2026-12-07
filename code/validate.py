#!/usr/bin/env python3
"""發布前檢查：資料合理性 + 版面（390／1280 寬、字級特大、無 JS 錯誤、無水平捲動、深色底）。
用法：python3 validate.py 工作資料夾 ；全部通過印出 ALL OK，否則以結束碼 1 離開。"""
import sys, json, os
W = sys.argv[1]
R = json.load(open(f"{W}/result.json", encoding="utf-8")); F = json.load(open(f"{W}/flows.json", encoding="utf-8")); T = json.load(open(f"{W}/tsmc.json", encoding="utf-8"))
TK = json.load(open(f"{W}/takeaways.json", encoding="utf-8"))
err = []
if not (900 <= R["tw_n"] <= 1300): err.append(f"上市檔數異常 {R['tw_n']}")
if not (700 <= R["tp_n"] <= 1100): err.append(f"上櫃檔數異常 {R['tp_n']}")
if R["ndays_tw"] < 260 or R["ndays_tp"] < 260: err.append("歷史交易日不足 260 天")
for k in ("tw", "tp"):
    for n, v in R[k].items():
        if not (0 <= v["pct"] <= 100) or v["total"] < 500: err.append(f"{k} {n} 日線統計異常 {v}")
if T["inst"][-1]["d"] != R["date"]: err.append("台積電法人資料日期不是本日")
if T["recent"][-1]["d"] != R["date"]: err.append("台積電行情日期不是本日")
if abs(sum(r["flow1"] for r in F["ind"])) > F["M0"] * 0.02: err.append("產業資金流進流出加總偏離零太多")
if len(F["ind"]) < 30: err.append("產業數不足")
if F["M0"] <= 0: err.append("全市場成交金額為零")
html = open(f"{W}/index.html", encoding="utf-8").read()
if "NaN" in html or "None" in html or "undefined" in html: err.append("頁面出現 NaN／None／undefined")
if not (TK.get("regime") or {}).get("label"): err.append("缺少市場體制標籤")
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
