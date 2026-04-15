#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
独立启动视频通话窗口（测试用）

用法:
    python run_video.py [模式] [对方名称] [对方IP]

参数:
    模式: door(大门端) 或 user(用户端), 默认 door
    对方名称: 默认 "测试房间"
    对方IP: 默认 "192.168.1.100"

示例:
    python run_video.py
    python run_video.py door "房间 1101" 192.168.1.100
    python run_video.py user "大门" 192.168.1.50
"""

import sys
import os

# 添加当前目录到路径（确保可以导入ui模块）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QPalette, QColor
from PyQt5.QtCore import Qt

from ui import VideoCallWindow


def main():
    # 解析参数
    is_door = sys.argv[1].lower() == "door" if len(sys.argv) > 1 else True
    peer_name = sys.argv[2] if len(sys.argv) > 2 else ("房间 1101" if is_door else "大门")
    peer_ip = sys.argv[3] if len(sys.argv) > 3 else "192.168.1.100"
    
    # 创建应用
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    # 设置深色主题
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(26, 26, 26))
    palette.setColor(QPalette.WindowText, Qt.white)
    app.setPalette(palette)
    
    # 创建并显示窗口
    window = VideoCallWindow(is_door=is_door, peer_name=peer_name, peer_ip=peer_ip)
    window.show()
    
    mode_str = "大门端" if is_door else "用户端"
    print(f"视频通话窗口已启动 - 模式: {mode_str}, 对方: {peer_name} ({peer_ip})")
    print("按 Ctrl+C 或关闭窗口退出")
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
