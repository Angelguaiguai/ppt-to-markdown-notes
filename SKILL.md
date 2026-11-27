---
name: ppt-to-markdown-notes
description: Convert classroom or lecture PPT/PPTX files into note-style Markdown organized by knowledge points (not by slide number), with LaTeX formulas, cropped diagram images, and a Yuque-importable ZIP package. Use when the user asks to convert PPT slides to Markdown/notes, wants formulas in LaTeX, wants diagram images preserved, or wants the result importable into Yuque (语雀). Also handles the recurring workflow of batch-converting multiple chapters with consistent conventions.
agent_created: true
---

# PPT 转笔记式 Markdown

## Overview

把课堂 PPT/PPTX 课件转换成**笔记式 Markdown**：按知识点分标题（不写"第 N 页"），公式用 LaTeX，图形裁剪为 ASCII 命名的图片，并额外生成一个可直接导入语雀的 ZIP 包。本 skill 固化了一套经过多章课件验证的流程与约定，保证多章之间格式一致。

## When to Use

- 用户要求把 `.ppt` / `.pptx` 转成 `.md`、笔记、Markdown 文档
- 用户提到公式用 LaTeX、图片要能导入语雀 / Yuque
- 用户批量转换多章课件，需要统一风格
- 课件含大量示意图、流程图、表格、公式（含 OLE 公式对象）

## 目录与命名约定（必须遵守）

给定课件 `D:\...\ppt\第X章 标题.ppt`，输出到同级 `md\` 目录：

```
md/
├── 第X章 标题.md              # 成品：笔记式 Markdown
├── 第X章 标题_语雀导入包.zip   # 成品：语雀导入包（md 在根 + images_chX/）
├── images_chX/
│   └── fig01.png ...           # 纯 ASCII 文件名，两位序号
└── temp/chX/
    ├── inspect/slides.md       # slidep 提取的逐页文字
    ├── slides/slide_01.png     # 全部页面渲染图
    ├── contact.png             # 缩略图总览
    └── crops_preview*.png      # 裁剪预览拼图
```

- 章节 key 用 `ch2`/`ch5`/`ch9` 形式；图片目录 `images_chX` 与章节对应（第1章可沿用 `images/`）。
- 图片一律 `fig01.png`、`fig02.png` … 纯 ASCII，**不用中文文件名**。
- Markdown 中图片路径统一用**正斜杠**：`images_chX/fig01.png`。
- ZIP 包根目录直接放 `.md` 文件 + `images_chX/` 文件夹，不要用外层文件夹包裹。

## Workflow

按顺序执行，勿跳步。每章都建任务清单跟踪（提取 → 裁剪 → 生成）。

### Step 1：提取文字与渲染页面

先确认 `slidep` 可用（`which slidep`）。然后：

1. `slidep inspect "<ppt>" --out "<temp>/chX/inspect"` → 得到 `slides.md`（逐页文字 + 元素坐标）。
2. 读取 `slides.md` 头部确认**提取坐标基准**（常见 960×720、1280×720、1440×1080）。
3. `slidep screenshot` 逐页渲染全部页面到 `<temp>/chX/slides/slide_NN.png`。
4. 用 PIL 确认**渲染尺寸**（常见 1440×1080 或 1920×1080）。
5. 计算并记住换算比例：裁剪坐标 = 提取坐标 × (渲染宽 / 提取宽)。例：提取 1280×720 → 渲染 1920×1080，比例 ×1.5。
6. 生成缩略图总览 `contact.png`（5 列，缩略图 300px 宽，红字标页码），用图像查看工具浏览，列出含图形/表格/公式的页。

可复用脚本：`scripts/extract_ppt.py`（自动完成提取、渲染、尺寸检测、坐标比例、总览拼图）。

### Step 2：逐页确认图形与公式

对 Step 1 列出的候选页逐张查看原图，判断三类内容：

- **图形/示意图/流程图/带权图/表格图示** → 需要裁剪成图片。
- **OLE 公式对象** → 在提取文字里表现为空白或 `&#32;` 空格串，在截图里也常是空白（尤其靠动画显示的公式）。**不要留空**，按学科标准定义用 LaTeX 重建（见 `references/workflow_details.md` 的"公式重建策略"）。
- **纯文字页** → 直接转文字，代码段用代码块重排，表格用 Markdown 表格重建。

对每类需裁剪的图形，记录精确的像素框 `(left, top, right, bottom)`（基于渲染图尺寸）。

### Step 3：裁剪图片并复核

用 PIL 按坐标裁剪到 `images_chX/figNN.png`，然后生成预览拼图并逐张查看：

- 是否完整包含目标图形（无切断）
- 是否包含过多无关正文或空白
- 不合适就微调坐标重裁

可复用脚本：`scripts/crop_figures.py`（接受 JSON 裁剪清单，输出图片 + 预览拼图）。

### Step 4：撰写笔记式 Markdown

按知识点分节，**禁止使用"## 第 N 页"这类分页标题**。推荐结构：

```
# 第X章 标题
> 说明来源、公式用 LaTeX、图片路径约定
## 学习要点
## 一、概述 / 基本概念
## 二、核心方法与算法（按具体知识点命名）
## 三、典型问题与实例
## 四、算法基本要素 / 总结
## 课后作业（可选，附 <details> 参考解答）
```

写作要点：

- 公式：行内 `$...$`，独立 `$$\dots$$`；分段函数/递推式用 `cases` 环境。
- 代码：保留课件中的 C/C++/伪代码，用代码块并规范缩进；伪代码可用缩进文本块。
- 表格：从提取数据重建为 Markdown 表格；缺失值保留空格占位。
- 图形：在对应知识点处插入 `![说明](images_chX/figNN.png)`。
- 金额等含 `$` 的数值写成普通文本（避免与 LaTeX 定界符冲突）；`/text{kg}` 之类笔误要修正为 `\text{kg}` 或改普通文本。
- 每章末尾可加"本章小结"。

详细规范与范例见 `references/workflow_details.md`。

### Step 5：校验并生成语雀 ZIP

1. 校验：图片引用是否全部存在、是否还有分页标题、`$` 是否成对、代码块围栏是否成对。
2. 生成 ZIP：把 `.md` 和 `images_chX/` 打包到 `第X章 标题_语雀导入包.zip`。
3. 校验 ZIP 条目数（应为 1 + 图片数）。
4. 更新工作区记忆日志，展示成品文件。

可复用脚本：`scripts/verify_and_package.py`（校验 md + 生成语雀 ZIP + 校验条目，一条命令完成）。

### Step 6：汇报

按固定格式汇报：成品文件路径、图片数量、公式/特殊页处理说明、校验结果、中间文件位置。

## 关键经验（避坑）

- **坐标基准 ≠ 渲染尺寸**：不同课件提取坐标基准不同（960/1280/1440×720 等），渲染常为 1440×1080 或 1920×1080，必须先算比例再裁剪。曾出现按小尺寸估算导致整批裁剪偏移、需重裁的情况。
- **OLE 公式空白**：文本提取与截图都空白时，按标准定义重建，不要贴图、不要留空。
- **动画页空白**：部分页内容靠动画显示，静态渲染为空（如纯图页、表格页），依据课件文字补全内容。
- **嵌入图片定位**：白色背景的嵌入图片可用像素分析找边界（统计近白像素行/列区间）；彩色块可统计特定颜色像素的 bbox。
- **语雀导入**：单个 `.md` 不会上传本地相对路径图片；必须导入 ZIP 包，且图片名 ASCII、路径正斜杠。
- **语雀会转义 HTML 实体**：语雀导入 Markdown 时把 `>` 转成 `&gt;`、`<` 转成 `&lt;`，若出现在 `$...$` 公式内会导致 KaTeX 报 `Expected 'EOF', got '&'`。**所有公式内的裸 `<`/`>` 必须写成 `\lt` / `\gt`**（如 `$k \gt 0$`、`$i \le k \lt j$`）。代码块/普通文本里的比较符不受影响，不要替换。写完后用脚本扫描公式体确认无裸尖括号。`verify_and_package.py` 已内置此项检测。
- **裁剪图片要留足边界**：示意图两端的符号（如 $r_n$）和底部文字标注容易被裁掉；裁剪后必须用图像查看工具逐张复核边缘元素是否完整，不能只看主体。
- **`<details>` 折叠块**在语雀可能显示异常，需在汇报中提示用户，必要时改成普通文本。
- 多章批量时，先完成一章做样板，后续章节严格对齐其结构。

## Resources

### scripts/

- `extract_ppt.py` — 提取逐页文字、渲染全部页面、检测尺寸与坐标比例、生成缩略图总览。
- `crop_figures.py` — 按 JSON 裁剪清单批量裁剪图片并生成预览拼图。
- `verify_and_package.py` — 校验 Markdown 图片引用/分页标题/定界符，生成并校验语雀导入 ZIP。

### references/

- `workflow_details.md` — 详细工作流：坐标换算表、公式重建策略、各页类型处理、Markdown 写作规范、汇报模板、常见课件差异。

脚本可直接运行，无需载入上下文；仅在需要适配新环境时读取源码。
