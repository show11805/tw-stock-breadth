#!/usr/bin/env python3
"""驗收用：直接從個股明細（stocks.json）獨立加總，不經過 groups.py，核對指定產業／次產業的成交額、占比與法人估計金額。
用法：python3 verify_case.py 工作資料夾 [產業代碼 或 次產業關鍵字 ...]（預設：24 半導體、銅箔基板）"""
import sys, json
W = sys.argv[1]; Q = sys.argv[2:] or ["24", "銅箔基板"]
S = json.load(open(f"{W}/stocks.json")); D, A, M = S["D"], S["allx"], S["M"]
I0, I1, P5 = 6, 5, [1, 2, 3, 4, 5]
M0 = sum(s["a"][I0] for s in A.values()); M1 = sum(s["a"][I1] for s in A.values()); MS5 = sum(s["a"][i] for s in A.values() for i in P5)
print(f"日期 {D[-2]}→{D[-1]}；全市場成交額 {M1/1e8:,.2f}→{M0/1e8:,.2f} 億元（{(M0/M1-1)*100:+.2f}%）")
for q in Q:
    groups = {f"產業{q}": [c for c, s in A.items() if s["ind"] == q]} if q.isdigit() else {k: [c for c in v if c in A] for k, v in M.items() if q in k}
    for k, cs in groups.items():
        T0 = sum(A[c]["a"][I0] for c in cs); T1 = sum(A[c]["a"][I1] for c in cs); S5 = sum(A[c]["a"][i] for c in cs for i in P5)
        net = [(A[c]["net"][3], c, A[c]["nm"]) for c in cs if A[c]["net"]]
        inst = sum(x[0] for x in net); lead = max(net, key=lambda x: abs(x[0]))
        print(f"[{k}] {len(cs)} 檔")
        print(f"  成交額 {T1/1e8:,.2f}→{T0/1e8:,.2f} 億元（{(T0-T1)/1e8:+,.2f}）；占比 {T1/M1*100:.2f}%→{T0/M0*100:.2f}%（{(T0/M0-T1/M1)*100:+.2f} 個百分點）；前五日合計占比 {S5/MS5*100:.2f}%")
        print(f"  舊版「流進」算法 {(T0/M0-T1/M1)*M0/1e8:+,.1f} 億元（占比差 × 當日全市場成交額，不是實際成交額變化）")
        print(f"  法人估計 {inst:+,.2f} 億元；最大個股 {lead[2]} {lead[1]} {lead[0]:+,.2f}；其餘 {len(net)-1} 檔合計 {inst-lead[0]:+,.2f}")
