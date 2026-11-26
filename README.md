# PPT 转笔记式 Markdown（可快速导入为WorkBuddy Skill）

把课堂 PPT / PPTX 课件转换成**笔记式 Markdown**：按知识点分标题（不写"第 N 页"），公式用 LaTeX，示意图裁剪为图片，并附一个可直接导入语雀的 ZIP 包。

> 这是一个 WorkBuddy Skill。把它放进 `~/.workbuddy/skills/` 后，直接说"把这份 PPT 转成 md / 笔记"即可自动触发；也可以手动调用内置脚本。

## 效果预览

转换后导入语雀的目录结构——按知识点组织，没有"第 N 页"这种分页标题：

![语雀中的笔记大纲](assets/yuque-outline.png)

正文效果——LaTeX 公式正常渲染，裁剪的插图随 Markdown 一同导入：

![语雀中的公式与插图渲染效果](assets/yuque-content.jpg)

## 为什么做这个

课堂课件转 Markdown 时，有几个反复踩到的坑：

- **语雀导入单个 `.md` 不会上传本地相对路径图片**，图片全部裂开 → 必须打包成 ZIP，且图片名用 ASCII、路径用正斜杠。
- **公式是 OLE 对象**：文本提取出来是空白或一串空格，截图渲染也是空白（靠动画显示）→ 不能留空，得按学科标准定义用 LaTeX 重建。
- **坐标基准不一致**：`slidep inspect` 的坐标基准（960×720 / 1280×720 / 1440×1080）常常不等于渲染尺寸（1440×1080 / 1920×1080），不换算比例直接裁剪就会整批偏移。
- **图形和文字混排**：流程图、带权图、表格截图必须从渲染页里精确裁出来，还要逐张复核有没有切断或带进无关正文。

这个 skill 把踩过的坑固化成了一套可复用的流程与约定。

## 功能特性

- 按知识点重组章节结构，去掉分页标题，形成真正可读的笔记
- 公式统一 LaTeX：行内 `$...$`、独立 `$$\dots$$`、分段用 `cases`
- OLE 空白公式按标准定义重建（主定理、Catalan 递推、Strassen、背包约束等）
- 图形裁剪为 `fig01.png` 等 ASCII 文件名，用正斜杠相对路径引用
- 自动生成语雀导入 ZIP（`.md` 在根 + `images_chX/` 文件夹）
- 内置校验：图片引用完整性、分页标题残留、`$` 与代码块定界符配对
- 三个可独立运行的 Python 脚本，也可交给 WorkBuddy 自动执行

## 安装

把整个 `ppt-to-markdown-notes` 文件夹放到 WorkBuddy 用户级 skills 目录：

```
~/.workbuddy/skills/ppt-to-markdown-notes/
```

Windows 下即 `C:\Users\<你的用户名>\.workbuddy\skills\ppt-to-markdown-notes\`。重启或新开会话后即可使用。

依赖：`slidep` 命令行工具（用于提取和渲染 PPT）、Python 3、Pillow（`pip install pillow`）。

## 使用方法

### 方式一：对话触发（推荐）

直接对 WorkBuddy 说：

> 把 `D:\study\专业课\5 算法分析\ppt\第10章 某某.ppt` 按之前的格式转成 md，公式用 LaTeX，图片要能导入语雀。

Skill 会自动按六步流程处理：提取 → 识别图形/公式 → 裁剪复核 → 写笔记式 Markdown → 校验打包 → 汇报。

### 方式二：手动运行脚本

```bash
# 1. 提取逐页文字、渲染全部页面、生成缩略图总览与坐标比例
python scripts/extract_ppt.py "第10章 某某.ppt" "md/temp/ch10"

# 2. 按裁剪清单裁出图形（boxes 用渲染图像素坐标）
python scripts/crop_figures.py "md/temp/ch10/slides" "md/images_ch10" "crops.json"

# 3. 校验 Markdown 并生成语雀导入 ZIP
python scripts/verify_and_package.py "md/第10章 某某.md" "md/images_ch10" \
  --zip "md/第10章 某某_语雀导入包.zip" --count 12
```

`crops.json` 示例：

```json
{
  "fig01.png": {"page": 7, "box": [340, 380, 1520, 930]},
  "fig02.png": {"page": 11, "box": [320, 440, 1300, 960]}
}
```

`page` 从 1 开始（对应 `slide_07.png`），`box` 为 `[left, top, right, bottom]`。

## 输出结构

```
md/
├── 第X章 标题.md              # 笔记式 Markdown
├── 第X章 标题_语雀导入包.zip   # 语雀导入包
├── images_chX/fig01.png ...    # ASCII 命名的图形
└── temp/chX/
    ├── inspect/slides.md       # 提取的逐页文字
    ├── slides/                 # 渲染的全部页面
    ├── contact.png             # 缩略图总览
    └── crops_preview.png       # 裁剪预览拼图
```

## 工作流

1. **提取**：`slidep inspect` 取文字与坐标；`slidep screenshot` 渲染全部页面。
2. **识别**：看缩略图总览，逐页判断哪些是图形、OLE 公式、纯文字或动画空白页。
3. **裁剪**：按实际渲染尺寸换算坐标，裁出图片并生成预览拼图逐张复核。
4. **写作**：按知识点分节重组内容，公式 LaTeX 化，代码用代码块，表格重建。
5. **校验**：检查图片引用、分页标题、定界符配对，生成语雀 ZIP。
6. **汇报**：说明成品、特殊页处理、校验结果与中间文件位置。

更多细节（坐标换算实测表、公式重建清单、写作规范、汇报模板）见 [`references/workflow_details.md`](references/workflow_details.md)。

## 语雀导入说明

在语雀知识库中选择 **新建 → 从文件导入 → Markdown → 选择生成的 ZIP 包**。不要只选 `.md` 文件——那样本地图片不会上传。

> 注：`<details>` 折叠块在语雀中可能显示异常。若用于课后作业参考解答，导入后请检查；必要时改成普通文本。

## License

MIT，详见 [LICENSE](LICENSE)。
