// 在 https://ic.tpex.org.tw/introduce.php?ic=D000 執行：抓產業價值鏈（次產業）對照，存入 window.name
const ics=["D000","C100","C200","C300","C400","A300","A200","A100","AB10","AB20","E000","AD10","5100","5200","5300","5400","5500","5600","5700","5800","4100","6000","R300","J000","I000","K000","F000","G000","H000","L000","B000","1000","M000","N000","O000","P000","2000","Q000","3000","R000","S000","T000","U000","V000","W000","Y000","X000"];
const m={};
for(const ic of ics){
  const t=await (await fetch('/introduce.php?ic='+ic)).text();
  const doc=new DOMParser().parseFromString(t,'text/html');
  const name=(doc.title.split('>').pop()||'').replace('產業鏈簡介','').trim();
  doc.querySelectorAll('div[id^="companyList_"]').forEach(d=>{
    const key=name+'｜'+(d.getAttribute('title')||d.id); const s=new Set(m[key]||[]);
    d.querySelectorAll('a[href*="stk_code="]').forEach(a=>{const c=(a.getAttribute('href').match(/stk_code=(\w+)/)||[])[1]; if(c&&/^[1-9]\d{3}$/.test(c)) s.add(c);});
    if(s.size) m[key]=[...s];
  });
  await new Promise(r=>setTimeout(r,300));
}
window.name='M:'+JSON.stringify(m);
'次產業環節數 '+Object.keys(m).length
