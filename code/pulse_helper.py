#!/usr/bin/env python3
"""非阻塞輔助資料抓取：外資期貨未平倉、台指夜盤，以及全市場注意／處置股名單。
用法：python3 code/pulse_helper.py YYYYMMDD 工作資料夾
任何外部端點異常皆安全降級為空值，不中斷主報表產出。"""
from __future__ import annotations

import datetime
import json
import os
import re
import subprocess
import sys
import urllib.request
from typing import Any

PAT_STOCK = re.compile(r"^[1-9]\d{3}$")
PULSE_URL = "https://raw.githubusercontent.com/show11805/market-pulse-public/main/pulse_latest.json"
TAIFEX_OI_URL = "https://openapi.taifex.com.tw/v1/MarketDataOfMajorInstitutionalTradersDetailsOfFuturesContractsBytheDate"
TWSE_NOTICE_URL = "https://openapi.twse.com.tw/v1/announcement/notice"
TWSE_PUNISH_URL = "https://openapi.twse.com.tw/v1/announcement/punish"
TPEX_NOTICE_URL = "https://www.tpex.org.tw/openapi/v1/tpex_trading_warning_information"
TPEX_PUNISH_URL = "https://www.tpex.org.tw/openapi/v1/tpex_disposal_information"


def fetch_json(url: str, timeout: int = 12) -> Any:
    """抓取 JSON 並自動剝除 UTF-8 BOM；若 urllib 失敗則改用系統 curl（維持完整 TLS 憑證驗證）。"""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (HuatanBreadthHelper/1.0)"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8-sig", errors="replace").lstrip("\ufeff")
        return json.loads(raw)
    except Exception:
        res = subprocess.run(
            ["curl", "-sS", "-L", "-m", str(timeout), "-A", "Mozilla/5.0", url],
            capture_output=True,
            text=True,
            encoding="utf-8-sig",
            errors="replace",
        )
        if res.returncode == 0 and res.stdout:
            return json.loads(res.stdout.lstrip("\ufeff"))
        raise RuntimeError(res.stderr.strip() or f"curl failed ({res.returncode})")


def _int_or_none(val: Any) -> int | None:
    try:
        s = str(val).replace(",", "").strip()
        if not s:
            return None
        return int(round(float(s)))
    except Exception:
        return None


def roc_to_ad(s: str) -> str | None:
    """將民國日期（如 1151204 或 115/12/04）轉為西元 YYYYMMDD。"""
    if not s:
        return None
    digits = re.sub(r"\D", "", str(s))
    if len(digits) == 7:
        y = int(digits[:3]) + 1911
        return f"{y:04d}{digits[3:5]}{digits[5:7]}"
    if len(digits) == 8 and digits.startswith("20"):
        return digits
    return None


def in_disposition_period(period: str, target_end: str) -> bool:
    """檢查 target_end (YYYYMMDD) 是否落於處置起迄期間（相容 115/12/04～115/12/10 與 1151204~1151210）。"""
    if not period:
        return False
    parts = re.split(r"[～~\-－—至]+", str(period))
    dates = [roc_to_ad(p) for p in parts]
    dates = [d for d in dates if d]
    if len(dates) >= 2:
        return dates[0] <= target_end <= dates[1]
    return False


def parse_taifex_oi_rows(rows: list[dict[str, Any]], target_end: str | None = None) -> dict[str, Any] | None:
    """從期交所三大法人期貨未平倉清單萃取臺股期貨 (TX) 外資／投信／自營淨未平倉與當日交易淨口數（相容原生 OpenAPI 與 market-pulse-public 欄位）。"""
    if not isinstance(rows, list) or not rows:
        return None
    tx_rows = [
        r for r in rows
        if isinstance(r, dict) and (
            "臺股期貨" in str(r.get("ContractCode", "")) or r.get("ContractCode") == "TX" or "item" in r
        )
    ]
    if not tx_rows:
        return None

    dates = sorted({str(r.get("Date") or r.get("date") or "").strip() for r in tx_rows if (r.get("Date") or r.get("date"))})
    if not dates:
        return None
    chosen_date = target_end if (target_end and target_end in dates) else dates[-1]
    day_rows = [r for r in tx_rows if str(r.get("Date") or r.get("date") or "").strip() == chosen_date]

    out: dict[str, Any] = {
        "date": chosen_date,
        "foreign_oi": None,
        "foreign_trd": None,
        "trust_oi": None,
        "dealer_oi": None,
        "total_oi": None,
        "source": "期交所 OpenAPI",
    }
    for r in day_rows:
        item = str(r.get("Item") or r.get("item") or "").strip()
        oi_net = _int_or_none(r.get("OpenInterest(Net)") if r.get("OpenInterest(Net)") is not None else r.get("oi_net"))
        trd_net = _int_or_none(r.get("TradingVolume(Net)") if r.get("TradingVolume(Net)") is not None else r.get("trading_net"))
        if "外資" in item:
            out["foreign_oi"] = oi_net
            out["foreign_trd"] = trd_net
        elif "投信" in item:
            out["trust_oi"] = oi_net
        elif "自營" in item:
            out["dealer_oi"] = oi_net

    vals = [out["foreign_oi"], out["trust_oi"], out["dealer_oi"]]
    if all(v is not None for v in vals):
        out["total_oi"] = sum(v for v in vals if v is not None)
    return out if out["foreign_oi"] is not None else None


def extract_notice_codes(rows: list[dict[str, Any]], code_field: str, target_end: str) -> set[str]:
    """萃取最新公布日（距 target_end <= 3 日曆天且 <= target_end）之 4 碼注意股代號。"""
    if not isinstance(rows, list):
        return set()
    end_dt = datetime.date(int(target_end[:4]), int(target_end[4:6]), int(target_end[6:8]))
    valid_items: list[tuple[str, str]] = []
    for r in rows:
        if not isinstance(r, dict):
            continue
        code = str(r.get(code_field, "")).strip()
        if not PAT_STOCK.match(code):
            continue
        ad_dt = roc_to_ad(str(r.get("Date", "")))
        if not ad_dt or ad_dt > target_end:
            continue
        dt_obj = datetime.date(int(ad_dt[:4]), int(ad_dt[4:6]), int(ad_dt[6:8]))
        if (end_dt - dt_obj).days <= 3:
            valid_items.append((ad_dt, code))
    if not valid_items:
        return set()
    latest_dt = max(d for d, _ in valid_items)
    return {c for d, c in valid_items if d == latest_dt}


def extract_punish_codes(rows: list[dict[str, Any]], code_field: str, target_end: str) -> set[str]:
    """萃取在 target_end 仍處於處置期間內的 4 碼處置股代號。"""
    if not isinstance(rows, list):
        return set()
    codes: set[str] = set()
    for r in rows:
        if not isinstance(r, dict):
            continue
        code = str(r.get(code_field, "")).strip()
        if not PAT_STOCK.match(code):
            continue
        if in_disposition_period(str(r.get("DispositionPeriod", "")), target_end):
            codes.add(code)
    return codes


def fetch_market_extra(target_end: str) -> dict[str, Any]:
    """彙整公開期貨夜盤／法人未平倉與全市場注意／處置股名單。"""
    errors: list[str] = []
    futures: dict[str, Any] | None = None
    night: dict[str, Any] | None = None

    # 1) 優先讀取 show11805/market-pulse-public 公開快照
    pulse_notice_loaded = False
    pulse_punish_loaded = False
    notice_codes: set[str] = set()
    punish_codes: set[str] = set()
    try:
        pulse = fetch_json(PULSE_URL, timeout=10)
        if isinstance(pulse, dict):
            tf = pulse.get("taifex") or {}
            nights = tf.get("tx_night") or []
            if isinstance(nights, list) and nights:
                n0 = nights[0]
                if isinstance(n0, dict) and n0.get("last") is not None:
                    night = {
                        "date": str(n0.get("date") or ""),
                        "last": n0.get("last"),
                        "change": n0.get("change"),
                        "pct": str(n0.get("pct") or ""),
                    }
            oi_rows = tf.get("tx_institutional_oi")
            if isinstance(oi_rows, list) and oi_rows and not tf.get("tx_institutional_error"):
                parsed = parse_taifex_oi_rows(oi_rows, target_end)
                if parsed and parsed.get("date") == target_end:
                    parsed["source"] = "market-pulse-public"
                    futures = parsed
            gen_at = str(pulse.get("generated_at_taipei") or "")[:10].replace("-", "")
            mops = pulse.get("tw_alerts_mops") or {}
            if gen_at == target_end and isinstance(mops, dict):
                n_items = mops.get("all_notice_items")
                p_items = mops.get("all_punish_items")
                if isinstance(n_items, list):
                    notice_codes |= extract_notice_codes(
                        [{"Code": x.get("code", ""), "Date": x.get("date", "")} for x in n_items if isinstance(x, dict)],
                        "Code",
                        target_end,
                    )
                    pulse_notice_loaded = True
                if isinstance(p_items, list):
                    punish_codes |= extract_punish_codes(
                        [{"Code": x.get("code", ""), "DispositionPeriod": x.get("period", "")} for x in p_items if isinstance(x, dict)],
                        "Code",
                        target_end,
                    )
                    pulse_punish_loaded = True
    except Exception as exc:
        errors.append(f"pulse_latest:{type(exc).__name__}")

    # 2) 若公開快照尚未含本日 (target_end) 期貨法人未平倉或受 BOM 錯誤影響，直打期交所 OpenAPI 補抓
    if futures is None:
        try:
            raw_oi = fetch_json(TAIFEX_OI_URL, timeout=12)
            futures = parse_taifex_oi_rows(raw_oi, target_end)
        except Exception as exc:
            errors.append(f"taifex_oi:{type(exc).__name__}")

    # 3) 全市場官方注意／處置股名單（公開快照當日無資料時直打官方 OpenAPI）
    for tag, url, field, is_punish in (
        ("twse_notice", TWSE_NOTICE_URL, "Code", False),
        ("twse_punish", TWSE_PUNISH_URL, "Code", True),
        ("tpex_notice", TPEX_NOTICE_URL, "SecuritiesCompanyCode", False),
        ("tpex_punish", TPEX_PUNISH_URL, "SecuritiesCompanyCode", True),
    ):
        if (not is_punish and pulse_notice_loaded) or (is_punish and pulse_punish_loaded):
            continue
        try:
            rows = fetch_json(url, timeout=12)
            if is_punish:
                punish_codes |= extract_punish_codes(rows, field, target_end)
            else:
                notice_codes |= extract_notice_codes(rows, field, target_end)
        except Exception as exc:
            errors.append(f"{tag}:{type(exc).__name__}")

    return {
        "end": target_end,
        "futures": futures,
        "night": night,
        "notice_codes": sorted(notice_codes),
        "punish_codes": sorted(punish_codes),
        "errors": errors,
    }


def main() -> None:
    if len(sys.argv) < 3:
        raise SystemExit("用法: python3 pulse_helper.py YYYYMMDD 工作資料夾")
    target_end, work_dir = sys.argv[1], sys.argv[2]
    data = fetch_market_extra(target_end)
    os.makedirs(work_dir, exist_ok=True)
    out_path = os.path.join(work_dir, "market_extra.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    fut = data.get("futures") or {}
    print(
        "EXTRA OK",
        target_end,
        f"foreign_oi={fut.get('foreign_oi')}",
        f"notice={len(data['notice_codes'])}",
        f"punish={len(data['punish_codes'])}",
    )


if __name__ == "__main__":
    main()
