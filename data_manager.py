import os
import sqlite3
import socket
import re
import subprocess
from drop_rate_database import DropRateDatabase

class GameDataManager:
    def __init__(self, server_root_dir, port):
        self.server_root_dir = server_root_dir
        self.port = port
        self.config_file = os.path.join(self.server_root_dir, "Config.ini")
        self.server_name = self.get_server_name()
        self.db_path = os.path.join(self.server_root_dir, "Mir200", "M2Data", "dyzSearch.DB")
        self.mon_items_dir = os.path.join(self.server_root_dir, "Mir200", "Envir", "MonItems")
        self.mon_gen_file = os.path.join(self.server_root_dir, "Mir200", "Envir", "MonGen.txt")
        self.map_info_file = os.path.join(self.server_root_dir, "Mir200", "Envir", "MapInfo.txt")
        # 检测当前程序目录下的sqlite3.dll
        self.sqlite_dll = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sqlite3.dll")
        self.map_aliases = {}  # 存储地图名到别称的映射
        
        # 初始化新的爆率数据库
        self.drop_rate_db = DropRateDatabase(server_root_dir)
    
    def _safe_int_conversion(self, value):
        """安全地将值转换为整数，处理大数值"""
        try:
            # 尝试转换为整数
            int_value = int(value)
            # 检查是否超出SQLite INTEGER范围 (-2^63 到 2^63-1)
            if int_value < -9223372036854775808 or int_value > 9223372036854775807:
                # 如果超出范围，返回字符串形式
                return str(int_value)
            return int_value
        except (ValueError, TypeError):
            # 如果无法转换为整数，返回字符串
            return str(value)
    
    def get_local_ip(self):
        """获取本机IP地址"""
        try:
            # 创建一个UDP套接字
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            # 连接到一个外部地址（不需要真实连接）
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except:
            return "127.0.0.1"
    
    def get_public_ip(self):
        """获取外网IP地址"""
        try:
            import requests
            response = requests.get('https://api.ipify.org', timeout=5)
            if response.status_code == 200:
                return response.text.strip()
        except:
            pass
        
        try:
            import requests
            response = requests.get('https://httpbin.org/ip', timeout=5)
            if response.status_code == 200:
                data = response.json()
                return data.get('origin', '').split(',')[0].strip()
        except:
            pass
        
        return "你的外网IP"
    
    def kill_port_process(self, port):
        """强制关闭指定端口的进程"""
        try:
            # 使用netstat查找占用端口的进程
            result = subprocess.run(
                ['netstat', '-ano'], 
                capture_output=True, 
                text=True, 
                shell=True
            )
            
            if result.returncode == 0:
                lines = result.stdout.split('\n')
                for line in lines:
                    if f':{port} ' in line and 'LISTENING' in line:
                        # 提取PID
                        parts = line.strip().split()
                        if len(parts) >= 5:
                            pid = parts[-1]
                            try:
                                # 终止进程
                                subprocess.run(['taskkill', '/PID', pid, '/F'], 
                                            capture_output=True, shell=True)
                                return True
                            except:
                                pass
            return False
        except Exception as e:
            return False
    
    def get_server_name(self):
        """从Config.ini文件读取服务端名字"""
        if not os.path.exists(self.config_file):
            return "DefaultServer"
        
        try:
            with open(self.config_file, 'r', encoding='gbk') as f:
                content = f.read()
        except UnicodeDecodeError:
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    content = f.read()
            except:
                return "DefaultServer"
        
        # 查找GameName
        match = re.search(r'GameName=([^\r\n]+)', content)
        if match:
            server_name = match.group(1).strip()
            # 清理服务端名称，移除或替换不安全的字符
            # 移除或替换SQL表名中不允许的字符
            # 替换连字符、空格和其他特殊字符为下划线
            server_name = re.sub(r'[^\w\u4e00-\u9fff]', '_', server_name)
            # 移除连续的下划线
            server_name = re.sub(r'_+', '_', server_name)
            # 移除开头和结尾的下划线
            server_name = server_name.strip('_')
            # 如果清理后为空，使用默认名称
            if not server_name:
                server_name = "DefaultServer"
            return server_name
        else:
            return "DefaultServer"
        
    def check_port_availability(self):
        """检查端口是否被占用"""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('localhost', self.port))
                s.close()
                return True
        except OSError:
            return False
    
    def check_required_files(self):
        """检查必需的文件和目录"""
        # 检查Config.ini文件
        if not os.path.exists(self.config_file):
            return False, f"错误: {self.config_file} 文件不存在"
        
        # 检查Envir/MonItems目录
        if not os.path.exists(self.mon_items_dir):
            return False, f"错误: {self.mon_items_dir} 目录不存在"
        
        # 检查MonGen.txt文件
        if not os.path.exists(self.mon_gen_file):
            return False, f"错误: {self.mon_gen_file} 文件不存在"
        
        # 检查MapInfo.txt文件
        if not os.path.exists(self.map_info_file):
            return False, f"错误: {self.map_info_file} 文件不存在"
        
        # 检查sqlite3.dll
        if not os.path.exists(self.sqlite_dll):
            return False, f"错误: {self.sqlite_dll} 文件不存在"
        
        return True, "所有文件检查通过"
    
    def create_database(self):
        """创建数据库和表"""
        # 确保M2Data目录存在
        m2data_dir = os.path.dirname(self.db_path)
        os.makedirs(m2data_dir, exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 使用服务端名字作为表名前缀
        map_table = f"{self.server_name}_Map"
        monitems_table = f"{self.server_name}_MonItems"
        item_table = f"{self.server_name}_Item"
        
        # 检查Map表是否存在
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='{}'".format(map_table))
        table_exists = cursor.fetchone() is not None
        
        if not table_exists:
            # 创建新表 - 使用TEXT类型存储大整数
            cursor.execute('''
                CREATE TABLE {} (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    map_name TEXT NOT NULL,
                    map_alias TEXT,
                    x TEXT NOT NULL,
                    y TEXT NOT NULL,
                    monster_name TEXT NOT NULL,
                    range_val TEXT NOT NULL,
                    count TEXT NOT NULL,
                    refresh_time TEXT NOT NULL,
                    country TEXT,
                    color TEXT
                )
            '''.format(map_table))
        else:
            # 检查map_alias列是否存在
            cursor.execute("PRAGMA table_info({})".format(map_table))
            columns = [column[1] for column in cursor.fetchall()]
            if 'map_alias' not in columns:
                # 添加map_alias列
                cursor.execute("ALTER TABLE {} ADD COLUMN map_alias TEXT".format(map_table))
            
            # 检查并修改数值字段为TEXT类型
            for column in ['x', 'y', 'range_val', 'count', 'refresh_time']:
                if column in columns:
                    # 检查字段类型
                    cursor.execute("PRAGMA table_info({})".format(map_table))
                    column_info = cursor.fetchall()
                    for col_info in column_info:
                        if col_info[1] == column and col_info[2] == 'INTEGER':
                            # 将INTEGER字段改为TEXT
                            cursor.execute("ALTER TABLE {} RENAME TO {}_temp".format(map_table, map_table))
                            cursor.execute('''
                                CREATE TABLE {} (
                                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                                    map_name TEXT NOT NULL,
                                    map_alias TEXT,
                                    x TEXT NOT NULL,
                                    y TEXT NOT NULL,
                                    monster_name TEXT NOT NULL,
                                    range_val TEXT NOT NULL,
                                    count TEXT NOT NULL,
                                    refresh_time TEXT NOT NULL,
                                    country TEXT,
                                    color TEXT
                                )
                            '''.format(map_table))
                            cursor.execute("INSERT INTO {} SELECT * FROM {}_temp".format(map_table, map_table))
                            cursor.execute("DROP TABLE {}_temp".format(map_table))
                            break
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS {} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                monster_name TEXT NOT NULL,
                item_name TEXT NOT NULL,
                probability TEXT NOT NULL,
                rate_numerator TEXT NOT NULL,
                rate_denominator TEXT NOT NULL
            )
        '''.format(monitems_table))
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS {} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT NOT NULL UNIQUE
            )
        '''.format(item_table))
        
        # 保存表名到实例变量
        self.map_table = map_table
        self.monitems_table = monitems_table
        self.item_table = item_table
        
        conn.commit()
        conn.close()
        return "数据库创建成功"
    
    def parse_map_info(self):
        """解析MapInfo.txt文件，获取地图名和别称的对应关系"""
        self.map_aliases = {}
        
        try:
            with open(self.map_info_file, 'r', encoding='gbk') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith(';') or not line.startswith('['):
                        continue
                    
                    # 找到第一个]的位置
                    end_bracket = line.find(']')
                    if end_bracket == -1:
                        continue
                    
                    # 提取[ ]中的内容
                    bracket_content = line[1:end_bracket]
                    
                    # 按制表符或空格分割
                    parts = re.split(r'\s+', bracket_content)
                    if len(parts) >= 2:
                        map_name = parts[0]
                        map_alias = parts[1]
                        
                        # 如果地图名包含|，取|前面的部分
                        if '|' in map_name:
                            map_name = map_name.split('|')[0]
                        
                        self.map_aliases[map_name] = map_alias
        
        except UnicodeDecodeError:
            try:
                with open(self.map_info_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith(';') or not line.startswith('['):
                            continue
                        
                        # 找到第一个]的位置
                        end_bracket = line.find(']')
                        if end_bracket == -1:
                            continue
                        
                        # 提取[ ]中的内容
                        bracket_content = line[1:end_bracket]
                        
                        # 按制表符或空格分割
                        parts = re.split(r'\s+', bracket_content)
                        if len(parts) >= 2:
                            map_name = parts[0]
                            map_alias = parts[1]
                            
                            # 如果地图名包含|，取|前面的部分
                            if '|' in map_name:
                                map_name = map_name.split('|')[0]
                            
                            self.map_aliases[map_name] = map_alias
            except:
                return f"错误: 无法读取文件 {self.map_info_file}"
        
        return f"共解析到 {len(self.map_aliases)} 个地图映射"
    
    def parse_monster_items(self):
        """解析怪物爆出物品数据 - 使用新的爆率解析系统"""
        # 使用新的爆率数据库系统
        self.drop_rate_db.create_database()
        result = self.drop_rate_db.parse_all_monster_drops()
        return f"怪物物品数据解析完成 - {result}"
    
    def _parse_monster_file_content(self, conn, cursor, monster_name, content):
        """解析怪物文件内容 - 已废弃，使用新的爆率解析系统"""
        pass
    
    def _parse_call_block(self, conn, cursor, monster_name, lines, start_index):
        """解析#CALL块 - 已废弃，使用新的爆率解析系统"""
        return start_index + 1
    
    def _parse_external_drop_file(self, conn, cursor, monster_name, file_path, tag_name):
        """解析外部爆率文件 - 已废弃，使用新的爆率解析系统"""
        pass
    
    def _parse_child_block(self, conn, cursor, monster_name, lines, start_index):
        """解析#CHILD块 - 已废弃，使用新的爆率解析系统"""
        return start_index + 1
    
    def parse_monster_generation(self):
        """解析怪物刷新数据"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 清空现有数据
        cursor.execute("DELETE FROM {}".format(self.map_table))
        
        # 更新现有记录的map_alias字段
        cursor.execute("UPDATE {} SET map_alias = map_name WHERE map_alias IS NULL".format(self.map_table))
        
        processed_lines = 0
        try:
            with open(self.mon_gen_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith(';'):
                        continue
                    
                    # 解析格式: "FOX02  	277	205	红狐狸          	400	300	15"
                    parts = re.split(r'\s+', line)
                    if len(parts) >= 7:
                        try:
                            map_name = parts[0]
                            # 使用安全的整数转换
                            x = self._safe_int_conversion(parts[1])
                            y = self._safe_int_conversion(parts[2])
                            monster_name = parts[3]
                            range_val = self._safe_int_conversion(parts[4])
                            count = self._safe_int_conversion(parts[5])
                            refresh_time = self._safe_int_conversion(parts[6])
                            country = parts[7] if len(parts) > 7 else ""
                            color = parts[8] if len(parts) > 8 else ""
                            
                            # 获取地图别称
                            map_alias = self.map_aliases.get(map_name, map_name)
                            
                            cursor.execute('''
                                INSERT INTO {} (map_name, map_alias, x, y, monster_name, range_val, count, refresh_time, country, color)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            '''.format(self.map_table), (map_name, map_alias, x, y, monster_name, range_val, count, refresh_time, country, color))
                            
                            processed_lines += 1
                            
                        except (ValueError, IndexError):
                            continue
        
        except UnicodeDecodeError:
            try:
                with open(self.mon_gen_file, 'r', encoding='gbk') as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith(';'):
                            continue
                        
                        # 解析格式: "FOX02  	277	205	红狐狸          	400	300	15"
                        parts = re.split(r'\s+', line)
                        if len(parts) >= 7:
                            try:
                                map_name = parts[0]
                                # 使用安全的整数转换
                                x = self._safe_int_conversion(parts[1])
                                y = self._safe_int_conversion(parts[2])
                                monster_name = parts[3]
                                range_val = self._safe_int_conversion(parts[4])
                                count = self._safe_int_conversion(parts[5])
                                refresh_time = self._safe_int_conversion(parts[6])
                                country = parts[7] if len(parts) > 7 else ""
                                color = parts[8] if len(parts) > 8 else ""
                                
                                # 获取地图别称
                                map_alias = self.map_aliases.get(map_name, map_name)
                                
                                cursor.execute('''
                                    INSERT INTO {} (map_name, map_alias, x, y, monster_name, range_val, count, refresh_time, country, color)
                                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                '''.format(self.map_table), (map_name, map_alias, x, y, monster_name, range_val, count, refresh_time, country, color))
                                
                                processed_lines += 1
                                
                            except (ValueError, IndexError):
                                continue
            except:
                return "错误: 无法读取MonGen.txt文件"
        
        conn.commit()
        conn.close()
        return f"怪物刷新数据解析完成，处理了 {processed_lines} 条记录"
    
    def initialize_data(self):
        """初始化所有数据"""
        result, message = self.check_required_files()
        if not result:
            return False, message
        
        try:
            db_result = self.create_database()
            map_result = self.parse_map_info()
            items_result = self.parse_monster_items()
            gen_result = self.parse_monster_generation()
            
            return True, f"{db_result}\n{map_result}\n{items_result}\n{gen_result}"
        except Exception as e:
            return False, f"数据初始化失败: {str(e)}" 