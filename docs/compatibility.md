# Compatibility · 已验证的范围

## 0.2.0 · Windows & Linux

| Scope · 项目 | Supported or tested | 支持或验证范围 |
| --- | --- | --- |
| Runtime · 运行环境 | 64-bit CPython 3.12 on Windows x64 or Linux x86-64, glibc 2.28+ | CPython 3.12 64 位。Windows x64 和 Linux x86-64，Linux 要求 glibc 2.28 及以上。 |
| Hosts · 实测环境 | Windows 11 and Server 2022, Ubuntu 24.04, isolated AlmaLinux 8.10 and Debian 12 slim user spaces | Windows 11、Server 2022 和 Ubuntu 24.04。AlmaLinux 8.10 与 Debian 12 slim 为隔离用户空间。 |
| Preview · 新预览 | Model space, AC1027 and AC1032. Check substitutions, dimensions and symbols. | AC1027 与 AC1032 模型空间。请核对替代字体、标注和符号。 |
| DOCX | Inline embedded AutoCAD.Drawing objects in the main body and tables of Transitional DOCX. Linked objects are skipped. | 常规 Transitional DOCX 的正文及表格中的行内内嵌对象。跳过链接对象。 |
| Unverified · 未验证 | Alpine/musl, ARM, macOS, other Python versions and arbitrary desktop editors | Alpine/musl、ARM、macOS、其他 Python 版本和未测试的桌面编辑器。 |

[Install / 安装](writer.md) · [Object scope / 对象范围](api.md#list_drawings) · [Limits / 限制](known-issues.md)

### English

See the [deployment guide](writer.md) for Windows 11 x64 and headless Linux x86-64. Checks on Debian 12 slim used an isolated filesystem inside an offline Ubuntu VM. No system fonts were installed. Matplotlib includes DejaVu fonts, and the wheel supplies a limited Chinese fallback. The same drawings were also checked with a local full Chinese font. A successful round trip does not certify visual equivalence with AutoCAD.

When a template has fixed row heights, check [font substitution and layout](writer.md#font-layout) on each target host. An existing embedded preview stays intact when fitted.

**Desktop evidence from 0.2.0rc2** · Word 16 and AutoCAD 2025 on Windows were used to edit copies made on both platforms. Two DWGs in four layouts on each platform gave eight successful edit, save, reopen and extraction checks. The added circle was present in the recovered drawing each time. A separate Word save and reopen check retained drawings and previews for 206 objects in 194 documents. See [layout limits](sizing.md#layout).

### 简体中文

[部署指南](writer.md)列出 Windows 11 x64 和无桌面 Linux x86-64 的实测环境。Debian 12 slim 使用断网 Ubuntu 虚拟机内的隔离文件系统，未运行 Docker 守护进程。“无额外字体”表示无系统或用户字体，仍可用 Matplotlib 自带字体和本库的精简黑体。同一批输入另用完整中文字体对照。逐字节回提不代表预览与 AutoCAD 的显示完全相同。

模板使用固定行高时，请在每台目标机器核对[替代字体与版面](writer.md#font-layout-zh)。适配已有对象只调整显示框，保留嵌入的预览。

**0.2.0rc2 实机记录** · 在 Windows 的 Word 16 和 AutoCAD 2025 中编辑两端生成件的副本。两张图、四种布局、两个生成平台共八次编辑，保存重开后均能从回提图纸读到新增圆。另有 194 份文档只做 Word 另存与重开，206 个对象的图纸和预览均保留。[版面仍需实测](sizing.md#layout)。

**Evidence boundary.** The desktop results above apply to the release candidate and its test copies. Installation, DWG byte comparison, visual review and editing are separate checks.

**证据边界**　上述桌面结果对应候选包及当时的测试副本。安装成功、回提字节一致、预览准确和可编辑性分别验证。

## Published Windows release and earlier tests · Windows 首版及早期实测

These historical records in Chinese cover the Windows-only first release and earlier tests. For the current platforms and limitations, use the [deployment guide](writer.md) and [known issues](known-issues.md).

| 项目 | 当时验证的范围 | 当时尚待确认 |
|---|---|---|
| 操作系统 | Windows x64、CPython 3.12.7。候选版 `0.1.0rc1` 的 wheel 和源码包均在本机及未安装 Word 或 AutoCAD 的中文 Windows Server 2022 x64 虚拟机中通过离线测试 | 其他 Python 版本、ARM、其他系统 |
| 图纸输入 | DWG 头 AC1027、AC1032，能正常解码的模型空间 | 其他版本、DXF、布局空间、外部参照及所有代理对象 |
| Word 容器 | 常规 Transitional DOCX，主部件位于 word/document.xml | Strict OOXML、页眉页脚、旧 DOC、加密和复杂兼容分支 |
| 提取 | 主文档中内嵌的 AutoCAD.Drawing 及数字版本后缀，根 Contents 为 DWG | 通用附件、链接对象、其他厂商存储 |
| 插入 | 追加、明确的正文空段落、直接表格物理单元格中的空段落，包括跨列格和合并起始格 | 自动辨认报告业务位置、跨页排版、向嵌套表格内部定位和复杂合并 |
| 显示 | 初始 PNG。适配读取 PNG、可定位 WMF 的长宽比，其他情况尝试原生声明 | 与任意 AutoCAD 原生显示完全一致、编辑后尺寸锁定 |
| 桌面编辑 | P10 的开发 wheel 在 Word 16.0.20625、AutoCAD 2025、125% 系统缩放下复验，使用默认 OLE 动作添加圆并更新 | 其他编辑动作、系统缩放、软件版本和 WPS |

### 实机显示尺寸

普通重存与实际进入 CAD 编辑须分开看。P10 的 113 份普通重存保留了 DWG、PNG 和原生尺寸。7 次实际编辑均回提到新增圆，预览从 PNG 更新为 WMF。同一图纸在两种绘图区保存后的框分别为 405.5 × 200.5 和 170 × 165.5 磅。

14 份 `fit_drawings` 输出均按上限写入，重开后图纸、预览、目标页码和总页数保持。Word 的实际宽高读数可能与文档声明不同。表格样本写入 180 磅后复测读为 180.5 磅。没有确认适用于所有环境的安全余量。

### 歧义与预览检查

- 根关系必须唯一指向内部主文档 `word/document.xml`。只处理唯一的正文。页眉、页脚及其他独立部件不参与定位、提取或适配。
- 发现兼容分支中的内嵌 CAD，或同一对象容器含多个 OLE、多个候选形状、相互矛盾的形状编号，均会拒绝处理。不会用图纸内容或对象编号去重，正常重复放置的图纸仍按出现次数提取。
- 插入或适配前检查已有 CAD 预览，包括非目标 CAD。枚举允许没有声明预览的对象。单独提取允许预览报错后继续，并给出警告。只检查文档中可解析的内嵌存储，无法从损坏的 ZIP 包或丢失的 DWG 流恢复数据。
- 预览须能通过内部图片关系取得非空部件。PNG 检查结构、校验和及结束块，WMF 检查文件头、声明长度及可定位头的边界。其他格式保留非空数据，尺寸适配尝试原生声明。没有验证全部绘图指令或视觉效果。

### 输入检查

单图或内嵌流至少 256 字节，要求以 `AC10` 和两位数字开头。对 AC1027、AC1032 检查其后五个字节为零，拒绝后续载荷全零的数据。这是当前版本依据已验证样本采用的识别条件。生成还需要实际解码并绘制模型空间。回提只校验存储、流长度和基本头部，不加载绘图进程，不能据此判断所有图元是否完好或可编辑。

包读取器拒绝重复成员、加密成员和带 DTD 的目标 XML。检测到签名目录或宏时拒绝修改。大小和成员数要求见 [资源限制](diagnostics.md#资源限制)。库不检查所有潜在活动内容，仅处理可信来源的文档。

测试记录中 113 个文件是相同的回归集，含 6 张 AC1027、107 张 AC1032。该样本结构不代表行业分布。不同环境下字体、DPI、显示器和软件版本都会影响结果。

### 独立来源图纸

P10 使用同一开发 wheel，另取厂商示例和四个公开项目中的 61 份 DWG（15 份 AC1027、46 份 AC1032）。18 份生成 DOCX 并逐字节回提，含 3 份带警告的输出。未生成的 43 份中，36 份遇到不支持的块内图元，4 份预览被拒，2 份未解码出模型空间图元，1 份渲染超时。失败时目标路径均未留下文档。

| 模型空间及其引用块所含图元 | 涉及文件 | 生成并回提 | 预览核对 |
|---|---:|---:|---|
| 填充 | 14 | 1 | 生成的一份缺少 ANSI31 斜线。4 个双边界实心填充单独测量时内部与留白正确 |
| 样条 | 9 | 2 | 两份为同一条开放三次样条的不同版本。独立计算的曲线到预览线条的最大距离小于 0.73 像素 |
| 嵌套块 | 5 | 0 | 4 个局部嵌套块的坐标可核对，整图仍因块内图元受限 |
| 普通文字或多行文字 | 26 | 5 | 18 处文字的内容与行数核对一致。另见多重引线文字缺失、蓝色标签变黑 |

同一文件可能出现在多行。样本偏重图块与特定功能，不同文件也可能包含相同图形。核对依据为源图解码数据、部分配套 DXF、独立几何计算和实际嵌入的 PNG。内置缩略图只作辅助，未启动桌面软件重新出图。此结果不能用于估算通用成功率或保证与原生 CAD 显示一致。

### P10.1 本机离线复验

使用重新构建的开发 wheel。独立组 61 份中，P10 成功的 18 份全部保留，又有 29 份生成并完整回提，合计 47 份，其中 23 份有警告。未生成的 14 份中，8 份含未解析标注，2 份缺少可变属性匹配值，1 份缺少块定义，2 份未解码出模型空间图元，1 份超时。未写出失败文档。

| 同一批文件，类别有交叉 | P10 生成并回提 | P10.1 生成并回提 | 重点核对 |
|---|---:|---:|---|
| 填充 | 1/14 | 7/14 | ANSI31 取样区域内 29 条预期斜线均有墨迹 |
| 样条 | 2/9 | 4/9 | 新生成两份图中的 4 条块内样条与独立采样对照 |
| 嵌套块 | 0/5 | 4/5 | 4 份均展开到第二层并保留可见属性值，另 1 份仍有未解析标注 |
| 普通文字或多行文字 | 5/26 | 15/26 | 11 处蓝色标签恢复颜色。另核对了 6 处多重引线文字的 33 行内容 |

原回归组 113 份均逐字节回提，画布、尺寸和警告与 P10 一致。111 份 PNG 未变，另两份的变化位于图案区域及其边缘。两份报告插入和 17 组历史编辑文件复验未见差异。P10.1 仅在本机离线复验。前述虚拟机和桌面结果均对应 P10。

### P10.2 本机离线复验

使用新构建的开发 wheel。原组 113 份的 PNG、画布与显示尺寸、警告和 DWG 回提全部与 P10.1 一致。2 份报告插入和 17 组历史编辑文件复读、适配也一致。对照更早的 B4 仍有两份已核对的填充变化。

独立组 61 份中，P10.1 的 47 份成功结果保持不变。新增 10 份成功并完整回提，分别涉及尺寸标注 7 份、属性和两点样条 2 份、大图超时 1 份。新增成功文件均带警告。全部 57 份成功文件中，33 份有警告，24 份无警告。另 4 份未生成，含未解码出模型图元的 2 份、缺少块定义的 1 份，以及缺少标注显示文字且画面过疏的 1 份。

在 9 份新增成功图纸中核对了 138 处标注的存储文字、锚点、方向和预览墨迹。部分字高较小，宽度与公差样式仍需复核。一份含 48,597 条直线的样本从超时变为约 14.8 秒完成生成及回提核验。此为该次本机记录，不保证其他图纸或机器的耗时。详见[预览说明](rendering.md)。没有用此包重新验证虚拟机或桌面编辑。

### P10.3 本机离线复验

开发环境和全新独立环境中的开发 wheel 均通过 106 项公开测试。与 P10.2 最终包比较，原组 113 份的内嵌 PNG、画布和原生尺寸、警告及原图回提全部一致。两份报告和 17 组历史编辑文件的离线检查一致。

独立组 61 份中，57 份仍可生成并完整回提，其中 33 份有警告。成功样本的预览、尺寸、字体和警告一致，4 份失败的错误和无输出行为也一致。另在 3 份图上对照详细诊断和普通绘制，验证生成的 PNG 及返回字段相同。本轮没有扩大兼容范围，也未用该包复验虚拟机和实机编辑。

### P11.3 候选版跨环境复验

在本机和两个断网的 Windows Server 2022 副本中分别验证 `0.1.0rc1` 的 wheel 和源码包。两种安装均通过 120 项公开测试。原组 113 份均可生成并原样回提，独立组 61 份中成功 57 份，其中 33 份带警告。其余 4 份按预期拒绝生成。两组成功样本的 PNG、显示尺寸和警告与本机一致。相同样本在多个环境重复测试，只计一次。

这些结果仅对应候选版和上述配置。重要标注仍需对照原图检查。桌面软件的交互编辑记录来自 P10。
