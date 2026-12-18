"""Read local evidence independently of the delivery scheduler."""
import json
import re
import time
import subprocess
from pathlib import Path


def sync_issues(base_dir, sync_logs=None):
    base_dir = Path(base_dir)
    config = json.loads((base_dir / "config/clients.json").read_text())
    settings = config["settings"]
    root = Path(settings.get("windows_sync_folder") or settings["local_sync_folder"])
    folders = {v["folder"] for v in config["clients"].values() if v.get("enabled", True)}
    issues = ["缺少客户目录 " + f for f in sorted(folders) if not (root / f).is_dir()]
    if sync_logs is None:
        sync_logs = Path.home() / "Library/Application Support/UGREEN_Nas_Pro/apps/syncSpace"
    try:
        log = max(sync_logs.glob("*/syncSpace.log"), key=lambda p: p.stat().st_mtime)
        if time.time() - log.stat().st_mtime > 3 * 3600:
            issues.append("绿联同步日志超过 3 小时未更新")
        with log.open("rb") as handle:
            handle.seek(max(0, log.stat().st_size - 512 * 1024))
            lines = handle.read().decode(errors="replace").splitlines()
    except (OSError, ValueError):
        return issues + ["无法读取绿联同步日志"]
    missing = set()
    for line in lines:
        match = re.search(r'item "([^"]+)"\): syncing: no connected device', line)
        if match:
            path = Path(match[1])
            if len(path.parts) >= 2 and path.parts[0] in folders and "已发送" not in path.parts and ".." not in path.parts:
                if not (root / path).exists() and not (root / path.parts[0] / "已发送" / path.name).exists():
                    missing.add(str(path))
    issues.extend("同步日志报告缺少本地副本 " + name for name in sorted(missing))
    return issues


def scan_summary(log_dir, day):
    files = sorted(Path(log_dir).glob(f"delivery-{day}-*.log"))
    for path in reversed(files):
        body = path.read_text(errors="replace")
        if "扫描结果 " in body:
            return body.rsplit("扫描结果 ", 1)[1].splitlines()[0]
    return "今天尚无新版扫描结果"


def ensure_client():
    from daily_delivery_report import load_dotenv, send_telegram
    from html import escape
    tools = Path(__file__).resolve().parent
    load_dotenv(tools / ".env")
    result = subprocess.run(["/usr/bin/pgrep", "-x", "UGREEN NAS"], stdout=subprocess.DEVNULL)
    if result.returncode == 1:
        subprocess.run(["/usr/bin/open", "-g", "-a", "/Applications/UGREEN NAS.app"], check=True)
    elif result.returncode:
        raise RuntimeError("无法检查绿联客户端进程")
    issues = sync_issues(tools.parent)
    if subprocess.run(["/usr/bin/pgrep", "-x", "syncspace_pro"], stdout=subprocess.DEVNULL).returncode:
        issues.append("绿联同步引擎未运行")
    statefile = tools.parent / "logs/ugreen-health-status.json"
    previous = json.loads(statefile.read_text()) if statefile.exists() else {}
    if issues != previous.get("issues", []) or (issues and time.time() - previous.get("time", 0) >= 86400):
        message = "⚠️ 绿联同步检查\n" + escape("\n".join(issues[:15])[:2400]) if issues else "绿联同步检查：先前记录的异常已解除。"
        send_telegram(message)
        tmp = statefile.with_suffix(".tmp")
        tmp.write_text(json.dumps({"time": time.time(), "issues": issues}, ensure_ascii=False))
        tmp.replace(statefile)


if __name__ == "__main__":
    ensure_client()
