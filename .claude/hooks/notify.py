#!/usr/bin/env python3
"""Windows 11 原生通知栏通知脚本"""
import subprocess
import sys


def notify(title, message):
    """通过 NotifyIcon 气球通知"""
    # 单引号转义
    title_safe = title.replace("'", "''")
    msg_safe = message.replace("'", "''")

    ps = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "$icon = New-Object System.Windows.Forms.NotifyIcon; "
        "$icon.Icon = [System.Drawing.SystemIcons]::Information; "
        "$icon.BalloonTipTitle = '" + title_safe + "'; "
        "$icon.BalloonTipText = '" + msg_safe + "'; "
        "$icon.Visible = $true; "
        "$icon.ShowBalloonTip(5000); "
        "$timer = New-Object System.Windows.Forms.Timer; "
        "$timer.Interval = 6000; "
        "$timer.Add_Tick({ $icon.Dispose(); $timer.Stop(); [System.Windows.Forms.Application]::ExitThread() }); "
        "$timer.Start(); "
        "[System.Windows.Forms.Application]::Run()"
    )

    subprocess.run(
        ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
        capture_output=True,
        timeout=10,
    )


def main():
    title = sys.argv[1] if len(sys.argv) > 1 else "Claude Code"
    message = sys.argv[2] if len(sys.argv) > 2 else "任务完成"
    notify(title, message)


if __name__ == "__main__":
    main()
