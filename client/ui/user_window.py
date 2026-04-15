#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
可视对讲系统 - 用户端主窗口（宽屏布局版）
支持查看大门、呼叫其他房间
"""

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QMessageBox, QFrame, QPushButton, QLineEdit
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont
from datetime import datetime

from core import CallSignalingClient
from .incoming_call_dialog import IncomingCallDialog
from .video_call_window import VideoCallWindow
from .view_door_dialog import ViewDoorDialog


class UserMainWindow(QMainWindow):
    """用户端主窗口 - 宽屏布局"""

    def __init__(self, server_host: str = "192.168.70.41", server_port: int = 9090, 
                 video_dev: str = "/dev/video0", audio_input: str = "default", 
                 audio_output: str = "plughw:0,0"):
        super().__init__()
        self.room_id = "获取中..."
        self.server_host = server_host
        self.server_port = server_port
        self.video_dev = video_dev  # 摄像头设备
        self.audio_input = audio_input  # 音频输入设备
        self.audio_output = audio_output  # 音频输出设备
        self.signaling_client = None
        self.is_calling = False
        self.current_peer_ip = None
        self.incoming_dialog = None
        self.video_call_window = None
        self.view_door_dialog = None

        self.init_ui()
        self.init_signaling()

    def init_ui(self):
        """初始化UI - 宽屏左右布局"""
        self.setWindowTitle("可视对讲 - 用户端")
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
                padding: 15px;
                font-size: 28px;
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
                background-color: #4CAF50;
                border: none;
            }
        """)
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(20, 0, 20, 0)

        # 用户端文字
        door_label = QLabel("🏠 用户端")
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

        # ===== 左侧区域：信息显示和控制 =====
        left_widget = QWidget()
        left_widget.setFixedWidth(350)
        left_layout = QVBoxLayout(left_widget)
        left_layout.setSpacing(20)
        left_layout.setAlignment(Qt.AlignCenter)

        # 房间号大显示
        self.room_label = QLabel("房间 获取中...")
        self.room_label.setAlignment(Qt.AlignCenter)
        self.room_label.setFont(QFont("Microsoft YaHei", 28, QFont.Bold))
        self.room_label.setStyleSheet("color: #4CAF50;")
        left_layout.addWidget(self.room_label)

        # 状态显示（文字形式，无图标）
        self.status_label = QLabel("等待呼叫...")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setFont(QFont("Microsoft YaHei", 18))
        self.status_label.setStyleSheet("color: #888; margin-top: 10px;")
        left_layout.addWidget(self.status_label)

        left_layout.addSpacing(30)

        # 目标房间号输入（用于呼叫其他房间）
        target_label = QLabel("呼叫其他房间:")
        target_label.setAlignment(Qt.AlignCenter)
        target_label.setFont(QFont("Microsoft YaHei", 12))
        target_label.setStyleSheet("color: #888;")
        left_layout.addWidget(target_label)

        self.target_input = QLineEdit()
        self.target_input.setAlignment(Qt.AlignCenter)
        self.target_input.setPlaceholderText("输入房间号")
        self.target_input.setFixedHeight(60)
        left_layout.addWidget(self.target_input)

        # 呼叫/挂断按钮（根据状态切换）
        self.call_btn = QPushButton("📞 呼叫")
        self.call_btn.setFixedHeight(50)
        self.call_btn.setFont(QFont("Microsoft YaHei", 14, QFont.Bold))
        self.call_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border-radius: 25px;
                font-size: 16px;
            }
            QPushButton:hover {
                background-color: #66BB6A;
            }
            QPushButton:pressed {
                background-color: #388E3C;
            }
            QPushButton:disabled {
                background-color: #555;
                color: #888;
            }
        """)
        self.call_btn.clicked.connect(self.on_call_or_hangup_clicked)
        left_layout.addWidget(self.call_btn)

        left_layout.addStretch()

        # 查看大门按钮（放最下面）
        self.view_door_btn = QPushButton("🏢 查看大门")
        self.view_door_btn.setFixedHeight(50)
        self.view_door_btn.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        self.view_door_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border-radius: 25px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #42A5F5;
            }
            QPushButton:pressed {
                background-color: #1976D2;
            }
        """)
        self.view_door_btn.clicked.connect(self.on_view_door_clicked)
        left_layout.addWidget(self.view_door_btn)

        left_layout.addSpacing(10)

        # 服务器信息
        self.server_info = QLabel(f"服务器: {self.server_host}:{self.server_port}")
        self.server_info.setAlignment(Qt.AlignCenter)
        self.server_info.setFont(QFont("Microsoft YaHei", 10))
        self.server_info.setStyleSheet("color: #555;")
        left_layout.addWidget(self.server_info)

        content_layout.addWidget(left_widget)

        # ===== 右侧区域：数字键盘 =====
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setAlignment(Qt.AlignCenter)

        # 数字键盘
        keypad_container = QWidget()
        keypad_layout = QVBoxLayout(keypad_container)
        keypad_layout.setSpacing(10)

        # 第1行
        row1 = QWidget()
        row1_layout = QHBoxLayout(row1)
        row1_layout.setSpacing(10)
        for i in ['1', '2', '3']:
            btn = self.create_digit_button(i)
            row1_layout.addWidget(btn)
        keypad_layout.addWidget(row1)

        # 第2行
        row2 = QWidget()
        row2_layout = QHBoxLayout(row2)
        row2_layout.setSpacing(10)
        for i in ['4', '5', '6']:
            btn = self.create_digit_button(i)
            row2_layout.addWidget(btn)
        keypad_layout.addWidget(row2)

        # 第3行
        row3 = QWidget()
        row3_layout = QHBoxLayout(row3)
        row3_layout.setSpacing(10)
        for i in ['7', '8', '9']:
            btn = self.create_digit_button(i)
            row3_layout.addWidget(btn)
        keypad_layout.addWidget(row3)

        # 第4行
        row4 = QWidget()
        row4_layout = QHBoxLayout(row4)
        row4_layout.setSpacing(10)

        clear_btn = self.create_func_button("C")
        clear_btn.clicked.connect(self.on_clear_clicked)
        row4_layout.addWidget(clear_btn)

        btn0 = self.create_digit_button("0")
        row4_layout.addWidget(btn0)

        backspace_btn = self.create_func_button("⌫")
        backspace_btn.clicked.connect(self.on_backspace_clicked)
        row4_layout.addWidget(backspace_btn)

        keypad_layout.addWidget(row4)

        right_layout.addWidget(keypad_container)
        content_layout.addWidget(right_widget)

        main_layout.addWidget(content_widget)

        # 启动时间更新定时器
        self.start_timer()

    def create_digit_button(self, text):
        """创建数字按钮"""
        btn = QPushButton(text)
        btn.setFixedSize(70, 70)
        btn.setFont(QFont("Microsoft YaHei", 20, QFont.Bold))
        btn.setStyleSheet("""
            QPushButton {
                background-color: #333333;
                color: white;
                border-radius: 35px;
                font-size: 24px;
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
        btn.setFixedSize(70, 70)
        btn.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        btn.setStyleSheet("""
            QPushButton {
                background-color: #666666;
                color: white;
                border-radius: 35px;
                font-size: 20px;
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
        self.update_time()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_time)
        self.timer.start(1000)

    def update_time(self):
        """更新时间显示"""
        now = datetime.now()
        time_str = now.strftime("%H:%M")
        self.time_label.setText(time_str)

    def init_signaling(self):
        """初始化信令客户端"""
        self.signaling_client = CallSignalingClient(
            server_host=self.server_host,
            server_port=self.server_port,
            is_door=False
        )

        # 连接信号
        self.signaling_client.room_assigned.connect(self.on_room_assigned)
        self.signaling_client.incoming_call.connect(self.on_incoming_call)
        self.signaling_client.call_accepted.connect(self.on_call_accepted)
        self.signaling_client.call_rejected.connect(self.on_call_rejected)
        self.signaling_client.call_ended.connect(self.on_call_ended)
        self.signaling_client.error_occurred.connect(self.on_error)

        self.signaling_client.start()
        self.update_status("连接中...", "📵", "#888")

    def on_digit_click(self, digit: str):
        """数字按钮点击"""
        current = self.target_input.text()
        if len(current) < 4:
            self.target_input.setText(current + digit)

    def on_clear_clicked(self):
        """清除按钮点击"""
        self.target_input.clear()

    def on_backspace_clicked(self):
        """退格按钮点击"""
        current = self.target_input.text()
        self.target_input.setText(current[:-1])

    def on_view_door_clicked(self):
        """查看大门按钮点击"""
        # TODO: 从服务器获取大门IP
        door_ip = "192.168.70.41"  # 临时使用服务器IP
        self.view_door_dialog = ViewDoorDialog(door_ip, self)
        self.view_door_dialog.exec_()
        self.view_door_dialog = None

    def on_call_or_hangup_clicked(self):
        """呼叫/挂断按钮点击（根据状态切换）"""
        if self.is_calling:
            # 当前在通话中，执行挂断
            self.on_hangup_clicked()
        else:
            # 当前未通话，执行呼叫
            self.on_call_clicked()

    def on_call_clicked(self):
        """呼叫按钮点击"""
        target_room = self.target_input.text().strip()
        if not target_room:
            QMessageBox.warning(self, "提示", "请输入目标房间号")
            return

        self.update_status(f"正在呼叫 {target_room}...", "📞", "#FF9800")

        # 发送呼叫请求
        if self.signaling_client.call_room(target_room):
            self.current_call_room = target_room
            self.update_status(f"等待接听...", "📞", "#FF9800")
        else:
            QMessageBox.warning(self, "呼叫失败", "无法发送呼叫请求")
            self.update_status("呼叫失败", "📵", "#f44336")

    def on_room_assigned(self, room_id: str):
        """服务器分配房间号"""
        self.room_id = room_id
        self.room_label.setText(f"房间 {room_id}")
        self.setWindowTitle(f"可视对讲 - 房间 {room_id}")
        self.update_status("已连接，等待呼叫", "📵", "#4CAF50")
        print(f"Room assigned: {room_id}")

    def on_incoming_call(self, room: str, peer_ip: str, peer_type: str = "DOOR"):
        """收到来电"""
        if self.is_calling:
            # 正在通话中，自动拒绝
            self.signaling_client.reject_call()
            return

        self.current_peer_ip = peer_ip
        self.current_peer_type = peer_type
        self.current_call_room = room  # 记录对方房间号
        self.update_status(f"收到来电 ({peer_type})", "📞", "#FF9800")

        # 显示来电弹窗（置顶），在弹窗中处理接听/拒绝
        caller_name = "大门" if peer_type == "DOOR" else f"房间 {room}"
        self.incoming_dialog = IncomingCallDialog(self.room_id, caller_name, self)
        result = self.incoming_dialog.exec_()

        if self.incoming_dialog.result == 'accept':
            # 接听
            if self.current_peer_ip:
                # 发送接受响应
                self.signaling_client.accept_call()

                self.is_calling = True
                self.update_status("通话中", "📞", "#4CAF50")

                # 将呼叫按钮变为挂断按钮
                self.set_call_button_to_hangup()

                # 根据对方类型显示不同的通话界面
                if self.current_peer_type == "DOOR":
                    peer_name = "大门"
                else:
                    peer_name = f"房间 {room}"

                # 打开视频通话窗口，传入设备参数
                # 被呼叫方 is_caller=False
                self.video_call_window = VideoCallWindow(
                    is_door=False,
                    peer_name=peer_name,
                    peer_ip=self.current_peer_ip,
                    my_room_id=self.room_id,
                    peer_room_id=room,
                    video_dev=self.video_dev,
                    audio_input=self.audio_input,
                    audio_output=self.audio_output,
                    is_caller=False,  # 被呼叫方
                    parent=self
                )
                self.video_call_window.call_ended.connect(self.on_video_call_ended)
                self.video_call_window.show()
        else:
            # 拒绝
            if self.current_peer_ip:
                self.signaling_client.reject_call()
            self.reset_call_state()
            self.update_status("已拒绝", "📵", "#888")

        self.incoming_dialog = None

    def on_hangup_clicked(self):
        """挂断按钮点击"""
        if self.signaling_client:
            self.signaling_client.end_call()

        self.on_video_call_ended()

    def on_video_call_ended(self):
        """视频通话结束"""
        self.is_calling = False
        self.update_status("通话结束", "📵", "#888")

        # 关闭视频窗口
        if self.video_call_window:
            self.video_call_window.close()
            self.video_call_window = None

        # 将挂断按钮恢复为呼叫按钮
        self.set_call_button_to_call()

    def on_call_accepted(self, peer_ip: str, peer_type: str = "USER"):
        """呼叫被接受（只有呼叫方会执行此方法）"""
        # 如果已经有视频窗口，说明被呼叫方已经创建了，不再重复创建
        if self.video_call_window is not None:
            print("视频窗口已存在，跳过创建")
            return

        self.is_calling = True
        self.current_peer_ip = peer_ip
        self.current_peer_type = peer_type
        self.update_status("通话中", "📞", "#4CAF50")

        # 将呼叫按钮变为挂断按钮
        self.set_call_button_to_hangup()

        # 根据对方类型显示不同的通话界面
        if peer_type == "DOOR":
            peer_name = "大门"
            peer_room_id = "DOOR"
        else:
            peer_name = f"房间 {self.current_call_room}"
            peer_room_id = self.current_call_room

        # 打开视频通话窗口，传入设备参数
        # 呼叫方 is_caller=True
        self.video_call_window = VideoCallWindow(
            is_door=False,
            peer_name=peer_name,
            peer_ip=peer_ip,
            my_room_id=self.room_id,
            peer_room_id=peer_room_id,
            video_dev=self.video_dev,
            audio_input=self.audio_input,
            audio_output=self.audio_output,
            is_caller=True,  # 呼叫方
            parent=self
        )
        self.video_call_window.call_ended.connect(self.on_video_call_ended)
        self.video_call_window.show()

    def on_call_rejected(self, reason: str):
        """呼叫被拒绝"""
        QMessageBox.information(self, "呼叫失败", f"对方拒绝了呼叫: {reason}")
        self.reset_call_state()
        self.update_status("呼叫被拒绝", "📵", "#f44336")

    def on_call_ended(self):
        """通话结束"""
        self.on_video_call_ended()

    def on_error(self, error_msg: str):
        """错误处理"""
        self.update_status("连接错误", "❌", "#f44336")
        QMessageBox.critical(self, "连接错误", error_msg)

    def reset_call_state(self):
        """重置通话状态"""
        self.is_calling = False
        self.current_peer_ip = None
        # 恢复呼叫按钮
        self.set_call_button_to_call()

    def set_call_button_to_hangup(self):
        """将呼叫按钮设置为挂断状态"""
        self.call_btn.setText("📵 挂断")
        self.call_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border-radius: 25px;
                font-size: 16px;
            }
            QPushButton:hover {
                background-color: #EF5350;
            }
            QPushButton:pressed {
                background-color: #D32F2F;
            }
        """)

    def set_call_button_to_call(self):
        """将按钮恢复为呼叫状态"""
        self.call_btn.setText("📞 呼叫")
        self.call_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border-radius: 25px;
                font-size: 16px;
            }
            QPushButton:hover {
                background-color: #66BB6A;
            }
            QPushButton:pressed {
                background-color: #388E3C;
            }
        """)

    def update_status(self, text: str, icon: str, color: str):
        """更新状态显示（icon参数保留但不使用）"""
        self.status_label.setText(text)
        self.status_label.setStyleSheet(f"color: {color};")

    def closeEvent(self, event):
        """窗口关闭事件"""
        # 关闭视频窗口
        if self.video_call_window:
            self.video_call_window.close()

        # 关闭查看大门窗口
        if self.view_door_dialog:
            self.view_door_dialog.close()

        # 停止信令客户端
        if self.signaling_client:
            self.signaling_client.stop()

        event.accept()
