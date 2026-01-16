#!/usr/bin/env python3
"""
PDF按书签拆分工具

功能：
- 输入带书签的PDF（单个文件或包含多个PDF的文件夹）
- 按照书签层级拆分成多个小PDF文件
- 支持按第一级书签拆分，或按第一二级书签拆分

使用方法：
    python pdf_split_by_bookmark.py <input_path> <output_dir> [--level 1|2]

参数：
    input_path: PDF文件路径或包含PDF的文件夹路径（支持相对路径）
    output_dir: 输出目录路径（支持相对路径）
    --level: 拆分级别，1表示只按第一级书签，2表示按第一二级书签（默认1）

示例：
    python pdf_split_by_bookmark.py ./input.pdf ./output --level 1
    python pdf_split_by_bookmark.py ./pdf_folder ./split_output --level 2
"""

import os
import sys
import argparse
import re
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass, field

from pypdf import PdfReader, PdfWriter


@dataclass
class Bookmark:
    """书签数据结构"""
    title: str
    level: int
    page: int  # 0-indexed
    children: List['Bookmark'] = field(default_factory=list)


def sanitize_filename(name: str) -> str:
    """清理文件名，移除非法字符"""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', name)
    name = name.strip('. ')
    if len(name) > 80:
        name = name[:80]
    if not name:
        name = "untitled"
    return name


def parse_outlines(reader: PdfReader) -> List[Bookmark]:
    """
    解析PDF书签/大纲，返回层级结构的书签列表
    """
    if not reader.outline:
        return []
    
    def get_page_number(dest) -> int:
        """获取目标页码（0-indexed）"""
        try:
            if hasattr(dest, 'page'):
                page_obj = dest.page
                for i, page in enumerate(reader.pages):
                    if page.indirect_reference == page_obj:
                        return i
                    if page == page_obj:
                        return i
                if hasattr(page_obj, 'idnum'):
                    for i, page in enumerate(reader.pages):
                        if hasattr(page.indirect_reference, 'idnum'):
                            if page.indirect_reference.idnum == page_obj.idnum:
                                return i
            return 0
        except Exception:
            return 0
    
    def parse_outline_item(item, level: int) -> Optional[Bookmark]:
        """解析单个大纲项"""
        try:
            if isinstance(item, list):
                return None
            
            title = str(item.title) if hasattr(item, 'title') else str(item.get('/Title', 'Untitled'))
            page = get_page_number(item)
            
            return Bookmark(title=title, level=level, page=page)
        except Exception as e:
            print(f"  警告：解析书签时出错: {e}")
            return None
    
    def parse_outline_recursive(outline, level: int = 1) -> List[Bookmark]:
        """递归解析大纲"""
        bookmarks = []
        i = 0
        while i < len(outline):
            item = outline[i]
            if isinstance(item, list):
                if bookmarks:
                    children = parse_outline_recursive(item, level + 1)
                    bookmarks[-1].children.extend(children)
            else:
                bookmark = parse_outline_item(item, level)
                if bookmark:
                    bookmarks.append(bookmark)
            i += 1
        return bookmarks
    
    return parse_outline_recursive(reader.outline)


def get_bookmark_ranges(bookmarks: List[Bookmark], total_pages: int, level: int = 1) -> List[Dict]:
    """
    根据书签获取页面范围
    
    Returns:
        包含页面范围信息的字典列表
    """
    ranges = []
    
    if level == 1:
        for i, bm in enumerate(bookmarks):
            if i < len(bookmarks) - 1:
                end_page = bookmarks[i + 1].page
            else:
                end_page = total_pages
            
            ranges.append({
                'title': bm.title,
                'folder': None,
                'folder_idx': None,
                'item_idx': i + 1,
                'start_page': bm.page,
                'end_page': end_page
            })
    
    elif level == 2:
        for idx, bm in enumerate(bookmarks):
            if bm.children:
                for i, child in enumerate(bm.children):
                    if i < len(bm.children) - 1:
                        end_page = bm.children[i + 1].page
                    else:
                        if idx < len(bookmarks) - 1:
                            end_page = bookmarks[idx + 1].page
                        else:
                            end_page = total_pages
                    
                    ranges.append({
                        'title': child.title,
                        'folder': sanitize_filename(bm.title),
                        'folder_idx': idx + 1,
                        'item_idx': i + 1,
                        'start_page': child.page,
                        'end_page': end_page
                    })
            else:
                if idx < len(bookmarks) - 1:
                    end_page = bookmarks[idx + 1].page
                else:
                    end_page = total_pages
                
                ranges.append({
                    'title': bm.title,
                    'folder': sanitize_filename(bm.title),
                    'folder_idx': idx + 1,
                    'item_idx': 1,
                    'start_page': bm.page,
                    'end_page': end_page
                })
    
    return ranges


def split_pdf(reader: PdfReader, start_page: int, end_page: int, output_path: Path) -> bool:
    """
    拆分PDF指定页面范围并保存
    """
    try:
        writer = PdfWriter()
        
        for page_num in range(start_page, end_page):
            if page_num < len(reader.pages):
                writer.add_page(reader.pages[page_num])
        
        if len(writer.pages) == 0:
            return False
        
        with open(output_path, 'wb') as f:
            writer.write(f)
        
        return True
    except Exception as e:
        print(f"    错误：保存PDF失败: {e}")
        return False


def process_pdf(pdf_path: Path, output_dir: Path, level: int = 1, flat: bool = False) -> bool:
    """
    处理单个PDF文件
    """
    print(f"\n{'='*60}")
    print(f"处理PDF: {pdf_path.name}")
    print(f"{'='*60}")
    
    try:
        reader = PdfReader(pdf_path)
    except Exception as e:
        print(f"  错误：无法打开PDF文件: {e}")
        return False
    
    total_pages = len(reader.pages)
    print(f"  总页数: {total_pages}")
    
    # 解析书签
    bookmarks = parse_outlines(reader)
    
    if not bookmarks:
        print(f"  警告：PDF没有书签，跳过处理")
        return False
    
    print(f"  第一级书签数: {len(bookmarks)}")
    
    # 显示书签结构
    print(f"  书签结构:")
    for bm in bookmarks:
        print(f"    - {bm.title} (第{bm.page + 1}页)")
        for child in bm.children:
            print(f"      - {child.title} (第{child.page + 1}页)")
    
    # 获取页面范围
    ranges = get_bookmark_ranges(bookmarks, total_pages, level)
    print(f"\n  将生成 {len(ranges)} 个PDF文件")
    
    # 为这个PDF创建输出目录
    pdf_name = pdf_path.stem
    pdf_output_dir = output_dir / sanitize_filename(pdf_name)
    pdf_output_dir.mkdir(parents=True, exist_ok=True)
    
    # 处理每个范围
    success_count = 0
    for i, range_info in enumerate(ranges):
        title = range_info['title']
        folder = range_info['folder']
        folder_idx = range_info['folder_idx']
        item_idx = range_info['item_idx']
        start_page = range_info['start_page']
        end_page = range_info['end_page']
        
        # 确保页码有效
        start_page = max(0, min(start_page, total_pages - 1))
        end_page = max(start_page + 1, min(end_page, total_pages))
        
        print(f"\n  [{i+1}/{len(ranges)}] {title}")
        print(f"       页面: 第{start_page + 1}页 - 第{end_page}页 (共{end_page - start_page}页)")
        
        # 确定输出路径（带序号）
        if flat:
            # 平铺模式
            if folder and level == 2:
                filename = f"{folder_idx:02d}_{folder}_{item_idx:02d}_{sanitize_filename(title)}.pdf"
            else:
                filename = f"{item_idx:02d}_{sanitize_filename(title)}.pdf"
            pdf_output_path = pdf_output_dir / filename
        else:
            # 层级模式
            if folder and level == 2:
                section_dir = pdf_output_dir / f"{folder_idx:02d}_{folder}"
                section_dir.mkdir(exist_ok=True)
                pdf_output_path = section_dir / f"{item_idx:02d}_{sanitize_filename(title)}.pdf"
            else:
                pdf_output_path = pdf_output_dir / f"{item_idx:02d}_{sanitize_filename(title)}.pdf"
        
        # 拆分并保存
        if split_pdf(reader, start_page, end_page, pdf_output_path):
            print(f"       -> {pdf_output_path.relative_to(output_dir)}")
            success_count += 1
        else:
            print(f"       -> 失败!")
    
    print(f"\n  ✓ 完成: {success_count}/{len(ranges)} 个文件")
    return success_count > 0


def main():
    parser = argparse.ArgumentParser(
        description='PDF按书签拆分工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
    # 按第一级书签拆分单个PDF
    python pdf_split_by_bookmark.py ./mybook.pdf ./output --level 1
    
    # 按第一二级书签拆分（第一级建文件夹，第二级生成PDF）
    python pdf_split_by_bookmark.py ./mybook.pdf ./output --level 2
    
    # 平铺模式：所有PDF放同一目录，方便ABBYY批量处理
    python pdf_split_by_bookmark.py ./mybook.pdf ./output --level 2 --flat
    
    # 批量处理文件夹中所有PDF
    python pdf_split_by_bookmark.py ./pdf_folder ./split_output --level 2 --flat
        """
    )
    
    parser.add_argument('input_path', type=str, 
                        help='PDF文件或文件夹路径')
    parser.add_argument('output_dir', type=str, 
                        help='输出目录路径')
    parser.add_argument('--level', type=int, choices=[1, 2], default=1,
                        help='拆分级别：1=按第一级书签，2=按第一二级书签（默认1）')
    parser.add_argument('--flat', action='store_true',
                        help='平铺模式：所有PDF输出到同一目录，不建子文件夹')
    
    args = parser.parse_args()
    
    # 处理路径
    input_path = Path(args.input_path)
    if not input_path.is_absolute():
        input_path = Path.cwd() / input_path
    
    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = Path.cwd() / output_dir
    
    # 验证输入路径
    if not input_path.exists():
        print(f"错误：输入路径不存在: {input_path}")
        sys.exit(1)
    
    # 创建输出目录
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("\n" + "=" * 70)
    print("   PDF按书签拆分工具")
    print("=" * 70)
    print(f"  输入路径: {input_path}")
    print(f"  输出目录: {output_dir}")
    print(f"  拆分级别: {args.level} ({'仅第一级书签' if args.level == 1 else '第一、二级书签'})")
    print(f"  平铺模式: {'是' if args.flat else '否'}")
    print("=" * 70)
    
    # 收集PDF文件
    pdf_files = []
    if input_path.is_file():
        if input_path.suffix.lower() == '.pdf':
            pdf_files.append(input_path)
        else:
            print(f"错误：输入文件不是PDF: {input_path}")
            sys.exit(1)
    else:
        pdf_files = list(input_path.glob('*.pdf'))
        pdf_files.extend(input_path.glob('*.PDF'))
        pdf_files = sorted(set(pdf_files))
    
    if not pdf_files:
        print("错误：未找到PDF文件")
        sys.exit(1)
    
    print(f"\n找到 {len(pdf_files)} 个PDF文件:")
    for pdf in pdf_files:
        print(f"  - {pdf.name}")
    
    # 处理每个PDF
    success_count = 0
    for pdf_file in pdf_files:
        if process_pdf(pdf_file, output_dir, args.level, args.flat):
            success_count += 1
    
    print("\n" + "=" * 70)
    print(f"  全部完成！")
    print(f"  成功处理: {success_count}/{len(pdf_files)} 个PDF")
    print(f"  输出目录: {output_dir}")
    print("=" * 70 + "\n")


if __name__ == '__main__':
    main()
