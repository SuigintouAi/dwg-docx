# Python API · 接口速查

[Home](../README.md) · [中文指南](../README.zh-CN.md) · [English walkthrough](../README.en.md) · [File guide](files.md)

**Windows x64 · Linux x86-64 · CPython 3.12 · dwg-docx 0.2.0**

Windows and headless Linux share the [bundled writer](writer.md). Creation and insertion report `StorageError` with code `writer-unavailable` before rendering if the extension cannot load. The other three operations never load it.

Windows 与无桌面 Linux 共用[内置写入器](writer.md)。扩展无法加载时，新建和插入会在渲染前抛出 `StorageError`，错误码为 `writer-unavailable`。另三项操作不加载扩展。

Pass a string or a `pathlib.Path` for any file or directory. Use trusted inputs. Output files must be new, and the parent of an output DOCX must already exist. The examples below are one sequence. Run the imports first with a supported `drawing.dwg` in the working directory.

路径可用字符串或 `pathlib.Path`。输入文件应来自可信来源，输出文件不能重名，输出 DOCX 的父目录须已存在。以下示例按顺序运行，先在当前目录放入一份支持的 `drawing.dwg`，再导入这些名称。

```python
from pathlib import Path
from dwg_docx import (
    Paragraph, TableCell, create_docx, insert_dwg,
    list_drawings, extract_dwgs, fit_drawings,
)

source = Path("drawing.dwg")
```

| Operation · 操作 | Inputs · 输入 | Returns · 返回值 |
| --- | --- | --- |
| [Create · 新建](#create_docx) | DWG → DOCX | `InsertResult` |
| [Insert · 插入](#insert_dwg) | DOCX + DWG → DOCX | `InsertResult` |
| [Inspect · 枚举](#list_drawings) | DOCX | `list[Drawing]` |
| [Recover · 提取](#extract_dwgs) | DOCX → DWG files | `list[Path]` |
| [Resize · 适配](#fit_drawings) | DOCX → DOCX | `FitResult` |

## create_docx

`create_docx(drawing, output, *, max_width_pt=420, max_height_pt=580, font_dir=None, font_map=None)`

Create an A4 document with the complete DWG and a PNG preview. Both size limits must be finite numbers greater than 0 and at most 1584 points (72 per inch). Use `font_dir` to search an additional directory for supported fonts. Check `warnings` and `fonts` before relying on the preview.

用完整 DWG 和 PNG 预览新建 A4 文档。显示框宽高上限都必须大于 0 且不超过 1584 磅，72 磅等于 1 英寸。可传入 `font_dir` 优先查找候选字体，使用前检查警告和字体记录。

```python
first = create_docx(source, "first.docx", max_width_pt=300)
print(first.output, first.object_id, first.width_pt, first.height_pt)
print(first.warnings, first.fonts)
```

**Dimension checks.** Inspect `result.warnings`. A label below one pixel also triggers `PreviewWarning` before either writing operation creates a document. See [strict handling and a separate review PNG](rendering.md#tiny-dimensions).

**极小尺寸检查。** 请检查 `result.warnings`。文字轮廓宽或高不足一个像素时，新建或插入在写出前还会发出 `PreviewWarning`。可按需[阻止写出或单独生成标注核对图](rendering.md#tiny-dimensions)。

### Local fonts · 本地字体

Both writing operations accept an optional `font_map`. Published 0.1.0 only has `font_dir` and a fixed list of names. Map the actual source font name (including its extension when present) to a trusted local TTF, OTF or TTC file. Relative paths start in the current working directory. Matches ignore case. The renderer first tries the mapping, then looks for a matching filename or unique stem in the supplied folder when the mapping is absent or lacks a character. It checks glyphs before using a fallback. A broken explicit mapping is an error.

两个写入操作都可传入 `font_map`。已发布的 0.1.0 只有 `font_dir` 和固定候选名。键为图中使用的字体名，原名有扩展名时请保留。值为可信的本地 TTF、OTF 或 TTC 文件，相对路径从当前工作目录解析。先按映射选择，映射未设置或缺字时在指定目录直接查找同名文件或唯一的无扩展名匹配，忽略大小写。缺字时逐项检查备用字形。显式指定的文件损坏时会报错。

```python
result = create_docx(
    source, "mapped.docx", font_dir="fonts",
    font_map={"txt": "fonts/NotoSansCJKsc-Regular.otf"},
)
print(result.fonts, result.warnings)
```

Supply the example file yourself. No fonts are downloaded, installed or embedded by this option. The tested scope covers selected Simplified Chinese text, English letters, digits and engineering symbols such as `⌀ Φ ± ° ≤ ≥`. Coverage depends on local files. Check dimensions and substitutions in the result. Other scripts, complex shaping and exact SHX or BigFont reproduction remain outside the tested scope. Both text and dimensions can combine verified faces. A [bundled subset](rendering.md) covers common Chinese characters if local candidates fail. Unsupported characters still stop the preview.

上例的映射文件需自行提供。省略两个字体参数也能使用[随包的精简字体](rendering.md)。普通文字和尺寸标注均可逐字回退。库不下载字体，不更改系统字体，也不把字体文件放进报告。预览只验证了部分简体中文、英文字母、数字和工程符号。请核对实际选字、标注和替换警告。仍然缺字时停止生成。

## insert_dwg

`insert_dwg(document, drawing, output, *, target=None, max_width_pt=420, max_height_pt=580, font_dir=None, font_map=None)`

Omit `target` to append. A specified location must be an existing empty paragraph. Paragraphs and tables are counted separately, starting at zero. A physical table cell can span several visual columns. For a merge, select its starting cell. Set a width limit yourself for narrow cells.

默认追加到正文末尾。指定位置时，目标必须是已有空段落。正文段落与表格分开从 0 计数。表格按实际存储的单元格定位，合并格选起始格。库不测量单元格可用宽度，窄列请自行设定宽度上限。

```python
second = insert_dwg(first.output, source, "pair.docx")
print(second.object_id, second.warnings)
```

| Target · 位置 | Meaning · 含义 |
| --- | --- |
| `Paragraph(2)` | Third direct body paragraph · 正文第三个直接段落，跳过表格内部段落 |
| `TableCell(table=0, row=1, cell=0)` | First paragraph of the first cell in row two of table one · 首表第二行首格的首段 |
| `TableCell(0, 1, 0, paragraph=1)` | Second paragraph in that cell · 同一单元格的第二段 |

To use a location, pass e.g. `target=Paragraph(2)` to `insert_dwg`. Use a template with that empty paragraph. The sample above appends to a freshly created document.

指定位置时向 `insert_dwg` 传入例如 `target=Paragraph(2)`，并先确认模板里存在那个空段落。上面的连续示例直接追加，不依赖模板。

**0.2.0** New files avoid internal relationship targets throughout the package, even missing ones. If a relationship part cannot be parsed safely, insertion stops before output. External links are never followed.

新文件会避开包内各部件引用的内部路径，包括已经缺失的文件。关系文件无法安全解析时，插入会在写出前停止。不会访问外部链接。

## list_drawings

`list_drawings(document)`

Inspect supported embedded objects in body order, including tables. Linked objects are skipped. The DWG is already in memory as `data`. A missing preview can produce `None`, while a broken reference can raise an error. List again after inserting before an existing drawing.

按正文顺序读取内嵌图纸，包括表格中的对象，跳过链接对象。`data` 是原始 DWG 字节。没有预览节点时预览字段可为空，已有预览引用损坏时枚举可能失败。插入位置在现有图纸之前时，请重新枚举。

**Tracked changes · 修订。** Indexes follow stored body XML order. Deleted and moved content may still contain drawings. Listing, extraction and fitting include them. To match a particular review view, resolve revisions on a copy and list again before choosing an index or sharing extracted files.

序号按正文 XML 的存储顺序计算。删除、插入或移动修订中仍然保存的图纸也会参与枚举、提取和适配。若想按某个审阅视图选图，先在副本中处理修订、重新枚举。分享提取结果前也要检查是否含旧图。

```python
items = list_drawings(second.output)
for item in items:
    print(item.index, item.prog_id, item.object_id, len(item.data))
    print(item.width_pt, item.height_pt, item.preview_format)
    print(len(item.preview) if item.preview else 0)
```

## extract_dwgs

`extract_dwgs(document, output_dir)`

Returns absolute paths. Drawing index 0 becomes `drawing-001.dwg`. No matching objects means an empty list. Recoverable drawings with unusable previews can still be extracted with a `PreviewWarning`. A damaged DWG stream still fails. **Review the complete DWG before sharing it.**

返回绝对路径列表，索引 0 对应 `drawing-001.dwg`，未命中时返回空列表。可提取原图但预览不可用时会发出 `PreviewWarning`。DWG 数据流本身损坏时仍会失败。**交付前检查隐藏图层、图框与文件属性。**

```python
files = extract_dwgs(second.output, "recovered")
assert len(files) == 2
assert all(path.read_bytes() == source.read_bytes() for path in files)
```

Names are checked before writing. If a later write fails, completed files remain. For errors during filename checks or writing, inspect `completed_paths`, `failed_index` and `failed_path` on the original `OSError`. Earlier failures can lack these fields.

写入前预检全部文件名。中途失败会保留已完成的文件。文件名预检或写入阶段的系统异常可读取上述进度字段，读取输入或创建目录时发生的异常可能没有这些字段。

**0.2.0** On Linux, a failed cleanup after a successful hard link issues a `RuntimeWarning` and extraction normally continues. If warnings are errors, inspect `completed_paths` (including the last successful file) and `temporary_path` before retrying. A leftover temporary name may still expose the same data.

Linux 上硬链接已写成、临时名清理失败时发出 `RuntimeWarning`，默认继续提取。若将警告升级为异常，重试前先核对 `completed_paths`（含刚写成的文件）和 `temporary_path`。残留临时名仍能访问同一份数据。

## fit_drawings

`fit_drawings(document, output, *, max_width_pt=420, max_height_pt=580, index=None)`

Shrink one display box or all of them to fit the limits. This is useful after an external edit. It does not enlarge drawings or alter the embedded DWG. `changed` is a tuple of changed indexes and can be empty.

编辑保存后可缩小显示框。默认检查全部对象，传入 `index` 只处理一张。不会放大图纸或改写内嵌 DWG。`changed` 返回实际改变的索引元组，也可能为空。

**0.2.0** Each target needs exactly one positive `width` and one positive `height` in `pt`. A duplicate or unsupported axis reads as `None` in the listing. Fitting that object raises `DocumentError` even if it appears small enough. You can still extract an intact DWG or fit another valid object. Repeating the same fit on its output returns an empty `changed` tuple and copies the bytes unchanged.

每个目标的宽、高须各有一条以 `pt` 表示的正值声明。重复声明或单位不受支持时，对应轴枚举为 `None`。即使看上去足够小，适配该对象也会报 `DocumentError`。仍可提取完整的原图或单独适配另一张尺寸明确的图纸。用相同上限再次适配上次的输出时，`changed` 为空，文档字节保持一致。

```python
fitted = fit_drawings(second.output, "fitted.docx", index=1, max_width_pt=180)
print(fitted.output, fitted.changed)
assert list_drawings(fitted.output)[1].data == items[1].data
```

## Errors · 异常

Catch `DrawingError` for library failures. Its subclasses are `DocumentError`, `LocationError`, `StorageError` and `PreviewError`. Branch on `code`. Review `source`, `index` and `details` before sharing logs. Invalid size limits raise `ValueError`. Filesystem failures retain their Python types.

库内错误可捕获 `DrawingError`，再按 `code` 处理。诊断字段可能含绝对路径或图纸内容，发布日志前请先清理。非法尺寸上限抛出 `ValueError`，文件系统错误保留原异常类型。

[Diagnostics · 错误码](diagnostics.md) · [Scope · 兼容范围](compatibility.md) · [Sizing · 尺寸](sizing.md) · [Privacy · 交付检查](../SECURITY.md)

[Fixed rows and page breaks · 固定行高与临界分页](sizing.md#layout)
