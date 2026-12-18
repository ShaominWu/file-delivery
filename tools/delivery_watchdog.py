#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Delivery watchdog.
Runs during the workday and starts a catch-up scan if delivery_agent has not
completed a scan recently. This is a safety net for missed calendar triggers.
"""

import glob
import os
import subprocess
import sys
from datetime import datetime, timedelta


TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(TOOLS_DIR)
LOG_DIR = os.path.join(BASE_DIR, "logs")
DELIVERY_AGENT = os.path.join(TOOLS_DIR, "delivery_agent.py")
SUCCESS_MARKERS = (
    "没有发现新文件，无需处理",
    "完成！共处理",
    "扫描结果 本机扫描完成",
)


def is_work_time(now):
    return 8 <= now.hour < 18


def latest_successful_scan_today():
    today = datetime.now().strftime("%Y%m%d")
    latest = None
    for path in glob.glob(os.path.join(LOG_DIR, f"delivery-{today}-*.log")):
        try:
            with open(path, "r", encoding="utf-8") as handle:
                text = handle.read()
            if "扫描结果 发送失败" in text or not any(marker in text for marker in SUCCESS_MARKERS):
                continue
            mtime = datetime.fromtimestamp(os.path.getmtime(path))
        except OSError:
            continue
        if latest is None or mtime > latest:
            latest = mtime
    return latest


def main():
    now = datetime.now()
    print(f"{now:%Y-%m-%d %H:%M:%S} delivery watchdog check")

    if not is_work_time(now):
        print("Outside work time, skip")
        return 0

    latest = latest_successful_scan_today()
    if latest and now - latest < timedelta(minutes=90):
        print(f"Recent delivery scan found at {latest:%H:%M:%S}, skip")
        return 0

    print("No recent successful scan found, starting catch-up delivery scan")
    result = subprocess.run([sys.executable, DELIVERY_AGENT], cwd=BASE_DIR)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
