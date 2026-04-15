import socket

# 使用数据库 
from DbUtils import db

# 使用线程池
import threading
from concurrent.futures import ThreadPoolExecutor
# 引入信号处理模块
import signal  

from typing import Tuple


class SocketUtils:
    def __init__(self,max_workers=10):
        # 创建线程池
        self.executor = ThreadPoolExecutor(max_workers=max_workers,thread_name_prefix="socket")
        # 创建数据库访问锁
        self.db_lock=threading.Lock()
        self.is_run = False
        self.host = "0.0.0.0"
        self.port=  9090
        self.server_sock = None  # 保存服务器套接字引用，用于信号处理
        db.connect()

    # 信号处理函数：捕获Ctrl+C（SIGINT)->解决ctrl+c无法退出问题
    def handle_signal(self, signum, frame):
        print("\nReceived the Ctrl+C signal and is forcibly exiting...")
        self.is_run = False  # 设置退出标志
        # 主动关闭服务器套接字，唤醒阻塞的accept()
        if self.server_sock:
            try:
                self.server_sock.close()
            except:
                pass

    # 定义工作函数(将客户端信息写入数据库，根据大门请求的房门号服务器给客户端发送对应的ip地址)
    def run(self,client_sock:socket.socket,client_address:Tuple[str,int]):
        print(f"{threading.current_thread().name} connection from:{client_address},connection socket:{client_sock}")
        
        # 设置recv超时（1秒），避免永久阻塞
        client_sock.settimeout(1.0)
        
        while self.is_run:
            try:
                data = client_sock.recv(1024).decode()
                
                # 当客户端主动调用 socket.close() 关闭连接后,会给服务端发送空数据
                if not data:  
                    print(f"client-{client_address} actively closes the connection")
                    break  # 跳出循环，关闭套接字
                
                if data.startswith("id:"):
                    # 给客户端发送录入结果
                    client_sock.sendall(self.record(data,client_address).encode())
                    print(f'{client_address} record success:{data[3:]}')
                elif data.startswith("id#"):
                    client_sock.sendall(self.get(data).encode())
                    print(f'{client_address} get success:{data[3:]}')
                else:
                    # 格式不符合要求，向客户端发送错误信息
                    message = f"data error:{data}"
                    client_sock.sendall(message.encode()) 
                    print(message)
            
            except socket.timeout:
                # 超时后不退出，继续循环检查self.is_run
                continue  
                  
            except Exception as e:
                print(f"socket quit:{e}")
                break
            
        client_sock.close()
        print(f"{threading.current_thread().name} connection closed!!!")
            
    # 启动服务器
    def start(self):
        # 注册信号处理函数：捕获Ctrl+C（SIGINT）
        signal.signal(signal.SIGINT, self.handle_signal)
        self.is_run = True
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as self.server_sock:
            # 绑定端口
            # 指定 0.0.0.0，表示该服务会监听本机所有可用的网络接口
            self.server_sock.bind((self.host, self.port))
            # 监听连接，监听连接数与线程池大小一致
            self.server_sock.listen(self.executor._max_workers)
            # 设置accept超时（1秒），避免永久阻塞
            self.server_sock.settimeout(1.0)
            # 打印服务器信息
            print(f'sever info:{self.host}:{self.port}')
            print(f"listen num:{self.executor._max_workers}")
            print('waiting for connection...')
            
            try:
                while self.is_run:
                    try:
                        # 超时会抛出socket.timeout，不影响循环
                        client_sock, client_address = self.server_sock.accept()
                    except socket.timeout:
                        if not self.is_run:
                            break
                        continue  # 超时后继续循环，检查self.is_run
                    except OSError:
                        # 服务器套接字被主动关闭时会触发OSError，直接退出循环
                        break
                    self.executor.submit(self.run, client_sock, client_address)
                    
            except Exception as e:
                print(f"server error:{e}")
            finally:
                self.is_run = False
                print("Start clearing resources...")
                self.executor.shutdown(wait=True)
                with self.db_lock:
                    try:
                        db.delete("delete from user")
                    except Exception as e:
                        print(f"Failed to clear the database: {e}")
                db.close()
                print("server closed completely")

    """ 
        录入数据库:
        客户端需要发送一次数据，格式为：--->id:房门号
        
        param:
            data: 客户端发送的数据
            client_address: 客户端地址
    """
    def record(self,data:str,client_address:Tuple[str,int]):
        # 添加锁防止多线程同时操作数据库
        with self.db_lock:
            # 写入数据库
            if db.insert(
                "insert into user(id,ip) values(%s,%s)",
                (data[3:], f'{client_address[0]}')
            ):
                # 插入成功
                return "record database success"
            # 插入失败
            return "record database failed"
            
           
    """ 
        获取房间号IP地址:
        大门客户端需要发送一次数据，格式为：---> id#请求房门号
        
        param:(此时发送请求的客户端一般是大门)
            data: 客户端发送的数据
    """ 
    def get(self,data:str):
        # 添加锁防止多线程同时操作数据库
        with self.db_lock:
            result = db.query(
                "select ip from user where id=%s",
                (data[3:],)
            )
            # 查询到的结果不为空，交换ip地址
            if result:
                # 服务器给客户端（大门）指定房门的ip地址和端口号
                 return f'{result[0][0]}'
            # 查询不到结果
            return "get failed"

if __name__ == "__main__":
    socketUtils = SocketUtils()
    socketUtils.start()
