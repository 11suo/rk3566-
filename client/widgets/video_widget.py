#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频显示组件
"""

from PyQt5.QtWidgets import QVBoxLayout, QLabel, QFrame
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap


class VideoWidget(QFrame):
    """视频显示组件"""
    
    def __init__(self, parent=None, label_text="视频区域"):
        super().__init__(parent)
        self.setFrameStyle(QFrame.StyledPanel | QFrame.Sunken)
        self.setStyleSheet("background-color: #1a1a1a; border: 2px solid #333;")
        self.setMinimumSize(320, 240)
        
        layout = QVBoxLayout(self)
        
        # 视频标签
        self.video_label = QLabel(label_text)
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setStyleSheet("color: #666; font-size: 16px; border: none;")
        layout.addWidget(self.video_label)
        
        # 状态标签
        self.status_label = QLabel("等待连接...")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("color: #888; font-size: 12px; border: none;")
        layout.addWidget(self.status_label)
    
    def set_status(self, text: str, color: str = "#888"):
        """设置状态文本"""
        self.status_label.setText(text)
        self.status_label.setStyleSheet(f"color: {color}; font-size: 12px; border: none;")
    
    def clear_video(self):
        """清除视频显示"""
        self.video_label.setText("视频区域")
        self.video_label.setPixmap(QPixmap())
