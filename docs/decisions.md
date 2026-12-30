# Design decisions · 设计决策

[Home · 首页](../README.md) · [Roadmap · 开发路线](../ROADMAP.md) · [API · 接口](api.md) · [Font proposal · 字体预检草案](#font-check)

When I open an old report, I want to see the drawing. When I need to change a dimension, I want the DWG back. Those two jobs explain a lot about how this library works.

翻开一份老报告，我希望能直接看到图。真要改个尺寸，我又得把那张 DWG 拿回来。做这个库时，不少取舍都跟这两件事有关。

## Scope · 产品边界

**What the library does.** This is a free, open-source Python library for embedding, previewing and retrieving DWGs in DOCX files. The first release targets Windows x64. A DWG is enough to start a report. The library generates the preview, so callers don't have to supply a WMF.

**库负责什么。** 这是一个免费开源的 Python 库，专注于 DOCX 里 DWG 图纸的嵌入、预览和提取，首版面向 Windows x64。新建报告时给一份 DWG 就够了，预览由库生成，调用方不用准备 WMF。

**Where desktop software comes in.** Creating a document, inserting, listing, extracting and resizing drawings all work without Word or AutoCAD. I use them to test whether a saved file can be opened and edited. Double-click editing needs a desktop application that can activate the embedded object. The library leaves application startup, shutdown and process management to the user.

**什么时候才用桌面软件。** 新建、插入、枚举、提取和显示尺寸适配都不依赖 Word 或 AutoCAD。我用它们来验证文件能否打开、编辑和保存。要双击编辑，用户仍需能激活内嵌对象的桌面软件。库不负责启动、退出或管理这些程序。

**What stays outside the project.** The library stands on its own. You supply your templates and choose your applications. It has no dependency on the original reporting application or its workspace. Matching the feature set of a commercial CAD suite is outside the scope.

**哪些事情留给使用者。** 库可以独立使用，不捆绑原业务软件，也不依赖旧工作区。用什么报告模板、配什么桌面软件，都由使用者决定。闭源商业套件的功能范围不作为项目的对标目标。

**Under investigation.** Linux servers are the next compatibility question. See the [Windows test record](compatibility.md) and [planned checks](../ROADMAP.md). DXF and other CAD object types remain out of scope. Changing a file extension cannot turn another format into a valid DWG stream.

**待研究。** 接下来优先研究 Linux 服务器上的自动化使用。详见[现有 Windows 验证记录](compatibility.md)和[后续验证计划](../ROADMAP.md)。暂不扩展到 DXF 或其他 CAD 对象。不能把其他格式改个扩展名就写入 DWG 数据流。

## What counts as a saved drawing · 怎样才算真的保存了

An ordinary Package attachment could open a drawing, but edits didn't reliably make it back into the report. That's why I chose a [native AutoCAD OLE object](ole-format.md). Seeing the change on screen is only the first check. Save the report, close it, reopen it and extract the DWG. For an unedited drawing, compare every byte. After an edit, look for the actual change in the recovered drawing.

早先试过普通 Package 附件。图能打开，改完却不一定能存回报告里，所以后来选择了[原生 AutoCAD OLE 对象](ole-format.md)。屏幕上看到了修改，我还不敢算它存好了。要把报告保存、关掉、重新打开，再把 DWG 取出来。没改过的图逐字节核对，改过的图检查实际修改有没有留下。

**Content and layout get separate checks.** After editing, the display box can change with the drawing area and display settings. [`fit_drawings`](sizing.md) can shrink an oversized box. The same physical size on every screen or desktop setup cannot be guaranteed.

**内容和排版分开验。** 编辑回写后，显示框可能随绘图区和显示环境发生变化。框太大时可用 [`fit_drawings`](sizing.md) 缩小。不同屏幕和桌面环境中的实际显示尺寸未必相同。

**Lessons from earlier attempts.** Offline processing never activates the object or redraws the DWG to recover it. Avoid calling the OLE close method directly through the vtable or issuing a Save As request directly to an embedded document that has no filename.

**早期试验留下的教训。** 离线处理不激活对象，也不靠重新绘图来恢复原件。不要通过底层 OLE 虚表直接调用关闭操作，也不要直接要求没有文件名的内嵌文档另存。

## Recovery and output · 提取与输出（P9）

**A broken preview.** When `extract_dwgs` can locate and read the DWG reliably, it can still save the drawing and issue a `PreviewWarning` identifying the affected object. A preview cannot reconstruct a missing DWG. Insertion and resizing retain stricter checks. The library never follows external links to fetch a drawing.

**预览坏了怎么办。** 只要能可靠定位并读出 DWG，`extract_dwgs` 就可以把图纸取回来，同时发出能定位到对象的 `PreviewWarning`。DWG 本身丢失时，无法靠预览还原。插入和尺寸修改仍执行更严格的检查。库不会跟随外部链接获取图纸。

**A batch stops halfway.** Each DWG is written separately. If writing fails, the files already completed by this call stay in place. The original filesystem exception carries `completed_paths`, `failed_index` and `failed_path`. Retries still protect existing files. See [diagnostics](diagnostics.md).

**批量提取写到一半失败怎么办。** 每张图单独写入。本次调用已经写好的文件保留，原生文件系统异常会附带已完成路径 `completed_paths`、失败索引 `failed_index` 和失败路径 `failed_path`。重试时仍保护已有文件。详见[错误诊断](diagnostics.md)。

## Choosing dependencies · 开源组件的取舍

[ezdwg](https://github.com/monozukuri-ai/ezdwg) already does the hard work of decoding DWG files. I'd like to build on that work. When a parser issue also affects other users, the first step is to reproduce it with a small drawing I can share and consider reporting it upstream.

读取 DWG 这件难事，[ezdwg](https://github.com/monozukuri-ai/ezdwg) 已经帮了我很大的忙。能沿用它的地方，我想继续沿用。遇到通用的解析问题，先用一张能公开的自制小图复现，再考虑反馈给上游。

Before adding a component, check its public API, license, offline installation, platform support and maintenance cost. If existing options can't preserve drawing data or meet compatibility needs, consider implementing only the missing piece.

引入组件前，先核对公开接口、许可、离线安装、平台支持和维护成本。如果现有方案满足不了图纸完整性或兼容性要求，再评估自己实现缺少的那一部分。

<a name="font-check"></a>

## Font preflight · 字体预检草案

**Available in 0.1.0.** `create_docx` and `insert_dwg` accept `font_dir`. They look in that folder first for [a fixed set of filenames](rendering.md). After rendering, check `InsertResult.fonts` and `InsertResult.warnings`.

**0.1.0 已有。** `create_docx` 和 `insert_dwg` 已接受 `font_dir`，会优先在该目录里查找[预设的候选字体文件](rendering.md)。生成后可查看 `InsertResult.fonts` 和 `InsertResult.warnings`。

**Under discussion.** I tried a drawing with just four lines and four circles. It still declared a font. Going by the style table alone, I could have asked someone to install a font the preview didn't need.

**还在讨论。** 我试过一张只有四条直线、四个圆的图，一个字都没有，样式表里照样写着字体。要是直接拿这张表去提醒用户装字体，人家就白忙一场了。

### Three different questions · 分三步看字体

| Stage · 阶段 | What we can learn | 能判断什么 |
| --- | --- | --- |
| Read · 读图 | Use ezdwg to list primary fonts and big fonts declared in text styles. A declaration alone says nothing about actual use. | 复用 ezdwg 读取文字样式中声明的主字体和大字体。只看声明，无法确定这张图是否用到了它。 |
| Before insertion · 插入前 | Identify fonts needed for this preview and predict substitutions. Check block text, attributes, dimensions, leaders and inline formatting in multiline text. Flag unresolved references. | 判断本次预览涉及哪些字体，预计会用什么替代。检查块内文字、属性、标注、引线和多行文字中的局部字体设置。无法确认的引用单独列出。 |
| After rendering · 渲染后 | Report the fonts actually used, substitutions and missing glyphs. Even an installed font may lack a character. | 记录实际用到的字体、替代情况和缺失字形。找到了字体文件，仍可能少某个字符。 |

### Proposed matching rules · 建议的匹配规则

**Use the same rules for checking and drawing.** Try an explicit mapping first, then a matching name in the user's font directory, then system fonts, then a fallback. If names collide, ask for a specific file. Before bundling any fallback, check character coverage and redistribution rights.

**预检和绘制用同一套规则。** 先查用户指定的映射，再查用户目录里的同名字体，然后查系统字体，最后试备用字体。遇到同名冲突，提示用户指定文件。要不要随库附带备用字体，还要核实字符覆盖范围和再分发许可。

**Tell the user what changed.** Report substitutions, including approximations for SHX text. `unknown-font` alone doesn't prove a character is missing. If a required symbol such as `±`, `°` or `≤` still can't be drawn, stop generating the report and identify the missing character. Keep the recovery rules for existing reports.

**把替代情况说清楚。** 哪个字体替代了哪个字体，要让用户知道。用其他字体近似显示 SHX 文字时也要标明。仅凭 `unknown-font` 无法判定缺字。如果替代后仍画不出尺寸里的 `±`、`°` 或 `≤` 等必要字符，就应中止生成并指出缺少的字符。已有报告的原图提取沿用现有规则。

**Keep font settings separate for each job.** Respect the caller's search paths and isolate concurrent jobs. Substitution affects the preview only. Leave the DWG untouched. Don't upload, install or attach the user's font files to the report.

**各个任务分开用字体。** 只在本地按用户指定的范围查找，并发任务的字体配置互不影响。替代只影响预览，原 DWG 保持不变。用户的字体文件不上传、不安装，也不随报告附送。

### Would a separate API help? · 需要单独的接口吗？

Before adding one, try a batch of drawings. Can we tell the user which fonts to supply before creating any reports? If that proves useful, `inspect_fonts()` could return a Python result that can be serialized to JSON. `font_map` is a possible name for explicit mappings. Both names and the result fields are tentative. General DWG queries belong with the parser.

先拿一批图纸试试。能不能在生成第一份报告之前，就让用户知道整批图还得补哪些字体？如果单独调用确实有用，再考虑提供 `inspect_fonts()`，返回可序列化为 JSON 的 Python 结果。显式映射的参数可以叫 `font_map`。这两个名字和返回字段都还没定。通用 DWG 字段查询留给解析库。

## Implementation choices · 可调整的实现选择（P8）

To make tests repeatable, I started with CPython 3.12 and pinned the dependency versions I had tested. The API takes paths and protects existing files by default. Each drawing renders in its own subprocess. These choices can be revisited as [platform testing](../ROADMAP.md) expands.

为了便于复现，最初固定使用 CPython 3.12 和实测依赖版本。接口接受文件路径，默认保护已有文件。每张图用单独的子进程渲染。随着[平台验证](../ROADMAP.md)扩大，这些实现选择可以重新评估。

The source distribution contains reusable code and synthetic tests. Real drawings, reports, historical logs and offline installation materials stay local. The [changelog](../CHANGELOG.md) records changes by release. Phase labels such as P8 help trace experiments independently of package versions.

源码发行包提供通用代码和自制样例测试。真实图纸、报告、历史日志和离线安装材料只留在本机。[变更记录](../CHANGELOG.md)按发行版本整理。P8 这样的阶段编号用于追溯实验，与安装包版本分开记录。

## Distribution and licensing · 发行与许可（P11）

Install `dwg-docx` and import `dwg_docx`. [PyPI 0.1.0](https://pypi.org/project/dwg-docx/0.1.0/) used Trusted Publishing through GitHub, scoped to the repository's `publish-pypi.yml` workflow and `pypi` environment. The maintainer decides when to publish each new version.

安装名为 `dwg-docx`，导入名为 `dwg_docx`。[PyPI 0.1.0](https://pypi.org/project/dwg-docx/0.1.0/) 通过 GitHub 可信发布上架，授权限定在本仓库的 `publish-pypi.yml` 工作流和 `pypi` 环境。每个新版本由维护者决定何时发布。

Both the source distribution and wheel include the [MIT License](../LICENSE) under the GitHub username SuigintouAi. [Upstream licenses](dependencies.md) are documented separately.

源码发行包和 wheel 均附带 [MIT 许可证](../LICENSE)，使用 GitHub 用户名 SuigintouAi 署名。[上游许可](dependencies.md)单独列出。
