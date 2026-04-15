import pymysql
import dotenv
import os


# 读取.env文件中的环境变量
dotenv.load_dotenv()

class DbUtils:
    # 初始化
    def __init__(self, host, user, password, database, port=3306, charset='utf8mb4'):
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.port = port
        self.charset = charset

        self.conn = None
        self.cursor = None

    # 连接数据库
    def connect(self):
        try:
            self.conn = pymysql.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database,
                port=self.port,
                charset=self.charset
            )
            print('Connect to database successfully.')
            self.cursor = self.conn.cursor()
            print('Create cursor successfully.')

        except Exception as e:
            print('Connect to database failed:', e)

    # 关闭数据库连接
    def close(self):
        if self.conn:
            self.conn.close()
            print('Close database connection successfully.')

    # 查询数据
    def query(self, sql, args=None):
        try:
            self.cursor.execute(sql, args)
            result = self.cursor.fetchall()
            return result
        except Exception as e:
            print('Query data failed:', e)
            return None


    # 插入数据
    def insert(self, sql, args=None):
        try:
            result = self.cursor.execute(sql, args)
            self.conn.commit()
            return result
        except Exception as e:
            print('Insert data failed:',e)
            return None

    # 更新数据
    def update(self, sql, args=None):  
        try:
            result = self.cursor.execute(sql, args)
            self.conn.commit()
            return result
        except Exception as e:
            print('Update data failed:', e)
            return None

    # 删除数据
    def delete(self, sql, args=None):
        try:
            result = self.cursor.execute(sql, args)
            self.conn.commit()
            return result
        except Exception as e:
            print('Delete data failed:', e)
            return None

db=DbUtils(
    host=os.getenv('DB_HOST'),
    user=os.getenv('DB_USER_NAME'),
    password=os.getenv('DB_PASSWORD'),
    database=os.getenv('DB_NAME'),
)    

if __name__ == '__main__':
    db.connect()

    # 查询测试
    result = db.query('SELECT * FROM user')
    print(result)

    # 插入测试
    # insert_result = db.insert('INSERT INTO user (id, ip) VALUES (%s, %s)', (1105, '192.168.20.113'))
    # print(insert_result)

    # 更新测试
    # updata_result = db.update('UPDATE user SET ip=%s WHERE id=%s', ('192.168.20.114', 1105))
    # print(updata_result)

    # 删除测试
    # delete_result = db.delete('DELETE FROM user WHERE id=%s', 1105)
    # print(delete_result)

    db.close()