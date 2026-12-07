#!/usr/bin/env python3
"""驗證台股均線多空廣度與資金流向路線三四項微升級：
1. 等權重 vs 加權漲跌幅與市場體制標籤
2. 次產業扣除台積電（2330）後之實質漲跌幅與漲跌家數
3. 雙階季線負乖離警戒（-10% 黃燈 / -17% 紅燈）
4. 期交所外資台指期未平倉（UTF-8 BOM 相容）與全市場注意／處置股徽章渲染
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODE = os.path.join(ROOT, "code")
sys.path.insert(0, CODE)

import pulse_helper as ph  # noqa: E402


class TestBreadthUpgrades(unittest.TestCase):
    def test_pulse_helper_taifex_and_badges(self):
        oi_rows = [
            {"Date": "20261204", "ContractCode": "臺股期貨", "Item": "自營商", "OpenInterest(Net)": "-1966", "TradingVolume(Net)": "2116"},
            {"Date": "20261204", "ContractCode": "臺股期貨", "Item": "投信", "OpenInterest(Net)": "101523", "TradingVolume(Net)": "-4013"},
            {"Date": "20261204", "ContractCode": "臺股期貨", "Item": "外資及陸資", "OpenInterest(Net)": "-103586", "TradingVolume(Net)": "3116"},
        ]
        fut = ph.parse_taifex_oi_rows(oi_rows, "20261204")
        self.assertIsNotNone(fut)
        self.assertEqual(fut["foreign_oi"], -103586)
        self.assertEqual(fut["trust_oi"], 101523)
        self.assertEqual(fut["dealer_oi"], -1966)
        self.assertEqual(fut["total_oi"], -4029)

        # 相容 market-pulse-public 轉換後鍵名
        mapped = [
            {"date": "20261204", "item": "自營商", "oi_net": -1966.0, "trading_net": 2116.0},
            {"date": "20261204", "item": "投信", "oi_net": 101523.0, "trading_net": -4013.0},
            {"date": "20261204", "item": "外資及陸資", "oi_net": -103586.0, "trading_net": 3116.0},
        ]
        fut2 = ph.parse_taifex_oi_rows(mapped, "20261204")
        self.assertEqual(fut2["foreign_oi"], -103586)

        # 處置期間起迄判斷（相容 TWSE 斜線波浪與 TPEX 無斜線波浪）
        self.assertTrue(ph.in_disposition_period("115/12/04～115/12/10", "20261204"))
        self.assertFalse(ph.in_disposition_period("115/12/04～115/12/10", "20261211"))
        self.assertTrue(ph.in_disposition_period("1151204~1151210", "20261206"))

        punish = ph.extract_punish_codes(
            [
                {"Code": "2313", "DispositionPeriod": "115/12/04～115/12/10"},
                {"Code": "9999", "DispositionPeriod": "115/11/01～115/11/10"},
                {"Code": "15952", "DispositionPeriod": "115/12/04～115/12/10"},  # 5碼可轉債排除
            ],
            "Code",
            "20261204",
        )
        self.assertEqual(punish, {"2313"})

        notice = ph.extract_notice_codes(
            [
                {"SecuritiesCompanyCode": "3081", "Date": "1151204"},
                {"SecuritiesCompanyCode": "3105", "Date": "1151203"},  # 舊一日不混入最新日
                {"SecuritiesCompanyCode": "0050", "Date": "1151204"},  # 0開頭排除
            ],
            "SecuritiesCompanyCode",
            "20261204",
        )
        self.assertEqual(notice, {"3081"})

    def test_adapt_build_validate_with_upgrades_and_warn_tier(self):
        with tempfile.TemporaryDirectory() as tmp:
            dates = [f"202611{d:02d}" for d in range(10, 30)]
            trend20 = [45.0] * 19 + [38.0]
            trend_tp = [42.0] * 19 + [36.0]
            ma_tw = {str(n): {"above": 400, "total": 1000, "pct": 40.0} for n in (5, 10, 20, 60, 120, 240)}
            ma_tp = {str(n): {"above": 300, "total": 800, "pct": 37.5} for n in (5, 10, 20, 60, 120, 240)}

            def mk_stat(close, prev, dev60=-11.2, above20=True):
                o = {"close": close, "prev": prev, "days": 260}
                for n in (5, 10, 20, 60, 120, 240):
                    dev = dev60 if n == 60 else (1.5 if (n == 20 and above20) else -2.0)
                    o[str(n)] = {"ma": round(close / (1 + dev / 100), 2), "dev": dev, "above": dev > 0}
                return o

            shell_res = {
                "end": dates[-1],
                "tp": {"date": dates[-1], "n": 800, "ndays": 280, "first": "20250901", "now": ma_tp, "trend": {str(n): trend_tp for n in (5, 10, 20, 60, 120, 240)}, "trendDates": dates},
                "tp_ew": {"chg": -0.65, "up": 250, "dn": 520, "flat": 30, "n": 800},
                "tp_top": [dict(mk_stat(1670.0, 1650.0, 5.0), code="3081", name="聯亞", mkt="上櫃")],
                "otc": mk_stat(260.0, 261.0, -3.5, False),
                "weight": {"w0": 38.5, "w1": 38.2, "mcap": 45.2},
                "tp_dates": dates,
            }
            ind_rows = [
                {"k": f"產業{i}", "n": 15, "T0": 100.0, "A5": 95.0, "T1": 96.0, "sh0": 3.0, "sh5": 2.9, "sh1": 2.8,
                 "d": 0.1, "flow": 3.0, "dd": 0.2, "flow1": 6.0 if i < 15 else -6.0, "chg": 0.4, "up": 8, "dn": 6,
                 "fi": 5.0, "tr": 1.0, "de": -0.5, "inst": 5.5 - i * 0.4, "ip": 5.5,
                 "lead_buy": [2.0, "範例買"], "lead_sell": [-1.5, "範例賣"]}
                for i in range(32)
            ]
            # 合計 flow1 = 0
            for i in range(16):
                ind_rows[i]["flow1"] = 5.0
                ind_rows[i + 16]["flow1"] = -5.0

            si_row = ["半導體｜晶圓代工", 12, 10.0, 2.0, -1.0, 11.0, 350.0, 3.1, -0.42, 4, 8]
            st_row = ["半導體｜晶圓代工", 12, 350.0, 320.0, 1.2, 24.0, 0.85, 4, 8, 10.2, 11.4, -0.42]
            browser_res = {
                "tw": {"date": dates[-1], "n": 1000, "ndays": 280, "first": "20250901", "now": ma_tw, "trend": {str(n): trend20 for n in (5, 10, 20, 60, 120, 240)}, "trendDates": dates},
                "tw_ew": {"chg": -0.45, "up": 320, "dn": 640, "flat": 40, "n": 1000},
                "taiex": mk_stat(38000.0, 37600.0, -11.2, True),  # +1.06% 但等權 -0.45% -> 拉權值撐盤，且季線 -11.2% 觸發第一階黃燈
                "top": [dict(mk_stat(4200.0, 4150.0, 8.0), code="5274", name="信驊", mkt="上市")],
                "tsmc": {
                    "st": mk_stat(1400.0, 1380.0, 2.0, True),
                    "hi": [dates[-1], 1450.0],
                    "lo": [dates[0], 950.0],
                    "recent": [{"d": d, "close": 1380.0 + idx, "chg": 5.0, "pct": 0.4, "vol": 30000, "amt": 410.0, "share": 11.0} for idx, d in enumerate(dates[-10:])],
                    "inst": [{"d": d, "lots": [5000, 300, -100, 5200], "amt": [70.0, 4.2, -1.4, 72.8], "turn": 410.0, "share": 11.0} for d in dates[-6:]],
                    "inst_sum": [120.0, 10.0, -5.0, 125.0],
                    "T0": 410.0,
                    "A5": 390.0,
                },
                "flows": {
                    "M0": 3200.0, "MA5": 3000.0, "M1": 3100.0,
                    "inst_tot": [-50.0, 20.0, -10.0, -40.0],
                    "ind": ind_rows,
                    "nsegs": 40,
                    "si_top": [si_row], "si_bot": [si_row],
                    "st_in": [st_row], "st_out": [st_row],
                    "sbuy": [[12.5, "2313", "華通", "上市", 10.0, 2.0, 0.5, 4.2]],
                    "ssell": [[-15.0, "3081", "聯亞", "上櫃", -14.0, -0.5, -0.5, -2.1]],
                },
            }
            extra = {
                "end": dates[-1],
                "futures": {"date": dates[-1], "foreign_oi": -103586, "foreign_trd": 3116, "trust_oi": 101523, "dealer_oi": -1966, "total_oi": -4029, "source": "期交所 OpenAPI"},
                "night": {"date": dates[-1], "last": 42261.0, "change": 239.0, "pct": "0.57%"},
                "notice_codes": ["3081"],
                "punish_codes": ["2313"],
            }
            with open(f"{tmp}/shell_result.json", "w", encoding="utf-8") as f:
                json.dump(shell_res, f, ensure_ascii=False)
            with open(f"{tmp}/browser_result.json", "w", encoding="utf-8") as f:
                json.dump(browser_res, f, ensure_ascii=False)
            with open(f"{tmp}/market_extra.json", "w", encoding="utf-8") as f:
                json.dump(extra, f, ensure_ascii=False)

            env = {**os.environ, "RPT": tmp, "PYTHONUTF8": "1"}
            subprocess.run([sys.executable, "-B", os.path.join(CODE, "adapt.py"), tmp], check=True, env=env)
            subprocess.run([sys.executable, "-B", os.path.join(CODE, "build.py")], check=True, env=env)
            val = subprocess.run([sys.executable, "-B", os.path.join(CODE, "validate.py"), tmp], capture_output=True, text=True, env=env, encoding="utf-8")
            self.assertEqual(val.returncode, 0, val.stdout + val.stderr)
            self.assertIn("ALL OK", val.stdout)

            with open(f"{tmp}/index.html", encoding="utf-8") as f:
                html_txt = f.read()
            self.assertIn("拉權值撐盤", html_txt)
            self.assertIn("扣2330 -0.42%", html_txt)
            self.assertIn("-103,586 口", html_txt)
            self.assertIn('<span class="bdg lock">處置</span>', html_txt)
            self.assertIn('<span class="bdg warn">注意</span>', html_txt)
            self.assertIn("已進入 -10% 警戒區", html_txt)
            self.assertNotIn("None%", html_txt)

    def test_pullback_regime_and_extreme_qalert(self):
        with tempfile.TemporaryDirectory() as tmp:
            dates = [f"202611{d:02d}" for d in range(10, 30)]
            ma_tw = {str(n): {"above": 380, "total": 1000, "pct": 38.0} for n in (5, 10, 20, 60, 120, 240)}
            ma_tp = {str(n): {"above": 310, "total": 800, "pct": 38.8} for n in (5, 10, 20, 60, 120, 240)}
            mk = lambda cl, pr, d60: {
                "close": cl, "prev": pr, "days": 260,
                **{str(n): {"ma": round(cl / (1 + (d60 if n == 60 else 1.0) / 100), 2), "dev": (d60 if n == 60 else 1.0), "above": (d60 if n == 60 else 1.0) > 0} for n in (5, 10, 20, 60, 120, 240)},
            }
            sh = {
                "end": dates[-1],
                "tp": {"date": dates[-1], "n": 800, "ndays": 280, "first": "20250901", "now": ma_tp, "trend": {str(n): [40.0] * 20 for n in (5, 10, 20, 60, 120, 240)}, "trendDates": dates},
                "tp_ew": {"chg": -0.5, "up": 300, "dn": 470, "flat": 30, "n": 800},
                "tp_top": [dict(mk(500.0, 505.0, -5.0), code="3008", name="大立光上櫃例", mkt="上櫃")],
                "otc": mk(250.0, 255.0, -5.0),
                "weight": {"w0": 40.0, "w1": 40.5, "mcap": 50.0},
                "tp_dates": dates,
            }
            ind_rows = [{"k": f"業{i}", "n": 10, "T0": 50.0, "A5": 50.0, "T1": 50.0, "sh0": 2.0, "sh5": 2.0, "sh1": 2.0, "d": 0.0, "flow": 0.0, "dd": 0.0, "flow1": 0.0, "chg": -0.5, "up": 3, "dn": 6, "fi": -1.0, "tr": 0.0, "de": 0.0, "inst": -1.0, "ip": -2.0, "lead_buy": None, "lead_sell": [-0.8, "例"]} for i in range(31)]
            br = {
                "tw": {"date": dates[-1], "n": 1000, "ndays": 280, "first": "20250901", "now": ma_tw, "trend": {str(n): [39.0] * 20 for n in (5, 10, 20, 60, 120, 240)}, "trendDates": dates},
                "tw_ew": {"chg": -0.6, "up": 310, "dn": 650, "flat": 40, "n": 1000},
                "taiex": mk(35000.0, 35900.0, -17.5),  # -2.51% (低於等權 -0.6% - 0.5%) 且季線 -17.5% <= -17%
                "top": [dict(mk(3000.0, 3100.0, -4.0), code="5274", name="信驊", mkt="上市")],
                "tsmc": {"st": mk(1300.0, 1340.0, -3.0), "hi": [dates[-1], 1400.0], "lo": [dates[0], 950.0], "recent": [{"d": d, "close": 1300.0, "chg": -10.0, "pct": -0.8, "vol": 30000, "amt": 390.0, "share": 12.0} for d in dates[-10:]], "inst": [{"d": d, "lots": [-4000, 100, 0, -3900], "amt": [-52.0, 1.3, 0.0, -50.7], "turn": 390.0, "share": 12.0} for d in dates[-6:]], "inst_sum": [-52.0, 1.3, 0.0, -50.7], "T0": 390.0, "A5": 380.0},
                "flows": {"M0": 3000.0, "MA5": 3000.0, "M1": 3000.0, "inst_tot": [-100.0, 10.0, -5.0, -95.0], "ind": ind_rows, "nsegs": 20, "si_top": [["A｜B", 5, 1, 1, 0, 2, 50, 4, None, 2, 3]], "si_bot": [["A｜C", 5, -2, 0, 0, -2, 50, -4, None, 1, 4]], "st_in": [["A｜B", 5, 50, 40, 0.3, 9, 0.5, 3, 2, 1.3, 1.6, None]], "st_out": [["A｜C", 5, 40, 50, -0.3, -9, -0.5, 1, 4, 1.6, 1.3, None]], "sbuy": [[5.0, "2330", "台積電", "上市", 4.0, 1.0, 0.0, -2.9]], "ssell": [[-5.0, "2317", "鴻海", "上市", -4.0, -1.0, 0.0, -2.0]]},
            }
            with open(f"{tmp}/shell_result.json", "w", encoding="utf-8") as f:
                json.dump(sh, f, ensure_ascii=False)
            with open(f"{tmp}/browser_result.json", "w", encoding="utf-8") as f:
                json.dump(br, f, ensure_ascii=False)
            env = {**os.environ, "RPT": tmp, "PYTHONUTF8": "1"}
            subprocess.run([sys.executable, "-B", os.path.join(CODE, "adapt.py"), tmp], check=True, env=env)
            subprocess.run([sys.executable, "-B", os.path.join(CODE, "build.py")], check=True, env=env)
            with open(f"{tmp}/takeaways.json", encoding="utf-8") as f:
                tk = json.load(f)
            self.assertEqual(tk["regime"]["label"], "權值領跌、廣度偏弱")
            self.assertEqual(tk["alert_level"], "danger")
            with open(f"{tmp}/index.html", encoding="utf-8") as f:
                html_txt = f.read()
            self.assertIn("已達極端門檻", html_txt)

    def test_sync_from_inbox_pending_and_prune(self):
        import sync_from_inbox  # noqa: E402
        import cache_io  # noqa: E402

        with tempfile.TemporaryDirectory() as tmp:
            inbox_dir = os.path.join(tmp, "inbox")
            os.makedirs(inbox_dir, exist_ok=True)
            for d in ("20261120", "20261121", "20261124", "20261125", "20261126", "20261127", "20261130", "20261203", "20261204"):
                with open(os.path.join(inbox_dir, f"twse_{d}.txt"), "w", encoding="utf-8") as f:
                    f.write("dummy")
            cache_path = os.path.join(tmp, "twse_cache.txt")
            days = {d: {"2330": [1000.0, 100.0]} for d in ("20261120", "20261121", "20261124", "20261125", "20261126", "20261127", "20261130", "20261203")}
            taiex = {d: 23000.0 for d in days}
            t86 = {d: {"2330": [100.0, 10.0, 0.0, 110.0]} for d in days}
            cache_io.save(cache_path, days, taiex, {"2330": "台積電"}, {}, t86)

            pending = sync_from_inbox.find_pending_dates(inbox_dir, cache_path)
            self.assertEqual(pending, ["20261204"])

            removed = sync_from_inbox.prune_old_inbox(inbox_dir, keep=7)
            self.assertEqual(len(removed), 2)
            remaining = sorted(os.listdir(inbox_dir))
            self.assertEqual(len(remaining), 7)
            self.assertIn("twse_20261204.txt", remaining)
            self.assertNotIn("twse_20261120.txt", remaining)

    def test_security_no_secrets_before_public(self):
        root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        secret_pat = re.compile(r"(AIza[0-9A-Za-z\-_]{20,}|ghp_[0-9A-Za-z]{20,}|github_pat_[0-9A-Za-z_]{20,}|sk-ant-[0-9A-Za-z\-_]+)")
        for dirpath, dirnames, filenames in os.walk(root_dir):
            dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__")]
            for fn in filenames:
                if fn.endswith((".py", ".yml", ".yaml", ".sh", ".js", ".md", ".css")):
                    fp = os.path.join(dirpath, fn)
                    if os.path.abspath(fp) == os.path.abspath(__file__):
                        continue
                    with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                        self.assertIsNone(secret_pat.search(f.read()), f"疑似敏感字串於 {fp}")


if __name__ == "__main__":
    unittest.main()
