#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
可视对讲系统 - 主入口
支持启动大门端或用户端

用法:
    大门端: python main.py door [服务器地址] [服务器端口]
    用户端: python main.py user <房间号> [服务器地址] [服务器端口]

示例:
    python main.py door
    python main.py door 192.168.1.100 9090
    python main.py user 1101
    python main.py user 1101 192.168.1.100 9090
"""

import sys
import os

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QPalette, QColor
from PyQt5.QtCore import Qt

from ui import DoorMainWindow, UserMainWindow


def print_usage():
    """打印使用说明"""
    print("""
可视对讲系统 - 使用方法

启动大门端:
    python main.py door [服务器地址] [服务器端口]
    
    示例:
        python main.py door
        python main.py door 192.168.1.100
        python main.py door 192.168.1.100 9090

启动用户端:
    python main.py user <房间号> [服务器地址] [服务器端口]
    
    示例:
        python main.py user 1101
        python main.py user 1101 192.168.1.100
        python main.py user 1101 192.168.1.100 9090

说明:
    - 服务器地址默认为 localhost
    - 服务器端口默认为 9090
    - 确保服务器已启动 (python SERVER/utils/socketUtils_old.py)
    """)


def setup_application():
    """设置应用程序"""
    app = QApplication(sys.argv)
    
    # 设置应用样式
    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(44, 44, 44))
    palette.setColor(QPalette.WindowText, Qt.white)
    app.setPalette(palette)
    
    return app


def run_door_mode(server_host: str, server_port: int):
    """运行大门端模式"""
    app = setup_application()
    window = DoorMainWindow(server_host, server_port)
    window.show()
    sys.exit(app.exec_())


def run_user_mode(room_id: str, server_host: str, server_port: int):
    """运行用户端模式"""
    app = setup_application()
    window = UserMainWindow(room_id, server_host, server_port)
    window.show()
    sys.exit(app.exec_())


def main():
    """主函数"""
    if len(sys.argv) < 2:
        print_usage()
        sys.exit(1)
    
    mode = sys.argv[1].lower()
    
    if mode == "door":
        # 启动大门端
        server_host = sys.argv[2] if len(sys.argv) > 2 else "localhost"
        server_port = int(sys.argv[3]) if len(sys.argv) > 3 else 9090
        run_door_mode(server_host, server_port)
    
    elif mode == "user":
        # 启动用户端
        if len(sys.argv) < 3:
            print("错误: 用户端需要指定房间号")
            print_usage()
            sys.exit(1)
        
        room_id = sys.argv[2]
        server_host = sys.argv[3] if len(sys.argv) > 3 else "localhost"
        server_port = int(sys.argv[4]) if len(sys.argv) > 4 else 9090
        run_user_mode(room_id, server_host, server_port)
    
    elif mode in ["-h", "--help", "help"]:
        print_usage()
        sys.exit(0)
    
    else:
        print(f"错误: 未知模式 '{mode}'")
        print_usage()
        sys.exit(1)


if __name__ == "__main__":
    main()
