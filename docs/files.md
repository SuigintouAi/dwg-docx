# File guide · 公开文件索引

[Home](../README.md) · [中文指南](../README.zh-CN.md) · [API](api.md) · [Architecture · 运行流程](architecture.md)

GitHub shows the latest commit for each path. Use this index for file descriptions and the links below for common tasks.

GitHub 文件列表显示各路径最近一次提交的标题。下方索引按用途说明每个文件，常用操作可从以下入口查看。

[Fonts / 字体](api.md#fonts) · [Template positions / 模板定位](api.md#positions) · [Recovery / 提取恢复](api.md#extract_dwgs) · [Errors / 排错](diagnostics.md) · [Size / 尺寸](sizing.md#layout)

## Where to start · 先看哪里

| Task · 任务 | Reading order · 建议阅读顺序 |
| --- | --- |
| Try the library · 首次使用 | `examples/make_sample.py` → `examples/create_docx.py` → `examples/extract_dwg.py` |
| Place a drawing · 指定插入位置 | `models.py` → `insert.py` → `test_boundaries.py` |
| Investigate a preview · 排查预览异常 | `diagnostics.md` → `rendering.md` → `render/_validation.py` |
| Recover a drawing · 找回原图 | `extract.py` → `test_roundtrip.py` |
| Fit an edited drawing · 编辑后调整尺寸 | `sizing.md` → `sizing.py` → `test_reliability.py` |

Each row below links to a public file. The wheel installs the library under `dwg_docx`. The source distribution also contains the examples, documentation, scripts and tests. The final section lists files that only ship in the Git repository.

下表每行对应一个公开文件。安装 wheel 后可在 `dwg_docx` 中找到运行代码。源码发行包还包含示例、说明、脚本与测试。末节是仅在 Git 仓库出现的文件。索引对应当前主分支，已发布的旧版本可能少几份文档。

## Project · 项目入口

| File | Purpose | 作用 |
| --- | --- | --- |
| [`README.md`](../README.md) | English quick start, round-trip example and author’s note | 英文首页、往返示例和作者寄语 |
| [`README.zh-CN.md`](../README.zh-CN.md) | Chinese usage guide with insertion and recovery examples | 中文指南，含定位插入和提取失败处理 |
| [`README.en.md`](../README.en.md) | English walkthrough of all five operations | 从自制图纸到提取、适配的英文教程 |
| [`LICENSE`](../LICENSE) | MIT copyright and permission notice | MIT 版权与许可原文 |
| [`FONT-LICENSE.txt`](../FONT-LICENSE.txt) | Copyright and OFL 1.1 for the bundled font | 随包字体的版权和许可 |
| [`CHANGELOG.md`](../CHANGELOG.md) | Release history and changes awaiting release | 发行记录与尚未发布的变化 |
| [`ROADMAP.md`](../ROADMAP.md) | Development milestones and remaining validation | 开发阶段和待验证事项 |
| [`CONTRIBUTING.md`](../CONTRIBUTING.md) | How to report a problem and test a change | 报告问题、准备复现材料及验证改动 |
| [`SECURITY.md`](../SECURITY.md) | What a recipient can extract and how to report concerns | 交付范围检查与安全问题反馈 |
| [`pyproject.toml`](../pyproject.toml) | Package metadata, Python requirement, dependencies and lint rules | 包名、版本、Python 要求、依赖与代码检查配置 |
| [`MANIFEST.in`](../MANIFEST.in) | Exact files allowed in source builds | 源码发行包逐项清单 |
| [`requirements/baseline.txt`](../requirements/baseline.txt) | Pinned runtime and test dependencies | 复验运行与测试所用的固定版本 |
| [`requirements/dev.txt`](../requirements/dev.txt) | Baseline plus build and lint tools | 在基线之上加入构建工具和 Ruff |

## Guides · 技术说明

| File | Purpose | 作用 |
| --- | --- | --- |
| [`docs/files.md`](../docs/files.md) | This guide to the public files | 当前这份文件索引 |
| [`docs/api.md`](../docs/api.md) | Call signatures, working examples, results and failures | 五个接口的参数、示例、返回值及异常 |
| [`docs/package.md`](../docs/package.md) | Long description used for package builds | 构建时写入发行包的 PyPI 介绍 |
| [`docs/compatibility.md`](../docs/compatibility.md) | Tested platforms, file formats and editor behavior | 已验证的系统、文件格式及桌面编辑范围 |
| [`docs/known-issues.md`](../docs/known-issues.md) | Preview limitations and cases that need review | 预览偏差、拒绝条件和人工复核事项 |
| [`docs/diagnostics.md`](../docs/diagnostics.md) | Error codes and recovery suggestions | 各错误码的含义与处理办法 |
| [`docs/architecture.md`](../docs/architecture.md) | How a DWG moves through preview, storage and document writing | 从 DWG 到预览、嵌入、复核和输出的流程 |
| [`docs/ole-format.md`](../docs/ole-format.md) | How a shape, preview and OLE storage are connected | 正文形状、预览关系与内嵌存储的对应方式 |
| [`docs/rendering.md`](../docs/rendering.md) | Rendering process, font lookup and warnings | 渲染进程、字体选择及警告 |
| [`docs/sizing.md`](../docs/sizing.md) | Display units, scaling and behavior after editing | 显示框单位、缩放及编辑后适配 |
| [`docs/writer.md`](../docs/writer.md) | Bundled writer, local installation and migration | 内置写入器、本地安装和迁移 |
| [`docs/four-holes.png`](../docs/four-holes.png) | The actual PNG extracted from the example DOCX | 从自制四孔板示例文档中取出的实际预览 |
| [`docs/decisions.md`](../docs/decisions.md) | Design choices and compatibility tradeoffs | 设计决策及兼容性取舍 |
| [`docs/experiments.md`](../docs/experiments.md) | Historical observations and limits of the evidence | 历史实验及其能说明的范围 |
| [`docs/dependencies.md`](../docs/dependencies.md) | Upstream sources, pinned versions and license notes | 上游来源、固定版本及许可说明 |

## Examples and tools · 示例与开发工具

| File | Purpose | 作用 |
| --- | --- | --- |
| [`examples/make_sample.py`](../examples/make_sample.py) | Generate a four-hole plate DWG for local trials | 生成供试用的四孔板 DWG |
| [`examples/create_docx.py`](../examples/create_docx.py) | Create an A4 report from one DWG | 从一张 DWG 新建报告 |
| [`examples/insert_dwg.py`](../examples/insert_dwg.py) | Append a DWG to an existing report | 向已有报告追加一张图 |
| [`examples/extract_dwg.py`](../examples/extract_dwg.py) | Recover embedded DWGs into a directory | 将内嵌图纸提取到指定目录 |
| [`examples/review_dimensions.py`](../examples/review_dimensions.py) | Save a separate proof of small labels on request | 按需单独生成极小标注核对图 |
| [`examples/fit_drawing.py`](../examples/fit_drawing.py) | Limit display dimensions for one or all drawings | 限制一张或全部图纸的显示尺寸 |
| [`scripts/setup.ps1`](../scripts/setup.ps1) | Prepare a local CPython 3.12 environment and run a quick check | 建立本地开发环境并快检 |
| [`scripts/verify.py`](../scripts/verify.py) | Check the installed writer and round trip on both platforms | 在两端核对内置写入器和图纸回提 |
| [`scripts/subset_font.py`](../scripts/subset_font.py) | Reproduce the renamed Chinese subset offline | 离线复现改名的精简中文字体 |
| [`scripts/check_distribution.py`](../scripts/check_distribution.py) | Stage reviewed files and check archives, metadata and licenses | 准备公开副本，核对归档内容、元数据与许可 |

## Embedding and recovery · 嵌入和回提

| File | Purpose | 作用 |
| --- | --- | --- |
| [`src/dwg_docx/__init__.py`](../src/dwg_docx/__init__.py) | Expose the supported names imported from dwg_docx | 定义用户可从包顶层导入的名称 |
| [`src/dwg_docx/api.py`](../src/dwg_docx/api.py) | Collect the five public operations | 汇集五个公开操作 |
| [`src/dwg_docx/models.py`](../src/dwg_docx/models.py) | Define paragraph and cell targets, drawings and result objects | 定义段落、单元格、图纸及操作结果类型 |
| [`src/dwg_docx/errors.py`](../src/dwg_docx/errors.py) | Define exceptions, warning types and input context | 定义异常、预览警告与来源信息 |
| [`src/dwg_docx/_limits.py`](../src/dwg_docx/_limits.py) | Check the DWG header and bound file and archive reads | 检查 DWG 文件头，限制输入大小和解压规模 |
| [`src/dwg_docx/_template.py`](../src/dwg_docx/_template.py) | Build the minimal A4 document and VML picture type | 生成最小 A4 文档与 VML 图形定义 |
| [`src/dwg_docx/insert.py`](../src/dwg_docx/insert.py) | Select the target paragraph, insert and verify an object | 定位段落，插入并复核内嵌对象 |
| [`src/dwg_docx/package.py`](../src/dwg_docx/package.py) | Resolve DOCX parts and relationships, then write without overwriting | 解析 DOCX 部件与关系，防止覆盖已有输出 |
| [`src/dwg_docx/_writer.py`](../src/dwg_docx/_writer.py) | Load the bundled writer before rendering | 在渲染前加载内置写入器 |
| [`writer/Cargo.toml`](../writer/Cargo.toml) | Rust package and direct dependencies | Rust 工程与直接依赖 |
| [`writer/Cargo.lock`](../writer/Cargo.lock) | Locked Rust dependencies | Rust 依赖锁 |
| [`writer/src/lib.rs`](../writer/src/lib.rs) | Write and verify compound storage in memory | 内存复合存储写入与自检 |
| [`writer/THIRD_PARTY.txt`](../writer/THIRD_PARTY.txt) | Upstream licenses and notices | 上游许可证与通知 |
| [`src/dwg_docx/extract.py`](../src/dwg_docx/extract.py) | Enumerate objects, inspect previews and recover DWG streams | 枚举对象、检查预览并回提 DWG 数据流 |
| [`src/dwg_docx/sizing.py`](../src/dwg_docx/sizing.py) | Read preview proportions and shrink display boxes | 根据预览比例收小显示框 |

## Preview rendering · 图纸预览

| File | Purpose | 作用 |
| --- | --- | --- |
| [`src/dwg_docx/render/__init__.py`](../src/dwg_docx/render/__init__.py) | Start the worker, enforce timeouts and read its result | 启动子进程、控制时限并校验返回值 |
| [`src/dwg_docx/render/_worker.py`](../src/dwg_docx/render/_worker.py) | Render a single drawing in an isolated process | 在独立进程中处理单张图纸 |
| [`src/dwg_docx/render/_adapter.py`](../src/dwg_docx/render/_adapter.py) | Keep version-specific ezdwg calls in one place | 集中适配固定版本的 ezdwg 接口 |
| [`src/dwg_docx/render/_model.py`](../src/dwg_docx/render/_model.py) | Read model space, expand blocks and build lookup tables | 读取模型空间、展开图块并整理查询表 |
| [`src/dwg_docx/render/_engine.py`](../src/dwg_docx/render/_engine.py) | Set up the canvas, paint the model and export a preview | 确定画布范围、组织各层绘制并生成预览 |
| [`src/dwg_docx/render/_annotations.py`](../src/dwg_docx/render/_annotations.py) | Paint text, multileaders and dimension labels | 绘制文字、多重引线和尺寸标注 |
| [`src/dwg_docx/render/_plot.py`](../src/dwg_docx/render/_plot.py) | Draw linework, dash patterns and planar fills | 处理线宽、虚线、实体和面填充 |
| [`src/dwg_docx/render/_visibility.py`](../src/dwg_docx/render/_visibility.py) | Check label scale and pixel contribution | 复核字形尺寸和极小标注的像素差异 |
| [`src/dwg_docx/render/_validation.py`](../src/dwg_docx/render/_validation.py) | Check image coverage, glyphs and missing geometry | 检查有效像素、缺字及几何内容缺失 |
| [`src/dwg_docx/render/curves.py`](../src/dwg_docx/render/curves.py) | Sample curves and transform block geometry and attributes | 曲线采样、图块坐标变换和属性匹配 |
| [`src/dwg_docx/render/dimensions.py`](../src/dwg_docx/render/dimensions.py) | Parse stored labels, stacked text and tolerances | 解析已存储的尺寸文字、堆叠内容和公差 |
| [`src/dwg_docx/render/_font_sources.py`](../src/dwg_docx/render/_font_sources.py) | Validate local mappings and match filenames | 校验本地映射，按文件名查找字体 |
| [`src/dwg_docx/render/fonts.py`](../src/dwg_docx/render/fonts.py) | Find candidate fonts and test character coverage | 查找候选字体并检查字符覆盖 |
| [`src/dwg_docx/render/DwgDocxFallbackSC-Regular.otf`](../src/dwg_docx/render/DwgDocxFallbackSC-Regular.otf) | Last resort for missing glyphs | 按需加载的精简中文兜底字体 |
| [`src/dwg_docx/render/pattern.py`](../src/dwg_docx/render/pattern.py) | Clip hatch segments to decoded boundaries | 将图案填充线裁剪到边界内 |

## Tests · 自动化测试

| File | Purpose | 作用 |
| --- | --- | --- |
| [`tests/fixtures/__init__.py`](../tests/fixtures/__init__.py) | Mark the shared fixture package | 标记公共测试素材包 |
| [`tests/fixtures/embedded.py`](../tests/fixtures/embedded.py) | Assemble a synthetic DOCX with PNG and WMF previews without the Windows writer | 不用 Windows 写入器，构造含 PNG 和 WMF 预览的双图文档 |
| [`tests/fixtures/synthetic.py`](../tests/fixtures/synthetic.py) | Create small DWGs for repeatable tests | 现场生成可重复测试的小图纸 |
| [`tests/fixtures/preview_checks.py`](../tests/fixtures/preview_checks.py) | Exercise synthetic entities and inspect rendered output | 构造特殊图元并检查预览结果 |
| [`tests/integration/__init__.py`](../tests/integration/__init__.py) | Mark the integration test package | 标记集成测试包 |
| [`tests/integration/test_roundtrip.py`](../tests/integration/test_roundtrip.py) | Exercise creation, insertion, extraction and fitting together | 检查创建、插入、提取及适配的完整流程 |
| [`tests/integration/test_boundaries.py`](../tests/integration/test_boundaries.py) | Verify target selection and preservation of unrelated content | 验证插入位置和非目标部件保护 |
| [`tests/integration/test_portable.py`](../tests/integration/test_portable.py) | Check listing, extraction, fitting and hard-link conflicts without native storage | 独立验证枚举、提取、尺寸适配和硬链接冲突 |
| [`tests/integration/test_preview.py`](../tests/integration/test_preview.py) | Check generated previews and isolated rendering | 核对实际预览和独立渲染行为 |
| [`tests/integration/test_mixed_dimensions.py`](../tests/integration/test_mixed_dimensions.py) | Exercise rotation and gaps on mixed labels | 验证混排尺寸标注的锚点、旋转和留白 |
| [`tests/integration/test_reliability.py`](../tests/integration/test_reliability.py) | Exercise malformed inputs, limits, diagnostics and output conflicts | 覆盖损坏输入、资源限制、诊断与输出冲突 |
| [`tests/unit/__init__.py`](../tests/unit/__init__.py) | Mark the unit test package | 标记单元测试包 |
| [`tests/unit/test_dimensions.py`](../tests/unit/test_dimensions.py) | Check label decoding, attribute matching and curve coordinates | 检查标注解析、属性对应与曲线坐标 |
| [`tests/unit/test_distribution.py`](../tests/unit/test_distribution.py) | Test public file selection, links, privacy and package integrity | 验证公开范围、链接、隐私和发行包完整性 |
| [`tests/unit/test_fonts.py`](../tests/unit/test_fonts.py) | Check font precedence, coverage and worker isolation | 验证字体优先级、缺字判断和任务隔离 |
| [`tests/unit/test_dimension_visibility.py`](../tests/unit/test_dimension_visibility.py) | Check pixel thresholds and review limits | 核验像素阈值和标注核对图限制 |
| [`tests/unit/test_preview_validation.py`](../tests/unit/test_preview_validation.py) | Test preview acceptance using synthetic masks | 用合成掩模验证预览接受条件 |
| [`tests/unit/test_primitives.py`](../tests/unit/test_primitives.py) | Test storage, package operations and layout calculations | 验证存储、文档结构及布局计算 |
| [`tests/unit/test_render_geometry.py`](../tests/unit/test_render_geometry.py) | Check hatch clipping and block geometry numerically | 按坐标核对填充裁剪和图块几何 |
| [`tests/unit/test_writer.py`](../tests/unit/test_writer.py) | Check backend selection, failures and concurrent writes | 验证写入器选择、异常和并发写入 |

## GitHub only · 仅在仓库中使用

| File | Purpose | 作用 |
| --- | --- | --- |
| [`scripts/native_storage.py`](https://github.com/SuigintouAi/dwg-docx/blob/main/scripts/native_storage.py) | Windows IStorage acceptance reference | 独立 Windows 原生存储对照 |
| [`.gitattributes`](https://github.com/SuigintouAi/dwg-docx/blob/main/.gitattributes) | Use consistent text line endings and keep PNGs binary | 统一文本换行并按二进制处理 PNG |
| [`.gitignore`](https://github.com/SuigintouAi/dwg-docx/blob/main/.gitignore) | Keep local environments and work files out of Git | 忽略本地环境、业务文件和生成物 |
| [`.github/ISSUE_TEMPLATE/bug_report.md`](https://github.com/SuigintouAi/dwg-docx/blob/main/.github/ISSUE_TEMPLATE/bug_report.md) | Ask for a reproducible bug report without real documents | 收集可复现的问题，避免附上真实文件 |
| [`.github/ISSUE_TEMPLATE/feature_request.md`](https://github.com/SuigintouAi/dwg-docx/blob/main/.github/ISSUE_TEMPLATE/feature_request.md) | Describe an unmet need and expected result | 说明使用场景、困难及期望结果 |
| [`.github/ISSUE_TEMPLATE/usage.md`](https://github.com/SuigintouAi/dwg-docx/blob/main/.github/ISSUE_TEMPLATE/usage.md) | Invite a short, voluntary account of how the library helped | 自愿分享使用经历 |
| [`.github/PULL_REQUEST_TEMPLATE.md`](https://github.com/SuigintouAi/dwg-docx/blob/main/.github/PULL_REQUEST_TEMPLATE.md) | Describe a proposed change and its verification | 说明改动目的与复验情况 |
| [`.github/workflows/publish-pypi.yml`](https://github.com/SuigintouAi/dwg-docx/blob/main/.github/workflows/publish-pypi.yml) | Verify the two wheels and source archive, refresh the documentation and check all three PyPI files before manual publication | 核对两个 wheel 和源码包，更新包内说明，复核三个文件后手动发布到 PyPI |
