#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
独立启动来电弹窗（测试用）

用法:
    python run_dialog.py [房间号]

示例:
    python run_dialog.py
    python run_dialog.py 1101
    python run_dialog.py 2202
"""

import sys
import os

# 添加当前目录到路径（确保可以导入ui模块）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QPalette, QColor
from PyQt5.QtCore import Qt

from ui import IncomingCallDialog


def main():
    # 解析参数
    room_number = sys.argv[1] if len(sys.argv) > 1 else "1101"
    
    # 创建应用
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    # 设置深色主题
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(26, 26, 26))
    palette.setColor(QPalette.WindowText, Qt.white)
    app.setPalette(palette)
    
    print(f"来电弹窗已启动 - 房间号: {room_number}")
    print("30秒后自动拒绝，或点击按钮响应")
    
    # 创建并显示弹窗（模态对话框）
    dialog = IncomingCallDialog(room_number)
    result = dialog.exec_()  # 这会阻塞直到弹窗关闭
    
    # 弹窗关闭后输出结果
    if dialog.result == 'accept':
        print("✅ 用户选择了：接听")
    elif dialog.result == 'reject':
        print("❌ 用户选择了：拒绝")
    else:
        print("⏱️ 超时自动拒绝")
    
    sys.exit(0)


if __name__ == "__main__":
    main()
