#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频通话窗口 - 微信风格
"""

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QPushButton, QFrame, QSizePolicy
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFont, QPalette, QColor, QIcon

from widgets import VideoWidget
from core import GStreamerManager


class VideoCallWindow(QMainWindow):
    """视频通话窗口 - 类似微信视频通话界面"""

    # 信号
    call_ended = pyqtSignal()  # 通话结束信号

    def __init__(self, is_door: bool, peer_name: str, peer_ip: str, 
                 my_room_id: str = None, peer_room_id: str = None, 
                 video_dev: str = "/dev/video0",
                 audio_input: str = "default", audio_output: str = "plughw:0,0",
                 is_caller: bool = False, parent=None):
        super().__init__(parent)
        self.is_door = is_door  # True=大门端, False=用户端
        self.peer_name = peer_name  # 对方名称（房间号或"大门"）
        self.peer_ip = peer_ip
        self.my_room_id = my_room_id  # 自己的房间号
        self.peer_room_id = peer_room_id  # 对方的房间号
        self.is_caller = is_caller  # 是否是呼叫方
        # 创建GStreamer管理器，传入自定义设备参数
        self.gst_manager = GStreamerManager(
            my_room_id=my_room_id,
            video_dev=video_dev,
            audio_input=audio_input,
            audio_output=audio_output
        )
        self.call_duration = 0  # 通话时长（秒）

        self.init_ui()
        self.start_video_stream()
        self.start_timer()
    
    def init_ui(self):
        """初始化UI - 微信风格"""
        self.setWindowTitle(f"视频通话 - {self.peer_name}")
        self.setMinimumSize(900, 700)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1a1a1a;
            }
        """)
        
        # 中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # ===== 顶部信息栏 =====
        top_bar = QFrame()
        top_bar.setFixedHeight(60)
        top_bar.setStyleSheet("""
            QFrame {
                background-color: rgba(0, 0, 0, 0.7);
                border-bottom: 1px solid #333;
            }
        """)
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(20, 10, 20, 10)
        
        # 对方名称
        self.name_label = QLabel(self.peer_name)
        self.name_label.setFont(QFont("Microsoft YaHei", 16, QFont.Bold))
        self.name_label.setStyleSheet("color: white;")
        top_layout.addWidget(self.name_label)
        
        top_layout.addStretch()
        
        # 通话时长
        self.duration_label = QLabel("00:00")
        self.duration_label.setFont(QFont("Microsoft YaHei", 14))
        self.duration_label.setStyleSheet("color: #aaa;")
        top_layout.addWidget(self.duration_label)
        
        main_layout.addWidget(top_bar)
        
        # ===== 视频区域 =====
        video_container = QWidget()
        video_container.setStyleSheet("background-color: #000;")
        video_layout = QVBoxLayout(video_container)
        video_layout.setContentsMargins(20, 20, 20, 20)
        video_layout.setSpacing(20)
        
        # 主视频（对方视频）- 大窗口
        self.remote_video = VideoWidget(label_text="对方视频")
        self.remote_video.setStyleSheet("""
            QFrame {
                background-color: #2a2a2a;
                border-radius: 12px;
                border: none;
            }
        """)
        self.remote_video.setMinimumSize(640, 480)
        video_layout.addWidget(self.remote_video, stretch=1)
        
        # 小窗口区域（本地视频）
        local_container = QWidget()
        local_layout = QHBoxLayout(local_container)
        local_layout.setContentsMargins(0, 0, 0, 0)
        local_layout.addStretch()
        
        # 本地视频小窗口 - 悬浮风格
        self.local_video = VideoWidget(label_text="我")
        self.local_video.setFixedSize(200, 150)
        self.local_video.setStyleSheet("""
            QFrame {
                background-color: #333;
                border-radius: 8px;
                border: 2px solid #555;
            }
        """)
        local_layout.addWidget(self.local_video)
        
        video_layout.addWidget(local_container)
        
        main_layout.addWidget(video_container, stretch=1)
        
        # ===== 底部控制栏 =====
        bottom_bar = QFrame()
        bottom_bar.setFixedHeight(120)
        bottom_bar.setStyleSheet("""
            QFrame {
                background-color: rgba(0, 0, 0, 0.8);
                border-top: 1px solid #333;
            }
        """)
        bottom_layout = QHBoxLayout(bottom_bar)
        bottom_layout.setSpacing(40)
        bottom_layout.setAlignment(Qt.AlignCenter)
        
        # 静音按钮
        self.mute_btn = self.create_control_button("🔇", "静音", "#666")
        self.mute_btn.clicked.connect(self.on_mute_clicked)
        bottom_layout.addWidget(self.mute_btn)
        
        # 切换摄像头按钮
        self.switch_camera_btn = self.create_control_button("🔄", "切换", "#666")
        self.switch_camera_btn.clicked.connect(self.on_switch_camera)
        bottom_layout.addWidget(self.switch_camera_btn)
        
        # 挂断按钮（红色大按钮）
        self.hangup_btn = self.create_control_button("📞", "挂断", "#ff4444", large=True)
        self.hangup_btn.clicked.connect(self.on_hangup)
        bottom_layout.addWidget(self.hangup_btn)
        
        # 扬声器按钮
        self.speaker_btn = self.create_control_button("🔊", "扬声器", "#666")
        self.speaker_btn.clicked.connect(self.on_speaker_clicked)
        bottom_layout.addWidget(self.speaker_btn)
        
        main_layout.addWidget(bottom_bar)
        
        # 更新状态
        self.remote_video.set_status("正在连接...", "#4CAF50")
        self.local_video.set_status("", "#666")
    
    def create_control_button(self, icon: str, text: str, color: str, large: bool = False):
        """创建控制按钮"""
        btn = QPushButton(f"{icon}\n{text}")
        btn.setFont(QFont("Microsoft YaHei", 10))
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {color};
                color: white;
                border: none;
                border-radius: {35 if large else 30}px;
                padding: 10px;
                min-width: {70 if large else 60}px;
                min-height: {70 if large else 60}px;
            }}
            QPushButton:hover {{
                background-color: {self.lighten_color(color)};
            }}
            QPushButton:pressed {{
                background-color: {self.darken_color(color)};
            }}
        """)
        return btn
    
    def lighten_color(self, hex_color: str) -> str:
        """颜色变亮"""
        color_map = {
            "#ff4444": "#ff6666",
            "#666": "#888",
            "#4CAF50": "#66BB6A",
        }
        return color_map.get(hex_color, hex_color)
    
    def darken_color(self, hex_color: str) -> str:
        """颜色变暗"""
        color_map = {
            "#ff4444": "#cc3333",
            "#666": "#444",
            "#4CAF50": "#388E3C",
        }
        return color_map.get(hex_color, hex_color)
    
    def start_video_stream(self):
        """启动视频流"""
        import platform

        # 只在Linux系统上启动GStreamer视频流
        if platform.system() == "Linux":
            # 判断对方是否是大门端
            is_peer_door = (self.peer_room_id == "DOOR" or self.peer_name == "大门")

            if self.is_door:
                # 我是大门端，对方是用户
                self.gst_manager.start_door_stream(
                    self.peer_ip, self.peer_room_id, 
                    self.remote_video, self.local_video,  # 远程视频和本地预览
                    self.is_caller
                )
            else:
                # 我是用户端
                self.gst_manager.start_user_stream(
                    self.peer_ip, self.peer_room_id, 
                    self.remote_video, self.local_video,  # 远程视频和本地预览
                    is_peer_door, self.is_caller
                )
            self.remote_video.set_status("视频传输中", "#4CAF50")
            self.local_video.set_status("预览中", "#4CAF50")
        else:
            # Windows/Mac上仅显示模拟状态
            self.remote_video.set_status("视频模拟模式", "#FF9800")
            self.local_video.set_status("预览模拟模式", "#FF9800")
    
    def start_timer(self):
        """启动通话计时器"""
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_duration)
        self.timer.start(1000)  # 每秒更新
    
    def update_duration(self):
        """更新通话时长"""
        self.call_duration += 1
        minutes = self.call_duration // 60
        seconds = self.call_duration % 60
        self.duration_label.setText(f"{minutes:02d}:{seconds:02d}")
    
    def on_mute_clicked(self):
        """静音按钮点击"""
        # TODO: 实现静音功能
        pass
    
    def on_switch_camera(self):
        """切换摄像头"""
        # TODO: 实现摄像头切换
        pass
    
    def on_speaker_clicked(self):
        """扬声器按钮点击"""
        # TODO: 实现扬声器切换
        pass
    
    def on_hangup(self):
        """挂断按钮点击"""
        self.end_call()
    
    def end_call(self):
        """结束通话"""
        # 停止计时器
        if hasattr(self, 'timer'):
            self.timer.stop()
        
        # 停止视频流
        self.gst_manager.stop_all()
        
        # 发送信号
        self.call_ended.emit()
        
        # 关闭窗口
        self.close()
    
    def closeEvent(self, event):
        """窗口关闭事件"""
        # 确保视频流已停止
        self.gst_manager.stop_all()
        event.accept()
