# dwg-docx

[English](README.md) · [五个操作](docs/api.md) · [逐个文件说明](docs/files.md) · [安装与完整示例](docs/package.md#简体中文) · [兼容范围](docs/compatibility.md) · [反馈与贡献](CONTRIBUTING.md)

> 现在可以在无桌面的 Linux 服务器上批量生成报告，再拿到 Windows 上打开。两端共用内置 Rust 写入器。见[离线部署与迁移](docs/writer.md#简体中文)和[固定行高与临界分页](docs/sizing.md#layout)。

**dwg-docx 0.2.0** · Windows x64 · Linux x86-64 · CPython 3.12 · [MIT 代码](LICENSE) · [OFL 1.1 字体](FONT-LICENSE.txt) · [PyPI](https://pypi.org/project/dwg-docx/)

**把 DWG 嵌入 DOCX，自动生成预览，随时取回原图。** 可以新建文档，也可以把图纸插入已有文档的空段落。五个操作都无需安装 Word 或 AutoCAD。双击编辑嵌入对象时才需要能激活该对象的桌面软件。

## 从 PyPI 安装

使用 64 位 CPython 3.12 和新建的虚拟环境。安装预编译 wheel 无需 Rust 工具链或 pywin32。[为什么 GitHub 和 PyPI 上同名文件的校验值不同？](CHANGELOG.md#packages-020)

Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install dwg-docx==0.2.0 --only-binary=:all:
.\.venv\Scripts\python.exe -m pip check
```

Linux x86-64 · glibc 2.28+

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install dwg-docx==0.2.0 --only-binary=:all:
.venv/bin/python -m pip check
```

在 Linux 上运行下文的 Python 示例时，将解释器路径换为 `.venv/bin/python`。

有图纸时，把下面的[第一份文档](#第一份文档)示例保存为 `demo.py`，与 `drawing.dwg` 放在当前目录，再运行 `.\.venv\Scripts\python.exe demo.py`。也可以[从本地安装包运行](#从本地安装包运行)或[从源码生成样图](#从源码运行)。

如果模板的行高是固定的，请给段落和单元格边距留出空间。编辑后重新检查图纸、下一行文字和页码。

> **分享文档前，请先检查原图。** 收件人可以从 DOCX 中提取完整的 DWG。即使预览里看不到，隐藏图层、图框里的姓名和文件属性等信息也可能保留在原图中。请先在副本里清除不宜外发的内容，确认有权分享整份图纸，再嵌入文档。[如何检查交付文件](SECURITY.md)

初次使用可先看[安装及五个操作的完整示例](docs/package.md#简体中文)。如果手边没有 DWG，可从[源码示例](#从源码运行)生成测试图。

## 第一份文档

在安装了本包的 Python 环境中运行以下代码。示例里的路径都可以替换为 `pathlib.Path`。输出文件须为新路径。

```python
from dwg_docx import create_docx, extract_dwgs, list_drawings

result = create_docx("drawing.dwg", "drawing.docx")
print(result.width_pt, result.height_pt, result.warnings)

for drawing in list_drawings("drawing.docx"):
    print(drawing.index, drawing.prog_id, len(drawing.data))

paths = extract_dwgs("drawing.docx", "recovered")
print(paths)
```

新建文档使用 A4 页面。初始预览为 PNG。提取按正文顺序输出 `drawing-001.dwg` 等文件。没有目标对象时返回空列表。多个对象重名时仍按顺序区分。图纸索引从 0 开始，文件编号从 1 开始。插入新对象后请重新枚举。

### 预览损坏或提取中断

`extract_dwgs` 可以单独取回完整的 DWG。若预览缺失、引用失效或没有通过格式检查，会发出标明图纸索引的 `PreviewWarning`。外部预览不会被访问。外部 DWG、不可读的 OLE 存储和存在歧义的对象仍会中止提取。插入和调整尺寸要求已有 CAD 对象的预览通过检查。

提取前检查全部目标文件名。重名时不会写入任何图纸。中途写入失败时保留已完成的文件，异常类型沿用 Python 的文件系统错误。可按下例获取本次进度。

```python
from dwg_docx import extract_dwgs

try:
    files = extract_dwgs("report.docx", "recovered")
except OSError as exc:
    if hasattr(exc, "failed_index"):
        print(exc.completed_paths)  # 本次已写入文件的绝对路径元组
        print(exc.failed_index, exc.failed_path)  # 失败的图纸索引和目标路径
    raise
```

再次提取整批时请使用新目录。读取输入或创建目录阶段的系统错误没有逐文件进度。即使同名文件在预检后才出现，提交时也不会覆盖它。冲突会触发 `FileExistsError`，其 `filename` 指向发生冲突的目标文件。

### 诊断输入与渲染失败

用 `code` 判断错误类型，`source` 和 `index` 在可定位时提供输入路径和文档中的图纸序号。缺字错误的 `details` 可包含文字图元句柄和 Unicode 码位。

```python
from dwg_docx import DrawingError, create_docx

try:
    result = create_docx("drawing.dwg", "report.docx")
except DrawingError as exc:
    print(exc.code, exc.source, exc.index, exc.details, str(exc))
    raise
else:
    print(result.warnings, result.fonts)
```

单张 DWG 上限为 64 MiB，DOCX 文件、解压后各部件总量、按出现次数累计的内嵌 DWG 分别以 512 MiB 为限。DOCX 最多包含 10,000 个 ZIP 成员。这些限制用于控制资源消耗。详见 [错误码与处理建议](docs/diagnostics.md)。

## 在已有报告中插入

```python
from dwg_docx import insert_dwg, Paragraph, TableCell

# 不提供 target 时，追加在正文末尾。
insert_dwg("draft.docx", "drawing.dwg", "appended.docx")

# 以下两例分别要求目标段落已存在且为空。
insert_dwg("draft.docx", "drawing.dwg", "placed.docx", target=Paragraph(2))
insert_dwg(
    "draft.docx", "drawing.dwg", "cell.docx",
    target=TableCell(table=0, row=1, cell=0, paragraph=0),
    max_width_pt=240,
)
```

位置索引从 0 开始，只数同类 XML 直接子节点。例如 `Paragraph(2)` 选正文第三个直接段落，跳过表格及其内部段落。表格使用实际存储的单元格，跨列合并的 `gridSpan` 只占一个位置。纵向及旧式横向合并请指定起始格，续接格会触发 `LocationError`。目标段落可保留段落属性，含空文本运行、书签或已有内容也会拒绝。指定宽高上限时单位为磅，库不测量 Word 的可用单元格宽度。

正文中的内嵌 CAD 对象如果涉及 `mc:AlternateContent` 兼容分支，或对象和形状无法唯一对应，库会抛出 `DocumentError`。不会猜测阅读器选择哪一支。普通链接对象仍会跳过。

## 编辑后调整尺寸

```python
from dwg_docx import fit_drawings

change = fit_drawings(
    "edited.docx", "fitted.docx", index=0,
    max_width_pt=240, max_height_pt=135,
)
print(change.changed)
```

省略 `index` 会检查全部匹配对象。该步骤在外部编辑保存后按需调用，只收小或保持外框。要恢复原框约束，请在编辑前记录宽高，并将它们作为上限传回。详见 [尺寸说明](docs/sizing.md)。

## 从本地安装包运行

若已取得经过核对的本地 wheel，可在 Windows x64、CPython 3.12 的 PowerShell 中新建独立环境。以下命令从当前目录读取项目 wheel，从 PyPI 安装其运行依赖。

```powershell
python -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install --index-url https://pypi.org/simple/ .\dwg_docx-0.2.0-cp312-abi3-win_amd64.whl
& $py -m pip check
& $py -I -c "import dwg_docx; print(dwg_docx.__file__)"
```

如果使用源码发行包，请先配置 Rust、Cargo 及本机链接工具。再在新环境中运行下面的安装命令。

```powershell
& $py -m pip install --index-url https://pypi.org/simple/ .\dwg_docx-0.2.0.tar.gz
```

分发名为 `dwg-docx`，Python 导入名为 `dwg_docx`。wheel 文件名中的 `abi3` 不扩大本版本的 Python 支持范围。详见[兼容说明](docs/compatibility.md)。

## 从源码运行

进入本项目根目录，在 PowerShell 中执行。移动工程后重新创建本地环境，避免沿用旧位置的虚拟环境。

```powershell
.\scripts\setup.ps1 -Online
.\.venv\Scripts\python.exe -I -m unittest discover -s tests -v
```

`-Online` 使用本地配置的 Python 包源。可用 `-Python` 指定 CPython 3.12 的完整可执行文件路径。已核对固定版本的 [PyPI 来源及许可](docs/dependencies.md)。项目源码包不附带离线依赖。

没有图纸时，可以在空目录中生成自制的四孔板样图。以下命令在项目根目录运行，示例文件名应当尚未被占用。

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py examples/make_sample.py demo.dwg
& $py examples/create_docx.py demo.dwg demo.docx
& $py examples/insert_dwg.py demo.docx demo.dwg pair.docx
& $py examples/extract_dwg.py pair.docx recovered
& $py examples/fit_drawing.py pair.docx fitted.docx --width 180 --index 1
```

下图取自示例生成的 `demo.docx`。四孔板由 [make_sample.py](examples/make_sample.py) 绘制。文档同时保存供查看的 PNG 和可取回的 DWG。

![自制四孔板在 DOCX 中的实际预览](docs/four-holes.png)

## 使用前请了解

- 实测输入为 AC1027、AC1032 两代 DWG，绘制模型空间。DOCX 处理范围为常规正文及其表格中的内嵌 AutoCAD.Drawing 对象。详见 [兼容范围](docs/compatibility.md)。
- 读取 `InsertResult.warnings`。替代字体、图案填充和极短虚线会影响可读性。可给创建或插入函数传 `font_dir`。缺字或无法可靠绘制可能引发 `PreviewError`。
- 预览用于报告展示，重要标注和工程尺寸请对照原图。改变编辑窗口后，显示框可能变化，密集文字可能变小。`fit_drawings` 约束文档中写入的尺寸，Word 排版时的读数可能略有差异。版面紧张时请留余量并复核最终页面。
- 输出文件必须使用新路径，DOCX 的父目录须已存在。库处理错误继承 `DrawingError`，非法尺寸上限触发 `ValueError`，文件系统错误保留其 Python 类型。处理前请确保文件来源可信。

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
