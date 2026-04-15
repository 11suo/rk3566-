#!/usr/bin/env python3
import sys
sys.path.insert(0, 'd:/Desktop/dj/SERVER/utils')

from DbUtils import db

try:
    db.connect()
    db.cursor.execute("USE RK3566")
    
    # 查询所有数据
    result = db.query("SELECT * FROM user")
    
    print("=" * 50)
    print("数据库: RK3566")
    print("表: user")
    print("=" * 50)
    print(f"{'房间号':<10} {'IP地址':<20} {'在线状态':<10}")
    print("-" * 50)
    
    if result:
        for row in result:
            room_id, ip, online = row
            status = "在线" if online else "离线"
            print(f"{room_id:<10} {ip:<20} {status:<10}")
        print("-" * 50)
        print(f"总计: {len(result)} 条记录")
    else:
        print("数据库为空")
    
    db.close()
    
except Exception as e:
    print(f"错误: {e}")
