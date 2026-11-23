// 電腦版：在 GitHub 上傳頁（https://github.com/show11805/tw-stock-breadth/upload/main/inbox）執行。
// 先在證交所分頁執行 window.name = 'PCDATA:' + window.__P，再把同一分頁導到上傳頁，然後執行本檔並呼叫 pcUpload('twse_日期.txt')。
window.pcUpload = async function (fname) {
  if (!window.name.startsWith('PCDATA:')) return '找不到資料（window.name 已清空）';
  const inp = document.querySelector('input[type=file]');
  if (!inp) return '找不到上傳欄位（可能尚未登入 GitHub）';
  const dt = new DataTransfer(); dt.items.add(new File([window.name.slice(7)], fname, { type: 'text/plain' }));
  inp.files = dt.files; inp.dispatchEvent(new Event('change', { bubbles: true }));
  await new Promise(r => setTimeout(r, 5000));
  const t = document.querySelector('input[name="commit_title"],#commit-summary-input');
  if (t) { t.value = '電腦版上市資料 ' + fname; t.dispatchEvent(new Event('input', { bubbles: true })); }
  const b = [...document.querySelectorAll('button')].find(x => /Commit changes/.test(x.textContent));
  if (!b || b.disabled) return '找不到可按的提交按鈕';
  window.name = ''; setTimeout(() => b.click(), 100); return '已送出上傳';
};
'已載入 pcUpload';
