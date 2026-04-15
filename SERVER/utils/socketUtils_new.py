#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
可视对讲系统 - Socket服务器（新版）
支持自动分配ID、在线状态检测、呼叫转发
"""

import socket
import threading
import signal
from concurrent.futures import ThreadPoolExecutor
from typing import Tuple, Dict
from DbUtils import db


class SocketServer:
    def __init__(self, max_workers=10):
        self.executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="socket")
        self.db_lock = threading.Lock()
        self.is_run = False
        self.host = "0.0.0.0"
        self.port = 9090
        self.server_sock = None
        
        # 存储客户端连接信息: {ip: (socket, room_id)}
        self.clients: Dict[str, Tuple[socket.socket, str]] = {}
        self.clients_lock = threading.Lock()
        
        # 存储呼叫关系: {被呼叫方room_id: 呼叫方room_id}
        self.call_relations: Dict[str, str] = {}
        self.call_relations_lock = threading.Lock()
        
        db.connect()

    def handle_signal(self, signum, frame):
        """处理Ctrl+C信号"""
        print("\nReceived Ctrl+C, shutting down...")
        self.is_run = False
        if self.server_sock:
            try:
                self.server_sock.close()
            except:
                pass

    def get_or_create_room(self, client_ip: str) -> str:
        """
        根据IP获取或创建房间号
        1. 查询数据库，如果IP存在则返回对应房间号
        2. 如果不存在，创建新房间号并入库
        """
        with self.db_lock:
            # 先查询该IP是否已存在
            result = db.query("SELECT id FROM user WHERE ip = %s", (client_ip,))
            if result:
                room_id = result[0][0]
                print(f"IP {client_ip} found, room: {room_id}")
                return room_id
            
            # 不存在，创建新房间号
            # 查找最大房间号，+1作为新房间号
            result = db.query("SELECT MAX(CAST(id AS UNSIGNED)) FROM user")
            max_id = result[0][0] if result and result[0][0] else 1000
            new_room_id = str(max_id + 1)
            
            # 插入数据库
            if db.insert("INSERT INTO user(id, ip, online) VALUES(%s, %s, %s)", 
                        (new_room_id, client_ip, True)):
                print(f"Created new room {new_room_id} for IP {client_ip}")
                return new_room_id
            else:
                print(f"Failed to create room for IP {client_ip}")
                return None

    def set_online(self, room_id: str, online: bool):
        """设置用户在线状态"""
        with self.db_lock:
            db.update("UPDATE user SET online = %s WHERE id = %s", (online, room_id))
            status = "online" if online else "offline"
            print(f"Room {room_id} is now {status}")

    def get_room_ip(self, room_id: str) -> Tuple[str, bool]:
        """
        查询房间IP和在线状态
        返回: (ip, is_online)
        """
        with self.db_lock:
            result = db.query("SELECT ip, online FROM user WHERE id = %s", (room_id,))
            if result:
                ip, online = result[0]
                return ip, bool(online)
            return None, False

    def get_client_by_room(self, room_id: str) -> Tuple[socket.socket, str]:
        """根据房间号查找客户端socket"""
        with self.clients_lock:
            for ip, (sock, rid) in self.clients.items():
                if rid == room_id:
                    return sock, ip
        return None, None

    def handle_client(self, client_sock: socket.socket, client_address: Tuple[str, int]):
        """处理客户端连接"""
        client_ip = client_address[0]
        room_id = None
        is_door = False
        
        print(f"{threading.current_thread().name} connected from: {client_address}")
        client_sock.settimeout(5.0)
        
        # 第一步：等待客户端标识
        try:
            data = client_sock.recv(1024).decode()
            if data == "DOOR":
                is_door = True
                room_id = "DOOR"
                print(f"Client {client_ip} is DOOR")
            elif data == "USER":
                is_door = False
                # 自动分配/获取房间号
                room_id = self.get_or_create_room(client_ip)
                if not room_id:
                    client_sock.sendall("ERROR: Failed to assign room".encode())
                    client_sock.close()
                    return
                # 发送房间号给用户端
                client_sock.sendall(f"ROOM:{room_id}".encode())
                print(f"Client {client_ip} is USER, assigned room {room_id}")
            else:
                # 兼容旧版，默认按用户端处理
                room_id = self.get_or_create_room(client_ip)
                if not room_id:
                    client_sock.sendall("ERROR: Failed to assign room".encode())
                    client_sock.close()
                    return
                client_sock.sendall(f"ROOM:{room_id}".encode())
                print(f"Client {client_ip} (unknown type), assigned room {room_id}")
        except Exception as e:
            print(f"Failed to get client type: {e}")
            client_sock.close()
            return
        
        client_sock.settimeout(1.0)
        
        # 设置为在线状态（用户端）
        if not is_door:
            self.set_online(room_id, True)
        
        # 记录客户端连接
        with self.clients_lock:
            self.clients[client_ip] = (client_sock, room_id)
        
        print(f"Client {client_ip} registered as room {room_id}")
        
        # 进入消息循环
        while self.is_run:
            try:
                data = client_sock.recv(1024).decode()
                
                if not data:
                    print(f"Client {client_ip} disconnected")
                    break
                
                print(f"Received from {room_id}: {data}")
                
                if data.startswith("CALL:"):
                    # 处理呼叫请求: CALL:目标房间号
                    target_room = data[5:]
                    target_ip, is_online = self.get_room_ip(target_room)
                    
                    if not target_ip:
                        client_sock.sendall("ERROR: Room not found".encode())
                    elif not is_online:
                        client_sock.sendall("ERROR: Target offline".encode())
                    else:
                        # 转发呼叫请求给目标客户端
                        with self.clients_lock:
                            if target_ip in self.clients:
                                target_sock, target_room_id = self.clients[target_ip]
                                # 判断对方类型：DOOR或USER
                                peer_type = "DOOR" if target_room_id == "DOOR" else "USER"
                                try:
                                    # 记录呼叫关系：被呼叫方 -> 呼叫方
                                    with self.call_relations_lock:
                                        self.call_relations[target_room] = room_id
                                    
                                    target_sock.sendall(f"INCOMING:{room_id}:{client_ip}".encode())
                                    client_sock.sendall(f"CALLING:{target_room}:{target_ip}:{peer_type}".encode())
                                except:
                                    client_sock.sendall("ERROR: Target unreachable".encode())
                            else:
                                client_sock.sendall("ERROR: Target not connected".encode())
                
                elif data == "ACCEPT":
                    # 接受呼叫，只转发给呼叫方
                    with self.call_relations_lock:
                        caller_room = self.call_relations.get(room_id)
                    
                    if caller_room:
                        caller_sock, caller_ip = self.get_client_by_room(caller_room)
                        if caller_sock:
                            try:
                                # 只发送给呼叫方，被呼叫方不需要收到ACCEPTED
                                caller_sock.sendall("ACCEPTED".encode())
                                print(f"Call accepted: {room_id} -> {caller_room}")
                            except Exception as e:
                                print(f"Failed to forward ACCEPTED: {e}")
                                client_sock.sendall("ERROR: Failed to notify caller".encode())
                        else:
                            client_sock.sendall("ERROR: Caller disconnected".encode())
                    else:
                        # 没有呼叫关系，直接回复（兼容旧版）
                        client_sock.sendall("ACCEPTED".encode())
                
                elif data == "REJECT":
                    # 拒绝呼叫，转发给呼叫方
                    with self.call_relations_lock:
                        caller_room = self.call_relations.get(room_id)
                        if room_id in self.call_relations:
                            del self.call_relations[room_id]
                    
                    if caller_room:
                        caller_sock, caller_ip = self.get_client_by_room(caller_room)
                        if caller_sock:
                            try:
                                caller_sock.sendall("REJECTED".encode())
                                client_sock.sendall("REJECTED".encode())
                                print(f"Call rejected: {room_id} -> {caller_room}")
                            except Exception as e:
                                print(f"Failed to forward REJECTED: {e}")
                                client_sock.sendall("REJECTED".encode())
                        else:
                            client_sock.sendall("REJECTED".encode())
                    else:
                        client_sock.sendall("REJECTED".encode())
                
                elif data == "END":
                    # 结束通话，清理呼叫关系
                    with self.call_relations_lock:
                        # 查找并删除相关呼叫关系
                        for target, caller in list(self.call_relations.items()):
                            if caller == room_id or target == room_id:
                                del self.call_relations[target]
                                print(f"Call ended: {caller} <-> {target}")
                                break
                    client_sock.sendall("ENDED".encode())
                
                elif data == "HEARTBEAT":
                    # 心跳包，保持连接
                    client_sock.sendall("ALIVE".encode())
                
                else:
                    client_sock.sendall(f"UNKNOWN:{data}".encode())
                    
            except socket.timeout:
                continue
            except Exception as e:
                print(f"Client {room_id} error: {e}")
                break
        
        # 客户端断开，清理
        self.set_online(room_id, False)
        with self.clients_lock:
            if client_ip in self.clients:
                del self.clients[client_ip]
        
        # 清理呼叫关系
        with self.call_relations_lock:
            for target, caller in list(self.call_relations.items()):
                if caller == room_id or target == room_id:
                    del self.call_relations[target]
                    break
        
        client_sock.close()
        print(f"Client {room_id} connection closed")

    def start(self):
        """启动服务器"""
        signal.signal(signal.SIGINT, self.handle_signal)
        self.is_run = True
        
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as self.server_sock:
            self.server_sock.bind((self.host, self.port))
            self.server_sock.listen(self.executor._max_workers)
            self.server_sock.settimeout(1.0)
            
            print(f"Server started: {self.host}:{self.port}")
            print(f"Max connections: {self.executor._max_workers}")
            print("Waiting for connections...")
            
            try:
                while self.is_run:
                    try:
                        client_sock, client_address = self.server_sock.accept()
                    except socket.timeout:
                        if not self.is_run:
                            break
                        continue
                    except OSError:
                        break
                    
                    self.executor.submit(self.handle_client, client_sock, client_address)
                    
            except Exception as e:
                print(f"Server error: {e}")
            finally:
                self.is_run = False
                print("Shutting down...")
                self.executor.shutdown(wait=True)
                
                # 清理数据库状态
                with self.db_lock:
                    db.update("UPDATE user SET online = FALSE")
                
                db.close()
                print("Server closed")


if __name__ == "__main__":
    server = SocketServer()
    server.start()
