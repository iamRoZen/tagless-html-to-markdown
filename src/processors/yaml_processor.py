import os
import re
import yaml
from datetime import datetime
from typing import Dict, Any, List, Optional

from ..utils.file_utils import read_file, write_file

def add_yaml_frontmatter(md_file: str, metadata: Dict[str, Any]) -> str:
    """
    向Markdown文件添加YAML前置元数据
    
    Args:
        md_file: Markdown文件路径
        metadata: 要添加的元数据
        
    Returns:
        str: 更新后的文件路径
    """
    # 读取原始内容
    content = read_file(md_file)
    
    # 检查是否已有YAML前置元数据
    if content.startswith('---\n'):
        # 已有YAML，跳过
        return md_file
    
    # 格式化YAML
    yaml_str = yaml.dump(metadata, allow_unicode=True)
    
    # 添加YAML到内容前
    new_content = f"---\n{yaml_str}---\n\n{content}"
    
    # 写回文件
    write_file(md_file, new_content)
    
    return md_file

def batch_add_yaml(md_files: List[str], base_metadata: Dict[str, Any] = None) -> List[str]:
    """
    批量向多个Markdown文件添加YAML前置元数据
    
    Args:
        md_files: Markdown文件路径列表
        base_metadata: 基础元数据，会与自动生成的元数据合并
        
    Returns:
        List[str]: 更新的文件列表
    """
    if base_metadata is None:
        base_metadata = {}
    
    updated_files = []
    
    for md_file in md_files:
        # 从文件名和内容自动提取信息
        auto_metadata = extract_metadata_from_file(md_file)
        
        # 合并基础元数据和自动元数据
        metadata = {**auto_metadata, **base_metadata}
        
        # 添加YAML
        updated_file = add_yaml_frontmatter(md_file, metadata)
        updated_files.append(updated_file)
    
    return updated_files

def extract_metadata_from_file(md_file: str) -> Dict[str, Any]:
    """
    从文件名和内容中提取元数据
    
    Args:
        md_file: Markdown文件路径
        
    Returns:
        Dict[str, Any]: 提取的元数据
    """
    # 获取文件名作为别名
    filename = os.path.basename(md_file)
    alias = os.path.splitext(filename)[0]
    
    # 如果文件名有数字前缀，去除
    alias = re.sub(r'^\d+_', '', alias)
    
    # 使用Obsidian友好的日期时间格式
    current_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # 基本元数据模板
    metadata = {
        "Date": current_datetime,
        "aliases": "",
        "polish": False,
        "tags": [],
        "type": "教材",
        "source": [],
        "relation": [],
        "mastery": ""
    }
    
    return metadata