#!/usr/bin/env python3
import sys
sys.path.insert(0, 'd:/Desktop/dj/SERVER/utils')

from DbUtils import db

try:
    db.connect()
    
    # 创建数据库
    db.cursor.execute("CREATE DATABASE IF NOT EXISTS RK3566 CHARACTER SET utf8")
    print("Database RK3566 created or exists")
    
    # 使用数据库
    db.cursor.execute("USE RK3566")
    
    # 创建表
    db.cursor.execute("""
        CREATE TABLE IF NOT EXISTS user (
            id VARCHAR(20) PRIMARY KEY,
            ip VARCHAR(20)
        )
    """)
    print("Table 'user' created or exists")
    
    # 验证
    db.cursor.execute("SHOW TABLES")
    tables = db.cursor.fetchall()
    print(f"Tables: {tables}")
    
    db.close()
    print("Database setup completed!")
    
except Exception as e:
    print(f"Error: {e}")
