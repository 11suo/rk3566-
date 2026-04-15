#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查看大门弹窗 - 单向视频和音频
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QFrame
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont

from widgets import VideoWidget


class ViewDoorDialog(QDialog):
    """查看大门弹窗 - 单向查看大门摄像头和音频"""
    
    def __init__(self, door_ip: str, parent=None):
        super().__init__(parent)
        self.door_ip = door_ip
        self.is_viewing = False
        
        self.init_ui()
        self.start_viewing()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle("查看大门")
        self.setFixedSize(400, 500)
        
        # 设置窗口置顶
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.Dialog)
        
        # 设置深色主题
        self.setStyleSheet("""
            QDialog {
                background-color: #1a1a1a;
            }
            QLabel {
                color: #ffffff;
            }
            QPushButton {
                border: none;
                font-weight: bold;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # 标题
        title = QLabel("🏢 查看大门")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        title.setStyleSheet("color: #2196F3;")
        layout.addWidget(title)
        
        # 视频显示区域
        self.video_widget = VideoWidget(label_text="大门视频")
        self.video_widget.setStyleSheet("""
            QFrame {
                background-color: #2a2a2a;
                border-radius: 12px;
                border: 2px solid #333;
            }
        """)
        self.video_widget.setMinimumSize(360, 270)
        layout.addWidget(self.video_widget)
        
        # 状态显示
        self.status_label = QLabel("正在连接...")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setFont(QFont("Microsoft YaHei", 12))
        self.status_label.setStyleSheet("color: #888;")
        layout.addWidget(self.status_label)
        
        # 音频状态
        self.audio_label = QLabel("🔊 音频已开启")
        self.audio_label.setAlignment(Qt.AlignCenter)
        self.audio_label.setFont(QFont("Microsoft YaHei", 10))
        self.audio_label.setStyleSheet("color: #4CAF50;")
        layout.addWidget(self.audio_label)
        
        layout.addStretch()
        
        # 控制按钮
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(20)
        
        # 挂断/关闭按钮
        self.close_btn = QPushButton("📵 结束查看")
        self.close_btn.setFixedHeight(50)
        self.close_btn.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        self.close_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border-radius: 25px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #EF5350;
            }
            QPushButton:pressed {
                background-color: #D32F2F;
            }
        """)
        self.close_btn.clicked.connect(self.on_close)
        btn_layout.addWidget(self.close_btn)
        
        layout.addLayout(btn_layout)
        
        # 提示信息
        tip = QLabel("提示：此功能为单向查看，大门端不会看到您的视频")
        tip.setAlignment(Qt.AlignCenter)
        tip.setFont(QFont("Microsoft YaHei", 9))
        tip.setStyleSheet("color: #666;")
        layout.addWidget(tip)
    
    def start_viewing(self):
        """开始查看大门"""
        self.is_viewing = True
        self.video_widget.set_status("连接中...", "#FF9800")
        
        # TODO: 启动GStreamer接收大门视频流
        # 这里模拟连接成功
        QTimer.singleShot(1000, self.on_connected)
    
    def on_connected(self):
        """连接成功"""
        self.status_label.setText("已连接")
        self.status_label.setStyleSheet("color: #4CAF50;")
        self.video_widget.set_status("视频传输中", "#4CAF50")
    
    def on_close(self):
        """关闭查看"""
        self.is_viewing = False
        # TODO: 停止GStreamer视频流
        self.reject()
    
    def closeEvent(self, event):
        """窗口关闭事件"""
        self.is_viewing = False
        # TODO: 停止GStreamer视频流
        event.accept()
