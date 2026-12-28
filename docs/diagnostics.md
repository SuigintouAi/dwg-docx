# 错误码与处理建议

五个公开操作的库处理异常都继承 `DrawingError`。使用 `exc.code` 分支处理，`str(exc)` 供人阅读。可定位时 `source` 是输入文件的绝对路径，`index` 是正文内从 0 开始的 CAD 序号。两者缺省为 `None`。`details` 是补充信息元组，内容可能因图纸和环境而异。写入共享日志前请留意路径中包含的本机信息。

## 无效输入与文档

| 错误码 | 含义与建议 |
|---|---|
| `invalid-dwg` | DWG 头、最小长度、流长度或载荷检查未通过。核对原图和来源，避免把其他格式改名后嵌入 |
| `unsupported-version` | 新建及插入接受 AC1027 和 AC1032。使用受支持版本的 DWG |
| `dwg-decode`、`empty-model` | 模型空间无法解码，或没有图元。核对原图是否完整、图形是否位于模型空间 |
| `invalid-document`、`invalid-storage` | 文档结构有歧义、包损坏或无法读取 OLE 存储。保留原件，核对错误中的对象信息 |
| `external-target`、`invalid-relationship` | 需要内部部件的关系指向外部、缺失或类型不符。不跟随外部引用。仅预览关系失败时可单独提取 |
| `invalid-location` | 核对目标空段落、物理单元格或图纸序号 |

## 资源限制

1 MiB 为 1,048,576 字节。限制值本身可以使用，超过即拒绝。

| 对象 | 限制 | 错误码 |
|---|---:|---|
| 单张源 DWG 或内嵌 Contents | 64 MiB | `dwg-too-large` |
| DOCX 文件 | 512 MiB | `docx-too-large` |
| DOCX 全部 ZIP 成员的声明解压大小合计 | 512 MiB | `unpacked-too-large` |
| DOCX 成员数 | 10,000 | `too-many-parts` |
| 一个文档内按出现次数累计的 DWG 数据 | 512 MiB | `dwg-total-too-large` |

重复引用同一张图也计入累计值。插入新图可能使原本合格的文档超过上限，库会拒绝交付该输出。遇到限制可拆分文档或简化图纸。打开、渲染、写出和回读时可能同时持有多份数据，实际内存占用也取决于图元复杂度。文件大小不能预测渲染是否成功。

## 字体和渲染

| 错误码 | 含义与建议 |
|---|---|
| `missing-glyph` | 找不到字符字形。根据 `details` 中的码位和图元信息查找缺字，核对候选字体与 `font_dir` |
| `dimension-font` | 没有单一可验证的字体能够绘制整段标注。附带最多 32 个待覆盖码位，其中包含字高参照字符 H |
| `unsupported-geometry` | 图块、样条或其他几何条件无法可靠处理。具体原因见 `details` |
| `unsupported-geometry` 的属性详情 | `ambiguous-attribute` 表示标签重复或归属不明，`block-attribute-link` 表示实例关联清单与解码记录不一致，`block-attribute-value` 表示缺少可可靠匹配的属性值 |
| `invalid-extents`、`blank-preview` | 缺少有效范围或没有可见图形。核对图元位置、可见性和比例 |
| `preview-rejected` | 质量检查未通过。`details` 可能含 `touch-edge`、`sparse-output`、`unresolved-dimension` 等原因 |
| `renderer-init`、`renderer-failed` | 渲染器初始化或执行失败。核对安装、字体和依赖版本，附加信息可能包含异常类型 |
| `renderer-timeout`、`renderer-exit` | 单图超过 120 秒，或子进程异常退出。检查复杂度及退出码 |
| `renderer-result`、`renderer-checksum` | 子进程输出缺失、结构或画布异常，或 PNG 摘要不匹配。检查本地安装和临时文件环境 |

成功时仍应检查 `InsertResult.warnings`。详见 [自动预览与字体](rendering.md)。未细分的错误可能使用 `drawing-error` 或 `preview-failed`。

## 输出冲突和恢复

文件和目录访问错误保持原生 `OSError` 类型，非法尺寸仍使用 `ValueError`。指定的字体目录不存在时抛出 `FileNotFoundError`，传入普通文件时抛出 `NotADirectoryError`。

输出先写入目标目录的独立临时文件，完成刷新后由文件系统独占提交。预检后出现同名文件也会报冲突。批量提取以单个 DWG 为提交单位，不会回滚已完成文件。文件级失败时读取异常上的 `completed_paths`、`failed_index` 和 `failed_path`。有并发写入时，成功清单只包括本次调用已提交的路径。
