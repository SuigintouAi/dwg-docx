# Diagnostics · 错误码与处理建议

[English](#english) · [简体中文](#简体中文)

## English

Branch on `DrawingError.code`, not the message text. When known, `source` gives the absolute path and `index` identifies the drawing in document order, starting at zero. Either may be `None`. The `details` tuple can contain drawing or environment information. Remove local paths before sharing a log.

### Identify the signal

| Signal | Output state and next step |
| --- | --- |
| `InsertResult.warnings` | The output exists. Inspect the recorded substitutions and dimensions. |
| `PreviewWarning` | Before writing, a subpixel label can trigger this warning. During extraction, an unusable preview can warn while the DWG is recovered. Scope strict handling to the intended operation. |
| `DrawingError` | Inspect `code` first. A failed preview cannot produce a new drawing object. |
| `OSError` or `RuntimeWarning` | Check the output directory and any progress fields before retrying. A completed file can survive a later error. |

### Check the input first

| Code | What to check |
| --- | --- |
| `invalid-dwg`, `unsupported-version` | Check the original file, header and payload. Use AC1027 or AC1032 for creation and insertion. Renaming another file does not convert it. |
| `dwg-decode`, `empty-model` | Check that the source is complete and model space has readable entities. |
| `invalid-document`, `invalid-storage` | Check the DOCX structure, storage and the object's display size. If only the size is ambiguous, try extracting the DWG separately. |
| `writer-unavailable` | Install the matching wheel and clear `DWG_DOCX_WRITER=windows`. Reading, extracting and fitting do not load the writer. |
| `external-target`, `invalid-relationship` | Check for external, missing or mistyped targets. |
| `invalid-location` | Check the physical cell, merge start and zero-based index. A target paragraph may have properties but no runs or bookmarks. [Positions](api.md#positions) |

### Resource limits

The limit per DWG or embedded Contents stream is 64 MiB (`dwg-too-large`). A DOCX may contain up to 10,000 parts (`too-many-parts`). The compressed file, declared uncompressed total and cumulative DWG data each have a 512 MiB limit (`docx-too-large`, `unpacked-too-large`, `dwg-total-too-large`). Repeated references count each time. Insertion can push a document over the limit. Smaller files may still be expensive to render.

### Fonts and preview

[Font settings](api.md#fonts) · Use a mapping for `font_map`. A missing file can raise `FileNotFoundError`. Duplicate keys ignoring case, names containing a directory and unsupported file types can raise `ValueError`. An invalid explicit mapping can fail even before its font is needed.

- For `missing-glyph` or `dimension-font`, inspect the reported code points. A dimension can also fail if the chosen file cannot be bound correctly. For `font-ambiguous`, remove duplicates or map a specific file. Check file contents and permissions for `font-map-unreadable` or `font-bundle-unreadable`. [Font setup](writer.md#font-layout)
- For `unsupported-geometry`, inspect `details` for missing blocks, ambiguous attributes or incomplete spline tangents. For `invalid-extents`, `blank-preview` or `preview-rejected`, inspect model bounds, visible entities and the rendered result.
- For `review-subpixel-dimension` or `review-no-ink-dimension`, inspect distant entities and block scale. A separate [detail check](rendering.md#tiny-dimensions) can stop at `dimension-review-limit` (over 64 labels) or `dimension-review-empty` (no visible enlarged outline). Neither produces a partial review image.
- For `renderer-init` or `renderer-failed`, check dependencies and fonts. A job can exceed 120 seconds (`renderer-timeout`) or exit unexpectedly (`renderer-exit`). Treat `renderer-result` and `renderer-checksum` as failed outputs.

### Recover after an output error

Choose a new output path. Even after preflight another process can claim the name. Filesystem errors retain their Python types. Invalid size arguments raise `ValueError`. A missing font directory raises `FileNotFoundError` and a file used as a directory raises `NotADirectoryError`.

Extraction commits each drawing separately. Check `completed_paths`, `failed_index` and `failed_path` on a file error. A cleanup failure after a successful hard link produces a `RuntimeWarning` and leaves the output in place. If the write itself failed, check `__notes__` on the original exception. On Linux, a cleanup warning promoted to an exception can list a completed output in `completed_paths` and a leftover name in `temporary_path`. Verify both names before cleanup. Never write to that temporary path.

## 简体中文

五个公开操作的库处理异常都继承 `DrawingError`。使用 `exc.code` 分支处理，`str(exc)` 供人阅读。可定位时 `source` 是输入文件的绝对路径，`index` 是正文内从 0 开始的 CAD 序号。两者缺省为 `None`。`details` 是补充信息元组，内容可能因图纸和环境而异。写入共享日志前请留意路径中包含的本机信息。

### 区分提示与异常

| 类型 | 输出状态与处理 |
| --- | --- |
| `InsertResult.warnings` | 文档已生成，核对字体替代、标注等提示。 |
| `PreviewWarning` | 亚像素标注可在写入前触发警告。提取时预览损坏也会发出警告，DWG 仍可能恢复。严格模式只用于需要阻止写出的操作。 |
| `DrawingError` | 先检查 `code`。预览失败时无法生成新对象。 |
| `OSError` 或 `RuntimeWarning` | 重试前检查输出目录与进度字段。部分文件可能已经成功写入。 |

### 无效输入与文档

在 0.2.0 中，若 `fit_drawings` 报 `invalid-document`，先按 `source`、`index` 检查对应对象的显示框和预览。序号按正文 XML 存储顺序计算，含尚未处理的修订。对象容器或形状引用错误也会尽可能标明序号。无法确定对象时不推测序号。若仅有尺寸歧义，可先单独提取原图。

| 错误码 | 含义与建议 |
|---|---|
| `invalid-dwg` | DWG 头、最小长度、流长度或载荷检查未通过。核对原图和来源，避免把其他格式改名后嵌入 |
| `unsupported-version` | 新建及插入接受 AC1027 和 AC1032。使用受支持版本的 DWG |
| `dwg-decode`、`empty-model` | 模型空间无法解码，或没有图元。核对原图是否完整、图形是否位于模型空间 |
| `invalid-document`、`invalid-storage` | 文档结构有歧义、包损坏或无法读取 OLE 存储。保留原件，核对错误中的对象信息 |
| `writer-unavailable` | 确认当前解释器安装了匹配平台的完整 wheel，清除旧的 `DWG_DOCX_WRITER=windows` 设置。枚举、提取和尺寸适配无需加载内置扩展 |
| `external-target`、`invalid-relationship` | 需要内部部件的关系指向外部、缺失或类型不符。不跟随外部引用。仅预览关系失败时可单独提取 |
| `invalid-location` | 检查从 0 开始的索引、实际存储的单元格与合并起始格。段落可保留属性，不能包含空文本运行或书签。[定位示例](api.md#positions) |

### 资源限制

1 MiB 为 1,048,576 字节。限制值本身可以使用，超过即拒绝。

| 对象 | 限制 | 错误码 |
|---|---:|---|
| 单张源 DWG 或内嵌 Contents | 64 MiB | `dwg-too-large` |
| DOCX 文件 | 512 MiB | `docx-too-large` |
| DOCX 全部 ZIP 成员的声明解压大小合计 | 512 MiB | `unpacked-too-large` |
| DOCX 成员数 | 10,000 | `too-many-parts` |
| 一个文档内按出现次数累计的 DWG 数据 | 512 MiB | `dwg-total-too-large` |

重复引用同一张图也计入累计值。插入新图可能使原本合格的文档超过上限，库会拒绝交付该输出。遇到限制可拆分文档或简化图纸。打开、渲染、写出和回读时可能同时持有多份数据，实际内存占用也取决于图元复杂度。文件大小不能预测渲染是否成功。

### 字体和渲染

[字体配置](api.md#fonts) · `font_map` 应为映射。路径不存在可能引发 `FileNotFoundError`，忽略大小写后键重复、键含目录或文件格式不支持可能引发 `ValueError`。未用到映射中的字体也会预先检查路径。

遇到 `review-subpixel-dimension` 或 `review-no-ink-dimension` 时，先检查全图中远端对象和块比例，见[极小标注核查与交付保护](rendering.md#tiny-dimensions)。单独生成核对图时，`dimension-review-limit` 表示超过 64 条，`dimension-review-empty` 表示某条放大后仍未形成有效图形。两者都不会输出部分核对图。这些限制不改变正常 DOCX 的图幅。

| 错误码 | 含义与建议 |
|---|---|
| `missing-glyph` | 找不到字符字形。根据 `details` 中的码位和图元信息查找缺字，核对候选字体、`font_dir` 和 `font_map` |
| `font-ambiguous` | 遇到重名文件。移出重复项，或用 `font_map` 指定所需文件 |
| `font-map-unreadable` | 无法读取明确映射的字体。检查文件内容及访问权限。路径不存在时保留 Python 原生路径异常 |
| `dimension-font` | 标注仍有缺字，或选定的文件无法准确绑定。缺字时列出最多 32 个未覆盖码位，包含检查字高时可能缺少的 H。请提供对应字体 |
| `font-bundle-unreadable` | 无法读取随包字体。请核查安装文件和访问权限，必要时从可信包重新安装 |
| `unsupported-geometry` | 图块、样条或其他几何条件无法可靠处理。具体原因见 `details` |
| `unsupported-geometry` 的 `fit-tangent` 详情 | 多点拟合样条有端点切向，记录不匹配、向量无效、非平面或参数类型不在已支持范围。请核对原图的曲线类型和拟合数据 |
| `unsupported-geometry` 的属性详情 | `ambiguous-attribute` 表示标签重复或归属不明，`block-attribute-link` 表示实例关联清单与解码记录不一致，`block-attribute-value` 表示缺少可可靠匹配的属性值 |
| `invalid-extents`、`blank-preview` | 缺少有效范围或没有可见图形。核对图元位置、可见性和比例 |
| `preview-rejected` | 质量检查未通过。`details` 可能含 `touch-edge`、`sparse-output`、`unresolved-dimension` 等原因 |
| `renderer-init`、`renderer-failed` | 渲染器初始化或执行失败。核对安装、字体和依赖版本，附加信息可能包含异常类型 |
| `renderer-timeout`、`renderer-exit` | 单图超过 120 秒，或子进程异常退出。检查复杂度及退出码 |
| `renderer-result`、`renderer-checksum` | 子进程输出缺失、结构或画布异常，或 PNG 摘要不匹配。检查本地安装和临时文件环境 |

成功时仍应检查 `InsertResult.warnings`。详见 [自动预览与字体](rendering.md)。未细分的错误可能使用 `drawing-error` 或 `preview-failed`。

在 0.2.0 中，`review-spline-tangents` 表示有拟合样条未找到相应的原始记录。多点拟合可能沿用自然边界，需核对曲线两端。两点拟合仍要求能核对两端方向。空模型或只有明确隐藏的块时可能收到 `empty-model`。

### 输出冲突和恢复

文件和目录访问错误保持原生 `OSError` 类型，非法尺寸仍使用 `ValueError`。指定的字体目录不存在时抛出 `FileNotFoundError`，传入普通文件时抛出 `NotADirectoryError`。

输出先写入目标目录的独立临时文件，完成刷新后由文件系统独占提交。预检后出现同名文件也会报冲突。批量提取以单个 DWG 为提交单位，不会回滚已完成文件。文件级失败时读取异常上的 `completed_paths`、`failed_index` 和 `failed_path`。有并发写入时，成功清单只包括本次调用已提交的路径。

0.2.0 区分两种清理失败。

- 写入或独占提交失败，且清理临时文件也失败时，原异常保留。检查 `__notes__` 中的清理信息，同名冲突仍按 `FileExistsError` 处理。
- 在 Linux 上，硬链接建立成功后若临时名清理失败，输出有效，程序发出 `RuntimeWarning`。默认继续执行。若警告被升级为异常，`completed_paths` 包括刚完成的文件，`temporary_path` 指向残留名。先核实已写文件和残留名是否仍指向同一个文件，避免重试覆盖、误删或把残留临时文件一同分享。不要向该临时名写入数据。
