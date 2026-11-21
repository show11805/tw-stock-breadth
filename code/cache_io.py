"""上市歷史快取的讀寫：收盤價以「分」為單位做差分編碼後壓縮，成交金額只留最近 12 日。"""
import json, gzip, base64


def save(path, days, taiex, nm, vol, t86, keep=320, amt_days=12):
    keys = sorted(days)[-keep:]
    codes = sorted({c for d in keys for c in days[d]})
    lines = []
    for c in codes:
        prev = 0; out = []
        for d in keys:
            v = days[d].get(c)
            if v is None or v[0] is None:
                out.append(""); continue
            x = round(v[0] * 100); out.append(str(x - prev)); prev = x
        lines.append(c + ":" + ",".join(out))
    amt = {d: {c: v[1] for c, v in days[d].items() if v[1]} for d in keys[-amt_days:]}
    obj = {"dates": keys, "cl": "\n".join(lines), "amt": amt,
           "taiex": {d: taiex[d] for d in keys if d in taiex}, "nm": nm,
           "vol": {d: vol[d] for d in keys[-amt_days:] if d in vol}, "t86": t86}
    b = base64.b64encode(gzip.compress(json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode()
    open(path, "w").write(f"台股均線網頁用上市歷史快取（程式自動產生，請勿手動修改）\n最後交易日 {keys[-1]}，共 {len(keys)} 日\n{b}")
    return keys


def load(path):
    obj = json.loads(gzip.decompress(base64.b64decode(open(path).read().split("\n", 2)[2].strip())))
    keys = obj["dates"]; days = {d: {} for d in keys}
    for line in obj["cl"].split("\n"):
        c, s = line.split(":", 1); x = 0
        for d, t in zip(keys, s.split(",")):
            if t == "":
                continue
            x += int(t); days[d][c] = [x / 100, obj["amt"].get(d, {}).get(c, 0)]
    return days, obj["taiex"], obj["nm"], obj["vol"], obj["t86"]
