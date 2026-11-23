#!/bin/bash
# 電腦版第一段（在儲存庫根目錄執行）：櫃買與公開資料平台 → 列出要請瀏覽器抓的證交所日期。
# 最後一行：RESULT=WEEKEND / HOLIDAY / FAIL:<原因> / NEED={"mi":[...],"t86":[...]}
cd "$(dirname "$0")/.."
END=${END:-$(TZ=Asia/Taipei date +%Y%m%d)}
DOW=$(TZ=Asia/Taipei date -d "${END:0:4}-${END:4:2}-${END:6:2}" +%u)
if [ "$DOW" -ge 6 ]; then echo "RESULT=WEEKEND"; exit 0; fi
W=/home/claude/rpt_work; mkdir -p $W; find $W -mindepth 1 -maxdepth 1 ! -name tpex -exec rm -rf {} +
PC=1 TPEXCACHE=data/tpex_cache.json.gz python3 code/shell_fetch.py $END $W; rc=$?
if [ $rc -eq 3 ]; then echo "RESULT=HOLIDAY"; exit 0; fi
if [ $rc -ne 0 ]; then echo "RESULT=FAIL:櫃買或公開資料平台資料抓取失敗"; exit 0; fi
echo "NEED=$(python3 code/pc_need.py $W data/twse_cache.txt)"
