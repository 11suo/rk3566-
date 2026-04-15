#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
独立启动用户端主窗口（自动获取房间号）

用法:
    python run_user.py [摄像头设备]

示例:
    python run_user.py
    python run_user.py /dev/video1
"""

import sys
import os

# 添加当前目录到路径（确保可以导入ui模块）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QPalette, QColor
from PyQt5.QtCore import Qt

from ui import UserMainWindow


def main():
    # 默认配置
    server_host = "192.168.70.41"
    server_port = 9090
    video_dev = "/dev/video0"
    
    # 解析参数
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        # 如果参数以 /dev/ 开头，认为是设备路径
        if arg.startswith("/dev/"):
            video_dev = arg
        # 如果参数包含 : ，认为是 host:port 格式
        elif ":" in arg:
            parts = arg.split(":")
            server_host = parts[0]
            server_port = int(parts[1]) if len(parts) > 1 else 9090
        # 否则认为是IP地址
        else:
            server_host = arg
    
    # 创建应用
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    # 设置深色主题
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(26, 26, 26))
    palette.setColor(QPalette.WindowText, Qt.white)
    app.setPalette(palette)
    
    # 创建并显示窗口（自动获取房间号，传入摄像头设备）
    window = UserMainWindow(server_host, server_port, video_dev)
    window.show()
    
    print(f"用户端已启动 - 服务器: {server_host}:{server_port}")
    print(f"摄像头设备: {video_dev}")
    print("等待服务器分配房间号...")
    print("按 Ctrl+C 或关闭窗口退出")
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
