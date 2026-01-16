"""
图片处理模块 - 放置于 src/processors/image_processor.py

功能：
1. 从HTML文件中提取图片并复制到pictures文件夹
2. 清理图片文件名（去除空格和特殊字符）
3. 更新MD文件中的图片引用
4. 修复已存在的图片文件名和MD引用

使用方式:
    # 处理HTML中的图片
    python main.py -i input.html -o output_dir --images
    
    # 修复已有的图片和MD文件
    python main.py -o output_dir --fix-images
"""

import os
import re
import shutil
from typing import List, Dict, Tuple, Optional
from bs4 import BeautifulSoup

from ..utils.file_utils import read_file, write_file, ensure_directory_exists


# ============================================================
# 文件名清理
# ============================================================

def sanitize_image_name(image_name: str, prefix: str = None) -> str:
    """
    清理图片文件名，使其在Obsidian中可以正常显示
    
    采用白名单策略：只保留安全字符，其他全部替换为下划线
    安全字符：中文、英文、数字、下划线、连字符
    
    Args:
        image_name: 原始图片文件名
        prefix: 可选前缀（如文件夹名），用于区分不同来源的图片
        
    Returns:
        str: 清理后的文件名
        
    Example:
        >>> sanitize_image_name("03_第一章20 头部-3.jpg")
        '03_第一章20_头部-3.jpg'
        >>> sanitize_image_name("02_绪论-3.jpg", prefix="局解")
        '局解_02_绪论-3.jpg'
    """
    base_name, ext = os.path.splitext(image_name)
    
    # 白名单：只保留中文、英文、数字、下划线、连字符
    sanitized = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9_\-]', '_', base_name)
    
    # 移除连续的下划线
    sanitized = re.sub(r'_+', '_', sanitized)
    
    # 移除首尾的下划线
    sanitized = sanitized.strip('_')
    
    # 如果清理后为空，用默认名称
    if not sanitized:
        sanitized = 'image'
    
    # 添加前缀
    if prefix:
        # 清理前缀（同样用白名单）
        clean_prefix = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9_\-]', '_', prefix)
        clean_prefix = re.sub(r'_+', '_', clean_prefix).strip('_')
        if clean_prefix:
            sanitized = f"{clean_prefix}_{sanitized}"
    
    return sanitized + ext.lower()


def needs_sanitize(filename: str) -> bool:
    """检查文件名是否需要清理（包含非白名单字符）"""
    base_name, _ = os.path.splitext(filename)
    # 如果包含白名单之外的字符，就需要清理
    return bool(re.search(r'[^\u4e00-\u9fa5a-zA-Z0-9_\-]', base_name))


# ============================================================
# HTML图片提取与处理
# ============================================================

def extract_images_from_html(html_file: str, prefix: str = None) -> List[Dict[str, str]]:
    """
    从HTML文件中提取所有图片信息
    
    Args:
        html_file: HTML文件路径
        prefix: 图片名称前缀
    
    Returns:
        List[Dict]: 包含图片信息的列表
    """
    content = read_file(html_file)
    soup = BeautifulSoup(content, 'html.parser')
    
    html_dir = os.path.dirname(html_file)
    images = []
    seen_srcs = set()
    
    for img in soup.find_all('img'):
        src = img.get('src', '')
        if not src or src in seen_srcs:
            continue
        
        seen_srcs.add(src)
        original_name = os.path.basename(src)
        sanitized_name = sanitize_image_name(original_name, prefix)
        
        if os.path.isabs(src):
            full_path = src
        else:
            full_path = os.path.normpath(os.path.join(html_dir, src))
        
        images.append({
            'original_src': src,
            'original_name': original_name,
            'sanitized_name': sanitized_name,
            'full_path': full_path
        })
    
    return images


def copy_images_to_folder(images: List[Dict[str, str]], output_dir: str) -> Dict[str, str]:
    """
    复制图片到指定文件夹，返回原始src到新文件名的映射
    """
    ensure_directory_exists(output_dir)
    
    src_to_new_name = {}
    stats = {'copied': 0, 'skipped': 0, 'missing': 0}
    
    for img_info in images:
        original_src = img_info['original_src']
        full_path = img_info['full_path']
        sanitized_name = img_info['sanitized_name']
        dest_path = os.path.join(output_dir, sanitized_name)
        
        if os.path.exists(full_path):
            try:
                if os.path.exists(dest_path):
                    if os.path.getsize(full_path) == os.path.getsize(dest_path):
                        src_to_new_name[original_src] = sanitized_name
                        stats['skipped'] += 1
                        continue
                
                shutil.copy2(full_path, dest_path)
                stats['copied'] += 1
                src_to_new_name[original_src] = sanitized_name
            except Exception as e:
                print(f"  复制失败 {full_path}: {e}")
        else:
            stats['missing'] += 1
            src_to_new_name[original_src] = sanitized_name
    
    print(f"  图片: 复制 {stats['copied']}, 跳过 {stats['skipped']}, 缺失 {stats['missing']}")
    return src_to_new_name


# ============================================================
# MD文件引用更新
# ============================================================

def update_image_references_in_file(md_file: str, name_mapping: Dict[str, str]) -> bool:
    """
    更新单个MD文件中的图片引用
    
    Args:
        md_file: MD文件路径
        name_mapping: 原始名称/路径 -> 新文件名 的映射
    
    Returns:
        bool: 是否有更新
    """
    try:
        content = read_file(md_file)
        original_content = content
        
        for original, new_name in name_mapping.items():
            # 转义正则特殊字符
            escaped = re.escape(original)
            
            # 匹配 ![alt](path) 格式，path中包含原始名称
            pattern = rf'!\[([^\]]*)\]\(([^)]*{escaped}[^)]*)\)'
            replacement = f'![{new_name}]({new_name})'
            content = re.sub(pattern, replacement, content)
        
        if content != original_content:
            write_file(md_file, content)
            return True
        return False
    except Exception as e:
        print(f"  更新失败 {md_file}: {e}")
        return False


def update_image_references_in_files(md_files: List[str], name_mapping: Dict[str, str]) -> int:
    """批量更新MD文件"""
    updated = 0
    for md_file in md_files:
        if os.path.exists(md_file) and update_image_references_in_file(md_file, name_mapping):
            updated += 1
    return updated


# ============================================================
# 修复功能 - 处理已存在的文件
# ============================================================

def find_images_needing_fix(pictures_dir: str) -> List[Tuple[str, str]]:
    """
    查找pictures文件夹中需要重命名的图片（只清理非法字符，不加前缀）
    
    Returns:
        List[(原文件名, 新文件名)]
    """
    results = []
    
    if not os.path.isdir(pictures_dir):
        return results
    
    for filename in os.listdir(pictures_dir):
        filepath = os.path.join(pictures_dir, filename)
        if os.path.isfile(filepath) and needs_sanitize(filename):
            # fix时不加前缀，只清理非法字符
            results.append((filename, sanitize_image_name(filename, prefix=None)))
    
    return results


def find_md_files_recursive(base_dir: str) -> List[str]:
    """递归查找所有MD文件"""
    md_files = []
    for root, dirs, files in os.walk(base_dir):
        # 跳过pictures文件夹
        if 'pictures' in dirs:
            dirs.remove('pictures')
        for f in files:
            if f.endswith('.md'):
                md_files.append(os.path.join(root, f))
    return md_files


def find_broken_refs_in_md(md_file: str) -> Dict[str, str]:
    """
    查找MD文件中带非法字符的图片引用，返回需要修复的映射
    （只清理非法字符，不加前缀）
    
    Returns:
        Dict[原文件名, 新文件名]
    """
    mapping = {}
    
    with open(md_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 匹配 ![alt](path) 格式
    pattern = r'!\[([^\]]*)\]\(([^)]+)\)'
    for match in re.finditer(pattern, content):
        path = match.group(2)
        filename = os.path.basename(path)
        
        if needs_sanitize(filename):
            # fix时不加前缀
            new_name = sanitize_image_name(filename, prefix=None)
            mapping[filename] = new_name
            if path != filename:
                mapping[path] = new_name
    
    return mapping


def rename_images_in_folder(pictures_dir: str, renames: List[Tuple[str, str]]) -> int:
    """重命名图片文件"""
    count = 0
    
    for old_name, new_name in renames:
        old_path = os.path.join(pictures_dir, old_name)
        new_path = os.path.join(pictures_dir, new_name)
        
        if not os.path.exists(old_path):
            continue
        
        try:
            if os.path.exists(new_path):
                if os.path.getsize(old_path) == os.path.getsize(new_path):
                    os.remove(old_path)  # 删除重复文件
                    print(f"  [删除重复] {old_name}")
                    count += 1
                    continue
                else:
                    # 添加数字后缀避免覆盖
                    base, ext = os.path.splitext(new_name)
                    i = 1
                    while os.path.exists(new_path):
                        new_name = f"{base}_{i}{ext}"
                        new_path = os.path.join(pictures_dir, new_name)
                        i += 1
            
            os.rename(old_path, new_path)
            print(f"  [重命名] {old_name} -> {new_name}")
            count += 1
        except Exception as e:
            print(f"  [失败] {old_name}: {e}")
    
    return count


def fix_existing_images(output_dir: str) -> Tuple[int, int]:
    """
    修复已存在的图片文件名和MD引用
    
    Args:
        output_dir: 输出目录（包含pictures文件夹和MD文件）
    
    Returns:
        Tuple[重命名的图片数, 更新的MD文件数]
    """
    pictures_dir = os.path.join(output_dir, 'pictures')
    
    print("\n[修复] 扫描需要修复的文件...")
    
    # 1. 查找需要重命名的图片
    renames = find_images_needing_fix(pictures_dir)
    print(f"  发现 {len(renames)} 个图片需要重命名")
    
    # 2. 查找所有MD文件
    md_files = find_md_files_recursive(output_dir)
    print(f"  发现 {len(md_files)} 个MD文件")
    
    # 3. 收集所有需要修复的映射
    name_mapping = {old: new for old, new in renames}
    
    for md_file in md_files:
        broken_refs = find_broken_refs_in_md(md_file)
        name_mapping.update(broken_refs)
    
    if not name_mapping:
        print("  没有需要修复的内容")
        return 0, 0
    
    print(f"  共 {len(name_mapping)} 个名称需要修复")
    
    # 4. 重命名图片
    renamed_count = 0
    if renames:
        print("\n[修复] 重命名图片文件...")
        renamed_count = rename_images_in_folder(pictures_dir, renames)
    
    # 5. 更新MD文件
    print("\n[修复] 更新MD文件引用...")
    updated_count = 0
    for md_file in md_files:
        if update_image_references_in_file(md_file, name_mapping):
            print(f"  [更新] {os.path.basename(md_file)}")
            updated_count += 1
    
    return renamed_count, updated_count


# ============================================================
# 主处理函数
# ============================================================

def get_prefix_from_output_dir(output_dir: str) -> str:
    """
    从输出目录路径提取前缀名
    
    Example:
        >>> get_prefix_from_output_dir("/path/to/output/局解带图片")
        '局解带图片'
        >>> get_prefix_from_output_dir("/path/to/output")
        ''
    """
    # 获取目录名
    dir_name = os.path.basename(os.path.normpath(output_dir))
    
    # 如果是默认的 output 目录，不加前缀
    if dir_name.lower() == 'output':
        return ''
    
    return dir_name


def process_images_for_html(html_file: str, output_dir: str, md_files: List[str] = None) -> Tuple[int, int]:
    """
    处理单个HTML文件的图片
    
    Args:
        html_file: HTML文件路径
        output_dir: 输出目录（目录名将作为图片前缀）
        md_files: 需要更新的MD文件列表
    
    Returns:
        Tuple[处理的图片数, 更新的MD文件数]
    """
    pictures_dir = os.path.join(output_dir, 'pictures')
    ensure_directory_exists(pictures_dir)
    
    # 从输出目录提取前缀
    prefix = get_prefix_from_output_dir(output_dir)
    if prefix:
        print(f"  图片前缀: {prefix}")
    
    images = extract_images_from_html(html_file, prefix)
    
    if not images:
        print(f"  未在 {os.path.basename(html_file)} 中找到图片")
        return 0, 0
    
    print(f"  在 {os.path.basename(html_file)} 中找到 {len(images)} 张图片")
    
    # 复制图片（自动重命名）
    src_mapping = copy_images_to_folder(images, pictures_dir)
    
    # 更新MD文件
    updated_count = 0
    if md_files:
        updated_count = update_image_references_in_files(md_files, src_mapping)
        print(f"  更新了 {updated_count} 个MD文件")
    
    return len(src_mapping), updated_count


def process_images_batch(html_files: List[str], output_dir: str, 
                         md_files_map: Dict[str, List[str]] = None) -> Tuple[int, int]:
    """
    批量处理多个HTML文件的图片
    
    Args:
        html_files: HTML文件列表
        output_dir: 输出目录（目录名将作为图片前缀）
        md_files_map: HTML文件到对应MD文件的映射
    """
    total_images = 0
    total_updated = 0
    
    for html_file in html_files:
        md_files = md_files_map.get(html_file, []) if md_files_map else None
        images_count, updated_count = process_images_for_html(html_file, output_dir, md_files)
        total_images += images_count
        total_updated += updated_count
    
    # 处理完成后，自动运行修复确保所有文件都正确
    print("\n[自动修复] 检查并修复遗漏的问题...")
    fix_renamed, fix_updated = fix_existing_images(output_dir)
    
    return total_images + fix_renamed, total_updated + fix_updated
