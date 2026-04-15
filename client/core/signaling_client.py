#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
呼叫信令客户端 - 处理呼叫请求和响应（新版）
支持自动获取房间号
"""

import socket
from typing import Optional
from PyQt5.QtCore import QThread, pyqtSignal


class CallSignalingClient(QThread):
    """呼叫信令客户端"""
    
    # 信号定义
    room_assigned = pyqtSignal(str)  # 服务器分配的房间号
    incoming_call = pyqtSignal(str, str, str)  # 对方房间号, 对方IP, 对方类型(DOOR/USER)
    call_accepted = pyqtSignal(str, str)  # 对方IP, 对方类型(DOOR/USER)
    call_rejected = pyqtSignal(str)  # 原因
    call_ended = pyqtSignal()
    error_occurred = pyqtSignal(str)
    
    def __init__(self, server_host: str, server_port: int, is_door: bool = False):
        super().__init__()
        self.server_host = server_host
        self.server_port = server_port
        self.is_door = is_door
        self.is_running = False
        self.sock: Optional[socket.socket] = None
        self.room_id: Optional[str] = None
        self.peer_ip: Optional[str] = None
    
    def run(self):
        """主循环 - 连接服务器并监听信令"""
        self.is_running = True
        
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(5.0)
            self.sock.connect((self.server_host, self.server_port))
            
            # 发送客户端标识
            if self.is_door:
                self.sock.sendall("DOOR".encode())
            else:
                self.sock.sendall("USER".encode())
            
            self.sock.settimeout(1.0)
            
            # 如果是用户端，等待服务器分配房间号
            if not self.is_door:
                data = self.sock.recv(1024).decode()
                if data.startswith("ROOM:"):
                    self.room_id = data[5:]
                    print(f"Assigned room: {self.room_id}")
                    self.room_assigned.emit(self.room_id)
                else:
                    self.error_occurred.emit("Failed to get room assignment")
                    return
            
            # 监听信令
            while self.is_running:
                try:
                    data = self.sock.recv(1024).decode()
                    if not data:
                        break
                    
                    self.handle_signal(data)
                    
                except socket.timeout:
                    continue
                except Exception as e:
                    if self.is_running:
                        self.error_occurred.emit(f"接收错误: {e}")
                    break
                    
        except Exception as e:
            if self.is_running:
                self.error_occurred.emit(f"连接错误: {e}")
        finally:
            self.is_running = False
            if self.sock:
                self.sock.close()
    
    def handle_signal(self, data: str):
        """处理接收到的信令"""
        print(f"收到信令: {data}")
        
        if data.startswith("INCOMING:"):
            # 收到来电: INCOMING:对方房间号:对方IP
            parts = data.split(":")
            if len(parts) >= 3:
                room = parts[1]
                peer = parts[2]
                # 判断对方类型：如果是DOOR房间号，则是大门端
                peer_type = "DOOR" if room == "DOOR" else "USER"
                self.incoming_call.emit(room, peer, peer_type)
        
        elif data.startswith("CALLING:"):
            # 呼叫成功发送: CALLING:目标房间:目标IP:对方类型
            parts = data.split(":")
            if len(parts) >= 4:
                self.peer_ip = parts[2]
                peer_type = parts[3]  # DOOR 或 USER
                # 存储对方类型供后续使用
                self.peer_type = peer_type
        
        elif data == "ACCEPTED":
            # 呼叫被接受
            if self.peer_ip:
                # 使用之前存储的对方类型，默认为USER
                peer_type = getattr(self, 'peer_type', 'USER')
                self.call_accepted.emit(self.peer_ip, peer_type)
        
        elif data.startswith("ERROR:"):
            # 错误信息
            reason = data[6:]
            self.call_rejected.emit(reason)
        
        elif data == "END":
            # 通话结束
            self.call_ended.emit()
    
    def call_room(self, target_room: str):
        """大门端呼叫指定房间"""
        if self.sock:
            self.sock.sendall(f"CALL:{target_room}".encode())
            return True
        return False
    
    def accept_call(self):
        """用户端接受呼叫"""
        if self.sock:
            self.sock.sendall("ACCEPT".encode())
            return True
        return False
    
    def reject_call(self):
        """用户端拒绝呼叫"""
        if self.sock:
            self.sock.sendall("REJECT".encode())
            return True
        return False
    
    def end_call(self):
        """结束通话"""
        if self.sock:
            self.sock.sendall("END".encode())
    
    def stop(self):
        """停止信令客户端"""
        self.is_running = False
        if self.sock:
            try:
                self.sock.close()
            except:
                pass
        self.wait(2000)
