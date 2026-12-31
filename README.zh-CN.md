# dwg-docx

[English](README.en.md) · [首页](README.md) · [API](docs/api.md) · [PyPI](https://pypi.org/project/dwg-docx/) · [GitHub Release](https://github.com/SuigintouAi/dwg-docx/releases/tag/v0.2.0)

**dwg-docx 0.2.0** · CPython 3.12 (64-bit) · Windows x64 · Linux x86-64 (glibc 2.28+)

将 DWG 作为 AutoCAD OLE 对象嵌入 DOCX，自动生成 PNG 预览。支持枚举、提取内嵌图纸和调整显示尺寸。五个接口均无需安装 Word 或 AutoCAD。在文档内双击编辑对象需要兼容的桌面软件。

[安装](#install) · [五个操作](#round-trip) · [字体配置](#fonts) · [指定插入位置](#position) · [尺寸适配](#fit) · [异常处理](#errors) · [文件索引](docs/files.md)

> **分享文档前，请先检查原图。** 收件人可以从 DOCX 中提取完整的 DWG。即使预览里看不到，隐藏图层、图框里的姓名和文件属性等信息也可能保留在原图中。请先在副本里清除不宜外发的内容，确认有权分享整份图纸，再嵌入文档。[如何检查交付文件](SECURITY.md)

<a name="install"></a>

## 从 PyPI 安装

使用 64 位 CPython 3.12 和新建的虚拟环境。安装预编译 wheel 无需 Rust 工具链或 pywin32。[为什么 GitHub 和 PyPI 上同名文件的校验值不同？](CHANGELOG.md#packages-020)

**Windows x64 · PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install dwg-docx==0.2.0 --only-binary=:all:
.\.venv\Scripts\python.exe -m pip check
```

**Linux x86-64 · glibc 2.28+**

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install dwg-docx==0.2.0 --only-binary=:all:
.venv/bin/python -m pip check
```

下文的 `python` 指已安装本包的解释器。未激活虚拟环境时，Windows 使用 `.\.venv\Scripts\python.exe`，Linux 使用 `.venv/bin/python`。分发名为 `dwg-docx`，导入名为 `dwg_docx`。

<a name="round-trip"></a>

## 第一份文档

在工作目录放入一张可信的 AC1027 或 AC1032 图纸，命名为 `drawing.dwg`。预览取自模型空间。没有图纸时，可解压同版本[源码发行包](https://github.com/SuigintouAi/dwg-docx/releases/tag/v0.2.0)，在解压目录运行以下命令生成四孔板。已安装 wheel 时无需重新编译。

```console
python examples/make_sample.py drawing.dwg
```

![自制四孔板在 DOCX 中的实际预览](docs/four-holes.png)

将下例保存为 `demo.py`，在同一目录运行 `python demo.py`。示例新建 A4 文档，追加同一张图，枚举两个对象，将第二张图的显示宽度限制为 180 磅，再提取并逐字节核对两份 DWG。输出文件必须使用新名称，输出 DOCX 的父目录必须已存在。重跑时请换用空目录。

```python
from pathlib import Path
from dwg_docx import create_docx, extract_dwgs, fit_drawings, insert_dwg, list_drawings

source = Path("drawing.dwg")
result = create_docx(source, "first.docx")
print(result.warnings, result.fonts)

added = insert_dwg("first.docx", source, "pair.docx")
print(added.warnings)
for item in list_drawings("pair.docx"):
    print(item.index, item.width_pt, item.height_pt)
fit_drawings("pair.docx", "fitted.docx", index=1, max_width_pt=180)

first, second = extract_dwgs("fitted.docx", "recovered")
assert first.read_bytes() == second.read_bytes() == source.read_bytes()
```

`recovered` 中应有 `drawing-001.dwg` 和 `drawing-002.dwg`。对象索引从 0 开始，输出文件从 1 编号。没有匹配对象时提取返回空列表。成功取回原图仍需核对预览中的尺寸、公差和符号。[返回字段](docs/api.md#results) · [接口速查](docs/api.md)

<a name="fonts"></a>

## 配置预览字体

仅 `create_docx` 和 `insert_dwg` 生成新预览。两项参数都可省略。枚举、提取和尺寸适配沿用已有预览。

| 需求 | 参数 | 规则 |
| --- | --- | --- |
| 自动匹配目录中的文件 | `font_dir` | 指向已有目录，按文件名匹配，忽略大小写。原名没有扩展名时要求唯一同名文件。跳过子目录和符号链接。 |
| 指定替代文件 | `font_map` | 键为图纸中的字体名，保留原扩展名且不带路径。值为本地 TTF、OTF 或 TTC 文件，TTC 只使用第一个字体。 |
| 同时使用 | 两者 | 显式映射优先。缺字时再检查目录同名文件、系统及其他候选。 |

**可选示例**　图纸引用 `TestFont.ttf` 时，可用本地 `fonts/DejaVuSans.ttf` 替代。请先准备有权使用的文件，按实际图纸修改键与路径。映射值相对于工作目录解析，不会自动拼接 `font_dir`。没有这份字体时可跳过本例。

```python
from pathlib import Path
from dwg_docx import create_docx

fonts = Path("fonts")
result = create_docx(
    "drawing.dwg",
    "report.docx",
    font_dir=fonts,
    font_map={"TestFont.ttf": fonts / "DejaVuSans.ttf"},
)
print(result.fonts)
print(result.warnings)
```

`result.fonts` 列出本次预览实际使用的字体文件名。`font-substitution` 表示发生替代。普通文字和尺寸标注均可逐字符选字。其他候选缺字时按需加载含 GB2312 的 6,763 个汉字及部分附加字符的精简字体。仍然缺字可能阻止生成。请核对 SHX、大字体、专业符号和固定行高模板，替代字体可能改变字宽。

库不下载、安装或将字体文件写入文档，映射不修改原图。不存在的路径可能触发 `FileNotFoundError`。映射文件损坏时检查 `font-map-unreadable`。[完整选字规则](docs/rendering.md#fonts-zh) · [部署和版面](docs/writer.md#font-layout-zh)

<a name="position"></a>

## 在已有报告中插入

以下为独立示例。准备 `draft.docx`，确保正文第三个段落和第一张表第二行第一格的首段为空。三次调用各从模板创建一个新文档。省略 `target` 时追加到正文末尾。

```python
from dwg_docx import insert_dwg, Paragraph, TableCell

insert_dwg("draft.docx", "drawing.dwg", "appended.docx")

insert_dwg("draft.docx", "drawing.dwg", "placed.docx", target=Paragraph(2))
insert_dwg(
    "draft.docx", "drawing.dwg", "cell.docx",
    target=TableCell(table=0, row=1, cell=0, paragraph=0),
    max_width_pt=240,
)
```

位置索引从 0 开始，只数同类 XML 直接子节点。例如 `Paragraph(2)` 选正文第三个直接段落，跳过表格及其内部段落。表格使用实际存储的单元格，跨列合并的 `gridSpan` 只占一个位置。纵向及旧式横向合并请指定起始格，续接格会触发 `LocationError`。目标段落可保留段落属性，含空文本运行、书签或已有内容也会拒绝。指定宽高上限时单位为磅，库不测量 Word 的可用单元格宽度。

正文中的内嵌 CAD 对象如果涉及 `mc:AlternateContent` 兼容分支，或对象和形状无法唯一对应，库会抛出 `DocumentError`。不会猜测阅读器选择哪一支。普通链接对象仍会跳过。

<a name="fit"></a>

## 编辑后调整尺寸

准备含至少一张内嵌图纸的 `edited.docx`，也可复制上面的 `pair.docx` 用于练习。

```python
from dwg_docx import fit_drawings

change = fit_drawings(
    "edited.docx", "resized.docx", index=0,
    max_width_pt=240, max_height_pt=135,
)
print(change.changed)
```

省略 `index` 会检查全部匹配对象。该步骤在外部编辑保存后按需调用，只收小或保持外框。要恢复原框约束，请在编辑前记录宽高，并将它们作为上限传回。详见 [尺寸说明](docs/sizing.md)。

`changed` 是实际调整的索引元组。无需调整时仍会输出副本。宽高上限默认 420 × 580 磅，须为大于 0 且不超过 1,584 的有限数。固定行高时应预留段落间距和边距。[固定行高与分页](docs/sizing.md#layout)

<a name="errors"></a>

<a name="使用前请了解"></a>

## 异常与恢复

### 预览损坏或提取中断

`extract_dwgs` 可以单独取回完整的 DWG。若预览缺失、引用失效或没有通过格式检查，会发出标明图纸索引的 `PreviewWarning`。外部预览不会被访问。外部 DWG、不可读的 OLE 存储和存在歧义的对象仍会中止提取。插入和调整尺寸要求已有 CAD 对象的预览通过检查。

提取前检查全部目标文件名。重名时不会写入任何图纸。中途写入失败时保留已完成的文件，异常类型沿用 Python 的文件系统错误。可按下例获取本次进度。

以下示例使用第一节生成的 `pair.docx`。换用其他文件时请使用新的输出目录。

```python
from dwg_docx import extract_dwgs

try:
    files = extract_dwgs("pair.docx", "recovered-copy")
except OSError as exc:
    if hasattr(exc, "failed_index"):
        print(exc.completed_paths)
        print(exc.failed_index, exc.failed_path)
    raise
```

批量提取中断后请换用新目录。读取输入或创建目录失败时，异常上可能没有逐文件进度。

### 诊断输入与渲染失败

用 `code` 判断错误类型，`source` 和 `index` 在可定位时提供输入路径和文档中的图纸序号。缺字错误的 `details` 可包含文字图元句柄和 Unicode 码位。

```python
from dwg_docx import DrawingError, create_docx

try:
    result = create_docx("drawing.dwg", "checked.docx")
except DrawingError as exc:
    print(exc.code, exc.source, exc.index, exc.details, str(exc))
    raise
else:
    print(result.warnings, result.fonts)
```

单张 DWG 上限为 64 MiB，DOCX 文件、解压后各部件总量、按出现次数累计的内嵌 DWG 分别以 512 MiB 为限。DOCX 最多包含 10,000 个 ZIP 成员。这些限制用于控制资源消耗。详见 [错误码与处理建议](docs/diagnostics.md)。

`result.warnings` 是返回的诊断记录。生成时的亚像素标注和提取时的不可用预览还可能触发 Python 的 `PreviewWarning`。请按调用场景分别处理。输出冲突会抛出 `FileExistsError`，非法尺寸上限会抛出 `ValueError`。[严格检查标注](docs/rendering.md#tiny-dimensions) · [兼容范围](docs/compatibility.md) · [已知问题](docs/known-issues.md)

## 从本地安装包运行

在新的 CPython 3.12 虚拟环境中，按平台选择一个安装命令。以下命令仍可能从配置的包源下载依赖。[完全离线安装](docs/writer.md#简体中文)

Windows x64

```powershell
python -m pip install ./dwg_docx-0.2.0-cp312-abi3-win_amd64.whl
```

Linux x86-64

```sh
python -m pip install ./dwg_docx-0.2.0-cp312-abi3-manylinux_2_28_x86_64.whl
```

## 从源码运行

源码包需要 Rust、Cargo 和本机链接工具。以下命令适用于已下载的源码发行包。开发环境安装与测试方法见[贡献指南](CONTRIBUTING.md)。

```console
python -m pip install ./dwg_docx-0.2.0.tar.gz
```

## 运行示例脚本

已安装对应版本的库后，在含 `examples` 和 `drawing.dwg` 的源码目录执行。最后一条命令仅在发现需要单独核对的极小标注时写出 PNG，普通四孔板不会生成该文件。

```console
python examples/create_docx.py drawing.dwg demo.docx
python examples/insert_dwg.py demo.docx drawing.dwg demo-pair.docx
python examples/extract_dwg.py demo-pair.docx demo-recovered
python examples/fit_drawing.py demo-pair.docx demo-fit.docx --width 180 --index 1
python -I examples/review_dimensions.py drawing.dwg check.png
```

## 许可与商业使用

dwg-docx 可以免费商用，也可以用在闭源产品中，无需登记、通知作者或提供反馈。分发本库的副本或实质性部分时，请按 [MIT 许可证](LICENSE) 保留版权声明和许可声明。第三方组件的许可见[依赖说明](docs/dependencies.md)。

## 作者寄语

我是一个从事特种设备检验的工程技术人员。平时写检测报告，光是一页一页地往 Word 里插 CAD 对象，就经常把我搞得焦头烂额。有时候图都画好了，结果 Word 或者 AutoCAD 一报错，直接没保存上。

然后我就在想，要不先把图纸全部画完，再一张张插进去？结果还是会碰到各种各样的保存错误。

所以我就琢磨，能不能直接把 DWG 图纸插进去，不用再跟 Word 和 AutoCAD 的兼容性打架了？

我希望用一份文档就能办到三件事。出具报告的人能方便地插入 DWG 对象，读报告的人打开就能看到图，接手修改的人也能从同一份报告里取回原图。

为了让这件事变得简单，我算是试过不少办法了。最后，我把用得上的部分整理成了这个库，希望能让你少走些弯路。

如果它帮上了忙，我很想知道你用它解决了什么问题。欢迎在 [GitHub Issues](https://github.com/SuigintouAi/dwg-docx/issues) 选择「使用反馈」。哪怕只写一句“我用它把旧报告里的图纸取回来了”，我也会很高兴。

反馈完全自愿，商业使用也无需登记或告知。是否反馈都不影响 MIT 许可赋予你的任何权利。留言是公开的，请省略个人、单位和客户信息，不要上传业务文件。

—— SuigintouAi

## 致谢

感谢 [Noto CJK](https://github.com/notofonts/noto-cjk) 的贡献者。精简中文兜底字体取自该项目，分发时请保留 FONT-LICENSE.txt。

特别感谢 [ezdwg](https://github.com/monozukuri-ai/ezdwg) 的贡献者。借助你们的工作，dwg-docx 才能直接读取 DWG 图元并绘制预览。

也感谢 [Matplotlib](https://github.com/matplotlib/matplotlib)、[NumPy](https://github.com/numpy/numpy)、[Pillow](https://github.com/python-pillow/Pillow)、[lxml](https://github.com/lxml/lxml)、[olefile](https://github.com/decalage2/olefile) 的贡献者，也谢谢最初 Windows 版本用到的 [pywin32](https://github.com/mhammond/pywin32) 的贡献者。这个小工具能做出来，离不开你们分享的成果。

跨平台写入使用了 [cfb](https://github.com/mdsteele/rust-cfb) 和 [PyO3](https://github.com/PyO3/pyo3)，感谢两个项目的维护者。

## 延伸阅读

欢迎用自制样例[报告问题或参与开发](CONTRIBUTING.md)。涉及安全问题时请参见[安全说明](SECURITY.md)。

[变更记录](CHANGELOG.md) · [架构](docs/architecture.md) · [OLE 格式](docs/ole-format.md) · [渲染](docs/rendering.md) · [实验记录](docs/experiments.md) · [已知问题](docs/known-issues.md) · [路线图](ROADMAP.md)
