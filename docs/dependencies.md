# 依赖来源与授权核对

P11.0 针对 Windows x64、CPython 3.12 核对公开发行文件。表中链接指向固定版本的 PyPI 页面。版本以 [pyproject.toml](../pyproject.toml)、[运行及测试清单](../requirements/baseline.txt) 和 [开发清单](../requirements/dev.txt) 为准。

项目 wheel 只附本库的 Python 模块和发行元数据。依赖由安装工具另行获取。源码包另含文档、示例、构建与验证脚本、使用合成数据的测试。两种产物均不携带第三方 wheel、系统字体、外部图纸或业务报告。

## 七项直接依赖

| 依赖 | 用途 | 固定版本的声明与附带文件 |
|---|---|---|
| [ezdwg 0.24.0](https://pypi.org/project/ezdwg/0.24.0/) | DWG 解码、部分几何及文字绘制 | MIT。使用其 Python API 和二进制扩展，部分内部接口集中在 `render/_adapter.py` |
| [lxml 6.2.1](https://pypi.org/project/lxml/6.2.1/) | 文档 XML | BSD-3-Clause。另读 `LICENSES.txt` 中的例外及二进制组件说明，包括 iconv 的 LGPL-2.1 条款、libxml2、libxslt 和 zlib |
| [olefile 0.47](https://pypi.org/project/olefile/0.47/) | 独立读取复合文件 | 元数据为 BSD，正文含两条再分发条件及原 PIL 代码的许可段落 |
| [pywin32 312](https://pypi.org/project/pywin32/312/) | Windows 内存存储 | 元数据标注 PSF。使用的 COM 和 Win32 模块附 BSD 式条款。发行包还含 adodbapi 的 LGPL-2.1 文本及 MAPI 等组件声明 |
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
| 构建和风格检查 | [setuptools 75.8.2](https://pypi.org/project/setuptools/75.8.2/)、[wheel 0.45.1](https://pypi.org/project/wheel/0.45.1/) 和 [Ruff 0.15.16](https://pypi.org/project/ruff/0.15.16/) 均标注 MIT。构建工具包含各自的第三方许可文件 |

## 核对方法和边界

1. 从 [PyPI JSON API](https://docs.pypi.org/api/json/) 查询每个固定版本，按解释器和平台标签选择未撤回的 wheel。逐文件核对下载地址、长度和 SHA-256，检查 RECORD、METADATA、许可证及随附声明。全部 20 个版本都有可用的公开文件。另在全新环境从 PyPI 直接安装 17 项运行和测试依赖，核对实际下载报告。
2. 安装项目时，运行依赖由项目元数据声明。测试还需额外两项。完整固定环境见 [baseline.txt](../requirements/baseline.txt)。不要把本地重新打包的安装缓存当作上游原始发行物。
3. 预览在用户机器选择可用字体并输出 PNG，不分发系统字体文件。使用自备字体时需确认其许可，参考 [Microsoft 字体使用和再分发说明](https://learn.microsoft.com/en-us/typography/fonts/font-faq)。
4. 本表用于核对当前分发内容。若将来改为捆绑解释器、离线依赖、字体或原生二进制，需要针对实际组件重新审查再分发条件。本次未对上游原生扩展重建完整第三方源代码清单。
5. 本项目采用 [MIT 许可证](../LICENSE)。第三方库、原生组件和字体保留各自的许可及声明。项目发行包不捆绑这些依赖。
