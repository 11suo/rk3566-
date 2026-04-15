#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GStreamer视频流管理类 - 支持PyQt窗口嵌入和本地预览
使用软件编解码（x264enc/avdec_h264）确保兼容性
"""

import subprocess
import sys

# 导入GStreamer
import gi
gi.require_version("Gst", "1.0")
gi.require_version("GstVideo", "1.0")
from gi.repository import Gst, GstVideo, GLib, GObject


class GStreamerManager:
    """GStreamer视频流管理类"""
    
    # 大门端固定端口
    DOOR_VIDEO_RECV = 5000
    DOOR_VIDEO_SEND = 5001
    DOOR_AUDIO_RECV = 5002
    DOOR_AUDIO_SEND = 5003
    
    # 用户间通信端口基址
    USER_VIDEO_BASE = 6000
    USER_AUDIO_BASE = 7000
    USER_PREVIEW_BASE = 9000  # 本地预览端口基址
    
    def __init__(self, my_room_id: str = None, video_dev: str = "/dev/video0", 
                 audio_input: str = "default", audio_output: str = "plughw:0,0"):
        self.processes = {}
        self.local_video_dev = video_dev
        self.audio_output = audio_output
        self.audio_input = audio_input
        self.my_room_id = my_room_id
        
        # GStreamer管道
        self.remote_pipeline = None  # 远程视频接收
        self.remote_sink = None
        self.remote_bus = None
        
        self.preview_pipeline = None  # 本地预览接收
        self.preview_sink = None
        self.preview_bus = None
        
        # 初始化GStreamer
        Gst.init(sys.argv)
    
    def _get_door_ports(self, is_caller: bool) -> dict:
        """获取大门端通信端口"""
        if is_caller:
            return {
                'video_recv': self.DOOR_VIDEO_RECV,
                'video_send_target': self.DOOR_VIDEO_SEND,
                'preview_port': self.DOOR_VIDEO_RECV + 1000,  # 6000
                'audio_recv': self.DOOR_AUDIO_RECV,
                'audio_send_target': self.DOOR_AUDIO_SEND,
            }
        else:
            return {
                'video_recv': self.DOOR_VIDEO_SEND,
                'video_send_target': self.DOOR_VIDEO_RECV,
                'preview_port': self.DOOR_VIDEO_SEND + 1000,  # 6001
                'audio_recv': self.DOOR_AUDIO_SEND,
                'audio_send_target': self.DOOR_AUDIO_RECV,
            }
    
    def _get_user_ports(self, my_room: int, peer_room: int) -> dict:
        """获取用户间通信端口"""
        return {
            'video_recv': self.USER_VIDEO_BASE + my_room,
            'video_send_target': self.USER_VIDEO_BASE + peer_room,
            'preview_port': self.USER_PREVIEW_BASE + my_room,  # 本地预览端口
            'audio_recv': self.USER_AUDIO_BASE + my_room,
            'audio_send_target': self.USER_AUDIO_BASE + peer_room,
        }
    
    def create_video_receiver(self, port: int, video_widget, is_preview: bool = False) -> bool:
        """
        创建视频接收管道并嵌入到PyQt窗口
        
        Args:
            port: 接收端口
            video_widget: PyQt视频显示控件
            is_preview: 是否是本地预览
        """
        pipeline_attr = 'preview_pipeline' if is_preview else 'remote_pipeline'
        sink_attr = 'preview_sink' if is_preview else 'remote_sink'
        bus_attr = 'preview_bus' if is_preview else 'remote_bus'
        name_prefix = "preview" if is_preview else "remote"
        
        try:
            # 使用 decodebin 自动选择解码器
            sink_name = f"{name_prefix}_sink"
            pipeline_str = (
                f"udpsrc port={port} buffer-size=524288 ! "
                f"application/x-rtp,media=video,clock-rate=90000,encoding-name=H264,payload=96 ! "
                f"rtph264depay ! h264parse ! decodebin ! videoconvert ! "
                f"xvimagesink name={sink_name} sync=false"
            )
            print(f"{'本地预览' if is_preview else '远程视频'}接收管道: decodebin + xvimagesink")
            
            # 解析并创建管道
            pipeline = Gst.parse_launch(pipeline_str)
            setattr(self, pipeline_attr, pipeline)
            
            # 获取总线
            bus = pipeline.get_bus()
            setattr(self, bus_attr, bus)
            bus.add_signal_watch()
            bus.connect("message", self.on_bus_message)
            
            # 获取视频sink
            sink = pipeline.get_by_name(sink_name)
            setattr(self, sink_attr, sink)
            
            # 设置窗口句柄 - 需要转换为整数
            if video_widget and sink:
                win_id = int(video_widget.winId())
                sink.set_window_handle(win_id)
                print(f"{'本地预览' if is_preview else '远程视频'}窗口已嵌入，窗口ID: {win_id}")
            
            # 开始播放
            pipeline.set_state(Gst.State.PLAYING)
            print(f"{'本地预览' if is_preview else '远程视频'}接收管道已启动，端口: {port}")
            return True
            
        except Exception as e:
            print(f"创建{'本地预览' if is_preview else '远程视频'}接收管道失败: {e}")
            return False
    
    def on_bus_message(self, bus, message):
        """处理GStreamer消息"""
        t = message.type
        if t == Gst.MessageType.ERROR:
            err, debug = message.parse_error()
            print(f"GStreamer错误: {err}, {debug}")
        elif t == Gst.MessageType.EOS:
            print("视频流结束")
    
    def start_audio_streams(self, peer_ip: str, ports: dict):
        """启动音频发送和接收（参考 call.sh）"""
        import platform
        
        if platform.system() != "Linux":
            print("非Linux系统，跳过音频流")
            return
        
        # 1. 发送本地音频到对方
        audio_send_cmd = [
            "gst-launch-1.0", "-e", "-v",
            "alsasrc", f"device={self.audio_input}", "!",
            "audio/x-raw,format=S16LE,channels=1,rate=44100", "!",
            "audioconvert", "!",
            "audioresample", "!",
            "rtpL16pay", "pt=97", "!",
            "udpsink", f"host={peer_ip}",
            f"port={ports['audio_send_target']}",
            "sync=false"
        ]
        
        # 2. 接收对方音频
        audio_recv_cmd = [
            "gst-launch-1.0", "-e", "-v",
            "udpsrc", f"port={ports['audio_recv']}", "buffer-size=524288", "!",
            "application/x-rtp,media=audio,clock-rate=44100,encoding-name=L16,payload=97", "!",
            "rtpL16depay", "!",
            "audioconvert", "!",
            "audioresample", "!",
            "alsasink", f"device={self.audio_output}", "sync=false"
        ]
        
        try:
            self.processes['audio_send'] = subprocess.Popen(
                audio_send_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            print(f"音频发送已启动，目标: {peer_ip}:{ports['audio_send_target']}")
        except Exception as e:
            print(f"音频发送启动失败: {e}")
        
        try:
            self.processes['audio_recv'] = subprocess.Popen(
                audio_recv_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            print(f"音频接收已启动，端口: {ports['audio_recv']}")
        except Exception as e:
            print(f"音频接收启动失败: {e}")
    
    def start_video_sender(self, peer_ip: str, ports: dict):
        """
        启动视频发送 - 使用 tee 分流到对方和本地预览
        
        摄像头 -> tee -> 队列1 -> x264enc -> rtph264pay -> udpsink (发送到对方)
                  -> 队列2 -> x264enc -> rtph264pay -> udpsink (发送到本地预览端口)
        """
        import platform
        
        if platform.system() != "Linux":
            print("非Linux系统，跳过视频发送")
            return
        
        # 使用 tee 将视频流分成两路：一路发给对方，一路发给本地预览
        video_send_cmd = [
            "gst-launch-1.0", "-e", "-v",
            "v4l2src", f"device={self.local_video_dev}", "!",
            "video/x-raw,width=640,height=480,framerate=15/1", "!",
            "autovideoconvert", "!",
            # 使用 tee 分流
            "tee", "name=t", "!",
            # 第一路：发送到对方
            "queue", "!",
            "x264enc", "tune=zerolatency", "bitrate=500", "speed-preset=ultrafast", "!",
            "h264parse", "config-interval=1", "!",
            "rtph264pay", "pt=96", "config-interval=1", "!",
            "udpsink", f"host={peer_ip}", f"port={ports['video_send_target']}", "sync=false", "t.", "!",
            # 第二路：发送到本地预览端口
            "queue", "!",
            "x264enc", "tune=zerolatency", "bitrate=500", "speed-preset=ultrafast", "!",
            "h264parse", "config-interval=1", "!",
            "rtph264pay", "pt=96", "config-interval=1", "!",
            "udpsink", "host=127.0.0.1", f"port={ports['preview_port']}", "sync=false"
        ]
        print(f"使用 tee 分流: 发送给对方 {peer_ip}:{ports['video_send_target']} 和本地预览 127.0.0.1:{ports['preview_port']}")
        
        try:
            self.processes['video_send'] = subprocess.Popen(
                video_send_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            print(f"视频发送已启动")
        except Exception as e:
            print(f"视频发送启动失败: {e}")
    
    def start_stream(self, peer_ip: str, peer_room_id: str, 
                     remote_video_widget, preview_video_widget,
                     is_door_peer: bool = False, is_caller: bool = False):
        """
        启动视频流 - 嵌入PyQt窗口
        
        Args:
            peer_ip: 对方IP地址
            peer_room_id: 对方房间号
            remote_video_widget: 远程视频显示控件
            preview_video_widget: 本地预览显示控件
            is_door_peer: 对方是否是大门端
            is_caller: 是否是呼叫方
        """
        self.stop_all()
        
        # 判断通信类型
        if self.my_room_id == "DOOR" or is_door_peer:
            ports = self._get_door_ports(is_caller)
            print(f"启动大门端视频流: 端口配置 {ports}")
        else:
            my_room = int(self.my_room_id) if self.my_room_id else 0
            peer_room = int(peer_room_id) if peer_room_id else 0
            
            if my_room == peer_room:
                print("错误：不能呼叫自己！")
                return False
            
            ports = self._get_user_ports(my_room, peer_room)
            print(f"启动用户间视频流: 端口配置 {ports}")
        
        import platform
        if platform.system() == "Linux":
            # 1. 创建远程视频接收管道（嵌入PyQt窗口）
            self.create_video_receiver(ports['video_recv'], remote_video_widget, is_preview=False)
            
            # 2. 创建本地预览接收管道（嵌入PyQt窗口）
            self.create_video_receiver(ports['preview_port'], preview_video_widget, is_preview=True)
            
            # 3. 启动视频发送（使用 tee 分流）
            self.start_video_sender(peer_ip, ports)
            
            # 4. 启动音频流
            self.start_audio_streams(peer_ip, ports)
            
            return True
        else:
            print("非Linux系统，跳过GStreamer启动")
            return False
    
    def start_door_stream(self, peer_ip: str, user_room_id: str, 
                          remote_video_widget, preview_video_widget, is_caller: bool = False):
        """大门端启动视频流"""
        self.my_room_id = "DOOR"
        return self.start_stream(peer_ip, user_room_id, 
                                remote_video_widget, preview_video_widget,
                                is_door_peer=False, is_caller=is_caller)
    
    def start_user_stream(self, peer_ip: str, peer_room_id: str, 
                          remote_video_widget, preview_video_widget,
                          is_door_peer: bool = False, is_caller: bool = False):
        """用户端启动视频流"""
        return self.start_stream(peer_ip, peer_room_id, 
                                remote_video_widget, preview_video_widget,
                                is_door_peer, is_caller)
    
    def stop_all(self):
        """停止所有视频流"""
        import platform
        
        # 停止远程视频接收管道
        if self.remote_pipeline:
            self.remote_pipeline.set_state(Gst.State.NULL)
            self.remote_pipeline = None
            self.remote_sink = None
            print("远程视频接收管道已停止")
        
        # 停止本地预览接收管道
        if self.preview_pipeline:
            self.preview_pipeline.set_state(Gst.State.NULL)
            self.preview_pipeline = None
            self.preview_sink = None
            print("本地预览接收管道已停止")
        
        # 停止其他进程
        for name, proc in list(self.processes.items()):
            try:
                proc.terminate()
                proc.wait(timeout=2)
            except:
                try:
                    proc.kill()
                except:
                    pass
        
        self.processes.clear()
        
        # 杀掉所有gst-launch进程
        if platform.system() == "Windows":
            subprocess.run(["taskkill", "/F", "/IM", "gst-launch-1.0.exe"], 
                          capture_output=True, shell=True)
        else:
            subprocess.run(["pkill", "-9", "gst-launch-1.0"], capture_output=True)
        
        # 释放摄像头设备
        if platform.system() != "Windows":
            subprocess.run(["fuser", "-vk", self.local_video_dev], capture_output=True)
