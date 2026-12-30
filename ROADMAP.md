# Roadmap · 开发路线

[Home · 首页](README.md) · [API · 接口](docs/api.md) · [Design decisions · 设计决策](docs/decisions.md) · [Development history · 开发历程](#history)

## Why I started · 我为什么做这个库

I got tired of inserting CAD objects into inspection reports one page at a time. Sometimes I'd finish a drawing only to get an error when I tried to save it. I wanted to finish the drawings first, put them in the report, and know that whoever picked it up later could get them back.

以前写检测报告，一页一页地插 CAD 对象，真把我折腾得够呛。有时候图都画好了，结果一报错，没保存上。我就想，能不能先把图画完，再放进报告里？以后谁接手，谁就能从这份报告里把原图拿回去。

I still come back to three questions. **Is it easy to put the drawing in? Can the reader make out the dimensions? Can the next person get the DWG back?**

到现在，我最在意的还是这三件事。**图好不好放进去？读报告的人看不看得清标注？接手的人拿不拿得回原图？**

## Current status · 现在能做什么

**0.2.0 · Windows x64 · Linux x86-64 · CPython 3.12** · [Installation · 安装](README.md#install) · [Tested scope · 验证范围](docs/compatibility.md)

All five operations run without Word or AutoCAD. For the preview, start with model space in an AC1027 or AC1032 DWG. The library works with embedded drawings in the body and tables of a conventional Transitional DOCX. Editing an object by double-clicking it still needs desktop software that can open it.

五个操作都不需要安装 Word 或 AutoCAD。生成预览时，使用 AC1027 或 AC1032 格式 DWG 的模型空间。文档处理范围是常规 Transitional DOCX 的正文和表格中的内嵌对象。要在文档里双击编辑图纸，仍需能打开该对象的桌面软件。

| Python | What you can do | 能做什么 |
| --- | --- | --- |
| [`create_docx`](docs/api.md#create_docx) | Start a report with one DWG and a PNG preview | 用一张 DWG 新建报告，自动生成 PNG 预览 |
| [`insert_dwg`](docs/api.md#insert_dwg) | Append a drawing or place it in an empty paragraph, including in a table | 追加图纸，或插入指定的正文、表格空段落 |
| [`list_drawings`](docs/api.md#list_drawings) | Inspect embedded drawings in document order | 按文档顺序查看内嵌图纸 |
| [`extract_dwgs`](docs/api.md#extract_dwgs) | Save the embedded DWGs to new files | 将内嵌 DWG 提取为新文件 |
| [`fit_drawings`](docs/api.md#fit_drawings) | Shrink oversized display boxes after editing | 编辑后缩小过大的图纸显示框 |

> **What comes next?** Keep the [Windows and Linux wheels](docs/writer.md) working across clean installs. A separate font check and a command-line tool have no scheduled date.
>
> **接下来。** 继续验证 [Windows 和 Linux 版](docs/writer.md)在不同环境中的安装与稳定性。独立字体预检和命令行工具还没有确定日期。

## Stability · 稳定性

**Can I get the same drawing back?** Test clean installs across Windows, Python and dependency versions. For each combination, run all five operations. Compare unedited DWGs byte for byte and check the original report and unrelated objects. Test what happens when two jobs choose the same output name or a write stops halfway.

**取回来的还是原来那张图吗？** 在不同 Windows、Python 和依赖版本组合下，从全新环境安装，复验五个操作。未经编辑的 DWG 要能逐字节取回，原报告和非目标对象要保持完整。还要检查两个任务同时写同一路径、写到一半中断时，哪些文件留了下来，调用方得到了什么提示。

**Can I trust the preview?** A DWG can survive intact even when a tolerance sign is hard to read. Compare dimensions, Chinese text, leaders, complex hatches and nested blocks with reference drawings. Keep separate counts of completed reports, warnings and refusals for the original and independent samples.

**预览里的数值看得清吗？** 原图能完整取回，预览里的公差符号仍可能挤在一起。要对着原图看尺寸、中文、引线、复杂填充和嵌套块。原有图纸和独立来源图纸分组复验，分别记录成功数量、警告和拒绝生成的原因。

## Compatibility · 兼容性

**Can a Linux server generate the report overnight?** Yes. Now I want to keep that workflow reliable as the server image and fonts change. I check three things.

**能不能让 Linux 服务器在夜里把报告生成好？** 现在可以了。我还想确保换了服务器镜像和字体，第二天早上依然能拿到可用的报告。每次准备新版本时，分三方面验证。

| Step · 步骤 | What to verify | 怎么验证 |
| --- | --- | --- |
| 1. Installation · 安装 | Identify Windows dependencies at install time and at runtime. Test listing, extraction, resizing, creation and insertion separately. | 梳理安装和运行时对 Windows 的依赖。枚举、提取、尺寸适配、新建和插入逐项验证，分别说明支持范围。 |
| 2. [OLE storage · OLE 存储](docs/ole-format.md) | Check the shared Rust writer with an independent reader, then open, edit, save, reopen and extract on Windows. | 用独立工具核对共用写入器生成的存储和原图，再到 Windows 上验证打开、编辑、保存、重开和回提。 |
| 3. [Fonts · 字体](docs/decisions.md#font-check) | Test a minimal server installation, a user font folder and concurrent jobs with different font settings. Check the symbols that affect a reading first. | 测试系统字体很少、用户指定字体目录、多个任务同时使用不同字体配置的场景。先核对影响读数的符号。 |

## Future possibilities · 以后还想试试

A command-line tool might help people who run batches from scripts. If there's demand, it should call the same Python functions and report the same warnings. I'd measure startup time per drawing and throughput for a batch before changing how jobs run.

如果你平时用脚本批量出报告，命令行工具（CLI）可能会方便些。真有这个需要，就复用现有 Python 接口和警告。批处理要不要优化，也先分别量一下单张图的启动时间和一批图的处理速度。

For now the focus stays on DWG objects in DOCX. DXF, other CAD object types, general drawing queries and desktop automation are outside this plan. If you have a use case, [tell me what you're trying to do](CONTRIBUTING.md). Please keep work drawings, reports and private fonts off public issues.

这阶段还是专心做好 DOCX 里的 DWG 对象。DXF、其他 CAD 对象、通用图纸信息查询和桌面自动化暂时放一放。如果你碰到了实际问题，欢迎[说说你的使用场景](CONTRIBUTING.md)。公开留言里请勿附上业务图纸、报告或私有字体。

## Road to 1.0 · 走向 1.0

I'll consider 1.0 when someone can install the library and run the examples on a supported system without my help, and when the following checks hold up across upgrades.

等到使用者在支持的环境里能自己装好、跑通示例，而且升级后下面几件事也经得住复验，我再考虑发布 1.0。

- Public calls, return values and error handling are predictable.

  公开接口、返回值和错误处理稳定，调用方能据此编写自动化流程。
- Serious issues affecting drawings, unrelated objects or critical annotations have been resolved within the supported scope.

  在支持范围内，影响原图、非目标对象或关键标注的严重问题已经解决。
- [Known limitations](docs/known-issues.md) are documented. Users can tell when to check a preview and when the library will refuse to write a report.

  [已知限制](docs/known-issues.md)写清楚了。用户知道什么时候要复核预览，什么时候库会拒绝输出。

## Maintenance · 长期维护

A reporting script may stay in use for years. After 1.0, I'll prioritize backward compatibility. If a breaking change becomes necessary, I'll aim to give advance notice, show how to migrate and leave time to switch. If a risk such as data loss calls for quicker action, I'll explain the exception and the upgrade steps.

一套出报告的脚本，写好了可能一用就是好多年。到了 1.0 以后，我会优先保持向后兼容。确实需要做不兼容的改动时，我会尽量提前说明影响，给出迁移示例，留出过渡时间。遇到可能损坏数据等需要尽快处理的情况，也会说明为什么要破例、使用者该怎么升级。

<a name="history"></a>

## Development history · 开发历程

I use labels like **P10.2** to find my way back to an experiment and its test results. **P13.0** is the working label for the stability and compatibility discussion above. For installable versions such as **0.1.0**, see the [changelog](CHANGELOG.md). Each result below belongs to the build and environment tested at the time.

我给每段开发工作编了个号，比如 **P10.2**，方便回头找当时改了什么、怎么验的。**P13.0** 是这次讨论稳定性和兼容性用的编号。要找 **0.1.0** 这样的安装版本，或追溯更早的实验，可以看[变更记录](CHANGELOG.md)。下面的数字只对应当时测试的包和环境。

### P8 · A standalone library · 独立开发起点

The first standalone build, `0.1.0.dev0`, kept the complete DWG in a native OLE object and generated the PNG preview. Local checks covered the packaged code and existing samples, including basic insertion into an existing document, listing, extraction and display sizing.

独立开发从 `0.1.0.dev0` 起步。把完整 DWG 存进原生 OLE 对象，自动生成 PNG 预览。本机用打包后的代码和已有样本验证了基本插入、枚举、提取与显示尺寸适配。

### P9 · API and file safety · 接口与文件安全

The five public operations and their success return types stayed the same. See [design decisions](docs/decisions.md), [supported documents](docs/compatibility.md) and [diagnostics](docs/diagnostics.md).

保留五个公开操作及其成功返回类型。详见[设计决策](docs/decisions.md)、[文档范围](docs/compatibility.md)和[错误诊断](docs/diagnostics.md)。

| Phase · 阶段 | What changed | 主要工作 |
| --- | --- | --- |
| P9.0 | Reviewed placement, return values, exceptions and output rules. Recorded two recovery decisions. | 复核定位参数、返回值、异常与输出策略，记录两项提取恢复决定。 |
| P9.1 | Tested mixed objects, multiple tables, merged cells, empty runs, relationship names, paragraph properties and preview types. Rejected ambiguous targets and checked unrelated parts. Added recovery with broken previews and partial-write reporting. | 用自制文档覆盖混合对象、多表格、合并单元格、空运行、不同关系命名、段落属性和多种预览。拒绝歧义位置，核对非目标部件，支持预览损坏时回提及中途写入失败时报告进度。 |
| P9.2 | Tested competing writes, invalid drawings, external relationships and size limits. Added error codes, source, drawing index and missing-character details. Validated renderer output and kept warnings for recoverable issues. | 覆盖并发冲突、无效图纸、外部关系和大小限制。新增错误码、来源、图纸索引和缺字定位，校验渲染子进程输出，保留可继续生成时的警告。 |

Checks covered documented behavior with synthetic cases, explained differences on real samples and verified that inputs stayed intact. Text-only edits did not require another large benchmark.

用自制样例核对文档承诺和实际行为，解释真实样本的回归差异，检查原件有无变化。只调整文字或文档时，不重复运行大型基准。

### P10 · Installation and editing · 安装与实机编辑

**Offline tests.** The same development wheel passed 68 public tests in a fresh local environment and an offline Windows Server 2022 x64 VM without Word or AutoCAD. Both runs agreed on PNGs, sizes, warnings and recovered bytes for 113 drawings, insertions into two reports and processing of 17 previously edited documents. Both covered synthetic text, nested blocks and simulated missing fonts. Local checks also covered examples, cold starts and a comparison with P9.2.

**离线验收。** 同一开发 wheel 在本机独立环境和未安装 Word、AutoCAD 的断网 Windows Server 2022 x64 虚拟机上各通过 68 项公开测试。两边 113 份图纸的 PNG、尺寸、警告、原图回提结果一致，两份报告插入和 17 组历史回写文件的处理结果也一致。两边均检查自制文字、嵌套块和模拟字体缺失，本机另跑了示例、单图冷启动及 P9.2 对比。

**Desktop.** Ordinary saves preserved all 113 drawings and previews. All 7 edited copies contained the change after saving, reopening and extracting. All 14 resized copies retained their contents. One displayed width in Word was 0.5 pt above the requested limit.

**实机复验。** 普通重存保留了全部 113 份图纸和预览。7 次编辑保存后，重开文档并回提都能看到修改。14 份尺寸适配副本均保留内容，其中一份在 Word 里实测宽度比要求多 0.5 磅。

Word and AutoCAD were used to check file compatibility. The [desktop shutdown issue](docs/known-issues.md) was recorded separately and did not block the library release.

Word 和 AutoCAD 只用于验证文件兼容性。试验中遇到的[桌面软件退出问题](docs/known-issues.md)单独记录，未作为库的发布条件。

### P10.1–P10.3 · Preview work · 预览改进

Each row reports local tests of a development wheel. A successful round trip means the DOCX was created and the extracted DWG matched the input byte for byte. Preview accuracy was reviewed separately. The [independent set](docs/compatibility.md) started at 18/61 in P10.

下表是各阶段开发 wheel 的本机结果。“往返成功”指生成 DOCX 后，取回的 DWG 与输入逐字节一致。预览准确性另行核对。[独立来源组](docs/compatibility.md)在 P10 的起点是 18/61。

| Phase · 阶段 | Changes · 改动 | Tests passed · 通过测试 | Original · 原组往返 | Independent · 独立组往返 |
| --- | --- | ---: | ---: | ---: |
| P10.1 | Hatches, leader text, colors and entities in blocks · 图案填充、引线文字、颜色和部分块内图元 | 82 | 113/113 | 47/61 |
| P10.2 | Dimensions, attribute matching, two-point fit splines and batched lines · 尺寸标注、属性匹配、两点拟合样条和直线批量绘制 | 98 | 113/113 | 57/61 |
| P10.3 | Renderer cleanup and separate regression runs, same five operations · 整理渲染模块、分组回归，保留五个操作 | 106 | 113/113 | 57/61 |

Two hatch changes in the original set were reviewed in P10.1. The results for that set held steady in P10.2, and both sets matched again in P10.3. Four drawings still failed safely because of missing model-space geometry, a missing block definition or uncertain dimension text.

P10.1 单独核对了原组两份图案变化。P10.2 原组稳定指标未变，P10.3 两组结果均与 P10.2 一致。仍有 4 份因未读出模型空间图元、缺失块定义或无法确认标注文字而拒绝输出。

Remaining checks include small or compressed labels, arrows, complex line types and more reference drawings for splines, hatches and text. Some calls rely on internal APIs in pinned dependencies. Upgrades need their own checks.

仍需核对过小或收窄的标注、箭头和复杂线型，补充不同形状的样条、复杂填充和有可靠对照的文字图纸。部分调用依赖固定版本的内部接口，升级时要单独复验。

### P11 · Preparing the first release · 首发准备

| Phase · 阶段 | Work completed | 完成的工作 |
| --- | --- | --- |
| P11.0 | Reviewed [dependencies and fonts](docs/dependencies.md), built from the public file list in a fresh directory and tested a clean install. The name check was a snapshot. | 核对[依赖和字体](docs/dependencies.md)，按公开清单在新目录构建并验证全新安装。包名查询只反映当时状态。 |
| P11.1 | Chose `dwg-docx` and MIT. Updated the [package guide](docs/package.md), metadata and local build checks. | 确定分发名 `dwg-docx` 和 MIT 许可，完善[安装包说明](docs/package.md)、元数据与本机构建检查。 |
| P11.2 | Added attribution and license files to both packages. Prepared bilingual guides, a sample preview, feedback templates and file checks. | 补齐署名和两种包中的许可文件，准备中英文说明、示例预览、反馈模板和公开文件检查。 |
| P11.3 | Tested the `0.1.0rc1` wheel and source distribution offline, locally and on Windows Server 2022 without Word or AutoCAD. | 在本机和未安装 Word、AutoCAD 的 Windows Server 2022 上，离线复验 `0.1.0rc1` 的 wheel 和源码发行包。 |
| P11.4 | Prepared `0.1.0` and reviewed public files, commit identity and packages. | 准备 `0.1.0`，复核公开文件、提交身份与发行包。 |
| P11.5 | Revised both guides, sharing advice, feedback templates and PyPI links. Rebuilt and checked both packages. | 完善双语说明、图纸交付提醒、反馈模板和 PyPI 链接，重新构建并验证两种包。 |

### P12 · First public release · 首次公开发布

**P12.0** published the source, wheel and source distribution on GitHub as `v0.1.0`. **P12.1** added the [English walkthrough](README.en.md), [Chinese guide](README.zh-CN.md), [API reference](docs/api.md) and [file guide](docs/files.md). Both [PyPI 0.1.0](https://pypi.org/project/dwg-docx/0.1.0/) packages were installed from PyPI on Windows x64. The PyPI builds corrected one classifier. The original GitHub files remain available with [different checksums](CHANGELOG.md).

**P12.0** 在 GitHub 发布 `v0.1.0` 源码、wheel 和源码发行包。**P12.1** 补充[英文快速入门](README.en.md)、[中文指南](README.zh-CN.md)、[接口速查](docs/api.md)和[文件索引](docs/files.md)。[PyPI 0.1.0](https://pypi.org/project/dwg-docx/0.1.0/) 的两种包均在 Windows x64 上从官方索引安装验证。PyPI 包修正了一项分类，GitHub 首发附件原样保留，二者的[校验值不同](CHANGELOG.md)。

### P13–P14 · One writer on two platforms · 两个平台共用一个写入器

P13 moved new documents and insertions to the same Rust writer, added local font mapping and bundled a small fallback. P14 checked dimension readings, non-target objects and output safety. During desktop tests, a complete drawing could still overlap the text below it. I now check the next row and page as well as the extracted drawing. [Template example](docs/sizing.md#layout)

P13 让两端的新建和插入共用 Rust 写入器，补充本地字体映射和精简兜底字体。P14 复核了标注读数、其他对象和输出保护。实机试验时，我发现图纸看着挺完整，下一行的文字却被压住了。现在除了回提原图，还要看看下一行和下一页。[模板中的例子](docs/sizing.md#layout)
