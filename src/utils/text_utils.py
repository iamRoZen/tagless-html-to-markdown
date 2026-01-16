import re
from typing import List, Dict, Any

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

def clean_content(md_content: List[str]) -> List[str]:
    """清理Markdown内容，移除多余空行"""
    cleaned_content = []
    prev_line = None
    
    for line in md_content:
        line = line.strip()
        if line or (prev_line and prev_line.strip()):  # 避免连续的空行
            cleaned_content.append(line)
        prev_line = line
    
    return cleaned_content

def format_text_for_markdown(text: str) -> str:
    """格式化文本，使其适合Markdown，例如处理特殊字符等"""
    # 前2个字符标记为斜体
    if len(text) > 2:
        text = "*" + text[:2] + "*" + text[2:]
    
    # 将数字加粗
    text = re.sub(r"(\d+)", r"*\1*", text)
    
    return text

def split_title_by_punctuation(text: str) -> List[str]:
    """
    按所有标点符号拆分标题文本，但保留标点符号
    专门用于标题处理，包含更多的分隔符
    """
    # 匹配几乎所有中英文标点符号
    pattern = r'([。！？；：!?;:，])'
    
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

def format_markdown_link(title, path):
    """
    创建符合标准的Markdown链接
    
    Args:
        title: 链接文本
        path: 链接目标路径
    
    Returns:
        格式化的Markdown链接
    """
    # 处理标题中的竖线符号（转义或移除）
    safe_title = title.replace("|", "\\|") if title else ""
    
    # 处理路径中的空格
    if path:
        # 规范化连续空格
        normalized_path = re.sub(r'\s+', ' ', path)
        safe_path = normalized_path.replace(" ", "%20")
    else:
        safe_path = ""
    
    return f"[{safe_title}]({safe_path})"