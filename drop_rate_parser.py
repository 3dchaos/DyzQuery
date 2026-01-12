#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
爆率文件解析器
支持四种爆率格式：
1. 普通格式：分子/分母 物品名
2. Child格式：#Child 分子/分母 [参数] (物品列表)
3. Child Random格式：#Child 分子/分母 Random [参数] (物品列表)
4. CALL格式：#CALL [文件路径] @标签名
"""

import os
import re
import math
from typing import List, Dict, Tuple, Optional
from txt_reader import TxtReader


class DropRateParser:
    """
    爆率文件解析器
    """
    
    def __init__(self, server_root_dir: str):
        self.server_root_dir = server_root_dir
        self.txt_reader = TxtReader()
        self.mon_items_dir = os.path.join(server_root_dir, "Mir200", "Envir", "MonItems")
        self.quest_diary_dir = os.path.join(server_root_dir, "Mir200", "Envir", "QuestDiary")
        
        # 缓存外部爆率文件，避免重复读取
        self.external_files_cache = {}
    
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
    
    def parse_monster_drop_file(self, monster_name: str) -> Dict[str, List[Dict]]:
        """
        解析怪物的爆率文件
        
        Args:
            monster_name: 怪物名称
            
        Returns:
            解析结果字典，格式为 {'normal': [...], 'child': [...], 'call': [...]}
        """
        file_path = os.path.join(self.mon_items_dir, f"{monster_name}.txt")
        
        if not os.path.exists(file_path):
            return {'normal': [], 'child': [], 'call': []}
        
        content = self.txt_reader.read_file(file_path)
        if content is None:
            return {'normal': [], 'child': [], 'call': []}
        
        lines = content.split('\n')
        i = 0
        
        normal_items = []
        child_items = []
        call_items = []
        
        while i < len(lines):
            line = lines[i].strip()
            
            if not line or line.startswith(';'):
                i += 1
                continue
            
            if line.upper().startswith('#CALL'):
                call_items.extend(self._parse_call_block(lines, i))
                i += 1
            elif line.upper().startswith('#CHILD'):
                child_items.extend(self._parse_child_block(lines, i))
                i += 1
            else:
                normal_item = self._parse_normal_line(line)
                if normal_item:
                    normal_items.append(normal_item)
                i += 1
        
        return {
            'normal': normal_items,
            'child': child_items,
            'call': call_items
        }
    
    def _parse_normal_line(self, line: str) -> Optional[Dict]:
        """
        解析普通格式的爆率行
        
        Args:
            line: 单行内容
            
        Returns:
            解析结果字典或None
        """
        parts = self.txt_reader.split_line(line)
        if len(parts) < 2:
            return None
        
        rate_part = parts[0]
        item_name = ' '.join(parts[1:])
        
        # 验证概率格式
        if '/' in rate_part:
            try:
                numerator_str, denominator_str = rate_part.split('/')
                # 使用安全的整数转换
                numerator = self._safe_int_conversion(numerator_str)
                denominator = self._safe_int_conversion(denominator_str)
                
                # 检查数值有效性
                if (isinstance(numerator, int) and numerator > 0 and 
                    isinstance(denominator, int) and denominator > 0):
                    return {
                        'rate': f"{numerator}/{denominator}",
                        'item': item_name,
                        'count': 1
                    }
                elif (isinstance(numerator, str) and numerator.isdigit() and 
                      isinstance(denominator, str) and denominator.isdigit()):
                    # 如果转换为字符串，检查是否为正数
                    if int(numerator) > 0 and int(denominator) > 0:
                        return {
                            'rate': f"{numerator}/{denominator}",
                            'item': item_name,
                            'count': 1
                        }
            except (ValueError, TypeError):
                pass
        
        return None
    
    def _parse_child_block(self, lines: List[str], start_index: int) -> List[Dict]:
        """
        解析#CHILD块
        
        Args:
            lines: 所有行
            start_index: 开始索引
            
        Returns:
            解析结果列表
        """
        child_line = lines[start_index].strip()
        child_parts = self.txt_reader.split_line(child_line)
        
        if len(child_parts) < 2:
            return []
        
        # 解析子爆率
        child_rate = child_parts[1]
        is_random = 'RANDOM' in child_line.upper()
        
        try:
            child_numerator_str, child_denominator_str = child_rate.split('/')
            # 使用安全的整数转换
            child_numerator = self._safe_int_conversion(child_numerator_str)
            child_denominator = self._safe_int_conversion(child_denominator_str)
            
            # 检查数值有效性
            if not (isinstance(child_numerator, (int, str)) and isinstance(child_denominator, (int, str))):
                return []
            
            # 如果转换为字符串，检查是否为有效数字
            if isinstance(child_numerator, str) and not child_numerator.isdigit():
                return []
            if isinstance(child_denominator, str) and not child_denominator.isdigit():
                return []
                
        except ValueError:
            return []
        
        # 先统计括号内的所有物品数量（用于RANDOM模式计算）
        total_items = 0
        temp_i = start_index + 1
        while temp_i < len(lines) and not lines[temp_i].strip().startswith('('):
            temp_i += 1
        if temp_i < len(lines):
            temp_i += 1  # 跳过开始括号
            while temp_i < len(lines):
                temp_line = lines[temp_i].strip()
                if temp_line == ')':
                    break
                elif temp_line.startswith(';') or not temp_line:
                    temp_i += 1
                    continue
                else:
                    temp_parts = self.txt_reader.split_line(temp_line)
                    if len(temp_parts) >= 2:
                        total_items += 1
                temp_i += 1
        
        # 查找开始括号
        i = start_index + 1
        while i < len(lines) and not lines[i].strip().startswith('('):
            i += 1
        
        if i >= len(lines):
            return []
        
        # 解析括号内的物品
        items_in_block = []
        i += 1  # 跳过开始括号
        
        while i < len(lines):
            line = lines[i].strip()
            
            if line == ')':  # 结束括号
                break
            elif line.startswith(';') or not line:  # 注释或空行
                i += 1
                continue
            else:
                # 解析物品行
                parts = self.txt_reader.split_line(line)
                if len(parts) >= 2:
                    rate_part = parts[0]
                    item_name = ' '.join(parts[1:])
                    
                    if '/' in rate_part:
                        try:
                            numerator_str, denominator_str = rate_part.split('/')
                            # 使用安全的整数转换
                            numerator = self._safe_int_conversion(numerator_str)
                            denominator = self._safe_int_conversion(denominator_str)
                            
                            # 检查数值有效性
                            if not (isinstance(numerator, (int, str)) and isinstance(denominator, (int, str))):
                                continue
                            
                            # 如果转换为字符串，检查是否为有效数字
                            if isinstance(numerator, str) and not numerator.isdigit():
                                continue
                            if isinstance(denominator, str) and not denominator.isdigit():
                                continue
                            
                            # 转换为整数进行计算
                            child_num = int(child_numerator) if isinstance(child_numerator, str) else child_numerator
                            child_den = int(child_denominator) if isinstance(child_denominator, str) else child_denominator
                            num = int(numerator) if isinstance(numerator, str) else numerator
                            den = int(denominator) if isinstance(denominator, str) else denominator
                            
                            if is_random:
                                # RANDOM模式：子爆率 * 1/物品数量
                                combined_numerator = child_num
                                combined_denominator = child_den * total_items
                            else:
                                # 普通模式：子爆率 * 物品爆率
                                combined_numerator = child_num * num
                                combined_denominator = child_den * den
                            
                            # 使用安全的整数转换处理结果
                            final_numerator = self._safe_int_conversion(combined_numerator)
                            final_denominator = self._safe_int_conversion(combined_denominator)
                            
                            items_in_block.append({
                                'rate': f"{final_numerator}/{final_denominator}",
                                'item': item_name,
                                'count': 1
                            })
                            
                        except (ValueError, TypeError):
                            pass
                i += 1
        
        return items_in_block
    
    def _parse_call_block(self, lines: List[str], start_index: int) -> List[Dict]:
        """
        解析#CALL块
        
        Args:
            lines: 所有行
            start_index: 开始索引
            
        Returns:
            解析结果列表
        """
        call_line = lines[start_index].strip()
        
        # 解析格式: #CALL [\\爆率系统\基础爆率.txt] @药水
        if '[' in call_line and ']' in call_line:
            # 提取文件路径
            start_bracket = call_line.find('[')
            end_bracket = call_line.find(']')
            file_path_part = call_line[start_bracket + 1:end_bracket]
            
            # 提取标签名
            tag_part = call_line[end_bracket + 1:].strip()
            if tag_part.startswith('@'):
                tag_name = tag_part[1:]  # 去掉@符号
            else:
                tag_name = tag_part
            
            # 构建完整文件路径
            if file_path_part.startswith('\\\\'):
                # 绝对路径格式，去掉开头的\\
                relative_path = file_path_part[2:]
            else:
                # 相对路径格式
                relative_path = file_path_part
            
            # 构建完整路径
            full_path = os.path.join(self.quest_diary_dir, relative_path)
            
            # 读取外部爆率文件
            return self._parse_external_drop_file(full_path, tag_name)
        
        return []
    
    def _parse_external_drop_file(self, file_path: str, tag_name: str) -> List[Dict]:
        """
        解析外部爆率文件
        
        Args:
            file_path: 外部文件路径
            tag_name: 标签名
            
        Returns:
            解析结果列表
        """
        # 检查缓存
        cache_key = f"{file_path}_{tag_name}"
        if cache_key in self.external_files_cache:
            return self.external_files_cache[cache_key]
        
        content = self.txt_reader.read_file(file_path)
        if content is None:
            return []
        
        lines = content.split('\n')
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            # 查找标签 [@药水] 或 [药水]
            if line == f"[@{tag_name}]" or line == f"[{tag_name}]":
                # 查找开始大括号
                i += 1
                while i < len(lines) and not lines[i].strip().startswith('{'):
                    i += 1
                
                if i >= len(lines):
                    break
                
                # 解析大括号内的内容
                i += 1  # 跳过开始大括号
                result_items = []
                
                while i < len(lines):
                    line = lines[i].strip()
                    
                    if line == '}':  # 结束大括号
                        break
                    elif line.startswith(';') or not line:  # 注释或空行
                        i += 1
                        continue
                    elif line.upper().startswith('#CHILD'):  # CHILD块
                        child_items = self._parse_child_block(lines, i)
                        result_items.extend(child_items)
                        i += 1
                    else:
                        # 解析普通物品行
                        normal_item = self._parse_normal_line(line)
                        if normal_item:
                            result_items.append(normal_item)
                        i += 1
                
                # 缓存结果
                self.external_files_cache[cache_key] = result_items
                return result_items
            
            i += 1
        
        return []
    
    def calculate_combined_rates(self, monster_name: str) -> Dict[str, List[Dict]]:
        """
        计算合并后的爆率
        
        Args:
            monster_name: 怪物名称
            
        Returns:
            合并后的爆率，格式为：
            {
                'item_name': [
                    {'rate': '1/10', 'count': 4},
                    {'rate': '1/100', 'count': 1}
                ]
            }
        """
        raw_rates = self.parse_monster_drop_file(monster_name)
        
        # 合并所有爆率
        all_items = []
        all_items.extend(raw_rates.get('normal', []))
        all_items.extend(raw_rates.get('child', []))
        all_items.extend(raw_rates.get('call', []))
        
        # 按物品名分组并合并相同爆率
        item_groups = {}
        
        for item in all_items:
            item_name = item['item']
            rate = item['rate']
            
            if item_name not in item_groups:
                item_groups[item_name] = {}
            
            if rate not in item_groups[item_name]:
                item_groups[item_name][rate] = 0
            
            item_groups[item_name][rate] += item['count']
        
        # 转换为最终格式
        result = {}
        for item_name, rates in item_groups.items():
            result[item_name] = [
                {'rate': rate, 'count': count}
                for rate, count in rates.items()
            ]
        
        return result
    
    def format_drop_rates(self, monster_name: str) -> str:
        """
        格式化爆率显示
        
        Args:
            monster_name: 怪物名称
            
        Returns:
            格式化的爆率字符串
        """
        combined_rates = self.calculate_combined_rates(monster_name)
        
        if not combined_rates:
            return f"{monster_name} 没有爆率数据"
        
        result_lines = [f"{monster_name} 爆率:"]
        
        for item_name, rates in sorted(combined_rates.items()):
            rate_strings = []
            for rate_info in rates:
                rate = rate_info['rate']
                count = rate_info['count']
                
                if count == 1:
                    rate_strings.append(rate)
                else:
                    rate_strings.append(f"{rate}（{count}次）")
            
            result_lines.append(f"  {item_name}: {', '.join(rate_strings)}")
        
        return '\n'.join(result_lines)


# 使用示例
if __name__ == "__main__":
    parser = DropRateParser("测试服务端目录")
    
    # 测试解析火蜥蜴的爆率
    monster_name = "火蜥蜴"
    formatted_rates = parser.format_drop_rates(monster_name)
    print(formatted_rates) 