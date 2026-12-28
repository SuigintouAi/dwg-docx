# Python API · 接口速查

[Home](../README.md) · [中文指南](../README.zh-CN.md) · [English walkthrough](../README.en.md) · [File guide](files.md)

**Windows x64 · CPython 3.12 · dwg-docx 0.1.0**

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

`create_docx(drawing, output, *, max_width_pt=420, max_height_pt=580, font_dir=None)`

Create an A4 document with the complete DWG and a PNG preview. Both size limits must be finite numbers greater than 0 and at most 1584 points (72 per inch). Use `font_dir` to search an additional directory for supported fonts. Check `warnings` and `fonts` before relying on the preview.

用完整 DWG 和 PNG 预览新建 A4 文档。显示框宽高上限都必须大于 0 且不超过 1584 磅，72 磅等于 1 英寸。可传入 `font_dir` 优先查找候选字体，使用前检查警告和字体记录。

```python
first = create_docx(source, "first.docx", max_width_pt=300)
print(first.output, first.object_id, first.width_pt, first.height_pt)
print(first.warnings, first.fonts)
```

## insert_dwg

`insert_dwg(document, drawing, output, *, target=None, max_width_pt=420, max_height_pt=580, font_dir=None)`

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

## list_drawings

`list_drawings(document)`

Inspect supported embedded objects in body order, including tables. Linked objects are skipped. The DWG is already in memory as `data`. A missing preview can produce `None`, while a broken reference can raise an error. List again after inserting before an existing drawing.

按正文顺序读取内嵌图纸，包括表格中的对象，跳过链接对象。`data` 是原始 DWG 字节。没有预览节点时预览字段可为空，已有预览引用损坏时枚举可能失败。插入位置在现有图纸之前时，请重新枚举。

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

## fit_drawings

`fit_drawings(document, output, *, max_width_pt=420, max_height_pt=580, index=None)`

Shrink one display box or all of them to fit the limits. This is useful after an external edit. It does not enlarge drawings or alter the embedded DWG. `changed` is a tuple of changed indexes and can be empty.

编辑保存后可缩小显示框。默认检查全部对象，传入 `index` 只处理一张。不会放大图纸或改写内嵌 DWG。`changed` 返回实际改变的索引元组，也可能为空。

```python
fitted = fit_drawings(second.output, "fitted.docx", index=1, max_width_pt=180)
print(fitted.output, fitted.changed)
assert list_drawings(fitted.output)[1].data == items[1].data
```

## Errors · 异常

Catch `DrawingError` for library failures. Its subclasses are `DocumentError`, `LocationError`, `StorageError` and `PreviewError`. Branch on `code`. Review `source`, `index` and `details` before sharing logs. Invalid size limits raise `ValueError`. Filesystem failures retain their Python types.

库内错误可捕获 `DrawingError`，再按 `code` 处理。诊断字段可能含绝对路径或图纸内容，发布日志前请先清理。非法尺寸上限抛出 `ValueError`，文件系统错误保留原异常类型。

[Diagnostics · 错误码](diagnostics.md) · [Scope · 兼容范围](compatibility.md) · [Sizing · 尺寸](sizing.md) · [Privacy · 交付检查](../SECURITY.md)
