# dwg-docx

[English guide](README.en.md) · [简体中文](README.zh-CN.md) · [API](docs/api.md) · [PyPI](https://pypi.org/project/dwg-docx/) · [GitHub Release](https://github.com/SuigintouAi/dwg-docx/releases/tag/v0.2.0)

**dwg-docx 0.2.0** · CPython 3.12 (64-bit) · Windows x64 · Linux x86-64 (glibc 2.28+)

**Python library for DWG drawings in DOCX reports.** Embed a DWG in a DOCX file as an AutoCAD OLE object with a PNG preview. List or extract the embedded drawings and resize their display boxes without installing Word or AutoCAD. In-place editing requires compatible desktop software.

将 DWG 作为 AutoCAD OLE 对象嵌入 DOCX，自动生成 PNG 预览。支持枚举、提取内嵌图纸和调整显示尺寸。五个接口均无需安装 Word 或 AutoCAD。在文档内双击编辑对象需要兼容的桌面软件。 [中文安装与示例](README.zh-CN.md) · [字体配置](README.zh-CN.md#fonts) · [作者寄语](#作者寄语)

**Changes since 0.1.0** · Headless Linux support, a bundled OLE writer on both platforms, local font mapping and stricter dimension checks. [Upgrade guide](docs/writer.md#upgrading) · [Release notes](CHANGELOG.md#release-020)

**0.2.0 主要变化**　新增无桌面 Linux 支持，两端内置同一套 OLE 写入器。支持本地字体映射，加强尺寸标注读数核验。[升级指南](docs/writer.md#迁移) · [变更记录](CHANGELOG.md#zh-020)

[Browse the repository by task](docs/files.md) · [按用途查找源码、示例和测试](docs/files.md)

<details>
<summary><strong>What does each file do? · 根目录文件和文件夹说明</strong></summary>

| Path | Purpose | 用途 |
| --- | --- | --- |
| [`README.md`](README.md) | Install the package and try a round trip | 安装并验证原图能否取回 |
| [`README.zh-CN.md`](README.zh-CN.md) | Chinese guide with paragraphs, tables and error handling | 中文指南，含定位插入和异常处理 |
| [`README.en.md`](README.en.md) | Run all five operations on a sample drawing | 用自制样图练习五个操作 |
| `examples/` | [Generate a drawing](examples/make_sample.py) and try the command-line examples | 生成样图，运行示例 |
| `docs/` | [API reference](docs/api.md), compatibility and diagnostics | 查接口、兼容范围和错误原因 |
| `src/` | [Library entry point](src/dwg_docx/__init__.py), DOCX editing and drawing previews | 运行库入口、文档操作与预览 |
| `writer/` | [Bundled Rust writer](docs/writer.md) | 内置的 Rust 写入器 |
| `tests/` | [Round-trip tests](tests/integration/test_roundtrip.py) and checks for invalid inputs | 验证原图一致性和异常输入处理 |
| `scripts/` | [Environment setup](scripts/setup.ps1), verification and package checks | 配置开发环境、快检与发行检查 |
| `requirements/` | [Pinned versions](requirements/baseline.txt) for repeatable tests | 复现实测环境所用的依赖版本 |
| [`pyproject.toml`](pyproject.toml) | Python version, dependencies and build settings | Python 版本、运行依赖与构建设置 |
| [`MANIFEST.in`](MANIFEST.in) | Files that go into a source distribution | 源码发行包文件清单 |
| [`CHANGELOG.md`](CHANGELOG.md) | Changes by release | 版本变化 |
| [`ROADMAP.md`](ROADMAP.md) | Planned work and validation goals | 开发计划与验证目标 |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Report a bug or propose a change | 反馈问题与提交改动 |
| [`SECURITY.md`](SECURITY.md) | Check what a recipient can recover | 交付前检查图纸中可被取回的信息 |
| [`LICENSE`](LICENSE) | MIT terms for the code | 代码采用 MIT 许可 |
| [`FONT-LICENSE.txt`](FONT-LICENSE.txt) | OFL 1.1 notice for the Chinese fallback | 精简中文字体的版权与许可 |
| `.github/` | Issue templates and manual publishing | 问题模板与手动发布流程 |
| `.gitattributes` | Line endings and binary file handling | 统一文本换行和二进制文件处理 |
| `.gitignore` | Files Git should leave out of commits | 忽略本地环境和生成文件 |

[All files, grouped by task · 逐个文件查看用途与源码](docs/files.md)

</details>

## Install

Use a fresh 64-bit CPython 3.12 environment. The wheels include the Rust writer. No compiler or pywin32 is needed. [Why do the GitHub and PyPI checksums differ?](CHANGELOG.md#packages-020)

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

For offline use, collect the [matching wheel and its dependencies](docs/writer.md). Building from source requires Rust, Cargo and a native linker.

## Try a round trip

Put a trusted `drawing.dwg` in the current folder. Save the snippet as `demo.py` and run `.\.venv\Scripts\python.exe demo.py` on Windows or `.venv/bin/python demo.py` on Linux. Use fresh output names each time.

```python
from pathlib import Path
from dwg_docx import create_docx, extract_dwgs

source = Path("drawing.dwg")
report = create_docx(source, "report.docx")
print(report.fonts, report.warnings)

[recovered] = extract_dwgs(report.output, "recovered")
assert recovered.read_bytes() == source.read_bytes()
```

The new A4 report contains the preview and the complete drawing. The example checks that `recovered/drawing-001.dwg` is byte-for-byte identical to the input.

> **Before sharing a report**, check the entire DWG, including hidden layers, title blocks and metadata. Recipients can recover details missing from the preview. [Sharing checklist](SECURITY.md)

<a name="no-drawing-handy"></a>

### Generate a sample DWG

With the wheel installed, run this from the [source distribution](https://github.com/SuigintouAi/dwg-docx/releases/tag/v0.2.0) root using the same interpreter. The script creates a four-hole plate for the example above. Skip this step if `drawing.dwg` already exists.

```console
python examples/make_sample.py drawing.dwg
```

<img src="docs/four-holes.png" width="440" alt="DOCX preview of a rectangular plate with a hole near each corner">

## Choose an operation

| I want to… | Function | Result |
| --- | --- | --- |
| Start a report with one drawing | [`create_docx`](docs/api.md#create_docx) | New A4 DOCX and preview diagnostics |
| Add a drawing to an existing report or table | [`insert_dwg`](docs/api.md#insert_dwg) | New DOCX, original left intact |
| Inspect the drawings without writing files | [`list_drawings`](docs/api.md#list_drawings) | Drawing bytes, sizes and available previews |
| Recover the DWGs from a report | [`extract_dwgs`](docs/api.md#extract_dwgs) | Paths in document order |
| Shrink the display box after editing | [`fit_drawings`](docs/api.md#fit_drawings) | New DOCX and changed indexes |

### Preview fonts and size

`create_docx` and `insert_dwg` accept `font_dir` for local filename matching and `font_map` for explicit replacements. Check `result.fonts` and `result.warnings`. Substitution can change text width and preview height. [Configure fonts](README.en.md#fonts) · [Result fields](docs/api.md#results) · [Errors and recovery](docs/diagnostics.md) · [Fixed rows](docs/sizing.md#layout)

**Scope.** Model space in AC1027 and AC1032 drawings, and embedded objects in the main body and tables of conventional Transitional DOCX files. Check warnings and compare important dimensions with the DWG. Text, hatches and annotations can differ from a CAD display. [Compatibility](docs/compatibility.md) · [Known limitations](docs/known-issues.md)

## Working on the project

- [File guide](docs/files.md) explains every public file, from the API to the rendering worker and tests.
- [Contributing](CONTRIBUTING.md) covers setup and tests. [GitHub Issues](https://github.com/SuigintouAi/dwg-docx/issues) accepts bug reports, suggestions and voluntary usage feedback. Keep real reports, drawings and personal details private.
- [Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md) · [Security](SECURITY.md)

## License and credits

Free for personal and commercial use under the [MIT License](LICENSE), including closed-source products. Retain the copyright and permission notices in copies or substantial portions of the software. No registration or feedback is required.

Thanks to the [Noto CJK](https://github.com/notofonts/noto-cjk) project for the fallback font. Keep FONT-LICENSE.txt with the subset.

Special thanks to the [ezdwg](https://github.com/monozukuri-ai/ezdwg) contributors. Your work makes it possible for dwg-docx to read DWG entities and draw previews.

Thank you also to everyone who contributes to [Matplotlib](https://github.com/matplotlib/matplotlib), [NumPy](https://github.com/numpy/numpy), [Pillow](https://github.com/python-pillow/Pillow), [lxml](https://github.com/lxml/lxml), [olefile](https://github.com/decalage2/olefile) and [pywin32](https://github.com/mhammond/pywin32), which powered the original Windows writer. I couldn't have built this little tool without the work you've shared.

Thanks to [cfb](https://github.com/mdsteele/rust-cfb) and [PyO3](https://github.com/PyO3/pyo3) for making the cross-platform writer possible.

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
