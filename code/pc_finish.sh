#!/bin/bash
# 電腦版第二段（在儲存庫根目錄執行）：還原瀏覽器取回的證交所資料 → 計算 → 存回快取（commit、push）→ 產生網頁 → 檢查。
# 用法：bash code/pc_finish.sh 編碼檔 應有長度    最後一行：RESULT=OK / FAIL:<原因>
cd "$(dirname "$0")/.."
W=/home/claude/rpt_work; L=$W/twse_local
END=$(python3 -c "import json;print(json.load(open('$W/shell_result.json'))['end'])")
python3 code/pc_decode.py "$1" $L $2 || { echo "RESULT=FAIL:瀏覽器資料還原失敗（請重新取回）"; exit 0; }
python3 code/pc_weight.py $W $L || { echo "RESULT=FAIL:台積電權重計算失敗"; exit 0; }
LOCAL=$L python3 code/cloud_twse.py $W data/twse_cache.txt; rc=$?
if [ -f $W/new_cache.txt ]; then
  cp $W/new_cache.txt data/twse_cache.txt
  if [ "${SKIP_PUSH:-0}" != "1" ]; then
    git rm -q --cached "$1" 2>/dev/null; rm -f "$1"
    git add data/twse_cache.txt data/tpex_cache.json.gz
    git -c user.name="Claude" -c user.email="noreply@anthropic.com" commit -qm "更新上市歷史快取 $END（電腦版）" && \
    (git push -q origin main || (git pull -q --rebase origin main && git push -q origin main)) >/dev/null 2>&1
  fi
fi
case $rc in
  0) ;;
  4) echo "RESULT=FAIL:證交所三大法人資料尚未公布或抓取失敗"; exit 0;;
  6) echo "RESULT=FAIL:上市歷史快取仍有缺日"; exit 0;;
  *) echo "RESULT=FAIL:上市資料計算失敗"; exit 0;;
esac
python3 code/index_kline.py $W data/index_ohlc.json $L || { echo "RESULT=FAIL:指數週K月K資料取得失敗"; exit 0; }
if [ "${SKIP_PUSH:-0}" != "1" ]; then
  git add data/index_ohlc.json && git -c user.name="Claude" -c user.email="noreply@anthropic.com" commit -qm "更新指數開高低收 $END" && (git push -q origin main || (git pull -q --rebase origin main && git push -q origin main)) >/dev/null 2>&1
fi
python3 code/pulse_helper.py $END $W || true
python3 code/adapt.py $W && RPT=$W python3 code/build.py && python3 code/validate.py $W | tee $W/validate.log
if grep -q "ALL OK" $W/validate.log; then echo "RESULT=OK"; else echo "RESULT=FAIL:網頁檢查未通過"; fi
