// 與 groups.py 相同邏輯的瀏覽器版（電腦版備援用）。輸入 all（代號→{nm,m,ind,a[7],c[7],net[4]億元}）、D（7 個交易日）、M（次產業對照）。
function computeGroups(all, D, M){
  const N={'01':'水泥','02':'食品','03':'塑膠','04':'紡織纖維','05':'電機機械','06':'電器電纜','08':'玻璃陶瓷','09':'造紙','10':'鋼鐵','11':'橡膠','12':'汽車','14':'建材營造','15':'航運','16':'觀光餐旅','17':'金融保險','18':'貿易百貨','19':'綜合','20':'其他','21':'化學','22':'生技醫療','23':'油電燃氣','24':'半導體','25':'電腦及週邊設備','26':'光電','27':'通信網路','28':'電子零組件','29':'電子通路','30':'資訊服務','31':'其他電子','32':'文化創意','33':'農業科技','34':'電子商務','35':'綠能環保','36':'數位雲端','37':'運動休閒','38':'居家生活'};
  const r2=v=>v===null||v===undefined?null:(Math.round(v*100)/100||0);
  const I0=D.length-1, I1=D.length-2, P5=[1,2,3,4,5].map(i=>D.length-7+i);
  const V=Object.values(all);
  let M0=0,M1=0,MS5=0; for(const s of V){M0+=s.a[I0];M1+=s.a[I1];P5.forEach(i=>MS5+=s.a[i]);}
  const pct=s=>{const a=s.c[I0],b=s.c[I1]; return (a&&b)?(a/b-1)*100:null;};
  function agg(codes){ let T0=0,T1=0,S5=0,n=0,up=0,dn=0,nc=0,sc=0; const inst=[0,0,0,0]; let lead=null;
    for(const c of codes){ const s=all[c]; if(!s) continue; n++; T0+=s.a[I0]; T1+=s.a[I1]; P5.forEach(i=>S5+=s.a[i]);
      const p=pct(s); if(p!==null){sc+=p;nc++; if(p>0)up++; if(p<0)dn++;}
      if(s.net){ for(let i=0;i<4;i++) inst[i]+=s.net[i]; if(!lead||Math.abs(s.net[3])>Math.abs(lead[2])) lead=[c,s.nm,s.net[3]]; } }
    const sh0=T0/M0*100, sh1=T1/M1*100, sh5=S5/MS5*100;
    const rest=lead?inst[3]-lead[2]:null;
    const flip=!!(lead&&Math.abs(inst[3])>=0.05&&Math.abs(rest)>=0.05&&((inst[3]>0)!==(rest>0)));
    return {n,T0:r2(T0/1e8),T1:r2(T1/1e8),dT:r2((T0-T1)/1e8),A5:r2(S5/5/1e8),sh0:r2(sh0),sh1:r2(sh1),sh5:r2(sh5),dp1:r2(sh0-sh1),dp5:r2(sh0-sh5),
      chg:nc?r2(sc/nc):null,up,dn,fi:r2(inst[0]),tr:r2(inst[1]),de:r2(inst[2]),inst:r2(inst[3]),ip:T0?r2(inst[3]/(T0/1e8)*100):0,
      lead:lead?[lead[0],lead[1],r2(lead[2])]:null,rest:r2(rest),flip}; }
  const G={}; for(const [c,s] of Object.entries(all)) if(N[s.ind]) (G[N[s.ind]]=G[N[s.ind]]||[]).push(c);
  const ind=Object.entries(G).map(([k,cs])=>Object.assign({k},agg(cs))).sort((a,b)=>b.T0-a.T0);
  const segs=Object.entries(M).map(([k,cs])=>Object.assign({k},agg(cs))).filter(s=>s.n>=5);
  const byI=[...segs].sort((a,b)=>b.inst-a.inst), byP=[...segs].sort((a,b)=>b.dp5-a.dp5);
  const lists={si_top:byI.slice(0,15),si_bot:byI.slice(-15).reverse(),sp_up:byP.slice(0,15),sp_dn:byP.slice(-15).reverse()};
  const dm={};
  for(const [name,rows] of Object.entries(lists).concat([['ind',ind]])) for(const r of rows) if(r.lead){
    const d=dm[r.lead[0]]=dm[r.lead[0]]||{nm:r.lead[1],rows:0,lists:new Set()}; d.rows++; d.lists.add(name); }
  const dom={}; for(const [c,d] of Object.entries(dm)) if(d.rows>=3) dom[c]={nm:d.nm,rows:d.rows,lists:[...d.lists].sort()};
  const adv={};
  for(const mk of ['上市','上櫃']){ const ps=V.filter(s=>s.m===mk).map(pct).filter(p=>p!==null);
    adv[mk]={n:ps.length,up:ps.filter(p=>p>0).length,dn:ps.filter(p=>p<0).length,flat:ps.filter(p=>p===0).length,avg:ps.length?r2(ps.reduce((a,b)=>a+b,0)/ps.length):null}; }
  const allp=V.map(pct).filter(p=>p!==null);
  const st=Object.entries(all).filter(e=>e[1].net).map(([c,s])=>[r2(s.net[3]),c,s.nm,s.m,r2(s.net[0]),r2(s.net[1]),r2(s.net[2]),r2(pct(s))]).sort((a,b)=>b[0]-a[0]);
  const itot=[0,1,2,3].map(i=>r2(V.reduce((a,s)=>a+(s.net?s.net[i]:0),0)));
  return {dates:D,M0:r2(M0/1e8),M1:r2(M1/1e8),MA5:r2(MS5/5/1e8),MS5:r2(MS5/1e8),inst_tot:itot,ind,nsegs:segs.length,lists,dom,adv,
    avg_all:allp.length?r2(allp.reduce((a,b)=>a+b,0)/allp.length):null,sbuy:st.slice(0,8),ssell:st.slice(-8).reverse(),nstocks:V.length};
}
if(typeof module!=='undefined') module.exports={computeGroups};
