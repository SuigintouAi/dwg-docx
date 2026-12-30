# dwg-docx

Embed DWG drawings in DOCX files as native OLE objects with PNG previews, extract the drawings and fit their display size. The Python library runs without Word or AutoCAD.

**Windows x64 · Linux x86-64 · CPython 3.12 · MIT code · OFL 1.1 font · 0.2.0**

只需一份 DWG，就能生成带预览的 DOCX。文档保留原图，提取时无需重新绘制。交互编辑需要能激活嵌入对象的桌面软件。

[中文说明](https://github.com/SuigintouAi/dwg-docx/blob/main/README.zh-CN.md) · [English guide](https://github.com/SuigintouAi/dwg-docx/blob/main/README.en.md) · [API](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/api.md) · [已知限制](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/known-issues.md) · [GitHub Issues](https://github.com/SuigintouAi/dwg-docx/issues)

> **分享前检查原图。** 收件人可从 DOCX 中提取完整 DWG。预览里看不见的图层、姓名和文件属性可能仍在原图中。请先清理图纸副本，确认可对外提供，再嵌入。详见[交付前检查](https://github.com/SuigintouAi/dwg-docx/blob/main/SECURITY.md)。
>
> **Check the DWG before sharing.** Recipients can recover the entire drawing, including layers and metadata invisible in the preview. Remove sensitive content from a copy before embedding it.

## 安装 · Installation

Use a fresh CPython 3.12 environment. Both platforms use the same command.

请在新建的 CPython 3.12 虚拟环境中执行。两个平台的安装命令相同。

```console
python -m pip install dwg-docx==0.2.0 --only-binary=:all:
python -m pip check
```

The wheels include the Rust writer. Word, AutoCAD, pywin32 and a Rust compiler are unnecessary for wheel installation. Linux wheels target x86-64 with glibc 2.28 or newer. Use CPython 3.12 and compatible binary dependencies. Alpine/musl and ARM are untested.

项目 wheel 已内置 Rust 写入器，安装时无需 pywin32 或 Rust 工具链。Linux 目标为 x86-64、glibc 2.28 及以上。请使用 CPython 3.12 和匹配的二进制依赖。Alpine/musl 和 ARM 尚未验证。

- Windows · `dwg_docx-0.2.0-cp312-abi3-win_amd64.whl`
- Linux · `dwg_docx-0.2.0-cp312-abi3-manylinux_2_28_x86_64.whl`

For offline use, put the matching wheel and all dependencies in a local `wheelhouse` folder. Run the following in a fresh environment.

离线时将匹配的 wheel 和完整依赖放在本地 `wheelhouse` 目录，在新的虚拟环境中执行以下命令。

```console
python -m pip install --no-index --find-links ./wheelhouse --only-binary=:all: dwg-docx==0.2.0
python -m pip check
```

## Embed and recover a DWG · 从图纸到文档，再取回原图

Use a trusted `drawing.dwg` in the working directory. Choose new output names and a new extraction folder on every run.

准备一份可信的 `drawing.dwg`，在上面的环境中运行。每个输出文件都要使用新路径。再次运行请更换输出名称及提取目录。

```python
from pathlib import Path
from dwg_docx import create_docx, extract_dwgs, fit_drawings, insert_dwg, list_drawings

source = Path("drawing.dwg")
result = create_docx(source, "first.docx")
print(result.warnings, result.fonts)

# 再追加一张，检查两个对象，并将第二张的显示宽度限制为 180 磅。
added = insert_dwg("first.docx", source, "pair.docx")
print(added.warnings)
for item in list_drawings("pair.docx"):
    print(item.index, item.width_pt, item.height_pt)
fit_drawings("pair.docx", "fitted.docx", index=1, max_width_pt=180)

first, second = extract_dwgs("fitted.docx", "recovered")
assert first.read_bytes() == second.read_bytes() == source.read_bytes()
```

## Scope and limits · 范围与限制

Use model space in AC1027 or AC1032 drawings and ordinary body paragraphs or tables in a DOCX. Review warnings and compare symbols, tolerances and small dimensions with the original. Font substitution can change the initial display height. Use the same licensed font files on each host and check fixed-height table rows and page breaks. Resizing never enlarges an object. Extraction may leave completed files after a later failure.

- 目前验证了 AC1027、AC1032 图纸的模型空间，以及常规 DOCX 正文及表格中的内嵌 AutoCAD.Drawing 对象。对象从 0 编号。指定插入位置时需要已有空段落。
- 预览受字体、标注、填充和图块结构影响。请检查返回的警告，重要尺寸对照原图。尺寸适配只缩小或保持显示框。跨系统新建图纸对象时，字体替代可能改变初始显示高度。建议统一部署有权使用的字体文件，并核对固定行高及分页。
- 输出不覆盖已有文件。库处理失败抛出 `DrawingError` 的子类，可检查 `code`。文件系统错误保留 Python 异常类型。批量提取中途失败时，已写入的文件会保留。

## 作者寄语和许可 · A note from the author

我从事特种设备检验。以前写检测报告，光是一页页往 Word 里插 CAD 对象，就经常把我搞得焦头烂额。有时候图都画好了，Word 或者 AutoCAD 一报错，直接没保存上。我就琢磨，能不能直接把 DWG 图纸插进去？

试了不少办法，最后有了这个库。希望写报告的人能方便地插图，读报告的人打开就能看图，接手修改的人也能从同一份报告里取回原图。

如果它帮上了忙，欢迎在 [GitHub Issues](https://github.com/SuigintouAi/dwg-docx/issues) 说说你用它解决了什么问题。反馈完全自愿，请不要公开业务文件或个人信息。

I work in special equipment inspection. Adding CAD objects to Word page after page used to drive me up the wall, especially when a drawing I'd just finished didn't get saved. I wondered if I could just drop the DWG files straight into the report. After quite a few tries, I put together this library so you can add a drawing, see it when you open the report and get the original back out later.

— SuigintouAi

可免费用于闭源商业产品，无需登记、通知或反馈。请按 [MIT 许可证](https://github.com/SuigintouAi/dwg-docx/blob/main/LICENSE) 在本库的副本或实质性部分中保留版权声明和许可声明。

Commercial use is welcome, including in closed-source products. The code is MIT licensed. Keep the separate FONT-LICENSE.txt (SIL OFL 1.1) with the bundled Chinese fallback. It loads on demand and does not cover all scripts. For server deployments, supply trusted local fonts with `font_dir` when needed.

本库按需使用精简中文兜底字体。随包字体保留 SIL OFL 1.1 许可，分发时请同时保留 FONT-LICENSE.txt。服务器如需原图字体、生僻字或其他语种，建议通过 `font_dir` 或 `font_map` 配置本地字体并核对预览。

In fixed-height tables, leave room for paragraph spacing and check the next row after editing. See the [layout guide](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/sizing.md).

表格固定行高时，请给段落预留空间，编辑后检查下一行文字和分页。详见[版面示例](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/sizing.md)。

## 致谢 · Acknowledgements

感谢 [Noto CJK](https://github.com/notofonts/noto-cjk) 的贡献者。精简中文兜底字体取自该项目，分发时请保留 FONT-LICENSE.txt。

特别感谢 [ezdwg](https://github.com/monozukuri-ai/ezdwg) 的贡献者为 DWG 读取和预览提供支持。也感谢 [Matplotlib](https://github.com/matplotlib/matplotlib)、[NumPy](https://github.com/numpy/numpy)、[Pillow](https://github.com/python-pillow/Pillow)、[lxml](https://github.com/lxml/lxml)、[olefile](https://github.com/decalage2/olefile) 和 [pywin32](https://github.com/mhammond/pywin32) 的贡献者。[依赖与许可](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/dependencies.md)

感谢 [cfb](https://github.com/mdsteele/rust-cfb) 和 [PyO3](https://github.com/PyO3/pyo3) 让我们可以在两个系统上使用同一个写入器。
