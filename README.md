# Mac mini 绿联云文件交付

2026-12-18 备份。Mac 登录后由 launchd 每小时整点扫描一次，使用系统时区。扫描目录对应「跨国传输_发送端」。按客户配置上传 Google Drive、发送邮件并归档。Drive 下载链接允许持有链接的人读取。

恢复时先建立 venv 并安装 requirements.txt，单独恢复 config/clients.json、tools/.env、Google OAuth 凭据和 logs 下的发送记录（包括 delivery-receipts.sqlite 和 sent-file-state.json）。避免在缺失记录时重扫历史归档。配置示例中的路径、收件人和链接需替换为实际值。可用 exclude_dirs 排除备份目录。

在没有扫描运行时执行 bash mac_setup/install_mac_scheduler.sh。安装器仅替换扫描计划，停用旧的三个固定时段和 watchdog。已有日报、清理和同步健康检查任务独立运行。不要使用旧版 Windows 时间表恢复 Mac 调度。
