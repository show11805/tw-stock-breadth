// 在上市分頁、b3 完成（done:true）後執行：計算上市均線廣度、加權指數、台積電、產業與次產業資金流向，回傳精簡結果
const S=window.__S; const P=JSON.parse(window.name.slice(2)); const M=P.M, TP=P.tp, DATES=P.DATES;
const MAS=[5,10,20,60,120,240]; const r2=v=>v===null||v===undefined?null:Math.round(v*100)/100;
const keys=Object.keys(S.days).sort(); const END=keys[keys.length-1];
if(END!==DATES[DATES.length-1]) throw new Error('上市最後交易日 '+END+' 與櫃買 '+DATES[DATES.length-1]+' 不一致');
// ---- 均線廣度
function breadth(ntrend){
  const last=S.days[END]; const codes=Object.keys(last).filter(c=>!(S.nm[c]||'').includes('-DR')); const T=keys.length; const ab={},va={};
  MAS.forEach(n=>{ab[n]=new Array(T).fill(0);va[n]=new Array(T).fill(0);});
  for(const c of codes){ const f=new Array(T); let p=null;
    for(let t=0;t<T;t++){const v=S.days[keys[t]][c]; if(v&&v[0]!==null&&v[0]!==undefined) p=v[0]; f[t]=p;}
    const cum=new Array(T+1).fill(0), cnt=new Array(T).fill(0); let k=0;
    for(let t=0;t<T;t++){ if(f[t]!==null)k++; cnt[t]=k; cum[t+1]=cum[t]+(f[t]===null?0:f[t]); }
    for(const n of MAS) for(let t=n-1;t<T;t++){ if(cnt[t]<n||f[t]===null||f[t-n+1]===null) continue; const ma=(cum[t+1]-cum[t+1-n])/n; va[n][t]++; if(f[t]>ma+1e-9*Math.abs(ma)) ab[n][t]++; }
  }
  const o={date:END,n:codes.length,ndays:T,first:keys[0],now:{},trend:{},trendDates:keys.slice(-ntrend)};
  for(const n of MAS){ o.now[n]={above:ab[n][T-1],total:va[n][T-1],pct:Math.round(ab[n][T-1]/va[n][T-1]*10000)/100}; o.trend[n]=[]; for(let t=T-ntrend;t<T;t++) o.trend[n].push(va[n][t]?Math.round(ab[n][t]/va[n][t]*1000)/10:null); }
  return o;
}
function stat(arr){ const o={close:arr[arr.length-1],prev:arr[arr.length-2],days:arr.length}; for(const n of MAS){ if(arr.length<n){o[n]=null;continue;} const m=arr.slice(-n).reduce((a,b)=>a+b,0)/n; o[n]={ma:r2(m),dev:r2((o.close/m-1)*100),above:o.close>m}; } return o; }
function ser(c){ let p=null; const a=[]; for(const k of keys){const v=S.days[k][c]; if(v&&v[0]!==null) p=v[0]; if(p!==null) a.push(p);} return a; }
const tw=breadth(20);
const taiex=stat(keys.map(k=>S.taiex[k]));
const top=Object.entries(S.days[END]).filter(e=>e[1][0]&&!(S.nm[e[0]]||'').includes('-DR')).sort((a,b)=>b[1][0]-a[1][0]).slice(0,6).map(e=>Object.assign(stat(ser(e[0])),{code:e[0],name:S.nm[e[0]],mkt:'上市'}));
// ---- 台積電
const ts=ser('2330'); const tst=stat(ts); const l240=keys.slice(-240);
let hi=null,lo=null; for(const k of l240){const v=S.days[k]['2330']; if(!v) continue; if(!hi||v[0]>hi[1]) hi=[k,v[0]]; if(!lo||v[0]<lo[1]) lo=[k,v[0]];}
const twAmt=k=>Object.values(S.days[k]).reduce((a,v)=>a+(v[1]||0),0);
const recent=[]; for(let i=keys.length-10;i<keys.length;i++){const k=keys[i],v=S.days[k]['2330'],p=S.days[keys[i-1]]['2330']; recent.push({d:k,close:v[0],chg:r2(v[0]-p[0]),pct:r2((v[0]/p[0]-1)*100),vol:Math.round((S.vol[k]||0)/1000),amt:r2(v[1]/1e8),share:r2(v[1]/twAmt(k)*100)});}
const tinst=DATES.slice(-6).map(k=>{const v=S.t86[k]['2330']||[0,0,0,0]; const cl=S.days[k]['2330'][0]; const a=S.days[k]['2330'][1]/1e8; return {d:k,lots:v.map(x=>Math.round(x/1000)),amt:v.map(x=>r2(x*cl/1e8)),turn:r2(a),share:r2(S.days[k]['2330'][1]/twAmt(k)*100)};});
const tsmc={st:tst,hi,lo,recent,inst:tinst,inst_sum:[0,1,2,3].map(i=>r2(tinst.reduce((a,o)=>a+o.amt[i],0))),T0:r2(S.days[END]['2330'][1]/1e8),A5:r2(DATES.slice(1,6).reduce((a,k)=>a+S.days[k]['2330'][1],0)/5/1e8)};
// ---- 個股合併（上市＋上櫃）
const D=DATES, I0=D.length-1, I1=D.length-2, P5=[1,2,3,4,5].map(i=>D.length-7+i);
const all={};
for(const [c,v] of Object.entries(S.days[END])){ if((S.nm[c]||'').includes('-DR')) continue; const a=D.map(k=>(S.days[k]&&S.days[k][c])?S.days[k][c][1]:0); const cl=D.map(k=>(S.days[k]&&S.days[k][c])?S.days[k][c][0]:null); const t=S.t86[END][c]; all[c]={nm:S.nm[c],m:'上市',ind:S.ind[c]||null,a,c:cl,net:t?t.map(x=>x*(cl[I0]||0)/1e8):null}; }
for(const [c,s] of Object.entries(TP)){ if(s.c[I0]===null&&s.a[I0]===0) continue; all[c]={nm:s.nm,m:'上櫃',ind:s.ind,a:s.a,c:s.c,net:s.net?s.net.map(x=>x*(s.c[I0]||0)/1e8):null}; }
let M0=0,M1=0,MS5=0; for(const s of Object.values(all)){M0+=s.a[I0];M1+=s.a[I1];P5.forEach(i=>MS5+=s.a[i]);}
function agg(codes){ let T0=0,T1=0,S5=0,n=0,up=0,dn=0,sc=0,nc=0; const inst=[0,0,0,0]; let lb=null,ls=null;
  for(const c of codes){ const s=all[c]; if(!s) continue; n++; T0+=s.a[I0]; T1+=s.a[I1]; P5.forEach(i=>S5+=s.a[i]);
    const a=s.c[I0],b=s.c[I1]; if(a&&b){const p=(a/b-1)*100; sc+=p; nc++; if(p>0)up++; else if(p<0)dn++;}
    if(s.net){ s.net.forEach((v,i)=>inst[i]+=v); if(!lb||s.net[3]>lb[0]) lb=[s.net[3],s.nm]; if(!ls||s.net[3]<ls[0]) ls=[s.net[3],s.nm]; } }
  const sh0=T0/M0*100, sh5=S5/MS5*100, sh1=T1/M1*100;
  return {n,T0:r2(T0/1e8),A5:r2(S5/5/1e8),T1:r2(T1/1e8),sh0:Math.round(sh0*1000)/1000,sh5:Math.round(sh5*1000)/1000,sh1:Math.round(sh1*1000)/1000,
    d:Math.round((sh0-sh5)*1000)/1000,flow:r2((sh0-sh5)/100*M0/1e8),dd:Math.round((sh0-sh1)*1000)/1000,flow1:r2((sh0-sh1)/100*M0/1e8),
    chg:nc?r2(sc/nc):null,up,dn,fi:r2(inst[0]),tr:r2(inst[1]),de:r2(inst[2]),inst:r2(inst[3]),ip:T0?r2(inst[3]/(T0/1e8)*100):0,
    lead_buy:lb&&lb[0]>0?[r2(lb[0]),lb[1]]:null,lead_sell:ls&&ls[0]<0?[r2(ls[0]),ls[1]]:null}; }
const N={'01':'水泥','02':'食品','03':'塑膠','04':'紡織纖維','05':'電機機械','06':'電器電纜','08':'玻璃陶瓷','09':'造紙','10':'鋼鐵','11':'橡膠','12':'汽車','14':'建材營造','15':'航運','16':'觀光餐旅','17':'金融保險','18':'貿易百貨','19':'綜合','20':'其他','21':'化學','22':'生技醫療','23':'油電燃氣','24':'半導體','25':'電腦及週邊設備','26':'光電','27':'通信網路','28':'電子零組件','29':'電子通路','30':'資訊服務','31':'其他電子','32':'文化創意','33':'農業科技','34':'電子商務','35':'綠能環保','36':'數位雲端','37':'運動休閒','38':'居家生活'};
const G={}; for(const [c,s] of Object.entries(all)) if(N[s.ind]) (G[N[s.ind]]=G[N[s.ind]]||[]).push(c);
const ind=Object.entries(G).map(([k,cs])=>Object.assign({k},agg(cs))).sort((a,b)=>b.inst-a.inst);
const segs=Object.entries(M).map(([k,cs])=>Object.assign({k},agg(cs))).filter(s=>s.n>=5);
const byI=[...segs].sort((a,b)=>b.inst-a.inst), byF=[...segs].sort((a,b)=>b.flow-a.flow);
const SIrow=s=>[s.k,s.n,s.fi,s.tr,s.de,s.inst,s.T0,s.ip];
const STrow=s=>[s.k,s.n,s.T0,s.A5,s.d,s.flow,s.chg,s.up,s.dn,s.sh5,s.sh0];
const st=Object.entries(all).filter(e=>e[1].net).map(([c,s])=>[r2(s.net[3]),c,s.nm,s.m,r2(s.net[0]),r2(s.net[1]),r2(s.net[2]),(s.c[I0]&&s.c[I1])?r2((s.c[I0]/s.c[I1]-1)*100):null]).sort((a,b)=>b[0]-a[0]);
const itot=[0,1,2,3].map(i=>r2(Object.values(all).reduce((a,s)=>a+(s.net?s.net[i]:0),0)));
JSON.stringify({tw,taiex,top,tsmc,flows:{M0:r2(M0/1e8),MA5:r2(MS5/5/1e8),M1:r2(M1/1e8),inst_tot:itot,ind,nsegs:segs.length,
  si_top:byI.slice(0,15).map(SIrow),si_bot:byI.slice(-15).reverse().map(SIrow),st_in:byF.slice(0,15).map(STrow),st_out:byF.slice(-15).reverse().map(STrow),
  sbuy:st.slice(0,8),ssell:st.slice(-8).reverse()},chk:{n:Object.keys(S.days[END]).length,sum:r2(Object.values(S.days[END]).reduce((a,v)=>a+(v[0]||0),0)),tw_amt:r2(twAmt(END)/1e8),log:S.log.length}})
