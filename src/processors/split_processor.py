import os
import re
from typing import List, Dict, Tuple

from ..utils.file_utils import read_file, write_file, ensure_directory_exists
from ..utils.text_utils import split_text_by_punctuation, format_markdown_link

def split_text_by_punctuation(text: str) -> List[str]:
    """按标点符号拆分文本，但保留标点符号"""
    # 匹配中英文标点符号
    pattern = r'([。！？；：!?;:])'
    
    # 使用捕获组拆分文本，保留标点符号
    parts = re.split(pattern, text)
    
    # 将标点符号与前面的文本合并
    result = []
    i = 0
    while i < len(parts):
        if i+1 < len(parts) and re.match(pattern, parts[i+1]):
            result.append(parts[i] + parts[i+1])
            i += 2
        else:
            if parts[i].strip():  # 只添加非空部分
                result.append(parts[i])
            i += 1
    
    return result

def extract_heading_title(heading_text: str) -> str:
    """
    从标题文本中提取实际标题，处理数字编号等情况
    
    Args:
        heading_text: 原始标题文本
    
    Returns:
        str: 提取后的实际标题
    """
    # 处理数字编号后跟句号的情况: "6 .随机事件" -> "随机事件"
    match = re.match(r'^\s*(\d+)\s*\.\s*(.*)', heading_text)
    if match:
        return match.group(2).strip()
    
    return heading_text.strip()

def split_markdown_by_headings(content: str, level: int = 1) -> List[Dict]:
    """
    按1至指定级别的所有标题将Markdown内容拆分为多个文件
    
    Args:
        content: Markdown内容
        level: 要拆分的最大标题级别（1-6）
        
    Returns:
        List[Dict]: 包含标题和内容信息的列表
    """
    # 匹配1到level级别的标题
    heading_pattern = re.compile(r'^(#{1,' + str(level) + r'})\s+(.*?)$', re.MULTILINE)
    
    # 查找所有匹配的标题
    matches = list(heading_pattern.finditer(content))
    
    # 如果没有找到匹配的标题
    if not matches:
        return [{"level": 0, "title": "main", "content": content}]
    
    # 存储结果
    result = []
    
    # 处理每个匹配的标题
    for i, match in enumerate(matches):
        # 获取标题级别和文本
        heading_level = len(match.group(1))
        heading_text = match.group(2).strip()
        
        # 获取内容范围
        start = match.start()
        end = len(content)
        
        # 寻找下一个标题作为结束点
        if i < len(matches) - 1:
            end = matches[i+1].start()
        
        # 提取内容
        section_content = content[start:end].strip()
        
        # 添加到结果列表
        result.append({
            "level": heading_level,
            "title": heading_text,
            "content": section_content
        })
    
    return result

def truncate_filename(filename: str, max_length: int = 100) -> str:
    """
    截断文件名以确保其不超过指定的最大长度
    
    Args:
        filename: 原始文件名
        max_length: 最大长度（默认100字符）
        
    Returns:
        str: 截断后的文件名
    """
    # 获取文件扩展名
    base, ext = os.path.splitext(filename)
    
    # 计算需要保留的基本名称长度
    max_base_length = max_length - len(ext)
    
    # 如果基本名称超过最大长度，截断它
    if len(base) > max_base_length:
        base = base[:max_base_length - 3] + "..."
    
    return base + ext

def split_heading_by_sentence(heading: str) -> str:
    """
    对标题按句子拆分，仅保留第一句
    
    Args:
        heading: 原始标题
        
    Returns:
        str: 拆分后的标题（第一句）
    """
    # 使用text_utils中的函数拆分句子
    sentences = split_text_by_punctuation(heading)
    
    # 如果有多个句子，仅返回第一句
    if sentences and len(sentences) > 0:
        return sentences[0]
    
    return heading


def safe_filename(title: str, max_length: int = 50) -> str:
    """
    生成安全的文件名
    
    - 移除/替换不安全字符
    - 删除空格
    - 限制长度
    
    Args:
        title: 原始标题
        max_length: 最大长度（默认50）
        
    Returns:
        str: 安全的文件名
    """
    # 移除不安全的字符（Windows文件名非法字符）
    safe_title = re.sub(r'[\\/*?:"<>|]', '', title)
    
    # 删除所有空格
    safe_title = re.sub(r'\s+', '', safe_title)
    
    # 移除连续的下划线
    safe_title = re.sub(r'_+', '_', safe_title)
    
    # 移除首尾的下划线
    safe_title = safe_title.strip('_')
    
    # 限制长度
    if len(safe_title) > max_length:
        safe_title = safe_title[:max_length].rstrip('_')
    
    return safe_title


def process_split_file(input_file: str, output_dir: str, level: int = 1) -> List[str]:
    """
    处理Markdown文件，按指定级别标题拆分
    
    文件命名规则：前缀_序号_标题.md
    前缀来自输入文件名（去掉扩展名后安全化处理）
    
    Args:
        input_file: 输入Markdown文件
        output_dir: 输出目录
        level: 拆分的最大标题级别
        
    Returns:
        List[str]: 创建的文件列表
    """
    # 读取文件内容
    content = read_file(input_file)
    
    # 按标题拆分
    sections = split_markdown_by_headings(content, level)
    
    # 从输入文件名获取前缀
    base_name = os.path.splitext(os.path.basename(input_file))[0]
    prefix = safe_filename(base_name, max_length=30)
    
    # 确保输出目录存在
    split_dir = os.path.join(output_dir, f"{prefix}_split")
    ensure_directory_exists(split_dir)
    
    # 创建目录文件
    toc = ["# 目录\n"]
    created_files = []
    
    # 处理每个部分
    for i, section in enumerate(sections):
        title = section["title"]
        section_level = section["level"]
        section_content = section["content"]
        
        # 对当前标题进行安全文件名处理
        safe_title = safe_filename(title)
        
        # 统一命名格式：前缀_序号_标题.md
        file_name = f"{prefix}_{i+1:02d}_{safe_title}.md"
        file_path = os.path.join(split_dir, file_name)
        
        # 写入内容
        try:
            write_file(file_path, section_content)
            created_files.append(file_path)
            
            # 添加到目录（按照标题级别缩进）
            indent = "  " * (section_level - 1)
            # 使用实际生成的文件名作为链接
            toc.append(f"{indent}- [{title}]({file_name})")

        except Exception as e:
            print(f"创建文件 {file_path} 时出错: {e}")
    
    # 写入目录文件
    toc_filename = f"{prefix}_00_目录.md"
    toc_path = os.path.join(split_dir, toc_filename)
    
    try:
        write_file(toc_path, "\n".join(toc))
        created_files.insert(0, toc_path)
    except Exception as e:
        print(f"创建目录文件 {toc_path} 时出错: {e}")
    
    return created_files

def normalize_filename(filename):
    """
    规范化文件名，合并连续空格并处理其他问题
    
    Args:
        filename: 原始文件名
        
    Returns:
        str: 规范化后的文件名
    """
    # 合并连续空格
    normalized = re.sub(r'\s+', ' ', filename)
    return normalized

def build_toc_tree(toc, sections, current_level, prefix, created_files, output_dir):
    """构建层级式目录并创建文件"""
    
    # 按标题级别排序
    sorted_sections = sorted(
        sections.items(), 
        key=lambda x: (x[1]["level"], x[0])
    )
    
    file_count = 1
    
    for section_id, section_data in sorted_sections:
        section_level = section_data["level"]
        title = section_data["title"]
        content = section_data["content"]
        
        # 只处理当前级别的标题
        if section_level == current_level + 1:
            # 创建文件名
            file_name = f"{file_count:02d}_{safe_filename(title)}.md"
            file_count += 1
            
            # 完整路径
            file_path = os.path.join(output_dir, file_name)
            
            # 写入文件
            try:
                write_file(file_path, content)
                created_files.append(file_path)
                
                # 添加到目录
                indent = "  " * section_level
                toc.append(f"{indent}- [{title}]({file_name})")
                
                # 递归处理子标题（增加层级后）
                sub_sections = {
                    k: v for k, v in sections.items() 
                    if v["level"] > section_level and 
                    not any(v["level"] <= s["level"] <= v["level"] for s in 
                           [sections[x] for x in created_files])
                }
                
                if sub_sections:
                    build_toc_tree(toc, sub_sections, section_level, 
                                  prefix + str(file_count - 1) + "_", 
                                  created_files, output_dir)
            except Exception as e:
                print(f"创建文件 {file_path} 时出错: {e}")

def split_by_headings(input_file: str, output_dir: str, level: int = 1) -> List[str]:
    """
    将HTML文件转换为Markdown后按标题拆分
    
    Args:
        input_file: 输入HTML文件路径或已经生成的Markdown文件
        output_dir: 输出目录
        level: 按哪一级标题拆分（1-6）
        
    Returns:
        List[str]: 创建的文件列表
    """
    # 为split文件创建专门的目录
    splits_dir = os.path.join(output_dir, 'splits')
    ensure_directory_exists(splits_dir)
    
    # 检查输入文件是否为Markdown
    if input_file.lower().endswith('.md'):
        return process_split_file(input_file, splits_dir, level)
    
    # 对于HTML文件，先转换为Markdown
    from .paragraph_processor import process_file
    
    # 转换HTML到Markdown
    _, full_md_file = process_file(input_file, output_dir)
    
    # 按标题拆分Markdown
    return process_split_file(full_md_file, splits_dir, level)
