#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自定义样式按钮
"""

from PyQt5.QtWidgets import QPushButton
from PyQt5.QtGui import QFont


class StyledButton(QPushButton):
    """自定义样式按钮"""
    
    def __init__(self, text: str, color: str = "#2196F3", parent=None):
        super().__init__(text, parent)
        self.setMinimumHeight(50)
        self.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {color};
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 20px;
            }}
            QPushButton:hover {{
                background-color: {self.lighten_color(color)};
            }}
            QPushButton:pressed {{
                background-color: {self.darken_color(color)};
            }}
            QPushButton:disabled {{
                background-color: #666;
                color: #999;
            }}
        """)
    
    @staticmethod
    def lighten_color(hex_color: str) -> str:
        """将颜色变亮"""
        color_map = {
            "#2196F3": "#42A5F5",  # 蓝色
            "#4CAF50": "#66BB6A",  # 绿色
            "#f44336": "#EF5350",  # 红色
            "#FF9800": "#FFA726",  # 橙色
            "#9C27B0": "#AB47BC",  # 紫色
            "#4a4a4a": "#666",     # 深灰
            "#666": "#888",        # 灰色
        }
        return color_map.get(hex_color, hex_color)
    
    @staticmethod
    def darken_color(hex_color: str) -> str:
        """将颜色变暗"""
        color_map = {
            "#2196F3": "#1976D2",
            "#4CAF50": "#388E3C",
            "#f44336": "#D32F2F",
            "#FF9800": "#F57C00",
            "#9C27B0": "#7B1FA2",
            "#4a4a4a": "#333",
            "#666": "#444",
        }
        return color_map.get(hex_color, hex_color)
