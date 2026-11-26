// 電腦版：在內建瀏覽器開啟 https://www.twse.com.tw/zh/ 後，以 javascript_tool 執行本檔內容，
// 再執行 pcFetch(["日期",...], ["日期",...])。結果壓縮後放在 window.__P（不含阿拉伯數字的編碼），
// 用 window.__P.slice(起點, 起點+15000) 分段取回。回傳摘要：各日期狀態與總長度。
window.pcFetch = async function (miDates, t86Dates) {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const P = { mi: {}, t86: {} }, st = [];
  const get = async u => { for (let k = 0; k < 3; k++) { try { const r = await fetch(u, { cache: 'no-store' }); if (r.ok) return await r.json(); } catch (e) {} await sleep(5000); } return null; };
  for (const d of miDates) {
    const j = await get(`/rwd/zh/afterTrading/MI_INDEX?date=${d}&type=ALLBUT0999&response=json`);
    if (!j) { st.push(d + ' 收盤：失敗'); P.mi[d] = { stat: 'FAIL' }; continue; }
    const o = { stat: j.stat, rows: [], tx: null };
    for (const t of (j.tables || [])) {
      const tt = t.title || '';
      if (tt.includes('每日收盤行情')) for (const r of t.data) { const c = String(r[0]).trim(); if (/^[1-9]\d{3}$/.test(c)) o.rows.push([c, r[1], r[2], r[4], r[8], String(r[9]).includes('-') ? '-' : '+', r[10]]); }
      if (tt.includes('價格指數(臺灣證券交易所)')) for (const r of t.data) if (String(r[0]).trim() === '發行量加權股價指數') o.tx = r[1];
    }
    P.mi[d] = o; st.push(d + ' 收盤：' + j.stat + ' 列數 ' + o.rows.length + (o.tx ? ' 有指數' : ' 無指數'));
    await sleep(3500);
  }
  for (const d of t86Dates) {
    const j = await get(`/rwd/zh/fund/T86?date=${d}&selectType=ALLBUT0999&response=json`);
    if (!j) { st.push(d + ' 法人：失敗'); P.t86[d] = { stat: 'FAIL' }; continue; }
    const o = { stat: j.stat, rows: [] };
    for (const r of (j.data || [])) { const c = String(r[0]).trim(); if (/^[1-9]\d{3}$/.test(c)) o.rows.push([c, r[4], r[7], r[10], r[11], r[18]]); }
    P.t86[d] = o; st.push(d + ' 法人：' + j.stat + ' 列數 ' + o.rows.length);
    await sleep(3500);
  }
  P.ix = {};
  for (const d of [miDates[miDates.length - 1]]) {
    const m = d.slice(0, 6);
    const j = await get(`/rwd/zh/TAIEX/MI_5MINS_HIST?date=${m}01&response=json`);
    P.ix[m] = j && j.stat === 'OK' ? j.data : [];
    st.push(m + ' 指數開高低收：' + (P.ix[m].length ? 'OK 列數 ' + P.ix[m].length : '失敗'));
  }
  const gz = await new Response(new Blob([JSON.stringify(P)]).stream().pipeThrough(new CompressionStream('gzip'))).arrayBuffer();
  let b = ''; const u8 = new Uint8Array(gz); for (let i = 0; i < u8.length; i += 8192) b += String.fromCharCode.apply(null, u8.subarray(i, i + 8192));
  const MAP = '!#$%&*-.:;';  // 數字 0~9 換成符號，避免工具把長串數字遮蔽
  window.__P = btoa(b).replace(/[0-9]/g, x => MAP[+x]);
  return st.join('；') + '｜總長度 ' + window.__P.length;
};
'已載入 pcFetch';
