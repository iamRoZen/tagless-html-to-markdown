import re
from typing import List, Dict, Any

class MarkdownParser:
    """解析和处理Markdown文件"""
    
    def __init__(self):
        # 标题正则表达式
        self.title_pattern = re.compile(r'^(#+)\s+(.*?)$')
    
    def parse_markdown(self, content: str) -> List[Dict[str, Any]]:
        """
        解析Markdown内容，识别标题和段落
        
        Args:
            content: Markdown文本内容
            
        Returns:
            List[Dict[str, Any]]: 包含解析结果的列表，每项是一个字典
        """
        lines = content.split('\n')
        result = []
        current_section = {"type": "paragraph", "content": [], "level": 0}
        
        for line in lines:
            # 检查是否是标题行
            title_match = self.title_pattern.match(line)
            
            if title_match:
                # 如果当前段落有内容，将其添加到结果中
                if current_section["content"]:
                    result.append(current_section)
                
                # 创建新的标题部分
                level = len(title_match.group(1))
                title_text = title_match.group(2)
                result.append({
                    "type": "heading",
                    "level": level,
                    "content": title_text
                })
                
                # 重置当前段落
                current_section = {"type": "paragraph", "content": [], "level": level}
            elif line.strip():
                # 非空行添加到当前段落
                current_section["content"].append(line)
        
        # 添加最后一个段落（如果有内容）
        if current_section["content"]:
            result.append(current_section)
        
        return result
    
    def get_table_of_contents(self, parsed_content: List[Dict[str, Any]]) -> str:
        """
        生成目录
        
        Args:
            parsed_content: 解析后的Markdown内容
            
        Returns:
            str: 目录Markdown文本
        """
        toc = ["# 目录"]
        
        for item in parsed_content:
            if item["type"] == "heading":
                indent = "  " * (item["level"] - 1)
                toc.append(f"{indent}- {item['content']}")
        
        return "\n".join(toc)
    
    def merge_markdown_files(self, files: List[str]) -> str:
        """
        合并多个Markdown文件
        
        Args:
            files: Markdown文件路径列表
            
        Returns:
            str: 合并后的Markdown内容
        """
        merged_content = []
        
        for file_path in files:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                merged_content.append(f"\n\n{content}")
        
        return "\n".join(merged_content)