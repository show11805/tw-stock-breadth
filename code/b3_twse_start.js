// 在 https://www.twse.com.tw/zh/trading/historical/mi-index.html 執行（背景約 20–25 分鐘）。開頭需先定義：
// const END='YYYYMMDD', DATES=[最近 7 個交易日 YYYYMMDD，最後一個是 END];
// 用 Web Worker 執行，避免分頁隱藏時計時器被瀏覽器降速。
window.__S={days:{},taiex:{},nm:{},vol:{},ind:{},t86:{},log:[],done:false,i:0,total:0};
const __code=`
const pat=/^[1-9]\\d{3}$/; const n=s=>{const v=parseFloat(String(s).replace(/,/g,'')); return isNaN(v)?null:v;};
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function J(u){ for(let a=0;a<20;a++){ try{ const r=await fetch('https://www.twse.com.tw'+u); return await r.json(); }catch(e){ postMessage({log:u+' '+e}); await wait(60000);} } throw new Error('fail '+u); }
onmessage=async(ev)=>{ const {END,DATES}=ev.data;
  const e=new Date(Date.UTC(+END.slice(0,4),+END.slice(4,6)-1,+END.slice(6))); let d=new Date(e.getTime()-430*86400000); const ds=[];
  while(d<=e){const w=d.getUTCDay(); if(w>0&&w<6) ds.push(d.toISOString().slice(0,10).replace(/-/g,'')); d=new Date(d.getTime()+86400000);}
  postMessage({total:ds.length});
  for(const x of ds){
    const j=await J('/rwd/zh/afterTrading/MI_INDEX?date='+x+'&type=ALLBUT0999&response=json');
    const out={x,ok:j.stat==='OK',px:{},nm:{},vol:null,taiex:null};
    if(out.ok) for(const t of j.tables||[]){ const tt=t.title||'';
      if(tt.includes('每日收盤行情')) for(const r of t.data){const c=r[0].trim(); if(!pat.test(c)) continue; out.px[c]=[n(r[8]),n(r[4])||0]; if(x===END) out.nm[c]=r[1].trim(); if(c==='2330') out.vol=n(r[2]);}
      if(tt.includes('價格指數(臺灣證券交易所)')) for(const r of t.data) if(r[0].trim()==='發行量加權股價指數') out.taiex=n(r[1]);
    }
    postMessage({day:out}); await wait(3500);
  }
  const ind={};
  for(const k of ['01','02','03','04','05','06','08','09','10','11','12','14','15','16','17','18','19','20','21','22','23','24','25','26','27','28','29','30','31','32','33','34','35','36','37','38']){
    const j=await J('/rwd/zh/afterTrading/MI_INDEX?date='+END+'&type='+k+'&response=json');
    for(const t of j.tables||[]) if((t.title||'').includes('每日收盤行情')) for(const r of t.data){const c=r[0].trim(); if(pat.test(c)) ind[c]=k;}
    await wait(3500);
  }
  const t86={};
  for(const x of DATES.slice(-6)){
    const j=await J('/rwd/zh/fund/T86?date='+x+'&selectType=ALLBUT0999&response=json'); const o={};
    for(const r of j.data||[]){const c=r[0].trim(); if(pat.test(c)) o[c]=[n(r[4])+n(r[7]),n(r[10]),n(r[11]),n(r[18])];}
    t86[x]=o; await wait(3500);
  }
  postMessage({fin:{ind,t86}});
};`;
const __w=new Worker(URL.createObjectURL(new Blob([__code],{type:'text/javascript'})));
__w.onmessage=(ev)=>{ const S=window.__S, m=ev.data;
  if(m.log) S.log.push(m.log);
  if(m.total) S.total=m.total;
  if(m.day){ S.i++; const o=m.day; if(o.ok){ S.days[o.x]=o.px; if(o.taiex!==null) S.taiex[o.x]=o.taiex; if(o.vol!==null) S.vol[o.x]=o.vol; Object.assign(S.nm,o.nm);} }
  if(m.fin){ S.ind=m.fin.ind; S.t86=m.fin.t86; S.done=true; }
};
__w.onerror=(e)=>window.__S.log.push('worker '+e.message);
__w.postMessage({END,DATES});
window.__worker=__w;
'已開始'
