# dwg-docx

**Windows x64 · Linux x86-64 · CPython 3.12 · 0.2.0**

[English guide](https://github.com/SuigintouAi/dwg-docx/blob/main/README.en.md) · [中文使用指南](https://github.com/SuigintouAi/dwg-docx/blob/main/README.zh-CN.md) · [GitHub](https://github.com/SuigintouAi/dwg-docx)

Embed, preview and extract DWG drawings in DOCX files with Python. [English](#english) · [简体中文](#简体中文)

## English

Create DOCX files with embedded AutoCAD OLE drawings and PNG previews. Add drawings to existing documents, inspect or extract them, and resize their display boxes.

### Install

Use a fresh 64-bit CPython 3.12 environment. On Linux you need x86-64 and glibc 2.28 or newer. Alpine Linux with musl and ARM systems are untested.

```console
python -m pip install dwg-docx==0.2.0 --only-binary=:all:
python -m pip check
```

The wheels include the Rust writer. You can generate reports on a headless server without Word, AutoCAD, pywin32 or a compiler. Double-click editing in a report requires desktop software that can activate the object.

### Five operations with one drawing

Place a trusted `drawing.dwg` in your working directory. This example creates a report, inserts the same drawing again, lists both objects and limits the second one to 180 points wide. The final line checks that both recovered files match the original byte for byte. Review the warnings and choose new output names and a fresh extraction folder each time.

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

### Fonts and return values

`create_docx` and `insert_dwg` return an `InsertResult`. Pass `font_dir` to match files in a local directory or `font_map` to map a source name to a trusted TTF, OTF or TTC. Explicit mappings take priority. Missing characters can use local alternatives and a limited Simplified Chinese subset. Check `fonts` and `warnings` for actual selections and substitutions. Exact SHX metrics and universal coverage are outside the tested scope. [Font configuration](https://github.com/SuigintouAi/dwg-docx/blob/main/README.en.md)

`list_drawings` returns drawing objects with DWG bytes and available previews. `extract_dwgs` returns output paths. `fit_drawings` returns the new document path and changed indexes in a `FitResult`. [API reference](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/api.md)

### Checks before sharing

- **Review the actual DWG.** Recipients get the entire drawing, including layers and file properties invisible in the preview. Clean a copy before embedding it. [Sharing checklist](https://github.com/SuigintouAi/dwg-docx/blob/main/SECURITY.md)

- **Dimensions and layout.** Compare labels and tolerances with the DWG. Substitution can change preview height. Reserve space in fixed rows and check page breaks. [Layout](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/sizing.md)

### Supported inputs and errors

Use model space in AC1027 or AC1032 drawings. The library handles inline AutoCAD.Drawing objects in ordinary body paragraphs and tables in Transitional DOCX files. Indexes start at zero. A specific insertion target must be an existing empty paragraph.

Paragraph properties are allowed. A run or bookmark can prevent insertion even in a blank-looking paragraph. Use the first cell of a merge. If listing fails on an unusable preview, extraction may still recover an intact DWG with a `PreviewWarning`.

Existing files are protected. Inspect `DrawingError.code` for library failures. File system errors retain their native types. During partial extraction, check `completed_paths` and `failed_index` when present before retrying. [Diagnostics](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/diagnostics.md) · [Limitations](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/known-issues.md)

### Offline installation

Collect the matching wheel below and all dependency wheels in `wheelhouse`. Run the following in a fresh environment. A build from source requires Rust, Cargo and a native linker. [Deployment guide](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/writer.md)

- Windows · `dwg_docx-0.2.0-cp312-abi3-win_amd64.whl`
- Linux · `dwg_docx-0.2.0-cp312-abi3-manylinux_2_28_x86_64.whl`

```console
python -m pip install --no-index --find-links ./wheelhouse --only-binary=:all: dwg-docx==0.2.0
python -m pip check
```

### A note from the author

I work in special equipment inspection. Adding CAD objects to Word page after page used to drive me up the wall, especially when a drawing I'd just finished didn't get saved. I wondered if I could just drop the DWG files straight into the report. After quite a few tries, I put together this library so you can add a drawing, see it when you open the report and get the original back out later.

If this helped, I'd love to hear what you used it for. Feedback on [GitHub Issues](https://github.com/SuigintouAi/dwg-docx/issues) is optional and public. Please leave out personal details, client information and work files.

— SuigintouAi

### License and thanks

Commercial use, including closed-source products, is welcome. No registration or notification is required. Keep the copyright and permission notices in copies or substantial portions of the code under the [MIT License](https://github.com/SuigintouAi/dwg-docx/blob/main/LICENSE). Include `FONT-LICENSE.txt` with the bundled font under SIL OFL 1.1.

Special thanks to [ezdwg](https://github.com/monozukuri-ai/ezdwg) for making DWG reading and previews possible. [cfb](https://github.com/mdsteele/rust-cfb) and [PyO3](https://github.com/PyO3/pyo3) made it possible to use one writer on both platforms. The fallback font comes from [Noto CJK](https://github.com/notofonts/noto-cjk). Thanks also to the contributors to [Matplotlib](https://github.com/matplotlib/matplotlib), [NumPy](https://github.com/numpy/numpy), [Pillow](https://github.com/python-pillow/Pillow), [lxml](https://github.com/lxml/lxml) and [olefile](https://github.com/decalage2/olefile). The first Windows version relied on [pywin32](https://github.com/mhammond/pywin32), whose contributors also deserve thanks. [Dependencies and licenses](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/dependencies.md)

---

## 简体中文

将 DWG 作为 AutoCAD OLE 对象嵌入 DOCX，自动生成 PNG 预览。支持向已有文档插入图纸、枚举和提取内嵌图纸、调整显示尺寸。

### 安装

请使用新的 64 位 CPython 3.12 虚拟环境。支持 Windows x64 和 Linux x86-64，Linux 需要 glibc 2.28 或更高版本。暂未验证使用 musl 的 Alpine Linux 和 ARM 设备。

```console
python -m pip install dwg-docx==0.2.0 --only-binary=:all:
python -m pip check
```

wheel 已内置 Rust 写入器。生成报告无需安装 Word、AutoCAD、pywin32 或编译器，没有桌面的服务器也能用。要在报告里双击编辑图纸，电脑上仍需装有能打开该对象的桌面软件。

### 五个操作的完整示例

在当前目录放一份可信的 `drawing.dwg`。下面先新建报告，再追加同一张图，列出两个对象，把第二张的显示宽度限制在 180 磅以内。最后一行会逐字节检查取回的两份图纸是否都与原图一致。再次运行时，请换用新的输出文件名和提取目录。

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

### 字体配置与返回值

`create_docx` 和 `insert_dwg` 返回 `InsertResult`。`font_dir` 在本地目录匹配字体文件，`font_map` 将图纸中的字体名映射到可信的 TTF、OTF 或 TTC 文件。显式映射优先，缺字时依次检查其他本地候选和随包的精简中文字体。请检查 `fonts` 和 `warnings` 中的实际选字及替代记录。替代字体无法保证精确还原 SHX 字宽或覆盖所有语种。[字体配置示例](https://github.com/SuigintouAi/dwg-docx/blob/main/README.zh-CN.md)

`list_drawings` 返回包含 DWG 字节和可用预览的图纸对象列表。`extract_dwgs` 返回输出路径列表。`fit_drawings` 返回 `FitResult`，包含新文档路径和实际调整的索引。[接口速查](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/api.md)

### 交付前检查

- **原图。** 收件人可以取回完整 DWG，预览里看不到的图层和文件属性可能还在。先在副本里清理不便公开的内容，再插入报告。[交付前检查](https://github.com/SuigintouAi/dwg-docx/blob/main/SECURITY.md)

- **标注与版面。** 对照 DWG 检查尺寸和公差。替代字体可能改变预览高度。固定行高时请预留排版空间并复核分页。[版面示例](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/sizing.md)

### 适用范围与异常处理

目前验证了 AC1027 和 AC1032 图纸的模型空间，以及常规 Transitional DOCX 正文段落和表格中的行内 AutoCAD.Drawing 对象。对象从 0 编号。指定插入位置时，目标必须是已经存在的空段落。

目标段落可保留段落属性，含空文本运行或书签时仍会拒绝插入。合并格应选择起始格。枚举因预览损坏而失败时，仍可尝试直接提取。原图完整时可能发出 `PreviewWarning` 并成功恢复。

程序保护已有文件。库内错误按 `DrawingError.code` 判断，文件系统错误保留原类型。提取中断后请先核对已写入的文件，检查异常是否带有 `completed_paths` 和 `failed_index`，再决定如何重试。[错误码与恢复](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/diagnostics.md) · [已知问题](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/known-issues.md)

### 离线安装

把对应平台的 wheel 和全部依赖的 wheel 放进 `wheelhouse` 目录，再在新的虚拟环境里运行以下命令。从源码构建还需要 Rust、Cargo 和本机链接工具。[部署指南](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/writer.md)

- Windows · `dwg_docx-0.2.0-cp312-abi3-win_amd64.whl`
- Linux · `dwg_docx-0.2.0-cp312-abi3-manylinux_2_28_x86_64.whl`

```console
python -m pip install --no-index --find-links ./wheelhouse --only-binary=:all: dwg-docx==0.2.0
python -m pip check
```

### 作者寄语

我从事特种设备检验。以前写检测报告，光是一页页往 Word 里插 CAD 对象，就经常把我搞得焦头烂额。有时候图都画好了，Word 或者 AutoCAD 一报错，直接没保存上。我就琢磨，能不能直接把 DWG 图纸插进去？

试了不少办法，最后有了这个库。希望写报告的人能方便地插图，读报告的人打开就能看图，接手修改的人也能从同一份报告里取回原图。

如果它帮上了忙，欢迎在 [GitHub Issues](https://github.com/SuigintouAi/dwg-docx/issues) 说说你用它解决了什么问题。反馈完全自愿，请不要公开业务文件或个人信息。

—— SuigintouAi

### 许可与致谢

个人和商业项目都可以免费使用，包括闭源产品。无需登记、通知或反馈。分发本库的副本或实质性部分时，请按 [MIT 许可](https://github.com/SuigintouAi/dwg-docx/blob/main/LICENSE) 保留版权和许可声明。随包字体单独采用 SIL OFL 1.1，分发字体时请一并保留 `FONT-LICENSE.txt`。

特别感谢 [ezdwg](https://github.com/monozukuri-ai/ezdwg) 的贡献者，你们的工作让读取 DWG、绘制预览成为可能。感谢 [cfb](https://github.com/mdsteele/rust-cfb) 和 [PyO3](https://github.com/PyO3/pyo3) 让两个平台能用同一个写入器。精简中文字体来自 [Noto CJK](https://github.com/notofonts/noto-cjk)。也感谢 [Matplotlib](https://github.com/matplotlib/matplotlib)、[NumPy](https://github.com/numpy/numpy)、[Pillow](https://github.com/python-pillow/Pillow)、[lxml](https://github.com/lxml/lxml) 和 [olefile](https://github.com/decalage2/olefile) 的贡献者，以及在最初的 Windows 版本中帮了大忙的 [pywin32](https://github.com/mhammond/pywin32)。[依赖与许可](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/dependencies.md)
