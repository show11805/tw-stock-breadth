#!/usr/bin/env python3
"""電腦版：把瀏覽器取回的編碼文字（可多段，依序寫在同一檔、可含換行）還原成證交所格式的檔案。
用法：python3 pc_decode.py 編碼檔 輸出資料夾 [應有長度]"""
import sys, os, json, gzip, base64
src, out = sys.argv[1], sys.argv[2]
txt = "".join(open(src).read().split())
if len(sys.argv) > 3 and len(txt) != int(sys.argv[3]):
    sys.exit(f"長度不符：取回 {len(txt)}，應為 {sys.argv[3]}")
MAP = "!#$%&*-.:;"
txt = txt.translate({ord(c): str(i) for i, c in enumerate(MAP)})
P = json.loads(gzip.decompress(base64.b64decode(txt)))
os.makedirs(out, exist_ok=True)
for d, o in P["mi"].items():
    rows = [[c, n, v, "", a, "", "", "", p, sg, ch] for c, n, v, a, p, sg, ch in o.get("rows", [])]
    j = {"stat": o["stat"], "tables": [{"title": "每日收盤行情(全部(不含權證、牛熊證))", "data": rows}]}
    if o.get("tx"): j["tables"].append({"title": "價格指數(臺灣證券交易所)", "data": [["發行量加權股價指數", o["tx"]]]})
    json.dump(j, open(f"{out}/MI_{d}.json", "w"), ensure_ascii=False)
    print("收盤", d, o["stat"], len(rows), "檔")
for d, o in P["t86"].items():
    rows = [[c, "", "", "", a, "", "", b, "", "", e, f] + [""] * 6 + [g] for c, a, b, e, f, g in o.get("rows", [])]
    json.dump({"stat": o["stat"], "data": rows}, open(f"{out}/T86_{d}.json", "w"), ensure_ascii=False)
    print("法人", d, o["stat"], len(rows), "檔")
for m, rows in P.get("ix", {}).items():
    if rows:
        json.dump({"data": rows}, open(f"{out}/IDX_{m}.json", "w"), ensure_ascii=False)
        print("指數開高低收", m, len(rows), "日")
