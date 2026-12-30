# Changelog · 变更记录

[Unreleased · 未发布](#unreleased) · [0.2.0](#release-020) · [0.1.0](#release-010) · [Development notes · 开发记录](#development) · [Early experiments · 早期试验](#experiments)

I started with a question. Could I put a DWG into a report, let someone edit it and get their changes back out of that same file? Three checks shaped the library. Close the report and reopen it. Extract the drawing and find the edit. Finally, try creating the report on a machine with neither Word nor AutoCAD installed.

这个库起于一个很实际的问题。报告里有一张工程图，能否只给一份 DWG，就在 Word 中看到图形，交给同事修改以后，还能从文档中取回修改过的图纸？

这条路上有三次决定性的检查。第一次把 Word 关掉再打开，发现刚才在 CAD 中看到的内容没有留下。第二次从文档中重新取出 DWG，终于读到了刚画的标记。第三次把生成程序送进一台没有安装 Word 或 AutoCAD 的电脑，检验它能否独立完成工作。

Release entries cover changes that affect users. The dated notes below explain how the work was tested. Phase labels such as P10.2 identify experiments and development builds. Each result applies to the build and environment described. Deprecations and removals will have separate entries when applicable.

先看版本变化，再按日期倒序追溯问题和验证过程。P10.2 这样的编号用于查找当时的实验或开发包。不同阶段的测试数字分开看，同一批图纸重复验证不累计。涉及弃用（Deprecated）或移除（Removed）时，单独记录受影响的接口和迁移办法。

<a name="unreleased"></a>

## Unreleased · 未发布

<a name="release-020"></a>

## 0.2.0 · Windows & Linux

[English](#en-020) · [简体中文](#zh-020) · [Checksums · 校验值](#packages-020)

<a name="en-020"></a>

### English

A report can now start on a headless Linux server and travel to a Windows desktop for editing. The five Python operations keep their existing call patterns. Use CPython 3.12 and install the [wheel for your platform](docs/writer.md). Source builds need Rust. See [compatibility](docs/compatibility.md) for the desktop and offline test scopes.

**Template check** · In Word, a complete picture in a short fixed row could overlap the next row. Allow room for paragraph layout, fit the specific drawing and recheck the page break. [Reproduction and example](docs/sizing.md#layout)

#### Added

- A valid dimension outline can disappear in a full-model PNG. The renderer now checks the final scale and compares pixels with subpixel labels hidden as a group. The original view stays intact. See [pre-write warnings and optional enlarged outlines](docs/rendering.md#tiny-dimensions).

- A [small Chinese fallback](docs/rendering.md) now ships with the package. The renderer opens it only when local candidates cannot cover a character. The code remains MIT licensed. The renamed font retains its [OFL terms](FONT-LICENSE.txt).

- Wheels now bundle one Rust writer for both Windows x64 and Linux x86-64. See [installation and migration](docs/writer.md). Reading, extraction and resizing do not load the extension.

- Both writing operations accept [local font mappings](docs/api.md) through `font_map`. The renderer can match other filenames in `font_dir`, check each glyph and report substitutions. See [font coverage](docs/rendering.md) for the tested languages and limits.

- Added [tests for existing documents](tests/integration/test_portable.py) that run without a native OLE writer. They cover a body paragraph, a table cell, PNG and WMF previews, recovery after preview damage and concurrent output.

- Added a [bilingual API guide](docs/api.md), a [file index](docs/files.md) and a quick guide to the repository root.

- Added a local check for unreviewed package classifiers before building. See [why the first upload failed](#classifier).

#### Changed

- Packages now declare both Windows and Linux in their metadata. The [deployment guide](docs/writer.md) covers clean installs, server fonts and preview checks. The distribution check rejects missing platform declarations and changes to the reviewed font notice.

- Previously, a label such as `直径⌀32` could fail when the Chinese characters and diameter sign came from different fonts. Dimensions now use a verified family list for the same text path. An unavailable glyph still stops generation.

- Prebuilt wheels are platform-specific. Source builds require Rust, Cargo and a native linker. The five Python calls stay unchanged.

- The home page now opens with an English installation and recovery example. The [Chinese guide](README.zh-CN.md) and the author's note remain available.

- The [roadmap](ROADMAP.md) and [design decisions](docs/decisions.md) now cover stability, Linux research and font checks in both languages. A font inspection API and a CLI remain proposals.

#### Removed

- Wheels no longer require pywin32. Remove `[writer]` and the separate `dwg-docx-writer` pin. Clear `DWG_DOCX_WRITER=windows` before writing. The internal `dwg_docx.storage` module now lives in a separate Windows acceptance script. Published 0.1.0 is unchanged.

#### Fixed

- Single-line text now uses its width factor both inside and outside blocks. A label near the edge can change the preview bounds and the initial display height.

- Supported multi-point cubic fit splines now follow the stored start and end directions independently. See [preview limits](docs/rendering.md#preview-accuracy) for supported cases.

- An invisible block reference no longer prevents a visible drawing from rendering. The preview also omits attributes belonging to the hidden instance. Empty drawings and missing visible block definitions are still rejected.

- Inserting a drawing could make a broken header image point to the new preview. Insertion now reserves internal targets across the package, including missing images and OLE parts.

- Fitting now checks for a single positive point value per axis before deciding that a drawing needs no changes. Ambiguous sizes still allow DWG recovery. Repeating a fit with the same limits no longer shrinks a rounded box by another 0.01 pt. Object errors include the input and drawing index when known.

- A failed temporary-name cleanup after a successful hard link now issues a `RuntimeWarning`. The completed file is kept. If writing failed first, the original error retains its type and carries a cleanup note. See [output recovery](docs/api.md#extract_dwgs).

- A dimension marked `L=40` could appear as `36.656` in the preview. The fallback renderer now preserves verified labels and simple numeric overrides. If it cannot confirm a reading, creation and insertion stop before writing the document. [Scope and examples](docs/rendering.md#dimension-readings)

- The preview worker used to look up the Windows `SystemRoot` before checking a supplied font directory. With that variable missing, even a drawing without text failed during initialization. Font discovery now uses local platform directories. Dimension labels can use multiple verified fonts. If no candidate covers a required glyph, rendering stops. [Font tests](tests/unit/test_fonts.py) cover missing glyphs, competing names and isolated jobs.

<a name="zh-020"></a>

### 简体中文

现在可以用无桌面的 Linux 服务器生成报告，再交给 Windows 电脑上的同事编辑。五个 Python 操作沿用原来的调用方式。请使用 CPython 3.12 和[对应系统的 wheel](docs/writer.md)。从源码构建需要 Rust。离线测试与桌面实测范围见[兼容说明](docs/compatibility.md)。

**模板核对** · Word 中的图片看着完整，固定行高不足时却会压到下一行。请预留段落排版空间，适配指定图纸后重新检查分页。[实测条件和示例](docs/sizing.md#layout)

#### 新增

- 标注有字形，缩进整张预览后却可能完全看不见。渲染器按实际方向检查字形大小，对不足一像素的标注分组隐藏复绘，检查整图是否发生像素变化。保留全图和原始 DWG。可通过 `PreviewWarning` 在写入前中止，或用[示例](examples/review_dimensions.py)单独放大核对。

- 精简服务器即使能正常安装，也可能在遇到第一个汉字时停止。本版新增按需加载的中文兜底字体，覆盖 GB2312 的 6,763 个汉字及部分额外字符。代码继续采用 MIT，字体单独保留 OFL 许可。

- Windows x64、Linux x86-64 的 wheel 均内置同一个 Rust 写入器。详见[安装与迁移](docs/writer.md)。枚举、提取和适配无需加载扩展。

- 两个写入操作新增 [`font_map` 本地字体映射](docs/api.md)。`font_dir` 可以匹配其他同名文件，渲染时检查字形并报告替代情况。已验证的文字及限制见[字体范围](docs/rendering.md)。

- 增加[已有文档的独立测试](tests/integration/test_portable.py)。不用 Windows 写入器即可验证正文与表格中的对象、PNG 和 WMF 预览、预览损坏后的回提和并发输出。

- 新增[中英 API 速查](docs/api.md)、[公开文件索引](docs/files.md)和仓库根目录用途速查。

- 构建前增加包分类检查，遇到未经核对的分类会停下来。详见[第一次上传失败的原因](#classifier)。

#### 变更

- 本版补齐 Linux 平台分类。[部署指南](docs/writer.md)补充独立安装、服务器字体和预览核查方法。平台声明缺失、随包字体版权或许可正文发生变更时，构建前检查会要求复核。

- 过去尺寸标注要求单个字体覆盖整串字符。即使“直径”和“⌀”都能显示，放在一起也可能失败。现在按字符检查覆盖范围，组合字体后统一定位、旋转并适配标注线留白。显式映射损坏或确实缺字时仍会报错。

- 预编译 wheel 按平台提供。源码构建需 Rust、Cargo 和本机链接工具。五个 Python 操作的调用方式不变。

- 首页改用英文快速入门，补充 PyPI 安装和原图回提示例，保留[完整中文指南](README.zh-CN.md)和作者寄语。

- [路线图](ROADMAP.md)和[设计决策](docs/decisions.md)改为中英双语，补充稳定性、Linux 和字体预检的研究方向。独立字体检查接口和 CLI 仍在讨论中。

#### 移除

- 本版移除 pywin32 运行依赖。请删去开发配置中的 `[writer]` 和单独的 `dwg-docx-writer` 依赖，清除 `DWG_DOCX_WRITER=windows`。原内部模块 `dwg_docx.storage` 移入独立 Windows 验收脚本。已发布的 0.1.0 不变。

#### 修复

- 单行文字在块内外都使用图纸指定的宽度系数。若文字位于图幅边缘，预览范围和初始显示高度可能随之变化。

- 对支持的多点三次拟合样条，分别按原图指定的起点和终点方向绘制。详见[适用范围](docs/rendering.md#preview-accuracy)。

- 隐藏的块引用不再导致含可见内容的整张图纸被拒绝。归属于该隐藏实例的属性文字也会一同隐藏。空画面和缺失定义的可见块仍会被拒绝。

- 页眉里缺失的图片可能意外变成新插入的图纸预览。现在为新预览和 OLE 文件取名时，会避开整个文档包内已被引用的路径，即使原文件已缺失。

- 适配前先核对每个目标的宽、高是否各有一个明确的正磅值，尺寸有歧义时仍可提取原图。同一上限重复适配时，已取整的显示框不会再缩小 0.01 磅。能定位的对象错误会带上文件和图纸序号。

- 硬链接已写成、临时名清理失败时，保留成功文件并发出 `RuntimeWarning`。写入本身失败时，保留原异常类型并补充清理信息。见[输出恢复](docs/api.md#extract_dwgs)。

- 标注写着 `L=40`，预览里却可能变成 `36.656`。备用绘制路径现在保留已核实的文字和简单数值标注。无法确认读数时，新建和插入会在写出文档前停止。[适用范围和示例](docs/rendering.md#dimension-readings)

- 预览进程过去先读取 Windows 的 `SystemRoot`，再检查用户字体目录。缺少这个变量时，连没有文字的图也会初始化失败。现在按平台查找本地字体，尺寸标注可混用经过字形核验的字体。必要字形无法覆盖时停止绘制。[字体测试](tests/unit/test_fonts.py)覆盖缺字、重名与并发隔离。

<a name="packages-020"></a>

### Why the checksums differ · 为什么同名文件的校验值不同

The [GitHub release](https://github.com/SuigintouAi/dwg-docx/releases/tag/v0.2.0) keeps the original tag and three attachments. For [PyPI](https://pypi.org/project/dwg-docx/0.2.0/#files), we reorganized the English and Chinese instructions before the first upload. The wheels have updated descriptions and file records. The source archive also contains the revised guides. The library code, compiled extensions, dependencies and licenses are unchanged. Use the hashes from the site you downloaded from.

[GitHub](https://github.com/SuigintouAi/dwg-docx/releases/tag/v0.2.0) 保留原标签和三个原始附件。首次上传 [PyPI](https://pypi.org/project/dwg-docx/0.2.0/#files) 前，我们把中英文说明分开排版，方便读者用一种语言从头读到尾。两个 wheel 更新了项目介绍和文件校验记录，源码包还收录了修订后的指南。库代码、编译好的扩展、依赖和许可均未改动。请在下载文件的网站核对 SHA-256。

<a name="release-010"></a>

## 0.1.0 · 2026-12-28

### Added · 新增

The first release for Windows x64 and CPython 3.12 can create a DOCX, insert a DWG with a preview, list embedded drawings, extract the DWGs and resize their display boxes. These operations work without Word or AutoCAD. Check the [supported scope](docs/compatibility.md) and [sharing precautions](SECURITY.md).

首个公开版本支持 Windows x64 和 CPython 3.12。可新建 DOCX、插入带预览的 DWG、枚举内嵌图纸、提取原图和调整显示尺寸。五个操作都无需 Word 或 AutoCAD。使用前请阅读[兼容范围](docs/compatibility.md)和[图纸交付提醒](SECURITY.md)。

<a name="classifier"></a>

### Fixed · 修复

#### PyPI 0.1.0 · 2026-12-28

[PyPI 项目页](https://pypi.org/project/dwg-docx/0.1.0/) · [安装说明](docs/package.md) · [原始 GitHub 发行版](https://github.com/SuigintouAi/dwg-docx/releases/tag/v0.1.0)

**Why the same filenames have different hashes.** PyPI rejected the first upload because `Topic :: Scientific/Engineering :: CAD` was not an accepted classifier. For PyPI, I rebuilt both archives with `Topic :: Scientific/Engineering`. The code, dependencies, license and version stayed the same. The original GitHub tag and attachments were retained.

**为什么同名文件的校验值不同？** 第一次上传时，PyPI 拒绝了未收录的分类 `Topic :: Scientific/Engineering :: CAD`。给 PyPI 的两个包只修正了分类，改用 `Topic :: Scientific/Engineering` 后重新构建。版本号、运行代码、依赖和 MIT 许可保持不变。GitHub 原标签和首发附件原样保留。

**Verification.** The manual workflow checked the SHA-256 values of the original and rebuilt files. The PyPI wheel and source distribution were installed in separate clean Windows environments. Each passed the same 126 public tests and a drawing round trip. Match the checksum to the download source.

**怎么验证。** 手动触发的发布流程核对了 GitHub 原附件和修正后两个包的 SHA-256。从 PyPI 取得的 wheel 和源码包分别装进两个全新的 Windows 环境，各通过同一套 126 项公开测试和一次图纸往返。核对校验值时请先看下载来源。

| 来源 / Source | 文件 / File | SHA-256 |
| --- | --- | --- |
| PyPI | `dwg_docx-0.1.0-py3-none-any.whl` | `5242bbe560a6ef8dc04dc45c3c909d6b27525149c197fb4d9b3bbd57a8f81033` |
| PyPI | `dwg_docx-0.1.0.tar.gz` | `0ebc201aec21d1b1562b6dc73546c81771a91f665e350d6a71366bab96bce823` |
| GitHub | `dwg_docx-0.1.0-py3-none-any.whl` | `6d6b39b1423c5e38573cb6e6f74005aefedfe7f6e403cb383b1a0a8a670733ed` |
| GitHub | `dwg_docx-0.1.0.tar.gz` | `2daf53c92f11a8158d7e15910de2ef371dacbac05b794a0ab4c245cae083ddcf` |

<a name="development"></a>

## Development notes · 开发记录

### 2026-12-31 · P14.0.5 · Checking text, curves and visibility · 文字、曲线和可见性

A label changed width when moved into an unscaled block. A transform check had accidentally gated the width factor. A second problem appeared before painting, when expanding an invisible block produced an empty result. [Synthetic DWG tests](tests/integration/test_preview.py) compare the embedded PNGs with and without a block, and with and without a hidden instance.

同一行字放进不缩放的块里，宽度却变了。原来文字宽度的处理取决于是否有变换矩阵。另一个问题发生得更早，隐藏块在展开时没有输出，被当成了空块。现在先按可见性选择对象，再统计和绘制。[自制 DWG 测试](tests/integration/test_preview.py)比较块内外文字的预览，也检查增加隐藏块后原画面是否保持一致。

Counting splines missed changes in their shape. The renderer previously read raw tangents for two-point fits only. It now checks matching fit data and applies each supported direction in local coordinates. [Curve tests](tests/unit/test_dimensions.py) compare two Bézier spans, endpoint derivatives and an unconstrained end. Local Windows checks covered 818 specified directions. Exact agreement with a desktop renderer remains unverified.

样条条数正确，端点走向也可能不对。此前只有两点拟合会读取附加切向。现在核对原始拟合点，再在局部坐标中分别施加可用的端点方向。[曲线测试](tests/unit/test_dimensions.py)对照两段贝塞尔曲线、端点导数和未指定方向的自然边界。本机 Windows 检查了 818 个指定方向，未与桌面客户端逐像素比对。

### 2026-12-30 · P14.0.4 · Protecting surrounding content and output · 文档与输出保护

A header could change meaning even when its XML stayed byte-for-byte identical. Relationship IDs are local to each part, but every part shares the same file names. A [test with missing targets](tests/integration/test_boundaries.py) checks which names remain unused after insertion. The [fit and output tests](tests/integration/test_portable.py) also check the document after a second fit and the files on disk when cleanup fails.

这次发现，只对比页眉 XML 还不够。关系编号归各个部件自己管理，图片和附件的路径却是共用的。页眉一个字节都没变，原本失效的关系也可能指向新图。现在[插入测试](tests/integration/test_boundaries.py)还会检查哪些路径应该继续空着。

另一个线索来自重复适配。3000 × 1763 的预览第一次缩到 200 × 117.53 磅，第二次却成了 199.99 × 117.53 磅。取整后的短边成了新的约束。现在先核对实际上限，再检查现有尺寸能否由同一比例取整得到。[适配和输出测试](tests/integration/test_portable.py)还会在写入与清理先后失败时，核对磁盘实物、异常类型和完成清单。

### 2026-12-30 · P14.0.3 · Checking the displayed reading · 核对实际绘制的读数

An explicit label survived decoding, but a fallback drawing routine treated the equals sign as a constraint and substituted the measured length. The diagnostic record still showed the original label. The adapter now withholds the measurement from that routine and checks the resolved text. The [regression test](tests/integration/test_mixed_dimensions.py) checks the text sent to the artist and compares the PNG with a literal reference and a measurement-only control.

解码后文字和诊断记录都正确，备用绘制函数却把等号当成了约束标记，改用了测量长度。适配层现在只给这条路径传入选定的读数，绘制前再检查一次。[回归测试](tests/integration/test_mixed_dimensions.py)核对实际交给文字绘制函数的内容，并把输出与直接绘制原文、只绘制测量值的两张图分别对照。

### 2026-12-30 · P13.5 · Shipping one writer · 单包写入

The previous prototype required two matching wheels and a Windows dependency even when it used Rust. The library now loads a private extension from its own wheel. A missing or incompatible extension still stops new documents and insertions before rendering. The Windows reference stays available for comparing the three streams and class identifier.

上一阶段安装 Rust 写入器需要配对两个包，Windows 还要安装原生存储依赖。现在写入时直接加载同一 wheel 里的扩展，缺失或不兼容时仍会在渲染前停止新建和插入。保留 Windows 原生工具，独立对照三条数据流和根类标识。

### 2026-12-30 · P13.4.3 · Editing across systems · 跨系统编辑复验

A synthetic drawing could be previewed and recovered byte for byte, yet AutoCAD rejected it during activation. I repeated the test with two previously editable drawings. I embedded each with the Windows native writer and with the same Rust writer on Windows and Linux. On one Windows workstation, Word and AutoCAD saved a new circle in all six copies. I reopened each report and checked the circle in the extracted DWG. The five Python calls stay the same. Existing Windows installations can keep working without the optional wheel.

一张自制图可以生成预览，取回的文件也一字不差，激活时 AutoCAD 却提示图形文件无效。于是我选了两张以前确实改过的图，分别用 Windows 原生存储和 Windows、Linux 上的 Rust 写入器生成文档。在同一台 Windows 电脑上，六份副本都能画上红圆、保存并重开。把 DWG 从报告里取出来，也能找到那个圆。五个函数的调用方式保持不变，原来没有安装配套包的 Windows 环境仍可继续使用。

[Large drawings and dimensions · 大图与尺寸标注](#dimensions) · [Missing details · 预览缺失](#preview) · [Safe recovery · 提取恢复](#recovery) · [Edits that vanished · 回写丢失](#writeback)

### 2026-12-28 · P11.5 · Sharing a report · 公开说明与反馈

Added the author's note, credits, voluntary feedback and commercial use guidance. The report can carry information hidden in the preview. A sharing checklist and feedback template help users avoid posting work files. Package links were checked without publishing personal contact details.

- 中英文首页和 PyPI 介绍补充作者在编写检测报告时遇到的插图与保存问题，精简上游致谢和商业使用说明。反馈完全自愿，MIT 许可证保持原文。
- 提醒分享文档前检查完整 DWG，包括预览不可见的内容。新增[交付前检查建议](SECURITY.md)和 GitHub 使用反馈模板。
- 发行元数据加入项目主页、源码和问题反馈链接。打包时逐项核对链接，不填写个人联系方式。五个操作、运行依赖和版本号不变。

### 2026-12-28 · P11.4 · Final review · 首版准备

Prepared `0.1.0` with the same operations, dependencies and preview scope as `0.1.0rc1`. Reviewed both installation paths, local paths and credentials. Expanded ignore rules for local files.

- 将版本号更新为 `0.1.0`，同步两种本地发行包的安装说明。五个 Python 操作、运行依赖和预览范围与 `0.1.0rc1` 相同。
- 扩大本地路径和凭据检查范围。补充仓库忽略规则，减少误收本机材料的风险。

### 2026-12-28 · P11.3 · Release candidate · 首个候选版

Reviewed archive metadata, links, credentials and author details. The `0.1.0rc1` wheel and source distribution were checked locally and on two offline Windows Server 2022 VMs without Word or AutoCAD. Each installation passed 120 public tests. Round trips matched at 113/113 and 57/61. Of the latter 57, 33 had warnings. Four inputs were rejected without output.

- 为 `0.1.0` 准备首个候选包，沿用 P11.2 的五个操作、运行代码和固定依赖。同步本地安装命令，保留[已知限制](docs/known-issues.md)。
- 加强仓库、wheel 和源码包的隐私检查，重点复核凭据、网络地址、归档注释和作者信息。说明文档只保留实际使用场景，项目仍以 GitHub 用户名署名。
- 在两台断网的 Windows Server 2022 虚拟机上分别验证候选版 wheel 和源码包。结果见[兼容说明](docs/compatibility.md)。

本机和两台虚拟机上的候选包安装各通过同一套 120 项公开测试。原组 113/113、独立组 57/61，后者 33 份带警告，另 4 份按预期拒绝输出。此处是候选包的离线结果，桌面编辑记录见 P10。

### 2026-12-28 · P11.2 · Attribution and public files · 开源文档与署名

Added the MIT license under SuigintouAi to both archives. Prepared an English guide, a synthetic preview, contribution instructions and safety notes. Reviewed repository and package contents separately. The runtime dependencies and five operations were unchanged.

- 以 SuigintouAi 署名，wheel 和源码包均附带 [MIT 许可证](LICENSE)。仅更新开发版，五个公开操作与依赖保持不变。
- 补充[英文入门](README.en.md)、自制图纸预览、[反馈与贡献指南](CONTRIBUTING.md)及[安全说明](SECURITY.md)。单独检查仓库文件和发行包，避免带入个人资料和测试材料。

### 2026-12-28 · P11.1 · Package identity · 本地候选准备

Chose `dwg-docx` for distribution, `dwg_docx` for import and MIT for licensing. Added package instructions for all five operations. Moved from `0.1.0.dev0` to `0.1.0.dev1` to distinguish local builds. The license file and attribution followed in P11.2.

- 项目名称确定为 `dwg-docx`，导入名保持 `dwg_docx`。当时选定 MIT，许可文件与署名在 P11.2 补齐。
- 增加[安装及五个操作的完整示例](docs/package.md)作为安装包的独立说明，补充适用环境和检索关键词。核对两种发行包的元数据和许可文件状态。
- 开发版本从 `0.1.0.dev0` 调整到 `0.1.0.dev1` 以区分本地产物。五个操作、运行依赖和支持范围不变。

### 2026-12-28 · P11.0 · Reproducible installation · 公开安装与发行检查

Documented public dependency sources and licenses. Listed source files explicitly in `MANIFEST.in`. Added separate checks for reviewed inputs, archive contents and dependency metadata. No runtime code or version change.

- 补充使用本地 wheel 和公开依赖的安装说明，整理[固定依赖的来源、许可及组件声明](docs/dependencies.md)。
- 改为在 `MANIFEST.in` 中逐文件列出公开源码。构建工具可复制已审查文件，分别检查 wheel 和源码包的清单、内容及依赖声明。未改变运行代码或版本，未发布。

### 2026-12-28 · P10.3 · Renderer maintenance · 渲染维护与回归整理

Centralized access to ezdwg internals and separated decoding, text, linework, hatching, layout and validation. Stopped collecting detailed test geometry in ordinary runs. On three drawings, both diagnostic modes produced identical PNGs and result fields. Both environments passed the same 106 tests. Both drawing sets matched P10.2, including the four refusals.

- 保持五个公开操作、诊断字段、输出规则和兼容范围不变。集中管理 ezdwg 内部接口，分开处理图纸读取、文字、线段与填充、画布适配和结果检查。
- 正常生成文档时不再额外记录整套样条坐标、图块路径、文字框等验收数据。保留相同的可见性和完整性判断。增加[预览复核建议](docs/rendering.md#如何判断预览是否可用)。
- 本机独立安装与开发环境各通过同一套 106 项公开测试。原组 113 份和独立组 61 份的结果与 P10.2 一致，详见[本机离线复验](docs/compatibility.md#p103-本机离线复验)。

另选 3 份图纸分别用详细诊断和普通绘制跑一遍，PNG 和返回字段均一致。独立组保留 4 份失败的错误类型和无输出行为，避免把减少诊断记录误当成放宽检查。

<a name="dimensions"></a>

### 2026-12-28 · P10.2 · Dimensions, attributes and timeouts · 尺寸标注、属性与大图

A dimension could have a placeholder where the displayed reading was expected. The linked anonymous block could still contain the formatted text. The renderer now checks the stored reading, position, orientation and any override before using it. Ambiguous readings still block output. Attribute matching uses the owning insert. A two-point cubic fit needs explicit parameters and both end tangents.

One drawing with 48,597 lines timed out. Above 4,096 lines the renderer now batches the segments while preserving their individual styles. The same input completed generation and extraction checks in about 14.8 seconds on the test machine, within the unchanged 120-second limit.

All 98 tests passed. The original 113 were stable. The independent set went from 47 to 57 successful round trips out of 61. Seven gains involved dimensions, two involved attributes and two-point splines, and one had timed out. All ten new successes carried warnings. Checks at 138 dimension labels on nine drawings compared text, anchors, orientation and visible strokes. Tiny labels, tolerance layouts and arrowheads still warrant visual review. In total, 33 of the 57 outputs had warnings. Two inputs had no decoded model-space entities, one lacked a block definition and one lacked reliable dimension text in a sparse view. This was a local offline test.

**发现与定位。** 上一轮有 8 份图纸因标注未解析而中止。尺寸对象本身可能只有占位符，实际显示的数字、单位和公差保存在关联的匿名块里。若直接把测得的几何长度填上去，就可能丢失用户设置的单位、精度或覆盖文字。

**处理。** 核对匿名块中唯一可信的文字记录、位置、方向和原有覆盖值。支持角度、半径、直径、双单位、分数和常用公差。只有居中文字过宽、两侧留白边界明确时才收窄，并提醒复核。无法确定读数时仍拒绝生成。

属性按插入对象及标签核对，明确空值和唯一编号后缀可以带警告处理，拒绝冲突记录。两点三次拟合样条要求有明确参数及两端切向量。

**还有一张图为什么超时？** 这张图有 48,597 条直线。模型空间与展开块中的直线合计超过 4,096 条时，改为批量绘制，保留各段的颜色、线宽和虚线相位。单图时限仍为 120 秒。原来超时的样本在该次本机试验中约 14.8 秒完成生成和回提核验。其他机器和图纸的耗时可能不同。

**验证。** 本机离线安装新开发 wheel，98 项公开测试通过。原组 113 份的预览、尺寸、警告和回提与 P10.1 一致。独立组从 47/61 增至 57/61。新增的 10 份中，7 份涉及标注，2 份涉及属性和两点样条，1 份是前面的大图，全部带有警告。

**仍要复核。** 在 9 份新增成功图纸上核对了 138 处标注的文字、锚点、方向和预览墨迹。小字、公差排版、收窄的文字和近似箭头仍应对照原图。57 份中 33 份有警告，另 4 份未生成，分别涉及模型空间图元未读出（2 份）、缺失块定义（1 份）和标注文字缺失且画面过疏（1 份）。详见[分组复验](docs/compatibility.md#p102-本机离线复验)。本轮未重跑实机或虚拟机试验。

<a name="preview"></a>

### 2026-12-28 · P10.1 · Missing hatches, text and colors · 离线预览与块内图元

One preview lacked the diagonal strokes of an ANSI31 hatch. Leader text could disappear and blue labels could turn black. The renderer now clips pattern lines to boundaries and holes, draws multiline leader text, restores supported colors and expands more block entities.

The new wheel passed 82 public tests. Round trips rose from 18 to 47 of 61. Checks covered 29 expected hatch strokes, 33 lines of text in six multileaders and 11 blue labels. Only two PNGs in the original 113 changed, both in and around the hatches. Four of five nested-block examples passed. Of the 47 completed drawings, 23 carried warnings. Review complex islands, curved boundaries and custom arrows.

**发现。** 一张图已经生成报告，取回的 DWG 也与原件一致，但预览少了 ANSI31 斜线。其他图上还发现多重引线文字缺失、蓝色标签变黑。只核对是否生成 PNG 和原图哈希，会漏掉这类问题。

**定位与处理。** 对照解码出的图案参数、文字记录、颜色和实际内嵌的 PNG，分别检查三个环节。

- 填充按线族、间距和相位生成笔画，在闭合边界内裁剪，保留孔洞、虚线和点。块内图案先在局部坐标裁剪，再变换。无有效定义、边界未闭合或超过绘制预算时拒绝生成。
- 平面多重引线分别处理文字、显式换行、引线和常用箭头。即使没有引线段也保留文字。普通文字和支持的线条按解析颜色绘制，在白底上调暗过亮的颜色。
- 补齐块内多段线、样条、椭圆、文字、属性、实心图元和嵌套变换。可变属性缺少匹配值时不拿默认值顶替。详见[预览边界](docs/rendering.md)。

**验证。** 在 ANSI31 取样区内，29 条预期斜线都能找到墨迹。另核对了 6 处多重引线的 33 行文字，11 处蓝色标签恢复颜色。5 份嵌套块样本中有 4 份能生成并完整回提。各项样本有交叉。

本机新环境安装开发 wheel，82 项公开测试通过。原组 113 份均完整回提，111 份 PNG 不变，另两份变化集中在图案区域及边缘。独立组从 18/61 增至 47/61，23 份有警告。复杂岛屿、曲线边界和自定义箭头仍要复核。见[独立来源图纸](docs/compatibility.md#独立来源图纸)。本轮未重跑实机或虚拟机试验。

### 2026-12-28 · P10 · A second set of drawings · 独立来源图纸验证

All 113 original inputs could round-trip, yet only 18 of 61 independently sourced drawings passed. Of 43 failures, 36 first hit an unsupported entity inside a block. Four previews were rejected, two drawings yielded no model-space entities and one timed out. Examining the actual PNGs exposed omissions even among successful runs. This check changed no library behavior.

- 使用同一开发 wheel 离线处理 61 份新图纸。18 份生成 DOCX 并逐字节回提，43 份未生成，其中 36 份首先遇到不支持的块内图元。此组与既有 113 份回归分开记录。
- 确认图案填充、多重引线文字可能缺失，普通文字可能改变颜色。详见[预览核对结果](docs/compatibility.md#独立来源图纸)。本次仅补充验收与说明，未更改库行为。

### 2026-12-28 · P10 · Editing on the desktop · 桌面编辑复验

Ordinary Word saves retained all 113 drawings, previews, sizes and three OLE streams. On Word 16.0.20625 and AutoCAD 2025 at 125% scaling, all seven edited copies retained the new mark after reopening. The test covered five drawings, a table and two drawing areas. All 14 resized copies preserved content and page placement. One width in Word was 0.5 pt over the limit. Dense annotations could shrink. A desktop shutdown issue was recorded separately.

- 同一开发 wheel 生成的 113 份单图经 Word 普通重存，DWG、PNG、原生尺寸及 OLE 三个流均保留。用 Word 16.0.20625 和 AutoCAD 2025 实际编辑 7 个副本，保存并重开后均能从图纸读回新增标记。覆盖五张不同图纸、一份表格报告和两种绘图区，系统缩放均为 125%。
- 14 份适配结果均保留图纸、预览和目标页码。文件中写入的尺寸均在限制内，Word 实测有一份比要求宽 0.5 磅。密集标注回写后可能变小。桌面试验中 AutoCAD 仍有退出残留，见[已知问题](docs/known-issues.md)。

### 2026-12-28 · P10 · Offline installation · 离线安装验收

One development wheel passed 68 public tests in each of two CPython 3.12.7 environments, one local and one offline Windows Server 2022 x64 VM without Word or AutoCAD. Recovered drawings, PNGs, sizes and warnings agreed for 113 files. Two report insertions and 17 previously edited documents also agreed. Whole-file hashes differed. Desktop editing was a separate check.

- 同一开发 wheel 在本机独立环境和未安装 Word 或 AutoCAD 的断网 Windows Server 2022 x64 虚拟机中通过安装、依赖检查和 68 项公开测试。两边使用 CPython 3.12.7 及同一组固定依赖。
- 113 份图纸的回提、PNG 哈希、尺寸和警告结果一致。两份报告的插入及 17 组历史回写文件的离线处理结果一致。整包哈希存在差异。此次没有重新验证桌面编辑或公开来源安装。

### 2026-12-28 · P9.2 · Limits and diagnostic errors · 文件限制和诊断

An output name can become occupied between the initial check and the write. The final write now protects the competing file and reports the target in `FileExistsError.filename`. Input checks cover the drawing header, payload and sizes before reading. Limits are 64 MiB per drawing, 512 MiB each for the DOCX, expanded members and accumulated DWGs, and 10,000 ZIP members. Renderer metadata and image digests are checked. Errors distinguish decoding, font and worker failures.

- 在读取输入和内嵌流之前检查大小，限制单张 DWG 为 64 MiB。DOCX 整包、解压总量和按出现次数累计的 DWG 各限 512 MiB，保留 10,000 个 ZIP 成员上限。输出重新检查。
- 收紧图纸头及空载荷检查。区分版本不支持、解码失败、空模型、缺字、渲染拒绝和子进程异常。处理异常提供 `code`、`source`、`index`、`details`，成功结果保留原有警告和字体字段。
- 指定目录中的候选字体损坏时报告文件名。缺字时尽可能给出图元类型、句柄和字符码位。父进程校验子进程结果、PNG 摘要和画布声明。
- 统一预检和并发提交阶段的冲突路径。竞争者已创建的文件受到保护，原生 `FileExistsError.filename` 指向目标文件。批量提取保留 P9.1 的成功清单与失败位置。

**怎样复验。** 让两个进程争用同一路径，检查已写入文件是否完整，失败一方报告的是否是用户要求的目标路径。P9.2 的 12 轮双进程竞争和超限文件试验与 68 项公开测试分别记录。详见[错误码和恢复字段](docs/diagnostics.md)。

<a name="recovery"></a>

### 2026-12-28 · P9.1 · Document boundaries and recovery · 文档边界和提取恢复

A damaged preview relationship can coexist with a readable drawing. Extraction now warns and returns verified DWG bytes. Insertion and sizing retain strict checks. Batch extraction checks all names first and reports completed paths and the failed target if an individual write fails.

Placement tests cover merged cells, occupied paragraphs, ambiguous document structure and alternate markup. Ambiguous object and shape associations are rejected. Existing objects and paragraph formatting are preserved. Size limits are rounded down to hundredths of a point before proportional fitting.

- 保留五个公开操作及其成功返回类型。插入时拒绝合并续接格、非空段落和有歧义的正文末尾，保留合并起始格、跨列单元格和段落属性。
- 收紧兼容范围。主文档指向不明确、内嵌 CAD 涉及兼容分支、对象与形状配对有歧义时会明确报错，避免重复提取或只修改一份兼容内容。
- 保护已有引用、其他对象和显示尺寸。显示上限精确到 0.01 磅，先向下取可表示的上限，再等比适配。
- 预览缺失或损坏时，`extract_dwgs` 可取回通过检查的 DWG，并发出带索引的 `PreviewWarning`。插入和适配会拒绝缺失或未通过检查的 CAD 预览。
- 批量提取仍预检所有文件名。若逐文件检查或写入失败，原生系统异常附带 `completed_paths`、`failed_index` 和 `failed_path`，已成功写入的文件保留。

**定位依据。** 文档里的预览关系和内嵌对象关系指向不同部件。用自制文档分别破坏预览引用和 DWG 数据流，能区分“图片看不了”和“图纸取不回”。只有前一种情况可以在警告后继续提取。中途写入失败时，对照已落盘文件与异常里的成功清单，确认没有把其他进程生成的文件算进来。

[Recovery cases · 恢复用例](tests/integration/test_boundaries.py) · [Concurrent writes · 并发写入用例](tests/integration/test_reliability.py)

### 2026-12-27 · P8 · A standalone Python package · 独立拆分

Separated the five operations from the report workflow. Added body and table placement, output checks and a separate renderer process. Extraction reads stored data without loading the renderer. Verified an independently installed wheel on Windows x64 and CPython 3.12 with two DWG generations. Only synthetic fixtures went into the public tests. The name, API and license were still under review.

- 从原报告工作流中抽出 Python 包，提供新建 DOCX、插入 DWG、列出对象、提取原图和调整显示尺寸五个入口。
- 支持正文末尾、指定的正文空段落、表格中的空段落。写入时检查部件路径、关系和对象编号，重新读取输出并核对已有图纸。已有输出文件默认受到保护。
- 把预览绘制移入独立 Python 进程，隔离缓存、字体选择和绘图配置。提取时只读文档与复合文件，不加载渲染器。
- 增加用代码生成图纸的公开测试，将真实业务素材和实验原件留在本机私有区。首个开发轮子使用独立安装环境验证。
- P8 当时只验证 Windows x64、CPython 3.12 和两代 DWG 输入。文档写入和取回可脱离桌面应用，交互编辑的实测组合是 Word 和 AutoCAD。当时项目名、接口和开源许可证尚未定稿。

<a name="experiments"></a>

## Early experiments · 独立项目前的验证

### 2026-12-27 · P7.1-B4 · When page count missed clipping · 图纸可以修改，版面也要守住

The first five edited drawings extended beyond the text area, yet each document still occupied one page. Eighteen ordinary-save comparisons identified a size reset between 31,680 and 31,681 twips on the tested setup. More conservative sizing and padding kept all five retests inside their frames. One report kept the figure on page 6 of 10. Shrinking the boxes alone also corrected five oversized objects without changing their DWGs or WMFs. All 17 edit sessions across five drawings retained the new circle after reopening.

最初 5 张图编辑后都越过了版心，文档却依然只有一页。继续用页数验收会漏掉裁切。后来加入了实际显示宽高、绘图区、回写预览比例和红圆形状的检查。

- 做了 18 组 Word 普通重存对照。在该版本上，把原生尺寸声明从 31,680 增至 31,681 twip 会使声明被重置。实验据此选取较保守的宽度声明，给过高或过宽的预览补白，保持绘图比例。
- 同样的 5 张图再次编辑，5 张都落在原框内。一份真实报告中的附图仍在第 6 页，总页数仍为 10。图可能缩小。其他显示环境仍待实测。
- 另试了一次事后修正。只改显示框的宽高，5 份超宽对象都重新放进原框，编辑后的 DWG 和 WMF 未动。
- 17 次实机编辑覆盖 5 张不同的图纸及各组对照。保存、关闭和重开后均能提取新增的红圆。这里验证的是当时的实验程序。

### 2026-12-27 · P7–P7.1-B3 · Hidden environment dependencies · 把开发机上的隐含依赖找出来

B2 and B3 each round-tripped the same 113 DWGs without a donor object, preview or template. Font initialization once stopped on a single missing file. With glyph checks, all 66 single-font omission trials completed, with warnings for all 17 visible changes. With all six system candidates missing, 45 geometry-only drawings passed and 68 text drawings were rejected. A changing root timestamp explained why whole-container hashes alone were misleading.

- 先在开发机隔离 Python 环境，再用断网的中文 Windows Server 2022 评估系统复核。只输入 DWG，未带入旧 OLE、预览或报告模板。B2、B3 各处理同一批 113 张 DWG，生成和提取均通过，图纸逐字节一致。
- 发现原来的字体初始化会因单个文件缺失而中止。改为检查可用字体和字符覆盖。66 次单项缺失试验全部生成，17 次像素变化均给出提示。六种候选系统字体都不可用时，45 张纯几何图成功，68 张含文字的图明确拒绝生成。
- 定位了容器哈希变化。根目录时间戳会变化。现在分别核对 DWG、预览、对象关系和显示尺寸。

### 2026-12-27 · P6–P6.2 · More complex drawings · 从第一张图走向复杂工程图

All 41 early samples produced previews, but 38 were simple outlines. Expanding to 113 exposed a nearly empty rendering of nested blocks. Block expansion, spline handling and additional checks restored the missing geometry. Two drawings retained hatch warnings, one also for short dashes.

- 早期 41 张保留样本全部有预览，38 张是简单轮廓。其余三张暴露出标注、几何和线型问题。
- 扩展到 113 张后，一张含嵌套图块的图只剩很少内容。加入异常拦截、块展开和样条处理，恢复了六支管结构。
- 113 张均得到非空预览。两张图的图案填充仍需复核，其中一张还存在极短虚线风险。保留这些提示，便于使用者判断。

### 2026-12-27 · P5–P5.1 · Display size after editing · 原生插入也会变大或变小

Changing only the editing area altered the display box after returning to Word. Native insertion showed the same behavior. Drawing persistence and layout became separate acceptance checks.

同一图纸、同一预览，只改变 CAD 编辑绘图区，回到 Word 后外框就会改变。用 Word 原生插入的对象做对照，也复现了这个现象。因此把“图纸是否写回”和“版面是否保持”拆成了两项验收。

### 2026-12-27 · P0–P4 · Starting with a DWG alone · 让使用者只准备一份 DWG

Both generated PNG and WMF previews survived two edit, save and reopen cycles on the reference drawing. PNG became the initial preview. After an edit the report keeps the preview returned by CAD, so callers do not need to prepare a WMF.

- 重新检查历史对象，对比多种预览方案。自动生成的 PNG 和 WMF 都在标准图上完成了两轮真实编辑、更新、保存和重开。
- 选择 PNG 继续开发。初始预览由程序生成，编辑后保留 CAD 返回的预览，使用者无需自己生成 WMF。

<a name="writeback"></a>

### 2026-09-14 至 09-15 · A locked temporary file · 处理临时文件故障

A repeated write in the old workflow failed while reading the temporary OLE file. A file handle could still be open on the next read. The storage path moved to an in-memory compound file with a commit and readback check. Windows reported a sharing violation (error 32) during repeated runs, even when a short test passed. The change concerns OLE storage. Rendering still has a temporary workspace.

**现象。** 早期流程连续处理图纸时，下一次读临时 OLE 文件可能失败，退出时连临时目录也清不掉。单次试验偶尔能成功。

**定位。** 两轮长流程都复现了故障。Windows 返回的是共享冲突（WinError 32），还有句柄未及时释放。仅查看失败后的临时目录，无法判断中间结果是否曾经生成。

**处理与边界。** 将复合文件的创建、提交、读回和校验移到内存，避免紧接着重新打开同一个磁盘中间文件。当前库沿用这条[存储路径](docs/ole-format.md)。预览子进程仍有自己的临时工作目录。

### 2026-09-11 · A saved edit and a distorted preview · 找到可以复核的保存路径

The native object's `Contents` stream held the DWG. Three replacement trials retained new marks and an updated preview after reopening. In one trial, a landscape preview inherited the tall display box of an empty object. Correcting the shape dimensions restored the aspect ratio. The payload, preview and display dimensions need independent checks.

**发现。** 原生对象里有一条名为 `Contents` 的数据流，里面是完整 DWG。替换这条流以后，双击能打开目标图纸。3 次会话都在编辑、返回、保存、重开后读到了新增标记，预览也能更新。

**另一个问题。** 换用空白对象做试验时，图纸内容正确，横向的预览却被拉成了竖长形。对比两个文档发现，替换了图纸和预览，正文里 `v:shape` 的宽高还沿用原空白对象的设置。

**处理与复验。** 显式写入与图纸比例匹配的显示宽高，再走一遍编辑、保存、重开和回提。该次试验中比例恢复，新增标记仍在。此后把原图、预览和显示框分开核验。其他绘图区下尺寸仍可能变化，见[尺寸策略](docs/sizing.md)。

### 2026-09-10 · Why a Package attachment fell short · 放弃普通附件方案

Opening a Package extracted a working copy. After editing and saving, the embedded data and preview were unchanged. A second activation extracted the original bytes again. The native-object control retained all seven original entities and a new text marker. That comparison led to native embedding.

**现象。** 普通 OLE Package 能显示图纸，双击也能按文件关联打开。修改并保存以后，报告看起来还是原来的样子。

**定位。** 比较编辑前后的内嵌数据和预览，两者都没变。再次激活又解出一份原始图纸。第一次改的是解包出来的副本，改动没有带回这份 DOCX。

**对照与决定。** 同机用原生 AutoCAD 对象手工编辑、正常返回并保存。重开后读到了原有 7 个图元和 1 个新增文字标记，预览也更新了。这个对照说明当时环境下原生对象可以回写，后续沿这条路线继续。

### 2026-09-09 · Seven entities in memory, none after reopening · 第一次关掉 Word 再打开

The embedded document showed seven entities in memory. After closing and reopening, the automated trial returned zero. Hiding the object before saving did not fix the loss. A low-level close attempt coincided with a CAD crash and was abandoned. The exact failure in the original save sequence was still unknown. Subsequent tests had to reopen the saved report and check the recovered drawing.

**怎么发现的。** 最初已经能把图纸里的 7 个图元导入 Word 中的嵌入对象。屏幕上看得见，从内存里也读得到。把文档保存、关掉再打开，读到的图元数却是 0。

**怎么定位的。** 直接保存 Word、先隐藏嵌入对象再保存，两种尝试重开后都未保住内容。由此把排查范围从“有没有导入”缩小到“编辑结果有没有写回文档”。当时还无法判定具体是哪个保存步骤出了问题。

**改变了什么。** 一次直接调用底层关闭接口时 CAD 崩溃，随后停用该做法。此后只有把报告保存、关闭、重开，再提取 DWG 核对新增标记，才算验证了回写。

---

See [experiments](docs/experiments.md), [sizing](docs/sizing.md) and [known limitations](docs/known-issues.md). Each future release will have its own version and date.

进一步阅读 [实验及其边界](docs/experiments.md)、[尺寸策略](docs/sizing.md) 和 [已知问题](docs/known-issues.md)。后续正式版本使用独立的版本标题与发布日期，不回填虚构的历史版本。
