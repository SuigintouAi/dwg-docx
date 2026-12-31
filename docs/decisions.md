# Design decisions · 设计决策

[Home · 首页](../README.md) · [Roadmap · 开发路线](../ROADMAP.md) · [API · 接口](api.md) · [Font proposal · 字体预检草案](#font-check)

[English](#english) · [简体中文](#简体中文)

## English

### Scope and storage

The five operations target embedded DWG drawings in DOCX. Generating a document requires a DWG and no separate preview. Template selection and desktop editing are outside the library. Windows and Linux share the [bundled Rust writer](writer.md). Desktop tools are used only in separate compatibility tests.

Ordinary Package attachments could open a drawing but did not reliably save edits back to the report. The library uses [AutoCAD OLE](ole-format.md). Editing checks save, close and reopen the document, then extract the DWG and verify the intended change.

**Content and layout get separate checks.** After editing, the display box can change with the drawing area and display settings. [`fit_drawings`](sizing.md) can shrink an oversized box. The same physical size on every screen or desktop setup cannot be guaranteed.

**Lessons from earlier attempts.** Offline processing never activates the object or redraws the DWG to recover it. Avoid calling the OLE close method directly through the vtable or issuing a Save As request directly to an embedded document that has no filename.

### Recovery and output

**A broken preview.** When `extract_dwgs` can locate and read the DWG reliably, it can still save the drawing and issue a `PreviewWarning` identifying the affected object. A preview cannot reconstruct a missing DWG. Insertion and resizing retain stricter checks. The library never follows external links to fetch a drawing.

**A batch stops halfway.** Each DWG is written separately. If writing fails, the files already completed by this call stay in place. The original filesystem exception carries `completed_paths`, `failed_index` and `failed_path`. Retries still protect existing files. See [diagnostics](diagnostics.md).

### Dependencies and distribution

[ezdwg](https://github.com/monozukuri-ai/ezdwg) decodes drawing entities for the preview. Parser issues should be reproduced with a shareable synthetic drawing before reporting upstream.

Before adding a component, check its public API, license, offline installation, platform support and maintenance cost. If existing options can't preserve drawing data or meet compatibility needs, consider implementing only the missing piece.

CPython 3.12 and pinned dependencies make checks repeatable. Each preview runs in its own process. Existing outputs are protected. The source distribution includes reusable code and synthetic tests.

Install `dwg-docx` and import `dwg_docx`. [PyPI 0.1.0](https://pypi.org/project/dwg-docx/0.1.0/) used Trusted Publishing through GitHub, scoped to the repository's `publish-pypi.yml` workflow and `pypi` environment. The maintainer decides when to publish each new version.

Both the source distribution and wheel include the [MIT License](../LICENSE) under the GitHub username SuigintouAi. [Upstream licenses](dependencies.md) are documented separately.

### Font selection and proposed preflight

Version 0.1.0 searched a fixed list in `font_dir`. Version 0.2.0 supports [explicit mappings and local filename matching](api.md#fonts). Font substitution is local to a rendering job and leaves the DWG unchanged. Even a four-line, four-circle drawing without text can declare fonts. A style table alone cannot establish glyph requirements.

A separate font inspection function has no release date. Any future preflight should reuse the renderer’s glyph checks and the parser’s existing capabilities. General DWG queries are outside this library.

## 简体中文

### 范围与对象存储

五个接口面向 DOCX 中的内嵌 DWG。生成新文档时只需提供 DWG，无需单独准备预览。模板选择和桌面编辑由调用方负责。Windows 与 Linux 共用[内置 Rust 写入器](writer.md)。桌面软件仅用于独立兼容性验证。

普通 Package 附件可打开图纸，但编辑结果无法可靠写回文档，因此采用[原生 AutoCAD OLE 对象](ole-format.md)。编辑验证包括保存、关闭、重开、提取，并确认预期修改已写入 DWG。

**内容和排版分开验。** 编辑回写后，显示框可能随绘图区和显示环境发生变化。框太大时可用 [`fit_drawings`](sizing.md) 缩小。不同屏幕和桌面环境中的实际显示尺寸未必相同。

**早期试验留下的教训。** 离线处理不激活对象，也不靠重新绘图来恢复原件。不要通过底层 OLE 虚表直接调用关闭操作，也不要直接要求没有文件名的内嵌文档另存。

### 提取与输出

**预览损坏。** 只要能可靠定位并读出 DWG，`extract_dwgs` 就可以把图纸取回来，同时发出能定位到对象的 `PreviewWarning`。DWG 本身丢失时，无法靠预览还原。插入和尺寸修改仍执行更严格的检查。库不会跟随外部链接获取图纸。

**批量提取中断。** 每张图单独写入。本次调用已经写好的文件保留，原生文件系统异常会附带已完成路径 `completed_paths`、失败索引 `failed_index` 和失败路径 `failed_path`。重试时仍保护已有文件。详见[错误诊断](diagnostics.md)。

### 依赖与分发

[ezdwg](https://github.com/monozukuri-ai/ezdwg) 负责预览所需的图元解码。向上游报告解析问题前，使用可公开的合成图复现。

引入组件前，先核对公开接口、许可、离线安装、平台支持和维护成本。如果现有方案满足不了图纸完整性或兼容性要求，再评估自己实现缺少的那一部分。

采用 CPython 3.12 和固定版本依赖以便复验。每张图在独立进程中生成预览，写入时保护已有文件。源码包提供库代码和合成测试。

安装名为 `dwg-docx`，导入名为 `dwg_docx`。[PyPI 0.1.0](https://pypi.org/project/dwg-docx/0.1.0/) 通过 GitHub 可信发布上架，授权限定在本仓库的 `publish-pypi.yml` 工作流和 `pypi` 环境。每个新版本由维护者决定何时发布。

源码发行包和 wheel 均附带 [MIT 许可证](../LICENSE)，使用 GitHub 用户名 SuigintouAi 署名。[上游许可](dependencies.md)单独列出。

<a name="font-check"></a>

### 字体选择与预检提案

0.1.0 仅在 `font_dir` 中查找固定候选名。0.2.0 支持[显式映射与同名匹配](api.md#fonts)。每次调用独立选择字体，替代仅影响预览。仅含四条直线和四个圆的无文字图纸也可能声明字体，因此无法仅凭样式表确定生成预览所需的字形。

独立字体预检尚未排期。未来评估时应复用渲染器的字形检查与解析库已有能力。通用 DWG 查询不在本库范围内。

### Proposed font checks · 字体预检的评估范围

These stages describe a possible future preflight. Only the rendering results are currently exposed by dwg-docx.

下表用于评估预检方案。dwg-docx 目前只提供生成预览时的字体使用结果。

| Stage · 阶段 | What we can learn | 能判断什么 |
| --- | --- | --- |
| Read · 读图 | Use ezdwg to list primary fonts and big fonts declared in text styles. A declaration alone says nothing about actual use. | 复用 ezdwg 读取文字样式中声明的主字体和大字体。只看声明，无法确定这张图是否用到了它。 |
| Before insertion · 插入前 | Identify fonts needed for this preview and predict substitutions. Check block text, attributes, dimensions, leaders and inline formatting in multiline text. Flag unresolved references. | 判断本次预览涉及哪些字体，预计会用什么替代。检查块内文字、属性、标注、引线和多行文字中的局部字体设置。无法确认的引用单独列出。 |
| After rendering · 渲染后 | Report the fonts actually used, substitutions and missing glyphs. Even an installed font may lack a character. | 记录实际用到的字体、替代情况和缺失字形。找到了字体文件，仍可能少某个字符。 |
