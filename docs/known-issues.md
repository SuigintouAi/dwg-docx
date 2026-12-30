# Known issues · 已知问题

[English](#english) · [简体中文](#简体中文)

## English

**Previews.** Compare the actual preview with the drawing, especially mixed fonts, symbols and narrow or rotated dimensions. The same-looking characters ∅ (U+2205), ⌀ (U+2300) and Ø (U+00D8) have different code points. A font may cover only some of them. Review substitutions and use [local fonts](writer.md) when necessary. The fallback cannot guarantee all scripts or exact SHX metrics.

**When generation stops.** A missing block definition, an ambiguous attribute or an unverified dimension can stop output. Recheck the source and [diagnostics](diagnostics.md). On a very large drawing, a tiny label can disappear at report scale. [Inspect the detail](rendering.md#tiny-dimensions) before relying on it. A few visible pixels do not prove the label is readable.

**What to compare.** Look at hatch spacing, islands, curved boundaries and short dashes. Check leaders, arrowheads, line breaks, tolerances and fractions. Bright text may be darker. Wide polylines in blocks may be drawn along their centerline. Some editing constraints are inferred from layers and anonymous blocks. See [preview coverage](rendering.md).

**Templates and editing.** Ambiguous CAD branches and merged continuation cells may be rejected. Test on a copy with the software your recipient will use. One synthetic DWG could be previewed and extracted intact but AutoCAD rejected it when activated. The library does not repair drawings. Check the extracted DWG, preview, adjacent row and page after saving and reopening. Word can repaginate, round dimensions or change storage timestamps on other objects. [Layout checks](sizing.md#layout)

**Output and recovery.** Use trusted files and new writable output paths. Extraction checks names first, then writes one file at a time. A later failure leaves completed files in place. There is no automatic resume. A damaged preview can produce a warning while the DWG remains recoverable. External references and unknown storage formats can still block recovery.

**Deployment and testing.** A cold start costs time and temporary disk space. Even an input within the size limit can exhaust resources or time out. Dependencies are pinned because some parsing relies on internal ezdwg methods. Desktop applications are only used in separate editing trials. In an earlier trial, AutoCAD processes remained after seven edits. Check process ownership and exit status individually. The library does not manage desktop processes.

## 简体中文

**预览。** 请对照原图检查混合字体、工程符号、窄间隙与旋转标注。看起来相近的 ∅（U+2205）、⌀（U+2300）和 Ø（U+00D8）是不同字符。能显示其中一个不代表能显示另外两个。遇到替代提示时请按需[配置本地字体](writer.md)。兜底字体无法覆盖全部语种，也无法保证还原 SHX 字宽。

| 优先级 | 现象 | 下一次应怎样验收 |
|---|---|---|
| 高 | 缺少可信的尺寸标注读数、缺少块定义或属性归属不明时会阻止输出 | 核实原图中是否存在可读的标注与关联记录，保持失败保护 |
| 高 | 极端图幅下标注可能完全不产生像素。见[核对方法](rendering.md#tiny-dimensions)。箭头、公差和分数仍可能近似 | 结合宽度、字高及样式警告核对局部图。文字位置有墨迹不保证所有字符清晰 |
| 高 | 图案已有填充，复杂岛屿样式、曲线边界与短虚线仍可能偏差 | 对照斜线覆盖、间距、孔洞及短线段，分别核对警告和实际 PNG |
| 中 | 多重引线的曲线、自定义箭头及混合样式仍需复核，亮色文字可能调暗 | 逐项检查文字锚点、引线、行数和色彩 |
| 中 | 块内宽多段线按中心线近似，部分编辑约束按图层和匿名块信息识别 | 对照实际线宽，区分不打印的动态约束与需要显示的标注。见[绘制范围](rendering.md) |
| 中 | 回写后密集标注可能过小，Word 显示读数也可能超过文档声明 | 适配时核对写入尺寸、预览比例和图纸完整性。表格实测曾有 0.5 磅显示偏差，排版紧张时留出余量 |
| 高 | 依赖固定，仍调用部分 ezdwg 内部方法 | 调用已集中在 `render/_adapter.py`。现有版本已核对公开来源，变更版本后需重新验证两组图纸 |
| 中 | 单图冷启动成本高，临时目录有磁盘开销 | 先测量不同图纸的成本，再考虑批处理及进程回收 |
| 中 | 缺字、空模型、少数稀疏画面可能明确失败 | 已有分项诊断。继续用不同系统字体组合核对字形与可读性 |
| 中 | 大文件在上限内也可能超时或占用较多内存 | 已复验直线密集图的批量绘制。仍需测量其他复杂图纸的解码、图块展开、绘制和写入开销 |
| 中 | 复杂 DOCX 的定位范围有限 | 合并续接格、存在歧义的 CAD 兼容分支会被拒绝。继续补充修订标记、复杂 VML 和不同来源的文档样本 |

## 实机试验特别注意

库的离线流程不调用桌面客户端。P10 实机验收另行启动桌面软件。7 次 AutoCAD 编辑完成后均有一个线程未退出，报告的退出码已为 0，但进程句柄未收到退出信号。本轮完成逐例核对和定向清理，原因仍未确定。库不会代用户管理或终止桌面进程。

后续实机试验必须隔离测试文件与用户文档，确认已有前台使用状态、创建时间及进程归属，检测进程真正退出。存在残留就先停下核对，禁止批量终止用户进程。记录 CPU 和输入活动是否发生，不记录按键内容。

## 桌面编辑与回提

可以将同一张图由 Windows 和 Linux 的 Rust 写入器分别嵌入，再在 Windows 上用 Word 与 AutoCAD 编辑。对照验证覆盖了中英文图和密集标注图。Word 会根据编辑后的预览尺寸重新分页，也可能更新其他嵌入对象的存储时间戳。对数据有保真要求时，请分别比较回提的 DWG、预览和版面。

一份自制 DWG 可以生成预览并逐字节回提，AutoCAD 激活时却提示图形文件无效。库不会自动修复图纸。需要交接编辑时，先用目标软件验证源图，并在文档副本上完成一次实际编辑、保存和重开。

## 数据和失败处理

只处理可信文件。所有输出文件均须为新路径，文件夹需可写。提取多个对象先检查名称冲突，随后按文件提交。发生写入故障时会保留已完成文件并报告进度，尚未提供自动续提。提取可在预览损坏时告警并继续，外部 DWG 引用、陌生存储和无法识别的结构仍会报错。

[编辑后检查下一行文字和分页](sizing.md#layout)
