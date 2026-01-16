import os
from typing import Optional, Tuple
from ..parsers.html_parser import HTMLParserFactory
from ..utils.file_utils import read_file, write_file, ensure_directory_exists

def extract_titles_and_content(html_file: str, title_md_file: str, full_md_file: str, custom_parser=None, parser_type=None) -> None:
    """
    从HTML文件中提取标题和完整内容，分别保存为Markdown文件
    
    Args:
        html_file: HTML源文件路径
        title_md_file: 输出标题Markdown文件路径
        full_md_file: 输出完整内容Markdown文件路径
        custom_parser: 可选的自定义解析器
        parser_type: 可选的解析器类型
    """
    # 读取HTML文件
    content = read_file(html_file)
    
    # 获取适当的解析器
    parser = custom_parser
    if not parser:
        parser = HTMLParserFactory.create_parser(filename=html_file, content=content, parser_type=parser_type)
    
    # 解析HTML
    full_content, titles_only = parser.parse_html(content)
    
    # 确保输出目录存在
    ensure_directory_exists(os.path.dirname(full_md_file))
    ensure_directory_exists(os.path.dirname(title_md_file))
    
    # 写入完整内容文件
    write_file(full_md_file, '\n'.join(full_content))
    
    # 写入仅标题文件
    write_file(title_md_file, '\n'.join(titles_only))
    
    print(f"转换完成，完整内容已保存为 {full_md_file}")
    print(f"标题结构已保存为 {title_md_file}")

def process_file(input_file: str, output_dir: Optional[str] = None, parser_type: Optional[str] = None) -> Tuple[str, str]:
    """
    处理单个HTML文件并生成Markdown输出
    
    Args:
        input_file: 输入HTML文件路径
        output_dir: 可选的输出目录
        parser_type: 可选的解析器类型
        
    Returns:
        Tuple[str, str]: 标题文件路径和完整内容文件路径
    """
    # 如果未指定输出目录，则使用当前的output目录
    if output_dir is None:
        # 获取项目根目录
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
        output_dir = os.path.join(project_root, 'output')
    
    # 创建标题和全文的子目录
    title_dir = os.path.join(output_dir, 'titles')
    content_dir = os.path.join(output_dir, 'contents')
    
    # 确保两个子目录都存在
    ensure_directory_exists(title_dir)
    ensure_directory_exists(content_dir)
    
    # 获取基本文件名（不包含扩展名）
    base_name = os.path.splitext(os.path.basename(input_file))[0]
    
    # 设置输出文件路径
    title_md_file = os.path.join(title_dir, f"{base_name}-title.md")
    full_md_file = os.path.join(content_dir, f"{base_name}.md")

    # 提取内容，传递parser_type参数
    extract_titles_and_content(input_file, title_md_file, full_md_file, parser_type=parser_type)
    
    return title_md_file, full_md_file