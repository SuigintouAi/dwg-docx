# How the library works · 库的工作方式

[English](#english) · [简体中文](#简体中文) · [Public API / 公开接口](api.md) · [Troubleshooting / 排查错误](diagnostics.md)

## English

1. Check the input size and destination. A new report starts with a minimal A4 template. For insertion, check the target paragraph first.
2. Select the [writer](writer.md) and use the same DWG bytes in an isolated preview worker. Verify its PNG digest, canvas size and result.
3. Build the [three OLE streams](ole-format.md) in memory with the same Rust extension on both platforms. Read them back before packaging. Windows native storage is a separate comparison tool.
4. Resolve internal targets across the package, reserving even referenced names whose files are missing. Relationship IDs are local to their owning part. Insertion rewrites the main document, its relationships and the content types manifest. Other existing ZIP members retain their contents.
5. Read back the new and existing objects in order. Verify the drawing data, preview and size before committing a temporary file without replacing an existing destination.

Reading and extraction do not start desktop applications. Fitting only adjusts the target display box. A fit that changes nothing produces a byte-identical copy. See [output errors](diagnostics.md) for partial extraction and cleanup failures.

### Module boundaries

The public names and immutable results live in `api`, `models` and `errors`. The document layer handles insertion, extraction and fitting. The package layer controls XML, ZIP and output. Only creation and insertion load the native writer and rendering worker. The runtime has no dependency on example scripts, acceptance tools or desktop automation.

## 简体中文

### 从 DWG 到文档

1. `_limits.py` 在打开文件后核对大小并限定读取长度。读取过程中检测到大小变化会中止。`insert.py` 检查输出目标和目标段落。新文档使用 `_template.py` 在内存构造最小 A4 包。
2. `_writer.py` 在预览前确定本次[写入器](writer.md)。`render.preview` 接收同一份 DWG 字节。独立 Python 解释器在单独的临时目录运行。父进程核对 PNG 哈希、画布尺寸和渲染结果。
3. Windows 和 Linux 在内存里调用同一个 Rust 扩展创建三条流并回读自检。无需查询本机 CAD 注册信息。Windows 原生 IStorage 仅用于独立验收。
4. `package.py` 核对根关系、唯一正文、类型清单和正文关系。0.2.0 分配文件名前一次性检查各部件的关系，按来源目录解析包内目标，避开已被引用的路径。关系 ID 只在所属部件内有效，分配正文 ID 时仍避开已有的正文引用。插入会重序列化主文档、主文档关系和内容类型清单，其他已有 ZIP 成员保持原始内容。
5. 通过独立于生成器的读取逻辑核对新对象和已有图纸。插入位置可能让后续索引顺延，按原顺序核对已有图纸的对象信息、数据、预览及宽高。校验通过后才把结果写入同目录临时文件，再以禁止覆盖的方式发布。

### 读取与适配

`list_drawings` 在内存中按文档顺序返回对象。lxml 和 olefile 解析文档及复合文件，Pillow 按需校验 PNG，不启动绘图进程。对没有预览节点的对象，枚举仍可返回空预览字段。已有预览引用损坏时枚举报错。

`extract_dwgs` 先解析对象及其内嵌 DWG，只允许预览检查降级为 `PreviewWarning`。将这类预览警告升级为错误时不会开始写入。所有 DWG 通过后再创建目录，预检所有文件名并逐个提交。文件名预检或写入抛出的 `OSError` 保留类型，附带本次完成路径、失败索引和路径。硬链接建立后，清理临时名失败会另发 `RuntimeWarning`，此时目标已写成。详见[异常与恢复](diagnostics.md)。

`fit_drawings` 读取已有预览比例，调整目标 VML 样式，重读并核对各项信息及预期宽高。没有修改时，输出与输入文档逐字节相同。

### 代码边界

| 模块 | 可依赖的内容 |
|---|---|
| api、models、errors | 对外导出、不可变结果、异常 |
| insert、extract、sizing | 通用 DOCX 对象操作 |
| package、_template、_limits | ZIP、XML、文件读写限制和 VML 结构 |
| `_writer`、`_native` | 按需加载扩展并在内存中创建、自检复合存储 |
| render | 独立进程，隔离字体、缓存和依赖的内部接口 |
| scripts、tests | 验收工具和合成图纸，运行库不反向引用 |

库里没有报告编号、业务模板路径或桌面自动化。设计选择见 [决策记录](decisions.md)。

### 预览子进程的分工

P10.3 保留父进程的输入检查、120 秒时限、返回字段和 PNG 校验。子进程按以下顺序处理一张图。

1. `_engine.py` 设置隔离字体环境。`_model.py` 读取模型空间、展开图块并整理标注和线型表。`_adapter.py` 集中调用固定版 ezdwg 的内部接口。
2. `_annotations.py` 绘制文字、多重引线和标注。`_plot.py` 处理填充、实体和线段。图案裁剪、标注解析和坐标变换仍可单独测试。
3. `_engine.py` 汇总实际边界并确定画布。直线批次和其他虚线在此后按同一比例计算线型，避免改变虚线相位。
4. `_validation.py` 检查像素、缺字、图块和样条完整性，区分拒绝输出和需要人工复核的情况。判断依据见[预览说明](rendering.md)。

正常调用只保留质量判定所需的计数、尺寸及警告等信息。内部验收可以另外记录图块矩阵、样条采样点、文字框等数据。两种模式必须使用同一套绘制和验收规则。公开接口没有新增诊断开关。
