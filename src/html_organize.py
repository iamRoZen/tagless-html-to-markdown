#!/usr/bin/env python3
"""
HTML文件分流工具

将平铺的HTML文件按文件名前缀还原成文件夹结构。
配合 pdf_split_by_bookmark.py --flat 使用。

支持的文件名格式：
- 带序号: "01_第一章_01_第一节.html" -> "01_第一章/01_第一节.html"
- 不带序号: "第一章_第一节.html" -> "第一章/第一节.html"

使用方法：
    python html_organize.py <input_dir> <output_dir> [--copy]

示例：
    python html_organize.py ./html_flat ./html_tree
    python html_organize.py ./html_flat ./html_tree --copy
"""

import os
import sys
import argparse
import shutil
from pathlib import Path


def organize_files(input_dir: Path, output_dir: Path, separator: str = "_", 
                   copy_mode: bool = False, extensions: tuple = ('.html', '.htm')) -> None:
    """
    按文件名前缀组织文件到文件夹
    
    支持的文件名格式：
    - 带序号: "01_第一章_01_第一节.html" -> "01_第一章/01_第一节.html"
    - 不带序号: "第一章_第一节.html" -> "第一章/第一节.html"
    """
    import re
    
    # 收集所有目标文件
    files = []
    for ext in extensions:
        files.extend(input_dir.glob(f'*{ext}'))
        files.extend(input_dir.glob(f'*{ext.upper()}'))
    files = sorted(set(files))
    
    if not files:
        print(f"未找到 HTML 文件")
        return
    
    print(f"找到 {len(files)} 个文件")
    print(f"分隔符: '{separator}'")
    print(f"模式: {'复制' if copy_mode else '移动'}")
    print("-" * 50)
    
    organized = 0
    flat_count = 0
    
    # 带序号的格式: 01_文件夹名_01_文件名.html
    pattern_with_idx = re.compile(r'^(\d+)_(.+?)_(\d+)_(.+)$')
    
    for file_path in files:
        filename = file_path.stem  # 不含扩展名
        ext = file_path.suffix
        
        # 先尝试匹配带序号的格式
        match = pattern_with_idx.match(filename)
        if match:
            folder_idx, folder_name, item_idx, item_name = match.groups()
            folder = f"{folder_idx}_{folder_name}"
            file_name = f"{item_idx}_{item_name}{ext}"
            
            target_dir = output_dir / folder
            target_dir.mkdir(parents=True, exist_ok=True)
            target_path = target_dir / file_name
        elif separator in filename:
            # 不带序号，用分隔符拆分
            parts = filename.split(separator, 1)
            folder_name = parts[0].strip()
            file_name = parts[1].strip() + ext
            
            target_dir = output_dir / folder_name
            target_dir.mkdir(parents=True, exist_ok=True)
            target_path = target_dir / file_name
        else:
            # 无法解析，直接放到输出目录
            target_path = output_dir / file_path.name
            flat_count += 1
        
        # 移动或复制
        if copy_mode:
            shutil.copy2(file_path, target_path)
        else:
            shutil.move(str(file_path), str(target_path))
        
        print(f"  {file_path.name}")
        print(f"    -> {target_path.relative_to(output_dir)}")
        organized += 1
    
    print("-" * 50)
    print(f"完成！共处理 {organized} 个文件")
    if flat_count:
        print(f"  其中 {flat_count} 个文件无法解析，保持平铺")


def main():
    parser = argparse.ArgumentParser(
        description='HTML文件分流工具 - 按文件名前缀还原目录结构',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
    # 处理带序号的文件名（配合 pdf_split_by_bookmark.py --flat）
    # "01_第一章_01_第一节.html" -> "01_第一章/01_第一节.html"
    python html_organize.py ./html_flat ./html_tree
    
    # 处理不带序号的文件名
    # "第一章_第一节.html" -> "第一章/第一节.html"
    python html_organize.py ./html_flat ./html_tree
    
    # 复制文件（保留原文件）
    python html_organize.py ./html_flat ./html_tree --copy
        """
    )
    
    parser.add_argument('input_dir', type=str, help='输入目录（平铺的HTML文件）')
    parser.add_argument('output_dir', type=str, help='输出目录（按文件夹组织）')
    parser.add_argument('--separator', '-s', type=str, default='_',
                        help='文件名中的分隔符（默认: _）')
    parser.add_argument('--copy', '-c', action='store_true',
                        help='复制文件而非移动')
    
    args = parser.parse_args()
    
    input_dir = Path(args.input_dir)
    if not input_dir.is_absolute():
        input_dir = Path.cwd() / input_dir
    
    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = Path.cwd() / output_dir
    
    if not input_dir.exists():
        print(f"错误：输入目录不存在: {input_dir}")
        sys.exit(1)
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 50)
    print("  HTML文件分流工具")
    print("=" * 50)
    print(f"输入目录: {input_dir}")
    print(f"输出目录: {output_dir}")
    print("=" * 50)
    
    organize_files(input_dir, output_dir, args.separator, args.copy)


if __name__ == '__main__':
    main()
