#!/usr/bin/env python3
"""將電腦版上傳至 inbox/ 的證交所編碼資料同步更新至 data/ 歷史快取（供 GitHub Actions 自動執行）。

設計重點：
1. 掃描 inbox/twse_YYYYMMDD.txt，自動挑出尚未完整寫入 data/twse_cache.txt（days 或 t86 缺漏）的日期並由舊到新依序處理。
2. 保留最近 7 個最新日期的 inbox/ 檔案（避免與同時執行第 6 步的 Claude 雲端容器產生刪除競態），僅清理更早之前的舊檔。
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

PAT_INBOX = re.compile(r"^twse_(\d{8})\.txt$")
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def list_inbox_dates(inbox_dir: str) -> dict[str, str]:
    """回傳 {YYYYMMDD: 檔案路徑}，僅納入符合 twse_YYYYMMDD.txt 命名的檔案。"""
    found: dict[str, str] = {}
    if not os.path.isdir(inbox_dir):
        return found
    for fn in sorted(os.listdir(inbox_dir)):
        m = PAT_INBOX.match(fn)
        if m:
            found[m.group(1)] = os.path.join(inbox_dir, fn)
    return found


def find_pending_dates(
    inbox_dir: str,
    cache_path: str,
    target_date: str = "",
    force: bool = False,
) -> list[str]:
    """找出待同步寫入快取的交易日（由舊到新排序）。"""
    available = list_inbox_dates(inbox_dir)
    if target_date:
        if target_date not in available:
            return []
        if force:
            return [target_date]
    sys.path.insert(0, os.path.join(REPO_ROOT, "code"))
    import cache_io  # noqa: E402

    if os.path.exists(cache_path):
        days, _, _, _, t86 = cache_io.load(cache_path)
    else:
        days, t86 = {}, {}

    candidates = [target_date] if target_date else sorted(available.keys())
    pending = []
    for d in candidates:
        if d not in available:
            continue
        if force or d not in days or d not in t86:
            pending.append(d)
    return pending


def prune_old_inbox(inbox_dir: str, keep: int = 7) -> list[str]:
    """僅保留最近 keep 筆日期的 inbox 檔，刪除較舊者以避免長期堆積並防與容器競態。"""
    available = list_inbox_dates(inbox_dir)
    ordered = sorted(available.keys(), reverse=True)
    removed: list[str] = []
    for old_date in ordered[keep:]:
        fp = available[old_date]
        os.remove(fp)
        removed.append(fp)
    return removed


def _run_checked(cmd: list[str], env: dict[str, str], allow_exit_codes: tuple[int, ...] = (0,)) -> int:
    proc = subprocess.run(cmd, cwd=REPO_ROOT, env=env)
    if proc.returncode not in allow_exit_codes:
        raise RuntimeError(f"指令失敗 ({proc.returncode}): {' '.join(cmd)}")
    return proc.returncode


def sync_date(end_date: str, inbox_file: str) -> str:
    """針對單一 inbox/twse_<YYYYMMDD>.txt 更新 data/tpex_cache.json.gz、data/twse_cache.txt 與 data/index_ohlc.json。"""
    code_dir = os.path.join(REPO_ROOT, "code")
    data_dir = os.path.join(REPO_ROOT, "data")
    cache_file = os.path.join(data_dir, "twse_cache.txt")
    tpex_cache = os.path.join(data_dir, "tpex_cache.json.gz")
    index_cache = os.path.join(data_dir, "index_ohlc.json")

    with tempfile.TemporaryDirectory(prefix=f"breadth_sync_{end_date}_") as work_dir:
        local_dir = os.path.join(work_dir, "twse_local")
        env = {**os.environ, "PYTHONUTF8": "1", "PC": "1", "TPEXCACHE": tpex_cache}

        rc = _run_checked(
            [sys.executable, os.path.join(code_dir, "shell_fetch.py"), end_date, work_dir],
            env=env,
            allow_exit_codes=(0, 3),
        )
        if rc == 3:
            return f"SKIP_HOLIDAY:{end_date}"

        _run_checked([sys.executable, os.path.join(code_dir, "pc_decode.py"), inbox_file, local_dir], env=env)
        _run_checked([sys.executable, os.path.join(code_dir, "pc_weight.py"), work_dir, local_dir], env=env)

        env_twse = {**env, "LOCAL": local_dir}
        rc_twse = _run_checked(
            [sys.executable, os.path.join(code_dir, "cloud_twse.py"), work_dir, cache_file],
            env=env_twse,
            allow_exit_codes=(0, 4, 5, 6),
        )
        new_cache = os.path.join(work_dir, "new_cache.txt")
        if os.path.exists(new_cache):
            shutil.copy2(new_cache, cache_file)
        if rc_twse != 0:
            raise RuntimeError(f"cloud_twse.py 結束碼異常 ({rc_twse})：{end_date}")

        _run_checked(
            [sys.executable, os.path.join(code_dir, "index_kline.py"), work_dir, index_cache, local_dir],
            env=env,
        )
    return f"SYNCED:{end_date}"


def main() -> None:
    ap = argparse.ArgumentParser(description="從 inbox/ 同步電腦版資料至 data/ 歷史快取")
    ap.add_argument("--date", default="", help="選填：指定 YYYYMMDD")
    ap.add_argument("--force", action="store_true", help="即使該日已在快取仍強制重算")
    ap.add_argument("--keep-inbox", type=int, default=7, help="保留最新 N 筆 inbox 檔，預設 7")
    args = ap.parse_args()

    inbox_dir = os.path.join(REPO_ROOT, "inbox")
    cache_path = os.path.join(REPO_ROOT, "data", "twse_cache.txt")
    available = list_inbox_dates(inbox_dir)
    pending = find_pending_dates(inbox_dir, cache_path, target_date=args.date.strip(), force=args.force)

    if not pending:
        print("NO_PENDING_INBOX")
    else:
        for d in pending:
            status = sync_date(d, available[d])
            print(status)

    removed = prune_old_inbox(inbox_dir, keep=args.keep_inbox)
    if removed:
        print("PRUNED:", [os.path.basename(x) for x in removed])


if __name__ == "__main__":
    main()
