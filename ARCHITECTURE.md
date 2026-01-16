# 架构说明

## 调用关系

```
main.py
│
├─→ paragraph_processor.process_file()
│   └─→ HTMLParserFactory.create_parser()
│       └─→ BaseHTMLParser.parse_html()
│           └─→ TitlePatterns.match_title()
│
├─→ split_processor.split_by_headings()
│   └─→ process_split_file()
│       └─→ split_markdown_by_headings()
│
├─→ image_processor.process_images_batch()
│   ├─→ extract_images_from_html()
│   ├─→ copy_images_to_folder()
│   └─→ update_image_references_in_files()
│
└─→ yaml_processor.batch_add_yaml()
    └─→ add_yaml_frontmatter()
```

## 核心数据结构

### 1. TitlePatterns（标题模式）

位置：`parsers/html_parser.py`

```python
# 存储结构
self.patterns = [
    {'hierarchy': 1, 'pattern': re.compile(r'^第.*章')},
    {'hierarchy': 2, 'pattern': re.compile(r'^第.*节')},
    {'hierarchy': 3, 'pattern': re.compile(r'^[一二三四五六七八九十]+、')},
    ...
]

# hierarchy: 标题级别（对应MD的 #, ##, ### ...）
# pattern: 正则表达式，用于匹配文本开头
```

### 2. parse_html 返回值

位置：`parsers/html_parser.py` → `BaseHTMLParser.parse_html()`

```python
def parse_html(self, html_content: str) -> Tuple[List[str], List[str]]:
    ...
    return (md_content, titles_only)

# md_content: List[str]
#   完整Markdown内容的行列表
#   例：['# 第一章 概述', '', '这是正文...', '', '## 第一节', ...]

# titles_only: List[str]
#   仅标题的列表（带#号）
#   例：['# 第一章 概述', '## 第一节', '### 一、定义', ...]
```

### 3. split_markdown_by_headings 返回值

位置：`processors/split_processor.py`

```python
def split_markdown_by_headings(content: str, level: int) -> List[Dict]:
    ...
    return [
        {
            "level": 1,           # 标题级别（#的数量）
            "title": "第一章 概述", # 标题文本
            "content": "# 第一章 概述\n\n正文内容..."  # 完整内容（含标题行）
        },
        {
            "level": 2,
            "title": "第一节 绑论",
            "content": "## 第一节 绪论\n\n..."
        },
        ...
    ]
```

### 4. 图片信息结构

位置：`processors/image_processor.py` → `extract_images_from_html()`

```python
# 返回值
[
    {
        'original_src': 'images/图1.jpg',    # HTML中的原始路径
        'original_name': '图1.jpg',          # 原始文件名
        'sanitized_name': '局解_图1.jpg',    # 清理后的文件名
        'full_path': '/abs/path/images/图1.jpg'  # 绝对路径
    },
    ...
]

# src到新文件名的映射（用于更新MD引用）
{
    'images/图1.jpg': '局解_图1.jpg',
    'images/图2.jpg': '局解_图2.jpg',
    ...
}
```

### 5. YAML 元数据结构

位置：`processors/yaml_processor.py`

```python
metadata = {
    "Date": "2024-01-01 12:00:00",
    "aliases": "",
    "polish": False,
    "tags": ["内科学", "医学"],
    "type": "教材",           # 教材/笔记/习题/总结/教辅
    "source": [],
    "relation": [],
    "mastery": ""             # 熟悉/掌握/了解/陌生
}
```

## 数据流

### HTML → Markdown

```
HTML文件
    ↓
BeautifulSoup 提取元素（<p>, <h1>, <table>...）
    ↓
遍历元素，提取文本
    ↓
TitlePatterns 匹配标题模式
    ↓
判断：是标题？
    ├─ 是 → 生成 "# 标题文本"
    └─ 否 → 作为正文段落
    ↓
输出：(md_content[], titles_only[])
    ↓
写入 contents/xxx.md 和 titles/xxx-title.md
```

### Markdown 拆分

```
MD文件内容
    ↓
正则匹配所有 1~N 级标题
    ↓
按标题位置切分内容
    ↓
生成 [{level, title, content}, ...]
    ↓
遍历，为每个 section 生成文件
    ├─ 文件名：prefix_序号_safe_filename(title).md
    └─ 同时生成目录 TOC
    ↓
输出：splits/xxx_split/
```

## 文件输入输出

```
输入                          输出
─────────────────────────────────────────────────
data/内科/第一章.html    →    output/内科/
                              ├── contents/第一章.md
                              ├── titles/第一章-title.md
                              ├── splits/第一章_split/
                              │   ├── 第一章_00_目录.md
                              │   ├── 第一章_01_xxx.md
                              │   └── ...
                              └── pictures/
                                  ├── 内科_图1.jpg
                                  └── ...
```

## 解析器继承关系

```
BaseHTMLParser
├── MedicalInternalHTMLParser   (internal)
├── SurgicalHTMLParser          (surgical)
├── MedicalPsychologyHTMLParser (psychology)
├── DentalHTMLParser            (dental)
├── StatisticalHTMLParser       (statistical)
├── OphthalmologyHTMLParser     (ophthalmology)
├── NuclearHTMLParser           (nuclear)
├── UltrasoundHTMLParser        (ultrasound)
├── DiagnosticsHTMLParser       (diagnostics)
└── rqcenHTMLParser             (rqcen)

# 区别仅在于 __init__ 中设置不同的 title_patterns
```

## 潜在问题 / 技术债

1. **TitlePatterns 顺序敏感**：匹配到第一个就返回，顺序影响结果
2. **hierarchy 硬编码**：每个解析器手动定义层级对应关系
3. **split 只读第一层**：`list_files` 不递归
4. **processed_elements**：用 set 去重已处理元素，但跨调用不清理
