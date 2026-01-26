# tagless-html-to-markdown
A tag-independent, regex-driven hierarchy inference system.

将 HTML/文本内容按标题模式解析为结构化 Markdown。

不依赖 HTML 标签，通过正则识别中文标题层级（第X章、第X节、一、（一）等）。

## 安装

```bash
pip install beautifulsoup4 pyyaml
```

## 使用

所有命令在项目根目录下执行。

## 工作流

```
tagless-html-to-markdown/
├── data/                    # 输入：待转换的HTML文件
│   ├── 内科/
│   ├── 外科/
│   └── ...
├── output/                  # 输出：生成的MD文件
│   ├── 内科/
│   ├── 外科/
│   └── ...
└── workflow/                # [可选] PDF预处理中转站
    ├── 01_pdf/              #   原始PDF
    ├── 02_pdf_split/        #   拆分后的PDF
    └── 03_ocr_html/         #   OCR输出的HTML
```

**简单流程**（已有HTML）：

```
data/内科/*.html  →  main.py  →  output/内科/
```

**推荐流程**（从PDF开始）：

```
workflow/01_pdf/教材.pdf
    ↓ pdf_split_by_bookmark.py
workflow/02_pdf_split/*.pdf
    ↓ OCR软件（手动）
workflow/03_ocr_html/*.html  →  直接放入data/，或用html_organize.py整理后放入
    ↓
data/内科/*.html
    ↓ main.py
output/内科/
```

> OCR 输出的 HTML 如果文件名已经规范，可以直接放进 `data/`；如果需要按文件名前缀整理成文件夹结构，可以用 `html_organize.py`。

### 完整流程示例

```bash
# 1. 拆分PDF
python src/pdf_split_by_bookmark.py workflow/01_pdf/内科学.pdf workflow/02_pdf_split --level 2 --flat

# 2. OCR识别（手动，使用ABBYY等软件）
#    输入：workflow/02_pdf_split/*.pdf
#    输出：workflow/03_ocr_html/*.html

# 3. 整理HTML到data/（二选一）
#    方式A：直接复制
cp workflow/03_ocr_html/*.html data/内科/
#    方式B：用工具按文件名前缀整理
python src/html_organize.py workflow/03_ocr_html data/内科

# 4. 转换为Markdown
python src/main.py --input data/内科 --output "内科" --batch --split --level 3 --parser-type internal
```



## 核心功能：HTML → Markdown

```bash
python src/main.py --input data/内科 --output "内科" --batch --split --level 3 --parser-type internal
```

输出：

```
output/内科/
├── contents/     # 完整内容 MD
├── titles/       # 仅标题 MD
└── splits/       # 按标题拆分的 MD
```

## 使用示例

基本转换：

```bash
python src/main.py --input data/外科 --output "外科" --batch --split --level 3 --parser-type surgical
```

带 YAML 元数据：

```bash
python src/main.py --input data/眼科 --output "眼科" --batch --split --level 3 --yaml --tag "眼科学" --type "教材" --parser-type ophthalmology
```

教辅处理：

```bash
python src/main.py --input data/贺银成/内科 --output "贺银成/内科" --batch --split --level 3 --yaml --tag "内科学" --type "教辅" --parser-type surgical
```

习题处理（不拆分）：

```bash
python src/main.py --input data/心理习题集 --output "心理习题集" --batch --yaml --tags "医学心理学" --type "习题"
```

带图片处理：

```bash
python src/main.py --input data/局解 --output "局解带图片" --batch --split --level 3 --images --parser-type surgical
```

## 命令行参数

| 参数              | 简写   | 说明                |
| --------------- | ---- | ----------------- |
| `--input`       | `-i` | 输入文件/目录           |
| `--output`      | `-o` | 输出子目录             |
| `--batch`       | `-b` | 批量处理              |
| `--split`       | `-s` | 按标题拆分             |
| `--level`       | `-l` | 拆分级别 (1-6)        |
| `--images`      | `-m` | 处理图片              |
| `--yaml`        | `-y` | 添加 YAML 元数据       |
| `--tags`        |      | 标签（逗号分隔）          |
| `--type`        |      | 类型：教材/笔记/习题/总结/教辅 |
| `--parser-type` |      | 解析器类型             |


## 项目结构

```
tagless-html-to-md/
├── src/
│   ├── main.py                      # 主入口，命令行参数处理
│   ├── pdf_split_by_bookmark.py     # [附加] PDF按书签拆分
│   ├── html_organize.py             # [附加] HTML文件整理
│   │
│   ├── parsers/                     # 解析器（核心）
│   │   ├── html_parser.py           #   基础解析器 + 工厂类
│   │   ├── medical_html_parsers.py  #   医学专用解析器
│   │   └── markdown_parser.py       #   Markdown解析器
│   │
│   ├── processors/                  # 处理器
│   │   ├── paragraph_processor.py   #   HTML→MD 主逻辑
│   │   ├── split_processor.py       #   按标题拆分MD
│   │   ├── image_processor.py       #   图片提取和处理
│   │   └── yaml_processor.py        #   YAML元数据添加
│   │
│   └── utils/                       # 工具函数
│       ├── file_utils.py            #   文件读写操作
│       └── text_utils.py            #   文本处理函数
│
├── demo/                            # 输出展示(为避免侵权)
└── output/                          # 默认输出目录
```

## 模块说明

### parsers/ - 解析器

**html_parser.py**
- `TitlePatterns`: 标题模式管理，存储正则表达式列表
- `BaseHTMLParser`: 基础解析器，从HTML提取文本并识别标题层级
- `HTMLParserFactory`: 工厂类，根据文件名或参数创建对应解析器

**medical_html_parsers.py**
- 各专业解析器（继承 `BaseHTMLParser`），定义不同的标题正则模式
- 添加新解析器：创建新类 → 在 `HTMLParserFactory._get_parsers()` 注册

### processors/ - 处理器

**paragraph_processor.py**
- `process_file()`: 主入口，调用解析器处理HTML，输出 titles/ 和 contents/

**split_processor.py**
- `split_markdown_by_headings()`: 按标题级别拆分MD内容
- `process_split_file()`: 生成拆分文件和目录

**image_processor.py**
- `extract_images_from_html()`: 从HTML提取图片
- `sanitize_image_name()`: 清理文件名
- `update_image_references_in_file()`: 更新MD中的图片引用

**yaml_processor.py**
- `add_yaml_frontmatter()`: 向MD文件添加YAML头

### utils/ - 工具

**file_utils.py**
- `read_file()`, `write_file()`: 文件读写
- `list_files()`: 列出指定扩展名的文件
- `ensure_directory_exists()`: 创建目录

**text_utils.py**
- `split_text_by_punctuation()`: 按标点拆分文本
- `clean_content()`: 清理多余空行



## 添加新解析器

1. 在 `medical_html_parsers.py` 创建新类：

```python
class NewHTMLParser(BaseHTMLParser):
    def __init__(self):
        super().__init__()
        patterns = [
            {'hierarchy': 1, 'pattern': re.compile(r'^第.*章')},
            {'hierarchy': 2, 'pattern': re.compile(r'^第.*节')},
            # 更多模式...
        ]
        self.title_patterns.set_patterns(patterns)
```

2. 在 `html_parser.py` 的 `_get_parsers()` 注册：

```python
cls._parsers = {
    # ...
    'new_parser': NewHTMLParser,
}
```

3. 使用：

```bash
python src/main.py --input data/xxx --output xxx --parser-type new_parser
```



## 附加工具

详见上方「完整流程示例」。

**PDF 按书签拆分**（需要 `pip install pypdf`）

```bash
python src/pdf_split_by_bookmark.py <输入PDF> <输出目录> --level 2 --flat
```

**HTML 文件整理**

```bash
python src/html_organize.py <输入目录> <输出目录>
```

## TODO

- [ ] **递归处理子目录**：支持 `--recursive` 参数，递归扫描输入目录的子文件夹，并保持输出目录结构一致
  - 涉及：`file_utils.py`、`main.py`、`paragraph_processor.py`
- [ ] **解析器数据结构优化**：重构 `TitlePatterns` 和解析器继承体系
- [ ] **anki模块删除**：不符合当下认知体系

## License

MIT

