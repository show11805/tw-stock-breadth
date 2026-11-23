"""產業、次產業與個股的資金流向明細（試作新版）。
輸入：個股表 allx（代號 → nm 名稱、m 市場、ind 產業代碼、a 七日成交金額（元）、c 七日收盤、net 本日法人買賣超估計金額（億元）[外資,投信,自營,合計]）、
      七個交易日 D（最後一個為本日）、次產業對照 M（「產業鏈｜環節」→ 代號）。
輸出：flows_v2.json 需要的所有數字。金額單位一律為億元；占比為 %；占比差為百分點。"""
N = {'01':'水泥','02':'食品','03':'塑膠','04':'紡織纖維','05':'電機機械','06':'電器電纜','08':'玻璃陶瓷','09':'造紙','10':'鋼鐵','11':'橡膠','12':'汽車','14':'建材營造','15':'航運','16':'觀光餐旅','17':'金融保險','18':'貿易百貨','19':'綜合','20':'其他','21':'化學','22':'生技醫療','23':'油電燃氣','24':'半導體','25':'電腦及週邊設備','26':'光電','27':'通信網路','28':'電子零組件','29':'電子通路','30':'資訊服務','31':'其他電子','32':'文化創意','33':'農業科技','34':'電子商務','35':'綠能環保','36':'數位雲端','37':'運動休閒','38':'居家生活'}


def r2(v):
    return None if v is None else (round(v, 2) or 0.0)


def r3(v):
    return None if v is None else (round(v, 3) or 0.0)


def compute(allx, D, M):
    I0, I1 = len(D) - 1, len(D) - 2
    P5 = list(range(len(D) - 6, len(D) - 1))  # 本日之前的 5 個交易日（不含本日）
    M0 = sum(s["a"][I0] for s in allx.values())
    M1 = sum(s["a"][I1] for s in allx.values())
    MS5 = sum(s["a"][i] for s in allx.values() for i in P5)

    def pct(s):
        a, b = s["c"][I0], s["c"][I1]
        return (a / b - 1) * 100 if a and b else None

    def agg(codes):
        T0 = T1 = S5 = 0.0; n = up = dn = nc = 0; sc = 0.0; inst = [0.0] * 4
        lead = None  # 法人估計金額絕對值最大的個股
        for c in codes:
            s = allx.get(c)
            if not s:
                continue
            n += 1; T0 += s["a"][I0]; T1 += s["a"][I1]; S5 += sum(s["a"][i] for i in P5)
            p = pct(s)
            if p is not None:
                sc += p; nc += 1; up += p > 0; dn += p < 0
            if s["net"]:
                for i in range(4):
                    inst[i] += s["net"][i]
                if lead is None or abs(s["net"][3]) > abs(lead[2]):
                    lead = [c, s["nm"], s["net"][3]]
        sh0, sh1, sh5 = T0 / M0 * 100, T1 / M1 * 100, S5 / MS5 * 100
        rest = inst[3] - lead[2] if lead else None
        flip = bool(lead and abs(inst[3]) >= 0.05 and abs(rest) >= 0.05 and (inst[3] > 0) != (rest > 0))
        return {"n": n, "T0": r2(T0 / 1e8), "T1": r2(T1 / 1e8), "dT": r2((T0 - T1) / 1e8), "A5": r2(S5 / 5 / 1e8),
                "sh0": r2(sh0), "sh1": r2(sh1), "sh5": r2(sh5), "dp1": r2(sh0 - sh1), "dp5": r2(sh0 - sh5),
                "chg": r2(sc / nc) if nc else None, "up": up, "dn": dn,
                "fi": r2(inst[0]), "tr": r2(inst[1]), "de": r2(inst[2]), "inst": r2(inst[3]),
                "ip": r2(inst[3] / (T0 / 1e8) * 100) if T0 else 0.0,
                "lead": [lead[0], lead[1], r2(lead[2])] if lead else None, "rest": r2(rest), "flip": flip}

    G = {}
    for c, s in allx.items():
        if s["ind"] in N:
            G.setdefault(N[s["ind"]], []).append(c)
    ind = sorted((dict(k=k, **agg(cs)) for k, cs in G.items()), key=lambda r: -r["T0"])
    segs = [dict(k=k, **agg(cs)) for k, cs in M.items()]
    segs = [s for s in segs if s["n"] >= 5]
    byI = sorted(segs, key=lambda s: -s["inst"])
    byP = sorted(segs, key=lambda s: -s["dp5"])
    lists = {"si_top": byI[:15], "si_bot": byI[-15:][::-1], "sp_up": byP[:15], "sp_dn": byP[-15:][::-1]}

    # 同一檔個股主導多個榜單：統計各榜單每一列的最大個股
    dom = {}
    for name, rows in list(lists.items()) + [("ind", ind)]:
        for r in rows:
            if r["lead"]:
                d = dom.setdefault(r["lead"][0], {"nm": r["lead"][1], "rows": 0, "lists": set()})
                d["rows"] += 1; d["lists"].add(name)
    dom = {c: {"nm": d["nm"], "rows": d["rows"], "lists": sorted(d["lists"])} for c, d in dom.items() if d["rows"] >= 3}

    # 上市、上櫃各自的漲跌家數
    adv = {}
    for mk in ("上市", "上櫃"):
        ps = [pct(s) for s in allx.values() if s["m"] == mk]
        ps = [p for p in ps if p is not None]
        adv[mk] = {"n": len(ps), "up": sum(p > 0 for p in ps), "dn": sum(p < 0 for p in ps), "flat": sum(p == 0 for p in ps),
                   "avg": r2(sum(ps) / len(ps)) if ps else None}
    allp = [p for p in (pct(s) for s in allx.values()) if p is not None]

    st = sorted(([r2(s["net"][3]), c, s["nm"], s["m"], r2(s["net"][0]), r2(s["net"][1]), r2(s["net"][2]), r2(pct(s))]
                 for c, s in allx.items() if s["net"]), key=lambda x: -x[0])
    itot = [r2(sum(s["net"][i] for s in allx.values() if s["net"])) for i in range(4)]
    return {"dates": D, "M0": r2(M0 / 1e8), "M1": r2(M1 / 1e8), "MA5": r2(MS5 / 5 / 1e8), "MS5": r2(MS5 / 1e8),
            "inst_tot": itot, "ind": ind, "nsegs": len(segs), "lists": lists, "dom": dom, "adv": adv,
            "avg_all": r2(sum(allp) / len(allp)) if allp else None,
            "sbuy": st[:8], "ssell": st[-8:][::-1], "nstocks": len(allx)}
