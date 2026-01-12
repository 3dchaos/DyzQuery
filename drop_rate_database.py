#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
爆率数据库管理器
支持复杂的爆率计算和存储
"""

import os
import sqlite3
from typing import List, Dict, Optional
from drop_rate_parser import DropRateParser


class DropRateDatabase:
    """
    爆率数据库管理器
    """
    
    def __init__(self, server_root_dir: str):
        self.server_root_dir = server_root_dir
        self.db_path = os.path.join(server_root_dir, "Mir200", "M2Data", "dyzSearch.DB")
        self.drop_rate_parser = DropRateParser(server_root_dir)
        
        # 确保数据库目录存在
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
    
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
    
    def create_database(self):
        """创建爆率数据库表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 创建怪物爆率表 - 使用TEXT类型存储大整数
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS monster_drop_rates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                monster_name TEXT NOT NULL,
                item_name TEXT NOT NULL,
                rate_numerator TEXT NOT NULL,
                rate_denominator TEXT NOT NULL,
                rate_string TEXT NOT NULL,
                drop_count INTEGER DEFAULT 1,
                drop_type TEXT DEFAULT 'normal',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(monster_name, item_name, rate_string)
            )
        ''')
        
        # 创建物品信息表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建爆率统计表 - 使用TEXT类型存储大整数
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS drop_rate_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                monster_name TEXT NOT NULL,
                item_name TEXT NOT NULL,
                total_rate_numerator TEXT NOT NULL,
                total_rate_denominator TEXT NOT NULL,
                total_rate_string TEXT NOT NULL,
                rate_breakdown TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(monster_name, item_name)
            )
        ''')
        
        conn.commit()
        conn.close()
        return "爆率数据库创建成功"
    
    def parse_all_monster_drops(self):
        """解析所有怪物的爆率文件"""
        mon_items_dir = os.path.join(self.server_root_dir, "Mir200", "Envir", "MonItems")
        
        if not os.path.exists(mon_items_dir):
            return "错误: MonItems目录不存在"
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 清空现有数据
        cursor.execute("DELETE FROM monster_drop_rates")
        cursor.execute("DELETE FROM items")
        cursor.execute("DELETE FROM drop_rate_stats")
        
        processed_files = 0
        total_items = 0
        
        for filename in os.listdir(mon_items_dir):
            if filename.endswith('.txt'):
                monster_name = filename[:-4]  # 去掉.txt后缀
                
                # 解析怪物爆率
                raw_rates = self.drop_rate_parser.parse_monster_drop_file(monster_name)
                
                # 存储爆率数据
                items_count = self._store_monster_drops(cursor, monster_name, raw_rates)
                total_items += items_count
                processed_files += 1
        
        # 计算合并后的爆率统计
        self._calculate_combined_rates(cursor)
        
        conn.commit()
        conn.close()
        
        return f"爆率数据解析完成，处理了 {processed_files} 个怪物文件，共 {total_items} 个物品爆率"
    
    def _store_monster_drops(self, cursor, monster_name: str, raw_rates: Dict) -> int:
        """存储怪物的爆率数据"""
        total_items = 0
        
        # 存储普通格式的爆率
        for item in raw_rates.get('normal', []):
            self._store_drop_rate(cursor, monster_name, item, 'normal')
            total_items += 1
        
        # 存储Child格式的爆率（已经是最终计算后的爆率）
        for item in raw_rates.get('child', []):
            self._store_drop_rate(cursor, monster_name, item, 'child')
            total_items += 1
        
        # 存储Call格式的爆率（已经是最终计算后的爆率）
        for item in raw_rates.get('call', []):
            self._store_drop_rate(cursor, monster_name, item, 'call')
            total_items += 1
        
        return total_items
    
    def _store_drop_rate(self, cursor, monster_name: str, item: Dict, drop_type: str):
        """存储单个爆率条目"""
        rate = item['rate']
        item_name = item['item']
        count = item.get('count', 1)
        
        # 解析概率
        if '/' in rate:
            numerator_str, denominator_str = rate.split('/')
            # 使用安全的整数转换
            numerator = self._safe_int_conversion(numerator_str)
            denominator = self._safe_int_conversion(denominator_str)
        else:
            return
        
        # 插入爆率记录
        cursor.execute('''
            INSERT OR REPLACE INTO monster_drop_rates 
            (monster_name, item_name, rate_numerator, rate_denominator, rate_string, drop_count, drop_type)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (monster_name, item_name, str(numerator), str(denominator), rate, count, drop_type))
        
        # 插入物品记录
        cursor.execute('''
            INSERT OR IGNORE INTO items (item_name)
            VALUES (?)
        ''', (item_name,))
    
    def _calculate_combined_rates(self, cursor):
        """计算并存储合并后的爆率统计"""
        # 获取所有怪物的爆率数据
        cursor.execute('''
            SELECT monster_name, item_name, rate_numerator, rate_denominator, drop_type
            FROM monster_drop_rates
            ORDER BY monster_name, item_name
        ''')
        
        # 按怪物和物品分组
        monster_items = {}
        for row in cursor.fetchall():
            monster_name, item_name, numerator, denominator, drop_type = row
            
            if monster_name not in monster_items:
                monster_items[monster_name] = {}
            
            if item_name not in monster_items[monster_name]:
                monster_items[monster_name][item_name] = []
            
            monster_items[monster_name][item_name].append({
                'rate': f"{numerator}/{denominator}",
                'drop_type': drop_type,
                'count': 1
            })
        
        # 计算每个物品的合并爆率
        for monster_name, items in monster_items.items():
            for item_name, rates in items.items():
                # 按爆率分组
                rate_groups = {}
                for rate_info in rates:
                    rate = rate_info['rate']
                    drop_type = rate_info['drop_type']
                    
                    if rate not in rate_groups:
                        rate_groups[rate] = []
                    rate_groups[rate].append(drop_type)
                
                # 生成爆率明细
                rate_breakdown = []
                for rate, drop_types in rate_groups.items():
                    # 对于Child和Call格式，只显示最终爆率，不显示原始子级爆率
                    if len(drop_types) == 1 and drop_types[0] in ['child', 'call']:
                        rate_breakdown.append(rate)
                    else:
                        # 对于普通格式或多个来源，显示次数
                        count = len(drop_types)
                        if count == 1:
                            rate_breakdown.append(rate)
                        else:
                            rate_breakdown.append(f"{rate}（{count}次）")
                
                rate_breakdown_str = ', '.join(rate_breakdown)
                
                # 计算总爆率（简化处理，取第一个爆率作为代表）
                first_rate = rates[0]['rate']
                total_numerator, total_denominator = first_rate.split('/')
                
                # 插入统计记录
                cursor.execute('''
                    INSERT OR REPLACE INTO drop_rate_stats 
                    (monster_name, item_name, total_rate_numerator, total_rate_denominator, total_rate_string, rate_breakdown)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (monster_name, item_name, total_numerator, total_denominator, first_rate, rate_breakdown_str))
    
    def get_monster_drop_rates(self, monster_name: str) -> List[Dict]:
        """获取怪物的爆率信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT item_name, total_rate_string, rate_breakdown
            FROM drop_rate_stats
            WHERE monster_name = ?
            ORDER BY item_name
        ''', (monster_name,))
        
        results = []
        for row in cursor.fetchall():
            item_name, total_rate, rate_breakdown = row
            results.append({
                'item_name': item_name,
                'total_rate': total_rate,
                'rate_breakdown': rate_breakdown
            })
        
        conn.close()
        return results
    
    def get_item_drop_monsters(self, item_name: str) -> List[Dict]:
        """获取物品的掉落怪物信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT monster_name, total_rate_string, rate_breakdown
            FROM drop_rate_stats
            WHERE item_name = ?
            ORDER BY monster_name
        ''', (item_name,))
        
        results = []
        for row in cursor.fetchall():
            monster_name, total_rate, rate_breakdown = row
            results.append({
                'monster_name': monster_name,
                'total_rate': total_rate,
                'rate_breakdown': rate_breakdown
            })
        
        conn.close()
        return results
    
    def search_monsters(self, keyword: str) -> List[str]:
        """搜索怪物名称"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT DISTINCT monster_name
            FROM drop_rate_stats
            WHERE monster_name LIKE ?
            ORDER BY monster_name
        ''', (f'%{keyword}%',))
        
        results = [row[0] for row in cursor.fetchall()]
        conn.close()
        return results
    
    def search_items(self, keyword: str) -> List[str]:
        """搜索物品名称"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT DISTINCT item_name
            FROM drop_rate_stats
            WHERE item_name LIKE ?
            ORDER BY item_name
        ''', (f'%{keyword}%',))
        
        results = [row[0] for row in cursor.fetchall()]
        conn.close()
        return results
    
    def get_database_stats(self) -> Dict:
        """获取数据库统计信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 统计怪物数量
        cursor.execute("SELECT COUNT(DISTINCT monster_name) FROM drop_rate_stats")
        monster_count = cursor.fetchone()[0]
        
        # 统计物品数量
        cursor.execute("SELECT COUNT(DISTINCT item_name) FROM drop_rate_stats")
        item_count = cursor.fetchone()[0]
        
        # 统计爆率条目数量
        cursor.execute("SELECT COUNT(*) FROM monster_drop_rates")
        drop_rate_count = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            'monster_count': monster_count,
            'item_count': item_count,
            'drop_rate_count': drop_rate_count
        }


# 使用示例
if __name__ == "__main__":
    db = DropRateDatabase("测试服务端目录")
    
    # 创建数据库
    print(db.create_database())
    
    # 解析所有爆率
    print(db.parse_all_monster_drops()) 