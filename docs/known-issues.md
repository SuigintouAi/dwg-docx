# Known issues · 已知问题

[English](#english) · [简体中文](#简体中文)

[Diagnostics · 错误码](diagnostics.md) · [Preview · 预览](rendering.md) · [Compatibility · 验证范围](compatibility.md)

## English

**Previews.** Compare the actual preview with the drawing, especially mixed fonts, symbols and narrow or rotated dimensions. The same-looking characters ∅ (U+2205), ⌀ (U+2300) and Ø (U+00D8) have different code points. A font may cover only some of them. Review substitutions and use [local fonts](../README.en.md#fonts) when necessary. The fallback cannot guarantee all scripts or exact SHX metrics.

**When generation stops.** A missing block definition, an ambiguous attribute or an unverified dimension can stop output. Recheck the source and [diagnostics](diagnostics.md). On a very large drawing, a tiny label can disappear at report scale. [Inspect the detail](rendering.md#tiny-dimensions) before relying on it. A few visible pixels do not prove the label is readable.

**What to compare.** Look at hatch spacing, islands, curved boundaries and short dashes. Check leaders, arrowheads, line breaks, tolerances and fractions. Bright text may be darker. Wide polylines in blocks may be drawn along their centerline. Some editing constraints are inferred from layers and anonymous blocks. See [preview coverage](rendering.md).

**Templates and editing.** Ambiguous CAD branches and merged continuation cells may be rejected. Test on a copy with the software your recipient will use. One synthetic DWG could be previewed and extracted intact but AutoCAD rejected it when activated. The library does not repair drawings. Check the extracted DWG, preview, adjacent row and page after saving and reopening. Word can repaginate, round dimensions or change storage timestamps on other objects. [Layout checks](sizing.md#layout)

**Output and recovery.** Use trusted files and new writable output paths. Extraction checks names first, then writes one file at a time. A later failure leaves completed files in place. There is no automatic resume. A damaged preview can produce a warning while the DWG remains recoverable. External references and unknown storage formats can still block recovery.

**Deployment.** Cold starts use time and temporary disk space. A drawing within the size limits can still time out. Verify the pinned dependencies in the service environment. An extracted DWG that matches the original may still be invalid in the target CAD application. Check a copy in that application if editing is required.

## 简体中文

**预览。** 请对照原图检查混合字体、工程符号、窄间隙与旋转标注。看起来相近的 ∅（U+2205）、⌀（U+2300）和 Ø（U+00D8）是不同字符。能显示其中一个不代表能显示另外两个。遇到替代提示时请按需[配置本地字体](../README.zh-CN.md#fonts)。兜底字体无法覆盖全部语种，也无法保证还原 SHX 字宽。

| 现象 | 影响与处理 |
| --- | --- |
| 尺寸读数无法核实，块定义缺失或属性归属不明 | 生成可能停止。检查原图与关联记录，按[错误码](diagnostics.md)定位。 |
| 标注过小或没有可见像素 | 对照原图检查远端对象、块比例、箭头、公差和分数。按需使用[独立核对图](rendering.md#tiny-dimensions)。 |
| 图案、引线和宽多段线与原图有差异 | 复核复杂岛屿、孔洞、曲线边界、短虚线及文字锚点。自定义箭头可能近似，亮色文字可能调暗，块内宽多段线可能仅显示中心线。 |
| 表格文字被遮挡、图纸换页 | 给段落和边距留出空间。按模板可用宽高适配，在目标软件复核下一行和页码。实际显示高度可能与声明值略有差异。 |
| 模板有合并格、修订或兼容分支 | 选择合并起始格。按 XML 顺序确认修订内对象。存在歧义的 CAD 分支会被拒绝。 |
| 缺字、空模型或画面过疏 | 检查可见图元、范围和字体。必要时配置本地字体。 |
| 图纸处理耗时或超时 | 冷启动消耗时间与临时磁盘空间，输入未超限仍可能超时。核对实际运行环境和固定依赖。 |

### 桌面编辑与回提

历史实机验证在 Windows 上编辑两端生成的文档副本，覆盖中英文图和密集标注图。详见[实际范围](compatibility.md)。Word 会根据编辑后的预览尺寸重新分页，也可能更新其他嵌入对象的存储时间戳。对数据有保真要求时，请分别比较回提的 DWG、预览和版面。

一份自制 DWG 可以生成预览并逐字节回提，AutoCAD 激活时却提示图形文件无效。库不会自动修复图纸。需要交接编辑时，先用目标软件验证源图，并在文档副本上完成一次实际编辑、保存和重开。

### 数据和失败处理

只处理可信文件。所有输出文件均须为新路径，文件夹需可写。提取多个对象先检查名称冲突，随后按文件提交。发生写入故障时会保留已完成文件并报告进度，尚未提供自动续提。提取可在预览损坏时告警并继续，外部 DWG 引用、陌生存储和无法识别的结构仍会报错。

[编辑后检查下一行文字和分页](sizing.md#layout)

## Historical desktop checks · 历史桌面验证

The library does not start or manage desktop software. In P10, seven editing checks left a CAD thread running. Desktop acceptance uses isolated copies and verifies process ownership and actual exit separately.

库的离线流程不调用桌面客户端。P10 实机验收另行启动桌面软件。7 次 AutoCAD 编辑完成后均有一个线程未退出，报告的退出码已为 0，但进程句柄未收到退出信号。本轮完成逐例核对和定向清理，原因仍未确定。库不会代用户管理或终止桌面进程。

后续实机试验必须隔离测试文件与用户文档，确认已有前台使用状态、创建时间及进程归属，检测进程真正退出。存在残留就先停下核对，禁止批量终止用户进程。记录 CPU 和输入活动是否发生，不记录按键内容。
