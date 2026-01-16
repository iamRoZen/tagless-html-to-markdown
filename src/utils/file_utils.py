import os
from typing import List, Dict, Any

def ensure_directory_exists(directory: str) -> None:
    """确保目录存在，如果不存在则创建"""
    if not os.path.exists(directory):
        os.makedirs(directory)

def read_file(file_path: str, encoding: str = 'utf-8') -> str:
    """读取文件内容"""
    with open(file_path, 'r', encoding=encoding) as f:
        return f.read()

def write_file(file_path: str, content: str, encoding: str = 'utf-8') -> None:
    """写入文件内容"""
    # 确保目录存在
    directory = os.path.dirname(file_path)
    ensure_directory_exists(directory)
    
    with open(file_path, 'w', encoding=encoding) as f:
        f.write(content)

def list_files(directory: str, extension: str = None) -> List[str]:
    """
    列出目录中的文件，可选择按扩展名过滤
    
    Args:
        directory: 要列出文件的目录
        extension: 文件扩展名过滤器（如 '.html', '.md'）
        
    Returns:
        List[str]: 文件路径列表
    """
    files = []
    for filename in os.listdir(directory):
        full_path = os.path.join(directory, filename)
        if os.path.isfile(full_path) and (extension is None or filename.lower().endswith(extension.lower())):
            files.append(full_path)
    return files


