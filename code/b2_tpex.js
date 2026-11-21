// 在 https://www.tpex.org.tw/zh-tw/mainboard/trading/info/pricing.html 執行；開頭需先定義 const DATES=[...最近 7 個交易日 YYYYMMDD，最後一個是本日]
const M=JSON.parse(window.name.slice(2)); const pat=/^[1-9]\d{3}$/; const n=s=>{const v=parseFloat(String(s).replace(/,/g,'')); return isNaN(v)?null:v;};
const tp={};
const co=await (await fetch('/openapi/v1/mopsfin_t187ap03_O')).json();
const ind={}; for(const r of co) ind[String(r.SecuritiesCompanyCode).trim()]=String(r.SecuritiesIndustryCode).trim();
for(const [i,ds] of DATES.entries()){
  const j=await (await fetch(`/www/zh-tw/afterTrading/otc?date=${ds.slice(0,4)}%2F${ds.slice(4,6)}%2F${ds.slice(6)}&type=EW&response=json`)).json();
  for(const r of j.tables[0].data){const c=r[0].trim(); if(!pat.test(c)) continue; const s=tp[c]=tp[c]||{nm:r[1].trim(),ind:ind[c]||null,a:Array(DATES.length).fill(0),c:Array(DATES.length).fill(null)}; s.a[i]=n(r[8])||0; s.c[i]=n(r[2]);}
  await new Promise(r=>setTimeout(r,800));
}
const END=DATES[DATES.length-1];
const q=await (await fetch(`/www/zh-tw/insti/dailyTrade?type=Daily&sect=EW&date=${END.slice(0,4)}%2F${END.slice(4,6)}%2F${END.slice(6)}&response=json`)).json();
for(const r of q.tables[0].data){const c=r[0].trim(); if(tp[c]) tp[c].net=[n(r[10])||0,n(r[13])||0,n(r[22])||0,n(r[23])||0];}
window.name='P:'+JSON.stringify({M,tp,DATES});
'上櫃個股 '+Object.keys(tp).length+'，法人資料 '+Object.values(tp).filter(s=>s.net).length
