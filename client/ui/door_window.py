#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
可视对讲系统 - 大门端主窗口（宽屏左右布局版）
"""

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QLineEdit, QLabel, QMessageBox, QGridLayout,
    QFrame, QPushButton
)
from PyQt5.QtCore import Qt, QSize, QTimer
from PyQt5.QtGui import QFont
from datetime import datetime

from core import CallSignalingClient
from .video_call_window import VideoCallWindow


class DoorMainWindow(QMainWindow):
    """大门端主窗口 - 宽屏左右布局"""

    def __init__(self, server_host: str = "localhost", server_port: int = 9090,
                 video_dev: str = "/dev/video0", audio_input: str = "default",
                 audio_output: str = "plughw:0,0"):
        super().__init__()
        self.server_host = server_host
        self.server_port = server_port
        self.video_dev = video_dev  # 摄像头设备
        self.audio_input = audio_input  # 音频输入设备
        self.audio_output = audio_output  # 音频输出设备
        self.signaling_client = None
        self.current_call_room = None
        self.is_calling = False
        self.video_call_window = None

        self.init_ui()
        self.init_signaling()

    def init_ui(self):
        """初始化UI - 宽屏左右布局"""
        self.setWindowTitle("可视对讲 - 大门端")
        self.setFixedSize(800, 600)

        # 设置深色主题
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1a1a1a;
            }
            QLabel {
                color: #ffffff;
                background-color: transparent;
            }
            QLineEdit {
                background-color: #2a2a2a;
                color: #ffffff;
                border: none;
                border-radius: 12px;
                padding: 20px;
                font-size: 36px;
                font-weight: bold;
            }
            QPushButton {
                border: none;
                font-weight: bold;
            }
        """)

        # 中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 主布局 - 垂直布局（顶部横栏 + 内容区）
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # ===== 顶部横栏 =====
        top_bar = QFrame()
        top_bar.setFixedHeight(60)
        top_bar.setStyleSheet("""
            QFrame {
                background-color: #2196F3;
                border: none;
            }
        """)
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(20, 0, 20, 0)

        # 大门文字
        door_label = QLabel("大门")
        door_label.setFont(QFont("Microsoft YaHei", 20, QFont.Bold))
        door_label.setStyleSheet("color: white;")
        top_layout.addWidget(door_label)

        top_layout.addStretch()

        # 时间显示
        self.time_label = QLabel("12:00")
        self.time_label.setFont(QFont("Microsoft YaHei", 18))
        self.time_label.setStyleSheet("color: white;")
        top_layout.addWidget(self.time_label)

        main_layout.addWidget(top_bar)

        # ===== 内容区域 =====
        content_widget = QWidget()
        content_layout = QHBoxLayout(content_widget)
        content_layout.setSpacing(30)
        content_layout.setContentsMargins(40, 30, 40, 30)

        # ===== 左侧区域：信息显示 =====
        left_widget = QWidget()
        left_widget.setFixedWidth(350)
        left_layout = QVBoxLayout(left_widget)
        left_layout.setSpacing(20)
        left_layout.setAlignment(Qt.AlignCenter)

        # 时间大显示
        self.big_time_label = QLabel("12:00")
        self.big_time_label.setAlignment(Qt.AlignCenter)
        self.big_time_label.setFont(QFont("Microsoft YaHei", 48, QFont.Bold))
        self.big_time_label.setStyleSheet("color: #2196F3;")
        left_layout.addWidget(self.big_time_label)

        # 日期显示
        self.date_label = QLabel("2024年1月1日 星期一")
        self.date_label.setAlignment(Qt.AlignCenter)
        self.date_label.setFont(QFont("Microsoft YaHei", 14))
        self.date_label.setStyleSheet("color: #888;")
        left_layout.addWidget(self.date_label)

        left_layout.addSpacing(20)

        # 状态显示
        self.status_label = QLabel("请输入房间号")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setFont(QFont("Microsoft YaHei", 16))
        self.status_label.setStyleSheet("color: #888;")
        left_layout.addWidget(self.status_label)

        # 房间号显示
        self.room_display = QLineEdit()
        self.room_display.setAlignment(Qt.AlignCenter)
        self.room_display.setReadOnly(True)
        self.room_display.setFixedHeight(90)
        left_layout.addWidget(self.room_display)

        left_layout.addSpacing(20)

        # 控制按钮区域（底部）
        control_layout = QHBoxLayout()
        control_layout.setSpacing(30)
        control_layout.setAlignment(Qt.AlignCenter)

        # 呼叫按钮
        self.call_btn = QPushButton("📞")
        self.call_btn.setFixedSize(90, 90)
        self.call_btn.setFont(QFont("Microsoft YaHei", 32))
        self.call_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border-radius: 45px;
                font-size: 36px;
            }
            QPushButton:hover {
                background-color: #66BB6A;
            }
            QPushButton:pressed {
                background-color: #388E3C;
            }
            QPushButton:disabled {
                background-color: #555555;
                color: #888888;
            }
        """)
        self.call_btn.clicked.connect(self.on_call_clicked)
        control_layout.addWidget(self.call_btn)

        # 挂断按钮（初始隐藏）
        self.hangup_btn = QPushButton("📵")
        self.hangup_btn.setFixedSize(90, 90)
        self.hangup_btn.setFont(QFont("Microsoft YaHei", 32))
        self.hangup_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border-radius: 45px;
                font-size: 36px;
            }
            QPushButton:hover {
                background-color: #EF5350;
            }
            QPushButton:pressed {
                background-color: #D32F2F;
            }
        """)
        self.hangup_btn.setVisible(False)
        self.hangup_btn.clicked.connect(self.on_hangup_clicked)
        control_layout.addWidget(self.hangup_btn)

        left_layout.addLayout(control_layout)

        left_layout.addSpacing(20)

        # 服务器信息
        self.info_label = QLabel(f"服务器: {self.server_host}:{self.server_port}")
        self.info_label.setAlignment(Qt.AlignCenter)
        self.info_label.setFont(QFont("Microsoft YaHei", 10))
        self.info_label.setStyleSheet("color: #555;")
        left_layout.addWidget(self.info_label)

        content_layout.addWidget(left_widget)

        # ===== 右侧区域：数字键盘 =====
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setAlignment(Qt.AlignCenter)

        # 第1行
        row1 = QWidget()
        row1_layout = QHBoxLayout(row1)
        row1_layout.setSpacing(15)
        for i in ['1', '2', '3']:
            btn = self.create_digit_button(i)
            row1_layout.addWidget(btn)
        right_layout.addWidget(row1)

        # 第2行
        row2 = QWidget()
        row2_layout = QHBoxLayout(row2)
        row2_layout.setSpacing(15)
        for i in ['4', '5', '6']:
            btn = self.create_digit_button(i)
            row2_layout.addWidget(btn)
        right_layout.addWidget(row2)

        # 第3行
        row3 = QWidget()
        row3_layout = QHBoxLayout(row3)
        row3_layout.setSpacing(15)
        for i in ['7', '8', '9']:
            btn = self.create_digit_button(i)
            row3_layout.addWidget(btn)
        right_layout.addWidget(row3)

        # 第4行
        row4 = QWidget()
        row4_layout = QHBoxLayout(row4)
        row4_layout.setSpacing(15)

        clear_btn = self.create_func_button("C")
        clear_btn.clicked.connect(self.on_clear_clicked)
        row4_layout.addWidget(clear_btn)

        btn0 = self.create_digit_button("0")
        row4_layout.addWidget(btn0)

        backspace_btn = self.create_func_button("⌫")
        backspace_btn.clicked.connect(self.on_backspace_clicked)
        row4_layout.addWidget(backspace_btn)

        right_layout.addWidget(row4)

        content_layout.addWidget(right_widget)

        main_layout.addWidget(content_widget)

        # 启动时间更新定时器
        self.start_timer()

    def create_digit_button(self, text):
        """创建数字按钮"""
        btn = QPushButton(text)
        btn.setFixedSize(75, 75)
        btn.setFont(QFont("Microsoft YaHei", 22, QFont.Bold))
        btn.setStyleSheet("""
            QPushButton {
                background-color: #333333;
                color: white;
                border-radius: 37px;
                font-size: 26px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #444444;
            }
            QPushButton:pressed {
                background-color: #2196F3;
            }
        """)
        btn.clicked.connect(lambda checked, digit=text: self.on_digit_click(digit))
        return btn

    def create_func_button(self, text):
        """创建功能按钮"""
        btn = QPushButton(text)
        btn.setFixedSize(75, 75)
        btn.setFont(QFont("Microsoft YaHei", 20, QFont.Bold))
        btn.setStyleSheet("""
            QPushButton {
                background-color: #666666;
                color: white;
                border-radius: 37px;
                font-size: 22px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #777777;
            }
            QPushButton:pressed {
                background-color: #888888;
            }
        """)
        return btn

    def start_timer(self):
        """启动时间更新定时器"""
        self.update_time()  # 立即更新一次
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_time)
        self.timer.start(1000)  # 每秒更新

    def update_time(self):
        """更新时间显示"""
        now = datetime.now()
        time_str = now.strftime("%H:%M")
        date_str = now.strftime("%Y年%m月%d日 %A").replace("Monday", "星期一").replace("Tuesday", "星期二").replace("Wednesday", "星期三").replace("Thursday", "星期四").replace("Friday", "星期五").replace("Saturday", "星期六").replace("Sunday", "星期日")

        self.time_label.setText(time_str)
        self.big_time_label.setText(time_str)
        self.date_label.setText(date_str)

    def init_signaling(self):
        """初始化信令客户端"""
        self.signaling_client = CallSignalingClient(
            server_host=self.server_host,
            server_port=self.server_port,
            is_door=True
        )

        # 连接信号
        self.signaling_client.call_accepted.connect(self.on_call_accepted)
        self.signaling_client.call_rejected.connect(self.on_call_rejected)
        self.signaling_client.call_ended.connect(self.on_call_ended)
        self.signaling_client.error_occurred.connect(self.on_error)

        self.signaling_client.start()
        self.update_status("已连接", "#4CAF50")

    def on_digit_click(self, digit: str):
        """数字按钮点击"""
        current = self.room_display.text()
        if len(current) < 4:
            self.room_display.setText(current + digit)

    def on_clear_clicked(self):
        """清除按钮点击"""
        self.room_display.clear()
        self.update_status("请输入房间号", "#888")

    def on_backspace_clicked(self):
        """退格按钮点击"""
        current = self.room_display.text()
        self.room_display.setText(current[:-1])

    def on_call_clicked(self):
        """呼叫按钮点击"""
        room_number = self.room_display.text().strip()

        if not room_number:
            QMessageBox.warning(self, "提示", "请输入房间号")
            return

        if self.is_calling:
            QMessageBox.information(self, "提示", "正在通话中")
            return

        self.update_status(f"正在呼叫 {room_number}...", "#FF9800")
        self.call_btn.setEnabled(False)

        # 发送呼叫请求
        if self.signaling_client.call_room(room_number):
            self.current_call_room = room_number
            self.update_status(f"等待接听...", "#FF9800")
        else:
            QMessageBox.warning(self, "呼叫失败", "无法发送呼叫请求")
            self.call_btn.setEnabled(True)
            self.update_status("呼叫失败，请重试", "#f44336")

    def on_call_accepted(self, peer_ip: str):
        """呼叫被接受"""
        self.is_calling = True
        self.peer_ip = peer_ip

        self.call_btn.setVisible(False)
        self.hangup_btn.setVisible(True)
        self.update_status("通话中", "#4CAF50")

        self.video_call_window = VideoCallWindow(
            is_door=True,
            peer_name=f"房间 {self.current_call_room}",
            peer_ip=peer_ip,
            my_room_id="DOOR",
            peer_room_id=self.current_call_room,
            video_dev=self.video_dev,
            audio_input=self.audio_input,
            audio_output=self.audio_output,
            is_caller=True,  # 大门端是呼叫方
            parent=self
        )
        self.video_call_window.call_ended.connect(self.on_video_call_ended)
        self.video_call_window.show()

    def on_call_rejected(self, reason: str):
        """呼叫被拒绝"""
        self.is_calling = False
        self.update_status(f"被拒绝: {reason}", "#f44336")
        QMessageBox.information(self, "呼叫结束", f"住户拒绝了呼叫: {reason}")
        self.reset_call_state()

    def on_call_ended(self):
        """通话结束"""
        self.on_video_call_ended()

    def on_video_call_ended(self):
        """视频通话窗口关闭"""
        self.is_calling = False
        self.update_status("通话结束", "#888")

        if self.video_call_window:
            self.video_call_window.close()
            self.video_call_window = None

        self.reset_call_state()

    def on_hangup_clicked(self):
        """挂断按钮点击"""
        if self.signaling_client:
            self.signaling_client.end_call()

        self.on_video_call_ended()

    def on_error(self, error_msg: str):
        """错误处理"""
        self.update_status(f"连接错误", "#f44336")
        QMessageBox.critical(self, "连接错误", error_msg)
        self.reset_call_state()

    def reset_call_state(self):
        """重置通话状态"""
        self.is_calling = False
        self.current_call_room = None
        self.call_btn.setEnabled(True)
        self.call_btn.setVisible(True)
        self.hangup_btn.setVisible(False)
        self.room_display.clear()

    def update_status(self, text: str, color: str = "#888"):
        """更新状态栏"""
        self.status_label.setText(text)
        self.status_label.setStyleSheet(f"color: {color};")

    def closeEvent(self, event):
        """窗口关闭事件"""
        if self.video_call_window:
            self.video_call_window.close()

        if self.signaling_client:
            self.signaling_client.stop()

        event.accept()
