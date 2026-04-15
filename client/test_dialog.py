#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试来电弹窗
"""

import sys
import os

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QPalette, QColor
from PyQt5.QtCore import Qt

from ui import IncomingCallDialog


def main():
    # 创建应用
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    # 设置深色主题
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(26, 26, 26))
    palette.setColor(QPalette.WindowText, Qt.white)
    app.setPalette(palette)
    
    print("创建弹窗...")
    # 创建弹窗
    dialog = IncomingCallDialog("1101")
    print("显示弹窗...")
    dialog.show()
    print("弹窗已显示，等待用户操作...")
    
    # 使用show()非模态显示，可以观察更久
    import time
    time.sleep(5)  # 等待5秒
    
    print("关闭弹窗")
    dialog.close()
    
    sys.exit(0)


if __name__ == "__main__":
    main()
