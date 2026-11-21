#!/usr/bin/env python3
"""把瀏覽器抓的補歷史（gzip+base64 JSON：{日期:{px:{代號:收盤}, tx:加權指數}}）轉成與證交所格式相同的每日檔，供 build_cache 使用。"""
import sys, json, gzip, base64, os
src, out = sys.argv[1], sys.argv[2]
txt = open(src).read().strip()
P = json.loads(gzip.decompress(base64.b64decode(txt)))
n = 0
for d, v in P.items():
    fn = f"{out}/{d}.json"
    if os.path.exists(fn):
        continue
    rows = [[c, "", "0", "0", "0", "", "", "", ("--" if p is None else str(p))] for c, p in v["px"].items()]
    j = {"stat": "OK", "tables": [{"title": "每日收盤行情(補)", "data": rows}]}
    if v.get("tx") is not None:
        j["tables"].append({"title": "價格指數(臺灣證券交易所)", "data": [["發行量加權股價指數", str(v["tx"])]]})
    json.dump(j, open(fn, "w"), ensure_ascii=False); n += 1
print("寫入", n, "日")
