#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
爆率计算过程打印工具
"""

import os
from txt_reader import TxtReader


class DropRateCalculator:
    def __init__(self, server_root_dir: str):
        self.server_root_dir = server_root_dir
        self.txt_reader = TxtReader()
        self.mon_items_dir = os.path.join(server_root_dir, "Mir200", "Envir", "MonItems")
        self.quest_diary_dir = os.path.join(server_root_dir, "Mir200", "Envir", "QuestDiary")
    
    def print_item_calculation_process(self, monster_name: str, target_item: str):
        """打印指定物品的爆率计算过程"""
        print(f"=== {monster_name} 的 {target_item} 爆率计算 ===")
        
        file_path = os.path.join(self.mon_items_dir, f"{monster_name}.txt")
        
        if not os.path.exists(file_path):
            print(f"❌ 爆率文件不存在: {file_path}")
            return
        
        content = self.txt_reader.read_file(file_path)
        if content is None:
            print(f"❌ 无法读取文件: {file_path}")
            return
        
        lines = content.split('\n')
        i = 0
        found_items = []
        
        while i < len(lines):
            line = lines[i].strip()
            
            if not line or line.startswith(';'):
                i += 1
                continue
            
            if line.upper().startswith('#CALL'):
                call_items = self._parse_call_block_with_details(lines, i, target_item)
                found_items.extend(call_items)
                i += 1
            elif line.upper().startswith('#CHILD'):
                child_items = self._parse_child_block_with_details(lines, i, target_item)
                found_items.extend(child_items)
                i += 1
            else:
                normal_item = self._parse_normal_line_with_details(line, target_item)
                if normal_item:
                    found_items.append(normal_item)
                i += 1
        
        print(f"\n📊 {target_item} 的最终爆率:")
        
        if not found_items:
            print(f"❌ 未找到 {target_item} 的爆率信息")
            return
        
        rate_groups = {}
        for item in found_items:
            rate = item['rate']
            source = item['source']
            if rate not in rate_groups:
                rate_groups[rate] = []
            rate_groups[rate].append(source)
        
        for rate, sources in rate_groups.items():
            print(f"  {rate}: {', '.join(sources)}")
    
    def _parse_normal_line_with_details(self, line: str, target_item: str):
        parts = self.txt_reader.split_line(line)
        if len(parts) < 2:
            return None
        
        rate_part = parts[0]
        item_name = ' '.join(parts[1:])
        
        if item_name.upper() == target_item.upper():
            print(f"  ✅ 普通格式: {rate_part} {item_name}")
            
            if '/' in rate_part:
                try:
                    numerator, denominator = map(int, rate_part.split('/'))
                    if numerator > 0 and denominator > 0:
                        return {
                            'rate': f"{numerator}/{denominator}",
                            'item': item_name,
                            'source': '普通格式'
                        }
                except ValueError:
                    pass
        
        return None
    
    def _parse_child_block_with_details(self, lines, start_index, target_item):
        child_line = lines[start_index].strip()
        child_parts = self.txt_reader.split_line(child_line)
        
        if len(child_parts) < 2:
            return []
        
        child_rate = child_parts[1]
        is_random = 'RANDOM' in child_line.upper()
        
        try:
            child_numerator, child_denominator = map(int, child_rate.split('/'))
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
        
        i = start_index + 1
        while i < len(lines) and not lines[i].strip().startswith('('):
            i += 1
        
        if i >= len(lines):
            return []
        
        items_in_block = []
        i += 1
        
        while i < len(lines):
            line = lines[i].strip()
            
            if line == ')':
                break
            elif line.startswith(';') or not line:
                i += 1
                continue
            else:
                parts = self.txt_reader.split_line(line)
                if len(parts) >= 2:
                    rate_part = parts[0]
                    item_name = ' '.join(parts[1:])
                    
                    if item_name.upper() == target_item.upper():
                        print(f"    ✅ CHILD格式: {rate_part} {item_name}")
                        
                        if '/' in rate_part:
                            try:
                                numerator, denominator = map(int, rate_part.split('/'))
                                
                                if is_random:
                                    combined_numerator = child_numerator
                                    combined_denominator = child_denominator * total_items
                                    print(f"      RANDOM模式: {combined_numerator}/{combined_denominator}")
                                else:
                                    combined_numerator = child_numerator * numerator
                                    combined_denominator = child_denominator * denominator
                                    print(f"      普通模式: {combined_numerator}/{combined_denominator}")
                                
                                items_in_block.append({
                                    'rate': f"{combined_numerator}/{combined_denominator}",
                                    'item': item_name,
                                    'source': f"CHILD{' RANDOM' if is_random else ''}模式"
                                })
                                
                            except ValueError:
                                pass
                    
                    items_in_block.append({'item': item_name, 'rate': rate_part})
            
            i += 1
        
        return [item for item in items_in_block if 'source' in item]
    
    def _parse_call_block_with_details(self, lines, start_index, target_item):
        call_line = lines[start_index].strip()
        
        if '[' in call_line and ']' in call_line:
            start_bracket = call_line.find('[')
            end_bracket = call_line.find(']')
            file_path_part = call_line[start_bracket + 1:end_bracket]
            
            tag_part = call_line[end_bracket + 1:].strip()
            if tag_part.startswith('@'):
                tag_name = tag_part[1:]
            else:
                tag_name = tag_part
            
            if file_path_part.startswith('\\\\'):
                relative_path = file_path_part[2:]
            else:
                relative_path = file_path_part
            
            full_path = os.path.join(self.quest_diary_dir, relative_path)
            
            return self._parse_external_drop_file_with_details(full_path, tag_name, target_item)
        
        return []
    
    def _parse_external_drop_file_with_details(self, file_path, tag_name, target_item):
        print(f"    📂 外部文件: {os.path.basename(file_path)}")
        
        content = self.txt_reader.read_file(file_path)
        if content is None:
            return []
        
        lines = content.split('\n')
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            if line == f"[@{tag_name}]" or line == f"[{tag_name}]":
                i += 1
                while i < len(lines) and not lines[i].strip().startswith('{'):
                    i += 1
                
                if i >= len(lines):
                    break
                
                i += 1
                result_items = []
                
                while i < len(lines):
                    line = lines[i].strip()
                    
                    if line == '}':
                        break
                    elif line.startswith(';') or not line:
                        i += 1
                        continue
                    elif line.upper().startswith('#CHILD'):
                        child_items = self._parse_child_block_with_details(lines, i, target_item)
                        result_items.extend(child_items)
                        i += 1
                    else:
                        normal_item = self._parse_normal_line_with_details(line, target_item)
                        if normal_item:
                            result_items.append(normal_item)
                        i += 1
                
                return result_items
            
            i += 1
        
        return []


if __name__ == "__main__":
    calculator = DropRateCalculator("测试服务端目录")
    calculator.print_item_calculation_process("雪域领主[狂化]", "龙牙") 