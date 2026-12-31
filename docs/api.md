# Python API · 接口速查

[English](#english) · [简体中文](#简体中文) · [Examples / 连续示例](#examples) · [Return fields / 返回字段](#results) · [Errors / 异常](#errors)

**0.2.0 · CPython 3.12 · Windows x64 · Linux x86-64 (glibc 2.28+)**

[Home](../README.md) · [English guide](../README.en.md) · [中文指南](../README.zh-CN.md) · [Deployment / 部署](writer.md)

| Operation · 操作 | Inputs · 输入 | Returns · 返回值 |
| --- | --- | --- |
| [Create · 新建](#create_docx) | DWG → DOCX | `InsertResult` |
| [Insert · 插入](#insert_dwg) | DOCX + DWG → DOCX | `InsertResult` |
| [Inspect · 枚举](#list_drawings) | DOCX | `list[Drawing]` |
| [Recover · 提取](#extract_dwgs) | DOCX → DWG files | `list[Path]` |
| [Resize · 适配](#fit_drawings) | DOCX → DOCX | `FitResult` |

## English

Windows and headless Linux share the [bundled writer](writer.md). Creation and insertion report `StorageError` with code `writer-unavailable` before rendering if the extension cannot load. The other three operations never load it.

Use trusted inputs. Paths accept strings or `pathlib.Path`. Choose new output filenames and an existing parent directory for each DOCX. Examples use AC1027 or AC1032 model space and conventional Transitional DOCX files.

### create_docx

`create_docx(drawing, output, *, max_width_pt=420, max_height_pt=580, font_dir=None, font_map=None)`

Create an A4 document with the complete DWG and a PNG preview. Both size limits must be finite numbers greater than 0 and at most 1584 points (72 per inch). Use `font_dir` to search an additional directory for supported fonts. Check `warnings` and `fonts` before relying on the preview.

`font_dir` and `font_map` apply only to creation and insertion. Check [font matching](#fonts) and [dimension warnings](rendering.md#tiny-dimensions). Insertion and fitting accept the same size limits.

### insert_dwg

`insert_dwg(document, drawing, output, *, target=None, max_width_pt=420, max_height_pt=580, font_dir=None, font_map=None)`

Omit `target` to append. A specified location must be an existing empty paragraph. Paragraphs and tables are counted separately, starting at zero. A physical table cell can span several visual columns. For a merge, select its starting cell. Set a width limit yourself for narrow cells.

A paragraph may retain its properties. Even an empty text run or bookmark makes it ineligible. Use the first cell of a merge. Ambiguous shape associations and CAD objects in `mc:AlternateContent` are rejected.

**0.2.0** New files avoid internal relationship targets throughout the package, even missing ones. If a relationship part cannot be parsed safely, insertion stops before output. External links are never followed.

### list_drawings

`list_drawings(document)`

Inspect supported embedded objects in body order, including tables. Linked objects are skipped. The DWG is already in memory as `data`. A missing preview can produce `None`, while a broken reference can raise an error. List again after inserting before an existing drawing.

**Tracked changes · 修订。** Indexes follow stored body XML order. Deleted and moved content may still contain drawings. Listing, extraction and fitting include them. To match a particular review view, resolve revisions on a copy and list again before choosing an index or sharing extracted files.

If a broken preview prevents listing, try [extraction](#extract_dwgs) directly.

### extract_dwgs

`extract_dwgs(document, output_dir)`

Returns absolute paths. Drawing index 0 becomes `drawing-001.dwg`. No matching objects means an empty list. Recoverable drawings with unusable previews can still be extracted with a `PreviewWarning`. A damaged DWG stream still fails. **Review the complete DWG before sharing it.**

Names are checked before writing. If a later write fails, completed files remain. For errors during filename checks or writing, inspect `completed_paths`, `failed_index` and `failed_path` on the original `OSError`. Earlier failures can lack these fields.

**0.2.0** On Linux, a failed cleanup after a successful hard link issues a `RuntimeWarning` and extraction normally continues. If warnings are errors, inspect `completed_paths` (including the last successful file) and `temporary_path` before retrying. A leftover temporary name may still expose the same data.

### fit_drawings

`fit_drawings(document, output, *, max_width_pt=420, max_height_pt=580, index=None)`

Shrink one display box or all of them to fit the limits. This is useful after an external edit. It does not enlarge drawings or alter the embedded DWG. `changed` is a tuple of changed indexes and can be empty.

**0.2.0** Each target needs exactly one positive `width` and one positive `height` in `pt`. A duplicate or unsupported axis reads as `None` in the listing. Fitting that object raises `DocumentError` even if it appears small enough. You can still extract an intact DWG or fit another valid object. Repeating the same fit on its output returns an empty `changed` tuple and copies the bytes unchanged.

Check [fixed rows and page breaks](sizing.md#layout) in the target viewer.

## 简体中文

Windows 与无桌面 Linux 共用[内置写入器](writer.md)。扩展无法加载时，新建和插入会在渲染前抛出 `StorageError`，错误码为 `writer-unavailable`。另三项操作不加载扩展。

请使用可信输入。文件和目录路径可传字符串或 `pathlib.Path`。请使用新的输出文件名，输出 DOCX 的父目录必须已存在。示例面向 AC1027 或 AC1032 模型空间和常规 Transitional DOCX 文档。

### [新建文档](#create_docx)

用完整 DWG 和 PNG 预览新建 A4 文档。显示框宽高上限都必须大于 0 且不超过 1584 磅，72 磅等于 1 英寸。可传入 `font_dir` 优先查找候选字体，使用前检查警告和字体记录。

`font_dir` 和 `font_map` 仅适用于新建和插入。详见[字体配置](#fonts)和[极小标注警告](rendering.md#tiny-dimensions)。相同的尺寸约束也适用于插入和适配。

### [插入图纸](#insert_dwg)

默认追加到正文末尾。指定位置时，目标必须是已有空段落。正文段落与表格分开从 0 计数。表格按实际存储的单元格定位，合并格选起始格。库不测量单元格可用宽度，窄列请自行设定宽度上限。

段落可保留段落属性。即使画面上没有文字，空文本运行、书签也会使目标无效。合并格只选起始格。对象和形状无法唯一对应，或 CAD 对象涉及 `mc:AlternateContent` 兼容分支时会拒绝处理。

新文件会避开包内各部件引用的内部路径，包括已经缺失的文件。关系文件无法安全解析时，插入会在写出前停止。不会访问外部链接。

### [枚举图纸](#list_drawings)

按正文顺序读取内嵌图纸，包括表格中的对象，跳过链接对象。`data` 是原始 DWG 字节。没有预览节点时预览字段可为空，已有预览引用损坏时枚举可能失败。插入位置在现有图纸之前时，请重新枚举。

序号按正文 XML 的存储顺序计算。删除、插入或移动修订中仍然保存的图纸也会参与枚举、提取和适配。若想按某个审阅视图选图，先在副本中处理修订、重新枚举。分享提取结果前也要检查是否含旧图。

若预览引用损坏导致枚举失败，可直接尝试[提取原图](#extract_dwgs)。

### [提取原图](#extract_dwgs)

返回绝对路径列表，索引 0 对应 `drawing-001.dwg`，未命中时返回空列表。可提取原图但预览不可用时会发出 `PreviewWarning`。DWG 数据流本身损坏时仍会失败。**交付前检查隐藏图层、图框与文件属性。**

写入前预检全部文件名。中途失败会保留已完成的文件。文件名预检或写入阶段的系统异常可读取上述进度字段，读取输入或创建目录时发生的异常可能没有这些字段。

Linux 上硬链接已写成、临时名清理失败时发出 `RuntimeWarning`，默认继续提取。若将警告升级为异常，重试前先核对 `completed_paths`（含刚写成的文件）和 `temporary_path`。残留临时名仍能访问同一份数据。

### [调整尺寸](#fit_drawings)

编辑保存后可缩小显示框。默认检查全部对象，传入 `index` 只处理一张。不会放大图纸或改写内嵌 DWG。`changed` 返回实际改变的索引元组，也可能为空。

每个目标的宽、高须各有一条以 `pt` 表示的正值声明。重复声明或单位不受支持时，对应轴枚举为 `None`。即使看上去足够小，适配该对象也会报 `DocumentError`。仍可提取完整的原图或单独适配另一张尺寸明确的图纸。用相同上限再次适配上次的输出时，`changed` 为空，文档字节保持一致。

固定行高或版面紧凑时，请继续检查[相邻行和分页](sizing.md#layout)。

<a name="positions"></a>

## Insert positions · 插入位置

| Target · 位置 | Meaning · 含义 |
| --- | --- |
| `Paragraph(2)` | Third direct body paragraph · 正文第三个直接段落，跳过表格内部段落 |
| `TableCell(table=0, row=1, cell=0)` | First paragraph of the first cell in row two of table one · 首表第二行首格的首段 |
| `TableCell(0, 1, 0, paragraph=1)` | Second paragraph in that cell · 同一单元格的第二段 |

`Paragraph(index)` and `TableCell(table, row, cell, paragraph=0)` take nonnegative integers. Pass one as `target`. The complete sequence below appends without a template.

上述位置参数均为非负整数，`paragraph` 默认为 0。将位置对象传给 `target`。下方连续示例使用追加方式，无需模板。

<a name="examples"></a>

## Five operations · 五个操作的连续示例

In an empty directory, supply only `drawing.dwg` or [generate the sample](../README.en.md#run-the-example). Run all six blocks in order in the same Python process. Use a new directory on repeat runs.

在空目录中准备 `drawing.dwg`，也可[生成样图](../README.zh-CN.md#第一份文档)。在同一 Python 进程按顺序执行以下六段代码。再次运行时请更换目录。

```python
from pathlib import Path
from dwg_docx import (
    Paragraph, TableCell, create_docx, insert_dwg,
    list_drawings, extract_dwgs, fit_drawings,
)

source = Path("drawing.dwg")
```

```python
first = create_docx(source, "first.docx", max_width_pt=300)
print(first.output, first.object_id, first.width_pt, first.height_pt)
print(first.warnings, first.fonts)
```

```python
second = insert_dwg(first.output, source, "pair.docx")
print(second.object_id, second.warnings)
```

```python
items = list_drawings(second.output)
for item in items:
    print(item.index, item.prog_id, item.object_id, len(item.data))
    print(item.width_pt, item.height_pt, item.preview_format)
    print(len(item.preview) if item.preview else 0)
```

```python
files = extract_dwgs(second.output, "recovered")
assert len(files) == 2
assert all(path.read_bytes() == source.read_bytes() for path in files)
```

```python
fitted = fit_drawings(second.output, "fitted.docx", index=1, max_width_pt=180)
print(fitted.output, fitted.changed)
assert list_drawings(fitted.output)[1].data == items[1].data
```

<a name="results"></a>

## Return fields · 返回字段

| Type · 类型 | Field · 字段 | Python | Meaning | 含义 |
| --- | --- | --- | --- | --- |
| `InsertResult` | `output` | `Path` | New document | 新建或插入后生成的文档路径 |
| | `object_id` | `str` | New OLE object ID | 新对象标识 |
| | `width_pt`, `height_pt` | `float` | Initial display size in points | 初始显示框的宽、高，单位为磅 |
| | `fonts` | `tuple[str, ...]` | Font files used for this preview | 本次预览使用的字体文件名，不列出全部字体声明 |
| | `warnings` | `tuple[str, ...]` | Preview diagnostics, possibly empty | 预览诊断记录，可能为空 |
| `Drawing` | `index` | `int` | Zero-based document order | 正文中的图纸索引，从 0 开始 |
| | `prog_id`, `object_id` | `str` | OLE type and ID. Missing ID gives an empty string. | OLE 类型与对象标识。标识缺失时为空字符串。 |
| | `data` | `bytes` | Saved DWG bytes | 当前文档中保存的 DWG 字节 |
| | `preview` | `bytes` or `None` | Embedded image, if present | 已有预览数据，可为空 |
| | `preview_format` | `str` or `None` | Lowercase extension such as `png` or `wmf` | 小写扩展名，无预览节点时可为空 |
| | `width_pt`, `height_pt` | `float` or `None` | Display size, if unambiguous | 显示尺寸，无法唯一确定有效磅值的轴为空 |
| `FitResult` | `output` | `Path` | New copy even if unchanged | 始终写入新副本 |
| | `changed` | `tuple[int, ...]` | Changed indexes only | 实际调整的图纸索引，可能为空 |

`extract_dwgs` → `list[Path]` · Absolute output paths in document order. No matches return `[]`.  
按正文顺序返回输出文件的绝对路径。未找到内嵌图纸时返回 `[]`。

<a name="fonts"></a>

## Local fonts · 本地字体

**Optional example.** Skip this block unless you have a drawing referencing `TestFont.ttf` and a licensed substitute at `fonts/DejaVuSans.ttf`. Change the key and paths to match your files.

**可选示例**　仅在图纸引用 `TestFont.ttf` 且已准备有权使用的 `fonts/DejaVuSans.ttf` 时运行。请按实际图纸更换键和路径。主流程无需此例。

```python
from pathlib import Path
from dwg_docx import create_docx

fonts = Path("fonts")
result = create_docx(
    "drawing.dwg",
    "mapped.docx",
    font_dir=fonts,
    font_map={"TestFont.ttf": fonts / "DejaVuSans.ttf"},
)
print(result.fonts)
print(result.warnings)
```

Both writing operations accept an optional `font_map`. Published 0.1.0 only has `font_dir` and a fixed list of names. Map the actual source font name (including its extension when present) to a trusted local TTF, OTF or TTC file. Relative paths start in the current working directory. Matches ignore case. The renderer first tries the mapping, then looks for a matching filename or unique stem in the supplied folder when the mapping is absent or lacks a character. It checks glyphs before using a fallback. A broken explicit mapping is an error.

两个写入操作都可传入 `font_map`。已发布的 0.1.0 只有 `font_dir` 和固定候选名。键为图中使用的字体名，原名有扩展名时请保留。值为可信的本地 TTF、OTF 或 TTC 文件，相对路径从当前工作目录解析。先按映射选择，映射未设置或缺字时在指定目录直接查找同名文件或唯一的无扩展名匹配，忽略大小写。缺字时逐项检查备用字形。显式指定的文件损坏时会报错。

TTF, OTF and TTC are supported. Only the first face of a collection is used. Font files remain local. [Selection order and limitations](rendering.md#fonts-en)

支持 TTF、OTF、TTC，集合中仅使用第一个字体。库不下载、安装或嵌入字体，不修改原 DWG。[优先级与覆盖范围](rendering.md#fonts-zh)

<a name="errors"></a>

<a name="errors--异常"></a>

## Error handling · 异常处理

Catch `DrawingError` for library failures. Its subclasses are `DocumentError`, `LocationError`, `StorageError` and `PreviewError`. Branch on `code`. Check `source` (path or `None`), `index` (zero-based or `None`) and `details` (tuple) locally. Remove paths, font names and drawing text from shared logs.

库内处理失败时可捕获 `DrawingError`，包括文档、位置、存储和预览错误。程序按 `code` 分支。`source` 是输入路径，`index` 是从 0 起算的图纸索引，两者可能为空。`details` 是诊断元组。对外分享前清除路径、字体名和图纸文字。

| Signal · 类型 | When and how to respond | 出现条件与处理 |
| --- | --- | --- |
| `InsertResult.warnings` | Inspect after success, especially substitutions and small labels. | 写入成功后复核字体替代、极小标注等提示。 |
| `PreviewWarning` | A subpixel label can trigger a warning before writing. Recovery can warn and still extract an intact DWG. Scope strict filters to writing calls. | 亚像素标注在写入前发出警告。提取时预览不可用也可能发出警告并继续。按调用场景设置严格模式。 |
| `ValueError` / `TypeError` | Check positive finite limits, mapping names and file types. Pass a mapping for `font_map`. | 非法尺寸上限、重复键、含目录的键或不支持的字体格式可能触发 `ValueError`。`font_map` 应为映射。 |
| `OSError` | Use a fresh output path. Check missing files, directories and permissions. During extraction inspect any progress fields before retrying. | 文件系统异常保留原类型。同名输出报 `FileExistsError`。检查缺失路径、权限和批量提取进度后再重试。 |
| `RuntimeWarning` | On Linux, a completed write may leave a temporary hard link. Verify committed paths before retrying. | Linux 写入已成功但临时名未清理时，检查已写路径和残留名，避免重复处理。 |

[Error codes and recovery · 错误码和恢复](diagnostics.md) · [Supported scope · 验证范围](compatibility.md) · [Privacy · 交付检查](../SECURITY.md)
