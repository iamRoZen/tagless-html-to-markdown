import os
import re
from typing import List, Dict, Optional, Tuple

from ..utils.file_utils import read_file, write_file, ensure_directory_exists

def remove_yaml_frontmatter(content: str) -> str:
    """移除Markdown文件开头的YAML前置元数据"""
    if content.startswith('---'):
        # 查找第二个 --- 标记
        second_marker = content.find('---', 3)
        if second_marker != -1:
            return content[second_marker + 3:].strip()
    return content

def parse_markdown_hierarchy(content: str) -> List[Dict]:
    """
    解析Markdown文件的层次结构
    
    返回格式:
    [
        {
            'level': 1,
            'text': '主标题',
            'children': [
                {
                    'level': 2,
                    'text': '子标题1',
                    'children': [...]
                },
                ...
            ]
        },
        ...
    ]
    """
    # 按行分割内容
    lines = content.splitlines()
    
    # 解析所有标题行
    headers = []
    content_map = {}  # 存储每个标题下的内容
    
    current_header = None
    current_content = []
    
    for line in lines:
        # 检查是否是标题行
        header_match = re.match(r'^(#+)\s+(.+)$', line)
        
        if header_match:
            # 如果找到新标题，保存之前标题的内容
            if current_header is not None:
                content_map[current_header] = '\n'.join(current_content).strip()
                current_content = []
            
            level = len(header_match.group(1))
            text = header_match.group(2).strip()
            
            # 解析出标题中的特殊格式（如 |第四节|）
            text = re.sub(r'\|([^|]+)\|', r'\1', text)
            text = re.sub(r'I([^I]+)I', r'\1', text)
            
            # 移除标题中的编号和特殊字符
            text = re.sub(r'^[①②③④⑤⑥⑦⑧⑨⑩]+', '', text)
            text = re.sub(r'^（[一二三四五六七八九十]+）', '', text)
            text = re.sub(r'^[（(][0-9]+[)）]', '', text)
            text = text.strip()
            
            headers.append({
                'level': level,
                'text': text,
                'index': len(headers)
            })
            
            current_header = len(headers) - 1
        elif current_header is not None:
            current_content.append(line)
    
    # 保存最后一个标题的内容
    if current_header is not None:
        content_map[current_header] = '\n'.join(current_content).strip()
    
    # 构建层次结构
    result = []
    stack = [{'level': 0, 'children': result}]
    
    for header in headers:
        while header['level'] <= stack[-1]['level']:
            stack.pop()
        
        header_copy = header.copy()
        header_copy['children'] = []
        header_copy['content'] = content_map.get(header['index'], '')
        
        stack[-1]['children'].append(header_copy)
        stack.append(header_copy)
    
    return result

def get_list_items(content: str) -> List[str]:
    """从内容中提取列表项"""
    items = []
    
    # 查找所有列表项（使用-、*、数字等开头的行）
    lines = content.splitlines()
    for line in lines:
        # 移除空行
        if not line.strip():
            continue
        
        # 匹配列表项格式
        list_match = re.match(r'^[\s]*([*\-•]|\d+\.)\s+(.+)$', line)
        if list_match:
            items.append(list_match.group(2).strip())
        else:
            # 如果不是列表项，将整行视为一个项
            items.append(line.strip())
    
    return items

def find_next_level_children(node, max_depth=6):
    """查找下一级的子标题，如果没有直接下级，则查找更深层级的标题"""
    # 如果没有子节点，返回空列表
    if not node['children']:
        return []
    
    # 获取所有直接子节点
    direct_children = node['children']
    
    # 如果直接子节点数量大于1，直接返回
    if len(direct_children) > 1:
        return direct_children
    
    # 如果只有0或1个直接子节点，查找下一级别的标题
    next_level = []
    
    # 递归查找所有子节点中的下一级标题
    def search_deeper(items, current_depth=1):
        if current_depth > max_depth:
            return []
        
        result = []
        for item in items:
            # 收集当前节点的所有子节点
            children = item['children']
            
            # 如果找到足够多的子节点，返回
            if len(children) > 1:
                return children
            
            # 否则继续递归搜索
            if children:
                deeper_result = search_deeper(children, current_depth + 1)
                if deeper_result:
                    return deeper_result
        
        return result
    
    # 从直接子节点开始搜索更深层级
    deeper_children = search_deeper(direct_children)
    
    # 如果找到了更深层级的子节点，返回它们
    if deeper_children:
        return deeper_children
    
    # 否则返回直接子节点(即使数量不足)
    return direct_children

def generate_hierarchical_cards(hierarchy: List[Dict], parent_path: List[str] = None) -> List[str]:
    """
    根据层次结构生成Anki卡片，支持跨级别查找子标题
    
    参数:
        hierarchy: 标题层次结构
        parent_path: 当前处理节点的父节点路径
        
    返回:
        Anki卡片列表
    """
    if parent_path is None:
        parent_path = []
    
    cards = []
    
    for item in hierarchy:
        # 构建当前路径
        current_path = parent_path + [item['text']]
        
        child_items = find_next_level_children(item)

        # 只为有多个子节点的标题创建卡片
        if len(child_items) > 1:
            # 获取子节点的文本
            child_texts = [child['text'] for child in child_items]
            
            # 构建带有编号的答案HTML
            answer_html = "<ol>"
            for child_text in child_texts:
                answer_html += f"<li>{child_text}</li>"
            answer_html += "</ol>"
            
            # 根据当前路径的长度格式化卡片
            if len(current_path) >= 3:
                card = f"{current_path[-3]} || {current_path[-2]} || {current_path[-1]} <code>{len(child_texts)}</code>\t{answer_html}"
            elif len(current_path) == 2:
                card = f"{current_path[-2]} || {current_path[-1]} <code>{len(child_texts)}</code>\t{answer_html}"
            else:
                card = f"{current_path[-1]} <code>{len(child_texts)}</code>\t{answer_html}"
            
            cards.append(card)
        
        # 递归处理子节点
        cards.extend(generate_hierarchical_cards(item['children'], current_path))
    
    return cards
    
def process_markdown_to_anki(md_file: str, output_dir: str, format: str = 'txt') -> Optional[str]:
    """处理单个Markdown文件并生成Anki卡片"""
    try:
        print(f"处理文件: {md_file}")
        
        # 读取Markdown内容
        md_content = read_file(md_file)
        
        # 移除YAML前置元数据
        md_content = remove_yaml_frontmatter(md_content)
        
        # 解析标题层次结构
        hierarchy = parse_markdown_hierarchy(md_content)
        
        if not hierarchy:
            print("警告: 未能解析出任何标题层次结构")
            return None
        
        # 生成Anki卡片
        cards = generate_hierarchical_cards(hierarchy)
        
        if not cards:
            print("警告: 未能生成任何卡片")
            return None
        
        # 确保输出目录存在
        ensure_directory_exists(output_dir)
        
        # 设置输出文件路径和格式
        base_name = os.path.splitext(os.path.basename(md_file))[0]
        extension = '.txt' if format == 'txt' else '.csv'
        anki_file = os.path.join(output_dir, f"{base_name}_anki{extension}")
        
        # 写入文件
        content_lines = []
        # 对于CSV格式，添加标题行
        if format == 'csv':
            content_lines.append('"卡片内容"')
            
            # 写入卡片，处理CSV中的引号
            for card in cards:
                card_text = card.replace('"', '""')
                content_lines.append(f'"{card_text}"')
        else:
            # 制表符分隔的文本格式
            for card in cards:
                content_lines.append(card)
        
        write_file(anki_file, '\n'.join(content_lines))
        
        print(f"成功生成 {len(cards)} 张卡片")
        return anki_file
    
    except Exception as e:
        print(f"处理文件时出错: {str(e)}")
        import traceback
        traceback.print_exc()  # 打印完整的错误堆栈
        return None

def batch_process_to_anki(input_dir: str, output_dir: str, format: str = 'txt') -> List[str]:
    """批量处理目录中的所有Markdown文件并生成Anki卡片"""
    # 确保输出目录存在
    ensure_directory_exists(output_dir)
    
    # 找出所有Markdown文件
    from ..utils.file_utils import list_files
    md_files = list_files(input_dir, '.md')
    
    if not md_files:
        print(f"在 {input_dir} 中未找到Markdown文件")
        return []
    
    print(f"找到 {len(md_files)} 个Markdown文件")
    
    anki_files = []
    for file in md_files:
        anki_file = process_markdown_to_anki(file, output_dir, format)
        if anki_file:
            anki_files.append(anki_file)
    
    print(f"处理完成，共生成 {len(anki_files)} 个Anki卡片文件")
    return anki_files
