# dwg-docx

[简体中文](README.zh-CN.md) · [作者寄语](#作者寄语) · [English guide](README.en.md) · [API](docs/api.md) · [File guide / 文件索引](docs/files.md) · [Downloads](https://github.com/SuigintouAi/dwg-docx/releases/tag/v0.1.0)

**Embed a DWG in a DOCX report and get the original drawing back.** Readers see a PNG preview. The next person editing the drawing can extract the DWG from the same file.

**Windows x64** · **CPython 3.12** · [MIT](LICENSE) · [v0.1.0](https://github.com/SuigintouAi/dwg-docx/releases/tag/v0.1.0)

All five Python operations work without Word or AutoCAD. Double-click editing requires a desktop application that can activate the embedded AutoCAD object.

## Install

Download `dwg_docx-0.1.0-py3-none-any.whl` from [GitHub Releases](https://github.com/SuigintouAi/dwg-docx/releases/tag/v0.1.0). In PowerShell, use a 64-bit Python 3.12 installation. The wheel contains the library and pip retrieves its dependencies.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .\dwg_docx-0.1.0-py3-none-any.whl
.\.venv\Scripts\python.exe -m pip check
```

## Try a round trip

Put a trusted `drawing.dwg` in the current folder. Save the snippet as `demo.py` and run `.\.venv\Scripts\python.exe demo.py`. Use fresh output names each time.

```python
from pathlib import Path
from dwg_docx import create_docx, extract_dwgs

source = Path("drawing.dwg")
report = create_docx(source, "report.docx")
print(report.warnings)

[recovered] = extract_dwgs(report.output, "recovered")
assert recovered.read_bytes() == source.read_bytes()
```

The new A4 report contains the preview and the complete drawing. The example checks that `recovered/drawing-001.dwg` is byte-for-byte identical to the input.

> **Before sharing a report**, check the entire DWG, including hidden layers, title blocks and metadata. Recipients can recover details missing from the preview. [Sharing checklist](SECURITY.md)

### No drawing handy?

Download `dwg_docx-0.1.0.tar.gz` from the [same release](https://github.com/SuigintouAi/dwg-docx/releases/tag/v0.1.0). The [source walkthrough](README.en.md#run-the-example) uses [make_sample.py](examples/make_sample.py) to generate a four-hole plate. This is the PNG stored in the resulting DOCX.

<img src="docs/four-holes.png" width="440" alt="DOCX preview of a rectangular plate with a hole near each corner">

## Choose an operation

| I want to… | Function | Result |
| --- | --- | --- |
| Start a report with one drawing | [`create_docx`](docs/api.md#create_docx) | New A4 DOCX and preview diagnostics |
| Add a drawing to an existing report or table | [`insert_dwg`](docs/api.md#insert_dwg) | New DOCX, original left intact |
| Inspect the drawings without writing files | [`list_drawings`](docs/api.md#list_drawings) | Drawing bytes, sizes and available previews |
| Recover the DWGs from a report | [`extract_dwgs`](docs/api.md#extract_dwgs) | Paths in document order |
| Shrink the display box after editing | [`fit_drawings`](docs/api.md#fit_drawings) | New DOCX and changed indexes |

**Scope.** Model space in AC1027 and AC1032 drawings, and embedded objects in the main body and tables of conventional Transitional DOCX files. Check warnings and compare important dimensions with the DWG. Text, hatches and annotations can differ from a CAD display. [Compatibility](docs/compatibility.md) · [Known limitations](docs/known-issues.md)

## Working on the project

- [File guide](docs/files.md) explains every public file, from the API to the rendering worker and tests.
- [Contributing](CONTRIBUTING.md) covers setup and tests. [GitHub Issues](https://github.com/SuigintouAi/dwg-docx/issues) accepts bug reports, suggestions and voluntary usage feedback. Keep real reports, drawings and personal details private.
- [Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md) · [Security](SECURITY.md)

## License and credits

Free for personal and commercial use under the [MIT License](LICENSE), including closed-source products. Retain the copyright and permission notices in copies or substantial portions of the software. No registration or feedback is required.

Special thanks to the [ezdwg](https://github.com/monozukuri-ai/ezdwg) contributors. Your work makes it possible for dwg-docx to read DWG entities and draw previews.

Thank you also to everyone who contributes to [Matplotlib](https://github.com/matplotlib/matplotlib), [NumPy](https://github.com/numpy/numpy), [Pillow](https://github.com/python-pillow/Pillow), [lxml](https://github.com/lxml/lxml), [olefile](https://github.com/decalage2/olefile) and [pywin32](https://github.com/mhammond/pywin32). I couldn't have built this little tool without the work you've shared.

## 作者寄语

[Read the author's note in English](README.en.md#a-note-from-the-author)

我是一个从事特种设备检验的工程技术人员。平时写检测报告，光是一页一页地往 Word 里插 CAD 对象，就经常把我搞得焦头烂额。有时候图都画好了，结果 Word 或者 AutoCAD 一报错，直接没保存上。

然后我就在想，要不先把图纸全部画完，再一张张插进去？结果还是会碰到各种各样的保存错误。

所以我就琢磨，能不能直接把 DWG 图纸插进去，不用再跟 Word 和 AutoCAD 的兼容性打架了？

我希望用一份文档就能办到三件事。出具报告的人能方便地插入 DWG 对象，读报告的人打开就能看到图，接手修改的人也能从同一份报告里取回原图。

为了让这件事变得简单，我算是试过不少办法了。最后，我把用得上的部分整理成了这个库，希望能让你少走些弯路。

如果它帮上了忙，我很想知道你用它解决了什么问题。欢迎在 [GitHub Issues](https://github.com/SuigintouAi/dwg-docx/issues) 选择「使用反馈」。哪怕只写一句“我用它把旧报告里的图纸取回来了”，我也会很高兴。

反馈完全自愿，商业使用也无需登记或告知。是否反馈都不影响 MIT 许可赋予你的任何权利。留言是公开的，请省略个人、单位和客户信息，不要上传业务文件。

—— SuigintouAi
