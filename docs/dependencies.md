# Dependencies and licenses · 依赖来源与授权核对

## English overview

The current runtime and bundled font are described below. The Python library is MIT licensed. Keep the separate [font license](../FONT-LICENSE.txt) and [Rust dependency notices](../writer/THIRD_PARTY.txt) with the files they cover. The historical Windows review and its tool versions are documented separately in Chinese. pywin32 is no longer a runtime dependency.

### Distribution scope · 分发范围

Use [pyproject.toml](../pyproject.toml) for the current Python requirements. The extension uses cfb and PyO3. Rust, Cargo, a linker and maturin are build tools. The independent Windows comparison tool is the only remaining use of pywin32. Check bundled notices and the actual wheels when redistributing offline dependencies.

以 [pyproject.toml](../pyproject.toml) 为当前运行依赖依据。Rust、Cargo、链接工具与 maturin 属于构建工具。Windows 原生对照工具单独使用 pywin32。分发离线依赖时需另行核对实际文件与第三方声明。

## 随包字体 · Bundled font

`DwgDocxFallbackSC-Regular.otf` 是 [Noto Sans CJK SC Regular 2.004](https://github.com/notofonts/noto-cjk) 的改名子集，原始文件为 Sans2.004 标签下的 `Sans/OTF/SimplifiedChinese/NotoSansCJKsc-Regular.otf`。本项目代码使用 MIT，随包字体按 [SIL OFL 1.1](../FONT-LICENSE.txt) 分发。0.2.0 发行元数据同时声明两者。用户提供的字体不会随包分发。

The code remains under MIT. The modified font retains the SIL OFL 1.1 license. The wheel and source archive include its notice. To reproduce the renamed subset offline with CPython 3.12 and fontTools 4.69.1, supply the upstream OTF from tag `Sans2.004`. The [subset script](../scripts/subset_font.py) checks the input hash and the output character set. Normal installation needs no font generation.

```text
python scripts/subset_font.py NotoSansCJKsc-Regular.otf src/dwg_docx/render/DwgDocxFallbackSC-Regular.otf
```

## Runtime dependencies · 0.2.0 的运行依赖

Windows and Linux share six direct Python dependencies. olefile reads compound files, lxml handles XML, and ezdwg, Matplotlib, NumPy and Pillow handle decoding, drawing and image checks. The native writer uses cfb and PyO3. Its [third-party notices](../writer/THIRD_PARTY.txt) accompany the MIT code and separate font notice. The Python dependencies are installed separately. If you redistribute a wheelhouse, review the licenses and native components of those particular wheels as well.

运行依赖由安装工具另行安装。如果要一起分发离线依赖目录，请另查其中每个实际 wheel 的授权和二进制组件。下方首发清单与 0.2.0 的差异以当前构建配置和锁文件为准。

两端共用六项 Python 直接依赖。[内置写入器](writer.md)使用 cfb 0.17.0 和 PyO3 0.27.2，由 maturin 1.10.2 构建。Rust 版本锁和随包通知见 [Cargo.lock](../writer/Cargo.lock) 及 [THIRD_PARTY.txt](../writer/THIRD_PARTY.txt)。wheel 包括 Python 库、本平台扩展、许可证和发行元数据。源码包另含 Rust 源码、文档、示例与合成测试。均不附带其他 Python wheel、系统字体或业务资料。

已发布的 0.1.0 仍依赖 pywin32。0.2.0 仅在 Windows 独立原生对照工具中使用 [pywin32 312](https://pypi.org/project/pywin32/312/)，该工具不随包安装。

## 六项直接依赖

| 依赖 | 用途 | 固定版本的声明与附带文件 |
|---|---|---|
| [ezdwg 0.24.0](https://pypi.org/project/ezdwg/0.24.0/) | DWG 解码、部分几何及文字绘制 | MIT。使用其 Python API 和二进制扩展，部分内部接口集中在 `render/_adapter.py` |
| [lxml 6.2.1](https://pypi.org/project/lxml/6.2.1/) | 文档 XML | BSD-3-Clause。另读 `LICENSES.txt` 中的例外及二进制组件说明，包括 iconv 的 LGPL-2.1 条款、libxml2、libxslt 和 zlib |
| [olefile 0.47](https://pypi.org/project/olefile/0.47/) | 独立读取复合文件 | 元数据为 BSD，正文含两条再分发条件及原 PIL 代码的许可段落 |
| [NumPy 2.5.5](https://pypi.org/project/numpy/2.5.5/) | 数值与几何计算 | 元数据列 BSD-3-Clause、0BSD、MIT、Zlib、CC0-1.0。此 wheel 另列 OpenBLAS、LAPACK 和带 GCC 运行库例外的 GPL-3.0-or-later |
| [Matplotlib 3.11.2](https://pypi.org/project/matplotlib/3.11.2/) | 无界面预览 | Matplotlib 自身许可及字体、FreeType、Qhull 等声明，详见[上游许可](https://matplotlib.org/stable/project/license.html) |
| [Pillow 13.0.0](https://pypi.org/project/pillow/13.0.0/) | PNG 校验 | MIT-CMU。其 `LICENSE` 还包含字体、压缩及图像编解码相关的组件条款 |

## 传递依赖与工具

| 范围 | 版本及声明 |
|---|---|
| Matplotlib 依赖 | [contourpy 1.4.0](https://pypi.org/project/contourpy/1.4.0/)、[cycler 0.12.1](https://pypi.org/project/cycler/0.12.1/) 和 [kiwisolver 1.5.1](https://pypi.org/project/kiwisolver/1.5.1/) 均为三条款 BSD 或相应修改版 |
| 字体、解析 | [fonttools 4.69.1](https://pypi.org/project/fonttools/4.69.1/) 为 MIT，另有 `LICENSE.external`。[pyparsing 3.3.4](https://pypi.org/project/pyparsing/3.3.4/) 为 MIT。[packaging 26.4](https://pypi.org/project/packaging/26.4/) 为 Apache-2.0 或 BSD-2-Clause |
| 日期和时区 | [python-dateutil 4.0.0](https://pypi.org/project/python-dateutil/4.0.0/) 元数据列 BSD-3-Clause，许可正文按贡献时间及重新授权情况另列 Apache-2.0。[tzdata 2026.6](https://pypi.org/project/tzdata/2026.6/) 为 Apache-2.0 |
| 合成测试 | [python-docx 1.2.0](https://pypi.org/project/python-docx/1.2.0/) 为 MIT，[typing-extensions 4.16.0](https://pypi.org/project/typing-extensions/4.16.0/) 为 PSF-2.0 |
| 构建和风格检查 | maturin 1.10.2、Ruff 0.15.16。Rust 编译器和链接器仅在从源码构建时使用 |

## 首发 0.1.0 的核对方法和边界

P11.0 针对 Windows x64、CPython 3.12 核对公开发行文件。表中链接指向固定版本的 PyPI 页面。版本以 [pyproject.toml](../pyproject.toml)、[运行及测试清单](../requirements/baseline.txt) 和 [开发清单](../requirements/dev.txt) 为准。

1. 从 [PyPI JSON API](https://docs.pypi.org/api/json/) 查询每个固定版本，按解释器和平台标签选择未撤回的 wheel。逐文件核对下载地址、长度和 SHA-256，检查 RECORD、METADATA、许可证及随附声明。全部 20 个版本都有可用的公开文件。另在全新环境从 PyPI 直接安装 17 项运行和测试依赖，核对实际下载报告。
2. 安装项目时，运行依赖由项目元数据声明。测试还需额外两项。完整固定环境见 [baseline.txt](../requirements/baseline.txt)。不要把本地重新打包的安装缓存当作上游原始发行物。
3. 预览在用户机器选择可用字体并输出 PNG，不分发系统字体文件。使用自备字体时需确认其许可，参考 [Microsoft 字体使用和再分发说明](https://learn.microsoft.com/en-us/typography/fonts/font-faq)。
4. 本表用于核对当前分发内容。若将来改为捆绑解释器、离线依赖、字体或原生二进制，需要针对实际组件重新审查再分发条件。本次未对上游原生扩展重建完整第三方源代码清单。
5. 本项目采用 [MIT 许可证](../LICENSE)。第三方库、原生组件和字体保留各自的许可及声明。0.1.0 未附带这些依赖。
