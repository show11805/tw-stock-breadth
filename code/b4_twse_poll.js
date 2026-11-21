// 進度查詢（每 3–5 分鐘查一次，done 為 true 才執行 b5）
const S=window.__S; JSON.stringify({i:S.i,total:S.total,days:Object.keys(S.days).length,done:S.done,log:S.log.slice(-2)})
