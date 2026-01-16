# Demo

示例 HTML 文件，用于测试工具。

## 使用

```bash
# 在项目根目录执行
python src/main.py --input demo/sample.html --output demo_output --split --level 3
```

## 预期输出

```
output/demo_output/
├── contents/
│   └── sample.md          # 完整内容
├── titles/
│   └── sample-title.md    # 仅标题
└── splits/
    └── sample_split/      # 按标题拆分
        ├── sample_00_目录.md
        ├── sample_01_第一章概述.md
        ├── sample_02_第一节基本概念.md
        └── ...
```
