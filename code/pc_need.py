#!/usr/bin/env python3
"""電腦版：列出這次要請瀏覽器到證交所抓的日期（只抓快取沒有的交易日＋本日；三大法人只抓最近 6 日缺的）。
用法：python3 pc_need.py 工作資料夾 快取檔 → 印出一行 JSON {"mi":[...],"t86":[...]}"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cache_io
W, CACHE = sys.argv[1], sys.argv[2]
SH = json.load(open(f"{W}/shell_result.json"))
END = SH["end"]; TPD = SH["tp_dates"]
days, taiex, nm, vol, t86 = cache_io.load(CACHE)
mi = [d for d in TPD[-300:] if d not in days and d != END] + [END]
tt = [d for d in TPD[-6:] if d not in t86 or d == END]
print(json.dumps({"mi": mi, "t86": tt}))
