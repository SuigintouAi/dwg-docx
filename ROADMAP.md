# Roadmap · 开发路线

[Home · 首页](README.md) · [API · 接口](docs/api.md) · [Design decisions · 设计决策](docs/decisions.md) · [Development history · 开发历程](#history)

[English](#english) · [简体中文](#简体中文) · [Compatibility / 兼容范围](docs/compatibility.md) · [Known issues / 已知问题](docs/known-issues.md)

## English

### Current support

Version 0.2.0 supports creating DOCX files, inserting DWGs, listing and extracting embedded drawings, and fitting display boxes on Windows x64 and Linux x86-64. See [installation requirements](docs/writer.md#english).

### Validation priorities

- Verify installation and all five operations across Windows versions, Linux distributions and dependency combinations.
- Compare unedited DWGs byte for byte and check unrelated objects, competing output paths and interrupted writes.
- Review dimensions, tolerances, text, hatches, splines and nested blocks. Report successful results, warnings and failures separately.
- Check embedded objects across systems and assess the effects of font substitution on fixed-height rows and page breaks.

### Scope

Font preflight and a command-line interface have no scheduled release. DXF conversion, embedding other CAD object types, general drawing queries and desktop automation are outside the current plan.

For compatibility reports, include your operating system, Python version, affected function, minimal reproduction steps and sanitized warnings. Keep business drawings, reports and private fonts out of public issues. [Contributing](CONTRIBUTING.md)

### Version 1.0 and compatibility

The criteria include independent installation, reproducible examples, predictable APIs and errors, and resolution of serious issues affecting drawing integrity, unrelated objects and critical labels. Tested configurations and known limitations should be clear in the public documentation.

After 1.0, backward compatibility takes priority. Necessary breaking changes should normally include advance notice, migration examples and a transition period. Urgent fixes for risks such as data loss may require faster changes, with impact and upgrade steps in the release notes.

## 简体中文

### 当前支持范围

0.2.0 支持在 Windows x64 和 Linux x86-64 上新建 DOCX、插入 DWG、枚举及提取内嵌图纸、调整图纸显示尺寸。系统与依赖要求见[安装指南](docs/writer.md#简体中文)。

### 后续验证重点

| 方向 | 验证内容 | 对使用者的影响 |
| --- | --- | --- |
| 安装与运行 | 在不同 Windows 版本、Linux 发行版和依赖组合中验证安装及五个接口 | 部署或升级前，可据实测范围选择环境 |
| 文档完整性 | 逐字节比对未经编辑的 DWG，检查非目标对象、并发输出冲突和写入中断 | 批量处理时能确认哪些文件已写入，哪些需要重试 |
| 预览准确性 | 比对尺寸读数、公差符号、文字、填充、样条和嵌套块，分别记录成功、警告与失败 | 可判断哪些图形需要复核，以及缺字是否会阻止生成 |
| 跨系统兼容性 | 检查两端生成的 OLE 对象、缺少系统字体时的替代效果、固定行高和分页 | 迁移运行环境后，可评估显示尺寸和版面变化 |

### 功能边界

当前版本不提供独立字体预检接口或命令行工具，两项功能均未排期。DXF 转换、其他 CAD 对象嵌入、通用图纸信息查询和桌面应用自动化不在当前计划内。

如需反馈兼容性问题，请提供系统与 Python 版本、使用的接口、最小复现步骤和脱敏后的警告。请勿上传业务图纸、报告或私有字体。[反馈指南](CONTRIBUTING.md)

### 1.0 发布条件与兼容性

1.0 的评估依据包括独立安装与示例复现、公开接口和错误处理的稳定性，以及影响图纸完整性、非目标对象和关键标注的严重问题是否已解决。已验证的范围和已知限制应能从公开文档查到。

1.0 之后优先保持向后兼容。必要的不兼容变更原则上提前公告，并提供迁移示例和过渡期。涉及数据丢失等紧急风险时，发布说明将列明影响和升级步骤。

### Operations in 0.2.0 · 当前接口

| Python | What you can do | 能做什么 |
| --- | --- | --- |
| [`create_docx`](docs/api.md#create_docx) | Start a report with one DWG and a PNG preview | 用一张 DWG 新建报告，自动生成 PNG 预览 |
| [`insert_dwg`](docs/api.md#insert_dwg) | Append a drawing or place it in an empty paragraph, including in a table | 追加图纸，或插入指定的正文、表格空段落 |
| [`list_drawings`](docs/api.md#list_drawings) | Inspect embedded drawings in document order | 按文档顺序查看内嵌图纸 |
| [`extract_dwgs`](docs/api.md#extract_dwgs) | Save the embedded DWGs to new files | 将内嵌 DWG 提取为新文件 |
| [`fit_drawings`](docs/api.md#fit_drawings) | Shrink oversized display boxes after editing | 编辑后缩小过大的图纸显示框 |

<a name="history"></a>

## Development history · 开发历程

P labels identify development stages. For installable versions, see the [changelog](CHANGELOG.md). Each result applies to the build and environment tested at that time.

P 编号用于追溯开发阶段。可安装的版本见[变更记录](CHANGELOG.md)。以下结果仅对应当时验证的构建和环境。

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
