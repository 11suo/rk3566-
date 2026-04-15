#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
来电弹窗
"""

from PyQt5.QtWidgets import QVBoxLayout, QHBoxLayout, QLabel, QDialog
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont

from widgets import StyledButton


class IncomingCallDialog(QDialog):
    """来电弹窗"""

    def __init__(self, room_number: str, caller_name: str = "大门", parent=None):
        super().__init__(parent)
        self.room_number = room_number
        self.caller_name = caller_name
        self.result = None  # 'accept' 或 'reject'

        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("来电")
        self.setMinimumSize(400, 250)
        # 设置窗口置顶
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.Dialog)
        self.setStyleSheet("""
            QDialog {
                background-color: #2c2c2c;
            }
            QLabel {
                color: #ffffff;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)

        # 来电提示图标
        icon_label = QLabel("📞")
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setFont(QFont("Microsoft YaHei", 48))
        layout.addWidget(icon_label)

        # 来电信息
        info_label = QLabel(f"{self.caller_name} 正在呼叫")
        info_label.setAlignment(Qt.AlignCenter)
        info_label.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        layout.addWidget(info_label)
        
        # 房间号
        room_label = QLabel(f"房间号: {self.room_number}")
        room_label.setAlignment(Qt.AlignCenter)
        room_label.setFont(QFont("Microsoft YaHei", 14))
        room_label.setStyleSheet("color: #aaa;")
        layout.addWidget(room_label)
        
        # 按钮布局
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(20)
        
        # 拒绝按钮
        reject_btn = StyledButton("📵 拒绝", color="#f44336")
        reject_btn.setMinimumHeight(60)
        reject_btn.clicked.connect(self.on_reject)
        btn_layout.addWidget(reject_btn)
        
        # 接听按钮
        accept_btn = StyledButton("📞 接听", color="#4CAF50")
        accept_btn.setMinimumHeight(60)
        accept_btn.clicked.connect(self.on_accept)
        btn_layout.addWidget(accept_btn)
        
        layout.addLayout(btn_layout)
        
        # 自动拒绝定时器（30秒无响应自动拒绝）
        self.auto_reject_timer = QTimer(self)
        self.auto_reject_timer.timeout.connect(self.on_reject)
        self.auto_reject_timer.start(30000)  # 30秒
    
    def on_accept(self):
        """接听"""
        self.auto_reject_timer.stop()
        self.result = 'accept'
        self.accept()
    
    def on_reject(self):
        """拒绝"""
        self.auto_reject_timer.stop()
        self.result = 'reject'
        self.reject()
