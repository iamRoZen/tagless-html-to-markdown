import os
import argparse
import sys
from typing import List, Tuple, Optional

# 添加项目根目录到sys.path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.processors.paragraph_processor import process_file as process_with_paragraph
from src.processors.split_processor import split_by_headings
from src.processors.anki_processor import process_markdown_to_anki
from src.utils.file_utils import list_files, ensure_directory_exists
from src.parsers.html_parser import HTMLParserFactory


def main():
    parser = argparse.ArgumentParser(description='HTML到Markdown的转换工具')
    parser.add_argument('--input', '-i', type=str, help='输入HTML文件或目录')
    parser.add_argument('--output', '-o', type=str, help='输出子目录 (默认存放在output/下)', default='')
    parser.add_argument('--processor', '-p', type=str, choices=['paragraph', 'medical'], 
                        help='使用的处理器类型', default='paragraph')
    parser.add_argument('--batch', '-b', action='store_true', help='批量处理目录中的所有HTML文件')
    parser.add_argument('--split', '-s', action='store_true', help='按标题拆分为多个Markdown文件')
    parser.add_argument('--level', '-l', type=int, choices=range(1, 7), 
                        help='按哪一级标题拆分（1-6）', default=2)
    parser.add_argument('--yaml', '-y', action='store_true', help='向Markdown文件添加YAML前置元数据')
    parser.add_argument('--tags', type=str, help='标签，用逗号分隔')
    parser.add_argument('--type', type=str, choices=['教材', '笔记', '习题', '总结', '教辅'], default='教材', help='文本类型')
    parser.add_argument('--source', type=str, help='来源')
    parser.add_argument('--relation', type=str, help='相关内容')
    parser.add_argument('--mastery', type=str, choices=['熟悉', '掌握', '了解', '陌生'], help='掌握程度')
    parser.add_argument('--parser-type', type=str, 
                choices=HTMLParserFactory.get_available_types(),
                help='指定使用的HTML解析器类型')
    
    # Anki卡片生成参数
    parser.add_argument('--anki', '-a', action='store_true', help='生成Anki卡片')
    parser.add_argument('--anki-format', '-f', type=str, choices=['txt', 'csv'], 
                      default='txt', help='Anki卡片输出格式')
    
    # 图片处理参数
    parser.add_argument('--images', '-m', action='store_true', 
                      help='处理HTML中的图片：复制到pictures文件夹并更新MD中的引用')
    parser.add_argument('--fix-images', action='store_true', 
                      help='修复已存在的图片文件名和MD引用（可单独使用，无需--input）')

    args = parser.parse_args()
    
    # 处理输出目录
    base_output_dir = os.path.join(project_root, 'output')
    ensure_directory_exists(base_output_dir)
    
    if args.output:
        if os.path.isabs(args.output):
            subdir = os.path.basename(args.output)
            output_dir = os.path.join(base_output_dir, subdir)
        else:
            output_dir = os.path.join(base_output_dir, args.output)
    else:
        output_dir = base_output_dir
    
    # === 单独修复模式 ===
    if args.fix_images and not args.input:
        if not args.output:
            print("错误: 使用 --fix-images 时必须指定 --output 目录")
            print("用法: python main.py -o 超声 --fix-images")
            return
        
        if not os.path.exists(output_dir):
            print(f"错误: 目录不存在 - {output_dir}")
            return
        
        print(f"修复目录: {output_dir}")
        from src.processors.image_processor import fix_existing_images
        renamed, updated = fix_existing_images(output_dir)
        print(f"\n修复完成: 重命名 {renamed} 个图片, 更新 {updated} 个MD文件")
        return
    
    # === 正常处理模式 ===
    if not args.input:
        parser.print_help()
        return
    
    print(f"输出目录: {output_dir}")
    
    # 确保输出目录存在
    ensure_directory_exists(output_dir)
    ensure_directory_exists(os.path.join(output_dir, 'titles'))
    ensure_directory_exists(os.path.join(output_dir, 'contents'))
    ensure_directory_exists(os.path.join(output_dir, 'splits'))
    
    if args.anki:
        ensure_directory_exists(os.path.join(output_dir, 'anki'))
    
    if args.images:
        ensure_directory_exists(os.path.join(output_dir, 'pictures'))
    
    args.output = output_dir
    
    processed_md_files = []
    html_to_md_map = {}
    processed_html_files = []
    
    # 处理文件
    if args.batch:
        if not os.path.isdir(args.input):
            print(f"错误: {args.input} 不是一个目录")
            return
        
        files = list_files(args.input, '.html')
        print(f"找到 {len(files)} 个HTML文件")
        
        if not files:
            print(f"在 {args.input} 中未找到HTML文件")
            return
        
        for file in files:
            md_files, html_file = process_single_file(file, args)
            if md_files:
                processed_md_files.extend(md_files)
                if html_file and args.images:
                    html_to_md_map[html_file] = md_files
                    processed_html_files.append(html_file)
    else:
        if not os.path.isfile(args.input):
            print(f"错误: {args.input} 不是一个文件")
            return
        
        md_files, html_file = process_single_file(args.input, args)
        if md_files:
            processed_md_files.extend(md_files)
            if html_file and args.images:
                html_to_md_map[html_file] = md_files
                processed_html_files.append(html_file)
    
    # 处理图片
    if args.images and processed_html_files:
        print("\n开始处理图片...")
        from src.processors.image_processor import process_images_batch
        total_images, total_updated = process_images_batch(
            processed_html_files, 
            args.output, 
            html_to_md_map
        )
        print(f"图片处理完成: 共处理 {total_images} 张图片，更新 {total_updated} 个文件")
    
    # 如果启用了fix-images，额外运行一次修复
    elif args.fix_images:
        print("\n运行图片修复...")
        from src.processors.image_processor import fix_existing_images
        renamed, updated = fix_existing_images(args.output)
        print(f"修复完成: 重命名 {renamed} 个图片, 更新 {updated} 个MD文件")
    
    # 打印统计
    print("\n处理完成!")
    print(f"总共生成 {len(processed_md_files)} 个文件")
    
    title_files = [f for f in processed_md_files if '/titles/' in f.replace('\\', '/')]
    content_files = [f for f in processed_md_files if '/contents/' in f.replace('\\', '/')]
    split_files = [f for f in processed_md_files if '/splits/' in f.replace('\\', '/')]
    anki_files = [f for f in processed_md_files if '/anki/' in f.replace('\\', '/')]
    
    print(f"- 标题文件: {len(title_files)} 个")
    print(f"- 内容文件: {len(content_files)} 个")
    print(f"- 拆分文件: {len(split_files)} 个")
    if args.anki:
        print(f"- Anki卡片: {len(anki_files)} 个")
    if args.images or args.fix_images:
        picture_dir = os.path.join(args.output, 'pictures')
        if os.path.exists(picture_dir):
            picture_count = len([f for f in os.listdir(picture_dir) if os.path.isfile(os.path.join(picture_dir, f))])
            print(f"- 图片文件: {picture_count} 个")


def process_single_file(file_path: str, args) -> Tuple[List[str], Optional[str]]:
    """处理单个文件，返回 (创建的文件列表, 原始HTML文件路径)"""
    print(f"处理文件: {file_path}")
    
    created_files = []
    content_file = ""
    title_file = ""
    html_file = None
    
    is_markdown = file_path.lower().endswith('.md')
    
    if is_markdown:
        # 处理Markdown文件
        if args.anki and not args.split and not args.yaml:
            anki_dir = os.path.join(args.output, 'anki')
            anki_file = process_markdown_to_anki(file_path, anki_dir, args.anki_format)
            if anki_file:
                created_files.append(anki_file)
                print(f"生成Anki卡片: {anki_file}")
                return created_files, None
        
        content_dir = os.path.join(args.output, 'contents')
        ensure_directory_exists(content_dir)
        base_name = os.path.splitext(os.path.basename(file_path))[0]
        
        from shutil import copyfile
        
        if base_name.endswith('-title'):
            title_dir = os.path.join(args.output, 'titles')
            ensure_directory_exists(title_dir)
            title_file = os.path.join(title_dir, os.path.basename(file_path))
            content_file = os.path.join(content_dir, f"{base_name[:-6]}.md")
            
            try:
                copyfile(file_path, title_file)
                created_files.append(title_file)
                content_original = os.path.join(os.path.dirname(file_path), f"{base_name[:-6]}.md")
                if os.path.exists(content_original):
                    copyfile(content_original, content_file)
                    created_files.append(content_file)
            except Exception as e:
                print(f"复制文件出错: {e}")
        else:
            content_file = os.path.join(content_dir, os.path.basename(file_path))
            title_file = os.path.join(args.output, 'titles', f"{base_name}-title.md")
            
            try:
                copyfile(file_path, content_file)
                created_files.append(content_file)
                title_original = os.path.join(os.path.dirname(file_path), f"{base_name}-title.md")
                if os.path.exists(title_original):
                    copyfile(title_original, title_file)
                    created_files.append(title_file)
            except Exception as e:
                print(f"复制文件出错: {e}")
        
        if args.split:
            print(f"按{args.level}级标题拆分")
            split_files = split_by_headings(content_file if os.path.exists(content_file) else file_path, args.output, args.level)
            created_files.extend(split_files)
            print(f"拆分完成，创建{len(split_files)}个文件")
    else:
        # 处理HTML文件
        html_file = file_path
        
        if args.processor == 'paragraph':
            title_file, content_file = process_with_paragraph(file_path, args.output, parser_type=args.parser_type)
        else:
            from src.processors.medical_processor import process_file as process_medical_html
            title_file, content_file = process_medical_html(file_path, args.output)
        
        created_files.extend([title_file, content_file])
        print(f"生成: {title_file}, {content_file}")
        
        if args.split:
            print(f"按{args.level}级标题拆分")
            split_files = split_by_headings(content_file, args.output, args.level)
            created_files.extend(split_files)
            print(f"拆分完成，创建{len(split_files)}个文件")
    
    # 添加YAML
    if args.yaml:
        from src.processors.yaml_processor import batch_add_yaml
        
        base_metadata = {}
        if args.tags:
            base_metadata["tags"] = [tag.strip() for tag in args.tags.split(',')]
        if args.type:
            base_metadata["type"] = args.type
        if args.source:
            base_metadata["source"] = args.source
        if args.relation:
            base_metadata["relation"] = args.relation
        if args.mastery:
            base_metadata["mastery"] = args.mastery
        
        # 自动推断学科标签
        file_basename = os.path.basename(file_path).lower()
        tag_keywords = {'心理': '医学心理学', '内科': '内科', '口腔': '口腔', '外科': '外科学'}
        for keyword, tag in tag_keywords.items():
            if keyword in file_basename:
                if "tags" not in base_metadata:
                    base_metadata["tags"] = []
                if tag not in base_metadata["tags"]:
                    base_metadata["tags"].append(tag)
        
        files_to_process = [f for f in created_files if not f.endswith('-title.md')]
        if files_to_process:
            updated_files = batch_add_yaml(files_to_process, base_metadata)
            print(f"添加YAML到 {len(updated_files)} 个文件")
    
    # 生成Anki卡片
    if args.anki:
        anki_dir = os.path.join(args.output, 'anki')
        ensure_directory_exists(anki_dir)
        
        if content_file and os.path.exists(content_file):
            anki_file = process_markdown_to_anki(content_file, anki_dir, args.anki_format)
            if anki_file:
                created_files.append(anki_file)
                print(f"生成Anki卡片: {anki_file}")
    
    return created_files, html_file


if __name__ == "__main__":
    main()
