#!/bin/bash
# 雲端版每日流程（在儲存庫根目錄執行）：抓資料 → 計算 → 產生網頁 → 檢查；快取有進度就 commit 並 push。
# 最後一行印出 RESULT=OK / HOLIDAY / WEEKEND / FALLBACK:<原因>
cd "$(dirname "$0")/.."
REPO=$(pwd)
END=${END:-$(TZ=Asia/Taipei date +%Y%m%d)}
DOW=$(TZ=Asia/Taipei date -d "${END:0:4}-${END:4:2}-${END:6:2}" +%u)
if [ "$DOW" -ge 6 ]; then echo "RESULT=WEEKEND"; exit 0; fi
W=/home/claude/rpt_work; mkdir -p $W
python3 code/shell_fetch.py $END $W; rc=$?
if [ $rc -eq 3 ]; then echo "RESULT=HOLIDAY"; exit 0; fi
if [ $rc -ne 0 ]; then echo "RESULT=FALLBACK:櫃買或公開資料平台資料抓取失敗"; exit 0; fi
BUDGET=${BUDGET:-60} python3 code/cloud_twse.py $W data/twse_cache.txt; rc=$?
if [ -f $W/new_cache.txt ]; then
  cp $W/new_cache.txt data/twse_cache.txt
  git add data/twse_cache.txt
  git -c user.name="Claude" -c user.email="noreply@anthropic.com" commit -qm "更新上市歷史快取 $END" && \
  (git -c push.negotiate=true push origin main || (git pull --rebase origin main && git push origin main)) >/dev/null 2>&1
fi
case $rc in
  0) ;;
  4) echo "RESULT=FALLBACK:證交所三大法人資料抓不到"; exit 0;;
  6) echo "RESULT=FALLBACK:上市歷史快取尚未補齊"; exit 0;;
  *) echo "RESULT=FALLBACK:上市資料抓取失敗"; exit 0;;
esac
python3 code/index_kline.py $W data/index_ohlc.json || true
python3 code/pulse_helper.py $END $W || true
python3 code/adapt.py $W && RPT=$W python3 code/build.py && python3 code/validate.py $W | tee $W/validate.log
if grep -q "ALL OK" $W/validate.log; then echo "RESULT=OK"; else echo "RESULT=FALLBACK:網頁檢查未通過"; fi
