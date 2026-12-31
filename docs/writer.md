# One package for Windows and Linux · Windows 与 Linux 单包安装

[English](#english) · [简体中文](#简体中文)

## English

**0.2.0** · The [five Python operations](api.md) keep their existing call patterns. Pick a wheel for your platform or build from source.

### Choose a build

Use a 64-bit Windows system or Linux x86-64 with glibc 2.28 or newer. Tests covered Windows 11, Windows Server 2022, AlmaLinux 8.10 (glibc 2.28), Debian 12 slim (2.36) and Ubuntu 24.04 (2.39). The first two Linux environments ran in isolated user spaces inside an Ubuntu VM.

Use CPython 3.12 even when the wheel name contains `abi3`. Check that **every dependency** has a matching wheel. Linux targets glibc 2.28 or newer on x86-64. Alpine/musl, ARM, macOS and other Python versions are outside the tested scope. [Compatibility notes](compatibility.md) separate historical desktop checks from offline tests.

### Install offline from wheels

Use a clean CPython 3.12 x64 environment. Put the matching wheel and all its Python dependencies in a local wheelhouse. Use only the intended version there. The directory can hold wheels for both platforms. pip selects the compatible one.

Create and activate a fresh environment in the folder containing `wheelhouse`. Pick the commands for your platform.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux**

```sh
python3.12 -m venv .venv
. .venv/bin/activate
```

**On either platform**

```console
python -m pip install --no-index --find-links ./wheelhouse --only-binary=:all: dwg-docx==0.2.0
python -m pip check
python -I -c "from importlib.metadata import version; import dwg_docx; print(version('dwg-docx'), dwg_docx.__file__)"
```

| Platform | Bundled writer |
|---|---|
| Windows x64 · win_amd64 | `dwg_docx/_native.pyd` |
| Linux x86-64 · manylinux_2_28_x86_64 | `dwg_docx/_native.abi3.so` |

Check that the import comes from the new environment. A prebuilt wheel needs no Rust compiler, pywin32, Word or AutoCAD. Desktop editing has separate requirements. If pip cannot find a matching distribution, check the Python version, CPU, wheelhouse and Linux C library. A successful `pip check` does not verify system libraries. On Linux, inspect the failing **trusted** extension with `ldd` if a shared library is missing.

### Check a server deployment

Use a trusted model-space AC1027 or AC1032 file named `drawing.dwg`, a writable temporary directory and fresh output paths. For a second run, change the output names. Run under the same account as the service.

```python
from pathlib import Path
from dwg_docx import create_docx, extract_dwgs

drawing = Path("drawing.dwg")
result = create_docx(drawing, "check.docx")
print(result.fonts, result.warnings)
recovered, = extract_dwgs("check.docx", "check-recovered")
assert recovered.read_bytes() == drawing.read_bytes()
```

Check a dimension at its intended print size. Compare signs, decimals, tolerances and rotated text against the original. A byte-perfect DWG can still have an approximate preview. If the drawing needs a particular face, mount a read-only directory and pass `font_dir` or [map a source name](api.md) with `font_map`. Both options affect only the preview. Neither uploads fonts nor installs them system-wide.

The [bundled fallback](dependencies.md) contains 6,763 GB2312 Han characters and selected additional characters. It loads only when local candidates lack a glyph. Other scripts, uncommon names and SHX appearance may need local fonts. A bad explicit mapping or an uncovered glyph can stop generation. Check the error code and details before retrying.

<a name="font-layout"></a>

### Fonts and report layout

When you create a DOCX or insert another DWG, the renderer measures text using the fonts it finds. A substitute can change the drawing bounds and the initial display height even when the width limit stays the same. Reading, extracting or fitting an existing object preserves its embedded preview.

For example, one drawing generated at 420 pt wide was 362.04 pt high on Windows and 357.42 pt on a headless Linux system. The difference was about 1.63 mm. This example illustrates a layout risk. Other drawings can differ by more.

1. Deploy the same licensed font files on each host. Use `font_map` for explicit choices or `font_dir` for a local folder. The bundled subset covers common Chinese characters and selected symbols. It cannot reproduce every SHX shape or script.
2. Check `result.fonts`, `result.warnings`, `result.width_pt` and `result.height_pt` on the destination host. Compare important labels and symbols with the original drawing.
3. Test fixed-height table rows and page breaks using your template. Set both `max_width_pt` and `max_height_pt` to fit the usable space. Leave room for paragraph spacing. Matching font names alone does not guarantee identical pixels.

### Upgrading

**From 0.1.0.** Install the matching wheel in a fresh environment. All five public functions keep their calling conventions. Both writing functions now accept `font_map`. The library no longer requires pywin32. Retain it if another application needs it. [Preview fonts](../README.en.md#fonts)

**From development builds only**

- Install only `dwg-docx`. Remove the old development extra `[writer]` and the separate `dwg-docx-writer` pin from requirements. Existing installations of that package are ignored. Leave pywin32 in place if other software needs it.
- Unset `DWG_DOCX_WRITER`. The old `auto` and `rust` values still work. The former `windows` mode and unknown values raise `StorageError` with code `writer-unavailable` before rendering. The same error indicates a missing or incompatible native extension. Reinstall the correct wheel. No secondary engine runs after a failure.
- Listing, extraction and fitting never load the writer. The internal module `dwg_docx.storage` has moved out of the installed package. For Windows acceptance only, run `python -I -B scripts/native_storage.py` in a source checkout with the installed library and pywin32 312.

### Building from source

Source installation requires Rust, Cargo, a suitable linker and the dependencies in `writer/Cargo.lock`. The build backend is maturin 1.10.2. Prepare the Cargo cache first for offline builds. Build from a fresh reviewed directory and verify the archives with `scripts/check_distribution.py --require-license`. The Rust project and Python package share a single root `pyproject.toml`.

[Fixed rows and page breaks](sizing.md#layout)

## 简体中文

**0.2.0** · [五个 Python 操作](api.md)沿用原有调用方式。可直接安装对应系统的 wheel，也可以从源码构建。

### 选择构建

实测环境有 Windows 11、Windows Server 2022，以及无桌面的 AlmaLinux 8.10（glibc 2.28）、Debian 12 slim（2.36）和 Ubuntu 24.04（2.39）。前两个 Linux 环境使用 Ubuntu 虚拟机里的隔离用户空间。

即使文件名带 `abi3`，也请使用 CPython 3.12。Linux 目标为 x86-64、glibc 2.28 及以上，所有依赖也要有匹配的 wheel。未覆盖 Alpine/musl、ARM、macOS 和其他 Python 版本。[兼容范围](compatibility.md)区分历史桌面实测和离线验收。

### 用 wheel 离线安装

准备全新的 CPython 3.12 x64 环境。将对应版本的 wheel 和它的 Python 依赖放入同一离线目录，不混放其他版本的主包。两个平台的 wheel 可以共存，pip 会自动选择。

在包含 `wheelhouse` 的目录中，按平台选择一组命令，创建并激活新环境。

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux**

```sh
python3.12 -m venv .venv
. .venv/bin/activate
```

**两个平台接下来都执行**

```console
python -m pip install --no-index --find-links ./wheelhouse --only-binary=:all: dwg-docx==0.2.0
python -m pip check
python -I -c "from importlib.metadata import version; import dwg_docx; print(version('dwg-docx'), dwg_docx.__file__)"
```

| 平台 | 内置写入器 |
|---|---|
| Windows x64 · win_amd64 | `dwg_docx/_native.pyd` |
| Linux x86-64 · manylinux_2_28_x86_64 | `dwg_docx/_native.abi3.so` |

确认导入路径在新环境内。安装预建 wheel 不需要 Rust 编译器、pywin32、Word 或 AutoCAD。交互编辑另有桌面软件要求。pip 找不到匹配版本时，请检查解释器、架构、离线目录和 Linux 的 C 库。即使 `pip check` 通过，系统动态库仍可能缺失。只对可信扩展使用 `ldd` 排查。

### 服务器上先做一次往返

用实际运行服务的账号，准备一张可信的 AC1027 或 AC1032 模型空间图纸 `drawing.dwg`。服务账号应能写临时目录和输出目录。重跑前更换输出路径。

```python
from pathlib import Path
from dwg_docx import create_docx, extract_dwgs

drawing = Path("drawing.dwg")
result = create_docx(drawing, "check.docx")
print(result.fonts, result.warnings)
recovered, = extract_dwgs("check.docx", "check-recovered")
assert recovered.read_bytes() == drawing.read_bytes()
```

按报告的实际显示尺寸核对符号、小数点、上下偏差和旋转文字。原图能完整取回，预览仍可能近似。需要特定字体时，挂载只读目录并通过 `font_dir` 指定，也可用 `font_map` [指定原字体到文件的映射](api.md)。两者只影响预览，不上传字体，也不安装到系统。

[随包的精简黑体](dependencies.md)覆盖 GB2312 的 6,763 个汉字及部分补充字符，本地候选缺字时才加载。其他语种、生僻字、SHX 原貌仍可能需要自备字体。明确映射的文件不可读，或仍缺少必要字形时，生成可能中止。请查看[错误码及详情](diagnostics.md)再重试。

<a name="font-layout-zh"></a>

### 字体与报告版面

新建 DOCX 或插入另一张 DWG 时，渲染器会用实际找到的字体测量文字。替代字体可能改变图幅边界，即使宽度上限一样，初始显示高度也可能变化。枚举、提取或适配已有对象时，会保留文档里已有的预览。

例如，同一张图按 420 磅宽生成，在 Windows 上高 362.04 磅，在无桌面的 Linux 上高 357.42 磅，相差约 1.63 毫米。这只是一次实测，其他图纸的差异可能更大。

1. 在各台机器上部署相同且有权使用的字体文件。用 `font_map` 明确指定字体，或用 `font_dir` 指向本地字体目录。内置精简字体覆盖常用中文和部分符号，无法复现所有 SHX 字形或覆盖所有语言。
2. 在实际部署环境核对 `result.fonts`、`result.warnings`、`result.width_pt` 和 `result.height_pt`。重要标注和符号请对照原图。
3. 用实际模板检查固定行高单元格与分页。按可用空间同时设置 `max_width_pt` 和 `max_height_pt`，给段落间距留出余量。即使字体名称相同，预览像素也可能有差异。

### 迁移

**从 0.1.0 升级**　在新环境中安装对应平台的 wheel。五个公开接口沿用原有调用方式，新建和插入均新增 `font_map`。运行库不再依赖 pywin32，其他应用需要时可保留。[预览字体](../README.zh-CN.md#fonts)

**仅适用于用过开发构建的环境**

- 只安装 `dwg-docx`。请从开发依赖中移除原来的 `[writer]` 和单独的 `dwg-docx-writer` 固定版本。旧配套包即使留在环境中也不会被加载。若其他软件需要 pywin32，可以保留。
- 清除 `DWG_DOCX_WRITER` 设置。原有 `auto` 和 `rust` 仍有效。原生模式 `windows` 和未知值会在渲染前报 `StorageError`，错误码为 `writer-unavailable`。扩展缺失或不兼容也会报此错误，请重新安装匹配的 wheel。写入失败不会切换其他引擎。
- 枚举、提取和适配不加载写入器。原内部模块 `dwg_docx.storage` 已移出安装包。仅当维护者需要核对 Windows 原生存储时，在仓库副本的独立验收环境安装本库和 pywin32 312，运行 `python -I -B scripts/native_storage.py`。

### 从源码构建

源码安装需要 Rust、Cargo、对应的链接工具和 `writer/Cargo.lock` 中的依赖。构建后端为 maturin 1.10.2，离线构建须先准备 Cargo 缓存。请从全新的已核对目录构建并执行发行检查，Rust 和 Python 共用根目录的构建配置。

[固定行高与分页示例](sizing.md#layout)
