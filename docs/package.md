# dwg-docx

**Windows x64 · Linux x86-64 · CPython 3.12 · 0.2.0**

[English guide](https://github.com/SuigintouAi/dwg-docx/blob/main/README.en.md) · [中文使用指南](https://github.com/SuigintouAi/dwg-docx/blob/main/README.zh-CN.md) · [GitHub](https://github.com/SuigintouAi/dwg-docx)

把 DWG 插进报告，打开就能看图，需要修改时还能取回原图。**本页下半部分有完整的中文说明和示例。**

## English

Put a DWG in a DOCX report as an embedded AutoCAD object. Readers see a PNG preview. When someone needs to edit the drawing, they can extract the original DWG from the same file.

### Install

Use a fresh 64-bit CPython 3.12 environment. On Linux you need x86-64 and glibc 2.28 or newer. Alpine Linux with musl and ARM systems are untested.

```console
python -m pip install dwg-docx==0.2.0 --only-binary=:all:
python -m pip check
```

The wheels include the Rust writer. You can generate reports on a headless server without Word, AutoCAD, pywin32 or a compiler. Double-click editing in a report requires desktop software that can activate the object.

### Put a drawing in a report and get it back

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

### Before you send the report

- **Review the actual DWG.** Recipients get the entire drawing, including layers and file properties invisible in the preview. Clean a copy before embedding it. [Sharing checklist](https://github.com/SuigintouAi/dwg-docx/blob/main/SECURITY.md)
- **Check the preview.** Compare dimensions, tolerances and symbols with the original. Set `font_map` for a named font or `font_dir` for a folder of licensed local fonts. The small Chinese fallback loads on demand. It cannot cover every writing system or reproduce every SHX font. [Preview limits](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/rendering.md)
- **Check the layout.** Substituted fonts can change the initial height. Leave room for paragraph spacing in fixed-height rows and check the next row and page after editing. `fit_drawings` can shrink a display box or leave it unchanged. [Layout examples](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/sizing.md)

### Supported inputs and errors

Use model space in AC1027 or AC1032 drawings. The library handles inline AutoCAD.Drawing objects in ordinary body paragraphs and tables in Transitional DOCX files. Indexes start at zero. A specific insertion target must be an existing empty paragraph.

Existing outputs are never overwritten. For library errors, inspect `DrawingError.code`. File system errors retain their Python exception types. If extraction fails partway through, completed files remain in place. [API reference](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/api.md) · [Known issues](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/known-issues.md)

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

一份报告里，读报告的人可以直接看图，接手修改的人也能把 DWG 原图取出来。库会把图纸作为 AutoCAD OLE 对象嵌入 DOCX，同时生成一张 PNG 预览。

### 安装

请使用新的 64 位 CPython 3.12 虚拟环境。支持 Windows x64 和 Linux x86-64，Linux 需要 glibc 2.28 或更高版本。暂未验证使用 musl 的 Alpine Linux 和 ARM 设备。

```console
python -m pip install dwg-docx==0.2.0 --only-binary=:all:
python -m pip check
```

wheel 已内置 Rust 写入器。生成报告无需安装 Word、AutoCAD、pywin32 或编译器，没有桌面的服务器也能用。要在报告里双击编辑图纸，电脑上仍需装有能打开该对象的桌面软件。

### 试着插一张图，再把原图取回来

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

### 交报告前，建议看这三处

- **看原图。** 收件人可以取回完整 DWG，预览里看不到的图层和文件属性可能还在。先在副本里清理不便公开的内容，再插入报告。[交付前检查](https://github.com/SuigintouAi/dwg-docx/blob/main/SECURITY.md)
- **看标注。** 留意返回的警告，对照原图检查尺寸、公差和符号。可以用 `font_map` 指定某种字体用哪个文件，或用 `font_dir` 指向有权使用的本地字体目录。随包的精简中文字体只在需要时加载，无法覆盖全部语种或还原所有 SHX 字形。[预览范围](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/rendering.md)
- **看下一行和下一页。** 替代字体可能改变图纸最初的显示高度。表格用了固定行高时，别忘了给段落留些空间。`fit_drawings` 只会缩小或保持图框，编辑后还要检查有没有压住下一行、挤到下一页。[版面示例](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/sizing.md)

### 哪些文件适用，遇到错误怎么办

目前验证了 AC1027 和 AC1032 图纸的模型空间，以及常规 Transitional DOCX 正文段落和表格中的行内 AutoCAD.Drawing 对象。对象从 0 编号。指定插入位置时，目标必须是已经存在的空段落。

所有输出均使用新路径，程序不会覆盖已有文件。遇到库抛出的异常，可查看 `DrawingError.code`。文件系统错误保留 Python 原有的异常类型。批量提取中途失败时，已经写好的文件会保留。[接口速查](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/api.md) · [已知问题](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/known-issues.md)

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
