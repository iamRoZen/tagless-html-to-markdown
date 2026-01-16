import re
from .html_parser import BaseHTMLParser, TitlePatterns
from bs4 import BeautifulSoup
from ..utils.text_utils import split_text_by_punctuation, clean_content

class MedicalInternalHTMLParser(BaseHTMLParser):
    def __init__(self):
        super().__init__()
        # 创建内科学专用的标题模式集（完全替换默认模式）
        internal_patterns = [
            {'hierarchy': 1, 'pattern': re.compile(r'^第.*章')},  # 匹配形如 "第四十四章 胆道疾病" 的标题
            {'hierarchy': 2, 'pattern': re.compile(r'^第.*节')},  # 匹配形如 "第一节 | 解剖生理概要" 的标题
            {'hierarchy': 2, 'pattern': re.compile(r'^［附］')},  # ［附］" 的标题

            {'hierarchy': 3, 'pattern': re.compile(r'^[一二三四五六七八九十]+、\s+.*')},  # 匹配形如 "一、 胆道系统的应用解剖" 的标题

            {'hierarchy': 3, 'pattern': re.compile(r'^[【\[［].*')},  # 【病因】等

            {'hierarchy': 4, 'pattern': re.compile(r'^\（[一二三四五六七八九十]+\s*\）')},  # 匹配形如 "（一） 肝内胆管" 的标题
            {'hierarchy': 4, 'pattern': re.compile(r'^\([一二三四五六七八九十]+\s*\)')},  # (一)(二)等
            
            {'hierarchy': 5, 'pattern': re.compile(r'^[1-9][0-9]*[﹒\.]\s+.*')},  # 匹配形如 "1﹒ 胆汁的分泌和功能" 的标题
            {'hierarchy': 5, 'pattern': re.compile(r'^[1-9][0-9]*[﹒\.].*')},  # 匹配形如 "1﹒ 胆汁的分泌和功能" 的标题
            {'hierarchy': 5, 'pattern': re.compile(r'^\d\s.')},  # 1﹒、2﹒等

            {'hierarchy': 6, 'pattern': re.compile(r'^（\d+\s*）\s*.*')},  # 匹配形如 "（1） 胆固醇的代谢" 的标题
            {'hierarchy': 6, 'pattern': re.compile(r'^\([1-9][0-9]*\s*\)\s+.*')},  # 匹配形如 "(1) 胆固醇的代谢" 的标题

            {'hierarchy': 7, 'pattern': re.compile(r'^\d+\s*[\)）]\s*.*')},  

        ]

        # 完全替换默认模式
        self.title_patterns.set_patterns(internal_patterns)


class SurgicalHTMLParser(BaseHTMLParser):
    def __init__(self):
        super().__init__()
        
        # 创建外科学专用的标题模式集
        surgical_patterns = [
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
        
        self.title_patterns.set_patterns(surgical_patterns)


class MedicalPsychologyHTMLParser(BaseHTMLParser):
    def __init__(self):
        super().__init__()
        
        # 创建心理学专用的标题模式集（完全替换默认模式）
        psychology_patterns = [
            {'hierarchy': 1, 'pattern': re.compile(r'^第[一二三四五六七八九十]+章')},

            {'hierarchy': 2, 'pattern': re.compile(r'^.第[一二三四五六七八九十]+节')},

            {'hierarchy': 3, 'pattern': re.compile(r'^[一二三四五六七八九十]+、')},

            {'hierarchy': 4, 'pattern': re.compile(r'^（[一二三四五六七八九十]+）')},
            {'hierarchy': 4, 'pattern': re.compile(r'^\([一二三四五六七八九十]+\)')},
            {'hierarchy': 4, 'pattern': re.compile(r'^（-）')},
            {'hierarchy': 4, 'pattern': re.compile(r'^\(-\)')},
            {'hierarchy': 4, 'pattern': re.compile(r'^\(Ξ\)')},
            {'hierarchy': 4, 'pattern': re.compile(r'^（Ξ）')},
            {'hierarchy': 4, 'pattern': re.compile(r'^【.*】.*')},  # 【病因】等

            {'hierarchy': 5, 'pattern': re.compile(r'^\d+\.\s*根据')},
            {'hierarchy': 5, 'pattern': re.compile(r'^\d+\.\s*鉴别')},
            {'hierarchy': 5, 'pattern': re.compile(r'^\d+\.\s')},
            {'hierarchy': 5, 'pattern': re.compile(r'^\d+\s\.')},
            {'hierarchy': 5, 'pattern': re.compile(r'^\d+.[\u4e00-\u9fa5]')},

            {'hierarchy': 6, 'pattern': re.compile(r'^（\d+）')},
            {'hierarchy': 6, 'pattern': re.compile(r'^\(\d+\)[\u4e00-\u9fa5]')},
            {'hierarchy': 6, 'pattern': re.compile(r'^[①②③④⑤⑥⑦⑧⑨]')}

        ]
        
        # 完全替换默认模式
        self.title_patterns.set_patterns(psychology_patterns)
        
# 可以轻松添加更多的专用解析器
class DentalHTMLParser(BaseHTMLParser):
    def __init__(self):
        super().__init__()
        
        # 创建口腔医学专用的标题模式集
        dental_patterns = [
            {'hierarchy': 1, 'pattern': re.compile(r'^第[一二三四五六七八九十]+章')},
            {'hierarchy': 2, 'pattern': re.compile(r'^第[一二三四五六七八九十]+节')},
            # 口腔医学特有的其他标题模式
        ]
        
        # 完全替换默认模式
        self.title_patterns.set_patterns(dental_patterns)


class StatisticalHTMLParser(BaseHTMLParser):
    def __init__(self):
        super().__init__()
        
        # 创建统计学专用的标题模式集
        statistical_patterns = [
            # 章级标题 - 第X章XXX
            {'hierarchy': 1, 'pattern': re.compile(r'^第[一二三四五六七八九十\d]+章\s*[^，。；？！]+')},
            
            # 节级标题 - 第X节XXX
            {'hierarchy': 2, 'pattern': re.compile(r'^第[一二三四五六七八九十\d]+节\s*[^，。；？！]+')},
            
            # 小节标题1 - 一、二、三、等
            {'hierarchy': 3, 'pattern': re.compile(r'^[一二三四五六七八九十]+、')},
            
            # 小节标题3 - （一）（二）（三）等
            {'hierarchy': 4, 'pattern': re.compile(r'^（[一二三四五六七八九十]+）')},
            {'hierarchy': 4, 'pattern': re.compile(r'^\([一二三四五六七八九十]+\)')},
            {'hierarchy': 4, 'pattern': re.compile(r'^（-）')},
            {'hierarchy': 4, 'pattern': re.compile(r'^\(-\)')},
            {'hierarchy': 4, 'pattern': re.compile(r'^\(Ξ\)')},
            {'hierarchy': 4, 'pattern': re.compile(r'^（Ξ）')},
            {'hierarchy': 4, 'pattern': re.compile(r'^(—)')},

            
            # 小节标题4 - 1）2）3）等 或 (1)(2)(3)等
            {'hierarchy': 5, 'pattern': re.compile(r'^\d+\s*.[\u4e00-\u9fa5]')},
            {'hierarchy': 5, 'pattern': re.compile(r'^（\d+）')},
            {'hierarchy': 5, 'pattern': re.compile(r'^\(\d+\)')},
            
            # 常见统计题目标题 - 例4-1, 习题, 练习等
            {'hierarchy': 6, 'pattern': re.compile(r'^例\d+-\d+')},
            {'hierarchy': 2, 'pattern': re.compile(r'^习\s*题')},
            {'hierarchy': 3, 'pattern': re.compile(r'^[（\(]\s*习\s*题\s*[）\)]')}

        ]
        
        # 完全替换默认模式
        self.title_patterns.set_patterns(statistical_patterns)


class OphthalmologyHTMLParser(BaseHTMLParser):
    def __init__(self):
        super().__init__()
        internal_patterns = [
            {'hierarchy': 1, 'pattern': re.compile(r'^第.*章')},  # 匹配形如 "第四十四章 胆道疾病" 的标题
            {'hierarchy': 2, 'pattern': re.compile(r'^第.*节')},  # 匹配形如 "第一节 | 解剖生理概要" 的标题
            {'hierarchy': 2, 'pattern': re.compile(r'^［附］')},  # ［附］" 的标题

            {'hierarchy': 3, 'pattern': re.compile(r'^[一二三四五六七八九十]+、\s+.*')},  # 匹配形如 "一、 胆道系统的应用解剖" 的标题

            {'hierarchy': 4, 'pattern': re.compile(r'^【.*】.*')},  # 【病因】等
            {'hierarchy': 4, 'pattern': re.compile(r'^\【.*\】')},  # 匹配形如 "【病因】" 的标题
            {'hierarchy': 4, 'pattern': re.compile(r'^\（[一二三四五六七八九十]+\s*\）')},  # 匹配形如 "（一） 肝内胆管" 的标题
            {'hierarchy': 4, 'pattern': re.compile(r'^\([一二三四五六七八九十]+\s*\)')},  # (一)(二)等

            {'hierarchy': 5, 'pattern': re.compile(r'^[1-9][0-9]*[﹒\.]\s+.*')},  # 匹配形如 "1﹒ 胆汁的分泌和功能" 的标题
            {'hierarchy': 5, 'pattern': re.compile(r'^[1-9][0-9]*[﹒\.].*')},  # 匹配形如 "1﹒ 胆汁的分泌和功能" 的标题
            {'hierarchy': 5, 'pattern': re.compile(r'^\d\s.')},  # 1﹒、2﹒等

            {'hierarchy': 6, 'pattern': re.compile(r'^\（[1-9][0-9]*\）\s+.*')},  # 匹配形如 "（1） 胆固醇的代谢" 的标题
            {'hierarchy': 6, 'pattern': re.compile(r'^\([1-9][0-9]*\)\s+.*')},  # 匹配形如 "(1) 胆固醇的代谢" 的标题

            {'hierarchy': 7, 'pattern': re.compile(r'^\d+\s*\)\s+.*')},  # 匹配形如 "1) 胆固醇的代谢" 的标题
            {'hierarchy': 7, 'pattern': re.compile(r'^\d+\s*）\s+.*')},  # 匹配形如 "1) 胆固醇的代谢" 的标题
        ]

        # 完全替换默认模式
        self.title_patterns.set_patterns(internal_patterns)


class NuclearHTMLParser(BaseHTMLParser):
    def __init__(self):
        super().__init__()
        internal_patterns = [
            {'hierarchy': 1, 'pattern': re.compile(r'^第.*章')},  # 匹配形如 "第四十四章 胆道疾病" 的标题
            {'hierarchy': 2, 'pattern': re.compile(r'^第.*节')},  # 匹配形如 "第一节 | 解剖生理概要" 的标题
            {'hierarchy': 2, 'pattern': re.compile(r'^［附］')},  # ［附］" 的标题
            {'hierarchy': 2, 'pattern': re.compile(r'^思考题')},  # ［附］" 的标题


            {'hierarchy': 3, 'pattern': re.compile(r'^[一二三四五六七八九十]+、\s+.*')},  # 匹配形如 "一、 胆道系统的应用解剖" 的标题

            {'hierarchy': 4, 'pattern': re.compile(r'^【.*】.*')},  # 【病因】等
            {'hierarchy': 4, 'pattern': re.compile(r'^\【.*\】')},  # 匹配形如 "【病因】" 的标题
            {'hierarchy': 4, 'pattern': re.compile(r'^\（[一二三四五六七八九十]+\s*\）')},  # 匹配形如 "（一） 肝内胆管" 的标题
            {'hierarchy': 4, 'pattern': re.compile(r'^\([一二三四五六七八九十]+\s*\)')},  # (一)(二)等

            {'hierarchy': 5, 'pattern': re.compile(r'^[1-9][0-9]*[﹒\.]\s+.*')},  # 匹配形如 "1﹒ 胆汁的分泌和功能" 的标题
            {'hierarchy': 5, 'pattern': re.compile(r'^[1-9][0-9]*[﹒\.].*')},  # 匹配形如 "1﹒ 胆汁的分泌和功能" 的标题
            {'hierarchy': 5, 'pattern': re.compile(r'^\d\s.')},  # 1﹒、2﹒等

            {'hierarchy': 6, 'pattern': re.compile(r'^\（[1-9][0-9]*\）\s+.*')},  # 匹配形如 "（1） 胆固醇的代谢" 的标题
            {'hierarchy': 6, 'pattern': re.compile(r'^\([1-9][0-9]*\)\s+.*')},  # 匹配形如 "(1) 胆固醇的代谢" 的标题

            {'hierarchy': 7, 'pattern': re.compile(r'^\d+\s*\)\s+.*')},  # 匹配形如 "1) 胆固醇的代谢" 的标题
            {'hierarchy': 7, 'pattern': re.compile(r'^\d+\s*）\s+.*')},  # 匹配形如 "1) 胆固醇的代谢" 的标题
        ]

        # 完全替换默认模式
        self.title_patterns.set_patterns(internal_patterns)

class UltrasoundHTMLParser(BaseHTMLParser):
    def __init__(self):
        super().__init__()
        
        psychology_patterns = [
            {'hierarchy': 1, 'pattern': re.compile(r'^第[一二三四五六七八九十]+章')},

            {'hierarchy': 2, 'pattern': re.compile(r'^第[一二三四五六七八九十]+节')},

            {'hierarchy': 3, 'pattern': re.compile(r'^[一二三四五六七八九十]+、')},

            {'hierarchy': 4, 'pattern': re.compile(r'^【.*】.*')}, 
            {'hierarchy': 4, 'pattern': re.compile(r'^\【.*\】')},  
            {'hierarchy': 4, 'pattern': re.compile(r'^\［.*\】')},  

            {'hierarchy': 5, 'pattern': re.compile(r'^（[一二三四五六七八九十]+）')},
            {'hierarchy': 5, 'pattern': re.compile(r'^\([一二三四五六七八九十]+\)')},
            {'hierarchy': 5, 'pattern': re.compile(r'^（-）')},
            {'hierarchy': 5, 'pattern': re.compile(r'^\(-\)')},
            {'hierarchy': 5, 'pattern': re.compile(r'^\(Ξ\)')},
            {'hierarchy': 5, 'pattern': re.compile(r'^（Ξ）')},
            {'hierarchy': 5, 'pattern': re.compile(r'^\(―\)')},

            {'hierarchy': 6, 'pattern': re.compile(r'^\d+\.\s*根据')},
            {'hierarchy': 6, 'pattern': re.compile(r'^\d+\.\s*鉴别')},
            {'hierarchy': 6, 'pattern': re.compile(r'^\d+\.\s')},
            {'hierarchy': 6, 'pattern': re.compile(r'^\d+\s+\.')},
            {'hierarchy': 6, 'pattern': re.compile(r'^\d+.[\u4e00-\u9fa5]')},

            {'hierarchy': 7, 'pattern': re.compile(r'^（\d+）')},
            {'hierarchy': 7, 'pattern': re.compile(r'^\(\d+\)\s*[\u4e00-\u9fa5]')},
            {'hierarchy': 7, 'pattern': re.compile(r'^\(I\)\s*[\u4e00-\u9fa5]')},
            {'hierarchy': 7, 'pattern': re.compile(r'^\(\d\s*\)\s*')},


        ]
        
        # 完全替换默认模式
        self.title_patterns.set_patterns(psychology_patterns)

class DiagnosticsHTMLParser(BaseHTMLParser):
    def __init__(self):
        super().__init__()
        # 创建内科学专用的标题模式集（完全替换默认模式）
        internal_patterns = [
            {'hierarchy': 1, 'pattern': re.compile(r'第.*章')},  # 匹配形如 "第四十四章 胆道疾病" 的标题
            
            {'hierarchy': 2, 'pattern': re.compile(r'^第.*节')},  # 匹配形如 "第一节 | 解剖生理概要" 的标题
            {'hierarchy': 2, 'pattern': re.compile(r'^［附］')},  # ［附］" 的标题

            {'hierarchy': 3, 'pattern': re.compile(r'^[一二三四五六七八九十]+、\s+.*')},  # 匹配形如 "一、 胆道系统的应用解剖" 的标题

            {'hierarchy': 4, 'pattern': re.compile(r'^【.*】.*')},  # 【病因】等
            {'hierarchy': 4, 'pattern': re.compile(r'^\【.*\】')},  # 匹配形如 "【病因】" 的标题
            
            {'hierarchy': 4, 'pattern': re.compile(r'^\（[一二三四五六七八九十]+\s*\）')},  # 匹配形如 "（一） 肝内胆管" 的标题
            {'hierarchy': 4, 'pattern': re.compile(r'^\([一二三四五六七八九十]+\s*\)')},  # (一)(二)等
            
            {'hierarchy': 5, 'pattern': re.compile(r'^[1-9][0-9]*[﹒\.]\s+.*')},  # 匹配形如 "1﹒ 胆汁的分泌和功能" 的标题
            {'hierarchy': 5, 'pattern': re.compile(r'^[1-9][0-9]*[﹒\.].*')},  # 匹配形如 "1﹒ 胆汁的分泌和功能" 的标题
            {'hierarchy': 5, 'pattern': re.compile(r'^\d\s.')},  # 1﹒、2﹒等

            {'hierarchy': 6, 'pattern': re.compile(r'^（\d+\s*）\s*.*')},  # 匹配形如 "（1） 胆固醇的代谢" 的标题
            {'hierarchy': 6, 'pattern': re.compile(r'^\([1-9][0-9]*\s*\)\s+.*')},  # 匹配形如 "(1) 胆固醇的代谢" 的标题

            {'hierarchy': 7, 'pattern': re.compile(r'^\d+\s*[\)）]\s*.*')},  # 匹配形如 "1) 胆固醇的代谢" 的标题

        ]

        # 完全替换默认模式
        self.title_patterns.set_patterns(internal_patterns)

class rqcenHTMLParser(BaseHTMLParser):
    def __init__(self):
        super().__init__()
        # 创建rqcen专用的标题模式集（完全替换默认模式）
        internal_patterns = [
            {'hierarchy': 1, 'pattern': re.compile(r'^第.*章')},  # 匹配形如 "第四十四章 胆道疾病" 的标题
            {'hierarchy': 2, 'pattern': re.compile(r'^\d+\.\d+')},  # 匹配形如 "第一节 | 解剖生理概要" 的标题

            {'hierarchy': 3, 'pattern': re.compile(r'^\d+\.\d+.\d+')},  # 匹配形如 "一、 胆道系统的应用解剖" 的标题
            {'hierarchy': 3, 'pattern': re.compile(r'^小结')},  # 匹配形如 "一、 胆道系统的应用解剖" 的标题

            {'hierarchy': 4, 'pattern': re.compile(r'^（\d+\s*）\s*.*')},  # 匹配形如 "（1） 胆固醇的代谢" 的标题
            {'hierarchy': 4, 'pattern': re.compile(r'^\(\d+\s*\)\s+.*')},  # 匹配形如 "(1) 胆固醇的代谢" 的标题

        ]

        # 完全替换默认模式
        self.title_patterns.set_patterns(internal_patterns)
