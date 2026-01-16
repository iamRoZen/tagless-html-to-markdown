import re
from typing import Tuple, List, Dict, Any
from bs4 import BeautifulSoup, NavigableString, Comment

from ..utils.text_utils import split_text_by_punctuation, clean_content, split_title_by_punctuation


class TitlePatterns:
    def __init__(self):
        # 默认标题模式（保持精简，只包含最基本的模式）
        self.default_patterns = [
            {'hierarchy': 1, 'pattern': re.compile(r'第.+章.*')},  # 章级标题
            {'hierarchy': 1, 'pattern': re.compile(r'第[一二三四五六七八九十]+章')},

            {'hierarchy': 2, 'pattern': re.compile(r'.*第[一二三四五六七八九十]+节.*')},  # 节级标题

            {'hierarchy': 3, 'pattern': re.compile(r'^[一二三四五六七八九十]+、.*')},  # 一、二、三等
            {'hierarchy': 3, 'pattern': re.compile(r'^附:\s')},  # 一、二、三等

            {'hierarchy': 3, 'pattern': re.compile(r'^（[一二三四五六七八九十]+）.*')},  # （一）（二）等
            {'hierarchy': 3, 'pattern': re.compile(r'^\([一二三四五六七八九十]+\).*')},  # (一)(二)等

            {'hierarchy': 3, 'pattern': re.compile(r'^[【\[［].*')},  # 【病因】等

            {'hierarchy': 4, 'pattern': re.compile(r'^[1-9][0-9]*[﹒\.].*')},  # 1﹒、2﹒等
            {'hierarchy': 4, 'pattern': re.compile(r'^\d\s.')},  # 1﹒、2﹒等

            {'hierarchy': 5, 'pattern': re.compile(r'^（[1-9][0-9]*.*）')},  # （1）（2）等
            {'hierarchy': 5, 'pattern': re.compile(r'^\([1-9][0-9]*.*\)')},  # (1)(2)等

            {'hierarchy': 6, 'pattern': re.compile(r'^\d+\s*[\)）]')},  # 匹配形如 "1) 胆固醇的代谢" 的标题
        ]
        self.patterns = self.default_patterns.copy()
    
    def set_patterns(self, patterns):
        """设置自定义标题模式（完全替换现有模式）"""
        self.patterns = patterns
    
    def add_pattern(self, hierarchy, pattern_re):
        """添加一个标题模式"""
        self.patterns.append({'hierarchy': hierarchy, 'pattern': pattern_re})
    
    def reset_patterns(self):
        """重置为默认标题模式"""
        self.patterns = self.default_patterns.copy()
    
    def match_title(self, text):
        """检查文本是否匹配任一标题模式，返回匹配的层级或0"""
        for pattern in self.patterns:
            if pattern['pattern'].match(text):
                return pattern['hierarchy']
        return 0


class BaseHTMLParser:
    def __init__(self):
        # 创建默认的标题模式对象
        self.title_patterns = TitlePatterns()
        self.processed_elements = set()
    
    def parse_html(self, html_content: str) -> Tuple[List[str], List[str]]:
        """解析HTML内容，返回Markdown内容和标题"""
        soup = BeautifulSoup(html_content, "html.parser")
        body = soup.body if soup.body else soup
        
        # 获取元素
        elements = self._get_elements(body)
        
        # 处理元素
        md_content, titles_only = self._process_elements(elements)
        
        # 清理连续的空行和多余的空白
        cleaned_content = clean_content(md_content)
        
        return cleaned_content, titles_only
    
    def _get_elements(self, body):
        """获取需要处理的HTML元素，子类可覆盖此方法"""
        return body.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'p', 'table', 'ul', 'ol', 'li', 'img'])
    
    def _process_elements(self, elements):
        """处理HTML元素，转换为Markdown，优化标题和正文的识别"""
        md_content = []
        titles_only = []
        
        for element in elements:
            # 跳过已处理的元素
            if element in self.processed_elements:
                continue
            
            # 处理特定元素
            if element.name == 'img':
                self._process_image(element, md_content)
            elif element.name == 'table':
                self._process_table(element, md_content)
            elif element.name in ['ul', 'ol']:
                self._process_list_container(element)
            elif element.name == 'li':
                self._process_list_item(element, md_content)
            else:
                # 获取文本内容
                text = element.text.strip()
                if not text:
                    continue
                
                # 检查是否为标题
                is_title, title_hierarchy, title_text = self._extract_title(text)
                
                if is_title:
                    title_md = f"{'#' * title_hierarchy} {title_text}"
                    md_content.append(f"\n{title_md}\n")
                    titles_only.append(title_md)
                    
                    # 如果剩余有内容，作为正文处理
                    remaining = text[len(title_text):].strip()
                    if remaining:
                        self._process_paragraph_content(remaining, md_content)
                else:
                    # 不是标题，作为正文处理
                    self._process_paragraph_content(text, md_content)
        
        return md_content, titles_only
        
    def _extract_title(self, text):
        """提取标题，返回(是否为标题, 标题层级, 标题文本)"""
        # 检查是否匹配任一标题模式
        for pattern in self.title_patterns.patterns:
            match = pattern['pattern'].match(text)
            if match:
              
                # 分割标题文本
                title_parts = split_title_by_punctuation(text)
                
                # 取第一部分作为标题
                if title_parts:
                    return True, pattern['hierarchy'], title_parts[0].strip()
                else:
                    return True, pattern['hierarchy'], text.strip()
        
        # 不是标题
        return False, 0, None
    
    def _process_image(self, element, md_content):
        """处理图片元素"""
        if 'src' in element.attrs:
            src = element.get('src', '')
            alt = element.get('alt', '')
            md_content.append(f'![{alt}]({src})')
    
    def _process_table(self, element, md_content):
        """处理表格元素"""
        self.processed_elements.add(element)
        
        table_md = []
        headers = element.find_all('th')
        
        if headers:
            table_md.append('| ' + ' | '.join([th.text.strip() for th in headers]) + ' |')
            table_md.append('| ' + ' | '.join(['---' for _ in headers]) + ' |')
        else:
            first_row = element.find('tr')
            if first_row:
                cells = first_row.find_all('td')
                table_md.append('| ' + ' | '.join([cell.text.strip() for cell in cells]) + ' |')
                table_md.append('| ' + ' | '.join(['---' for _ in cells]) + ' |')
                rows = element.find_all('tr')[1:]
            else:
                rows = element.find_all('tr')
        
        for row in (element.find_all('tr')[1:] if headers else rows):
            cells = row.find_all('td')
            for cell in cells:
                for child in cell.find_all():
                    self.processed_elements.add(child)
            table_md.append('| ' + ' | '.join([cell.text.strip() for cell in cells]) + ' |')
        
        md_content.append('\n' + '\n'.join(table_md) + '\n')
    
    def _process_list_container(self, element):
        """处理列表容器"""
        for li in element.find_all('li', recursive=False):
            self.processed_elements.add(li)
    
    def _process_list_item(self, element, md_content):
        """处理列表项"""
        self.processed_elements.add(element)
        md_content.append(f"- {element.text.strip()}")
    
    def _process_paragraph_content(self, text, md_content):
        """处理段落内容，确保不会混入标题"""
        md_content.append("\n")
        split_parts = split_text_by_punctuation(text)
        for part in split_parts:
            if part.strip():
                md_content.append(part.strip())
        md_content.append("\n")

    def _split_sentences(self, text):
        """将文本分割成句子"""
        sentences = []
        start = 0
        for i in range(len(text)):
            if text[i] in '。？！：；"\n':
                sentences.append(text[start:i+1].strip())
                start = i + 1
        
        if start < len(text):
            sentences.append(text[start:].strip())
        
        return sentences


# ============================================================
#                    工厂类（简化版）
# ============================================================
# 添加新 parser 的步骤：
# 1. 在 medical_html_parsers.py 中创建新类
# 2. 在下面的 PARSERS 字典中加一行
# 3. main.py 不用改（会自动获取可用列表）
# ============================================================

class HTMLParserFactory:
    
    # 解析器注册表（集中管理）
    _parsers = None
    
    @classmethod
    def _get_parsers(cls):
        """懒加载解析器字典，避免循环导入"""
        if cls._parsers is None:
            from .medical_html_parsers import (
                MedicalInternalHTMLParser, 
                MedicalPsychologyHTMLParser, 
                DentalHTMLParser, 
                StatisticalHTMLParser, 
                SurgicalHTMLParser, 
                OphthalmologyHTMLParser, 
                NuclearHTMLParser, 
                UltrasoundHTMLParser, 
                DiagnosticsHTMLParser, 
                rqcenHTMLParser
            )
            
            # ========== 在这里注册新的 parser ==========
            cls._parsers = {
                'default': BaseHTMLParser,
                'internal': MedicalInternalHTMLParser,
                'psychology': MedicalPsychologyHTMLParser,
                'dental': DentalHTMLParser,
                'statistical': StatisticalHTMLParser,
                'surgical': SurgicalHTMLParser,
                'ophthalmology': OphthalmologyHTMLParser,
                'nuclear': NuclearHTMLParser,
                'ultrasound': UltrasoundHTMLParser,
                'diagnostics': DiagnosticsHTMLParser,
                'rqcen': rqcenHTMLParser,
                # 'new_parser': NewHTMLParser,  # 添加新的就加一行
            }
            # ==========================================
            
        return cls._parsers
    
    @staticmethod
    def get_available_types():
        """获取所有可用的解析器类型（给 main.py 用）"""
        return list(HTMLParserFactory._get_parsers().keys())
    
    @staticmethod
    def create_parser(filename=None, content=None, parser_type=None):
        """创建解析器"""
        parsers = HTMLParserFactory._get_parsers()
        
        # 如果指定了类型
        if parser_type and parser_type in parsers:
            return parsers[parser_type]()
        
        # 根据文件名自动推断
        if filename:
            filename_mapping = {
                '内科学': 'internal',
                '医学心理学': 'psychology',
                '口腔': 'dental',
                '统计': 'statistical',
                '概率': 'statistical',
                '外科学': 'surgical',
                '眼科': 'ophthalmology',
                '核医学': 'nuclear',
                '超声': 'ultrasound',
                '诊断': 'diagnostics',
            }
            for keyword, parser_name in filename_mapping.items():
                if keyword in filename:
                    return parsers[parser_name]()
        
        # 默认返回基础解析器
        return BaseHTMLParser()
