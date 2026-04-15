#!/usr/bin/env python3
import sys
sys.path.insert(0, 'd:/Desktop/dj/SERVER/utils')

from DbUtils import db

try:
    db.connect()
    
    # 使用数据库
    db.cursor.execute("USE RK3566")
    
    # 删除旧表，创建新表（添加online字段）
    db.cursor.execute("DROP TABLE IF EXISTS user")
    db.cursor.execute("""
        CREATE TABLE user (
            id VARCHAR(20) PRIMARY KEY,
            ip VARCHAR(20) UNIQUE,
            online BOOLEAN DEFAULT FALSE
        )
    """)
    print("Table 'user' recreated with online field")
    
    # 验证表结构
    db.cursor.execute("DESCRIBE user")
    columns = db.cursor.fetchall()
    print(f"Table structure: {columns}")
    
    db.close()
    print("Database update completed!")
    
except Exception as e:
    print(f"Error: {e}")
