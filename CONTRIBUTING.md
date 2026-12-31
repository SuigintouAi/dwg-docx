# 反馈与贡献 · Contributing

[English](#english) · [简体中文](#简体中文) · [Development checks / 开发验证](#checks) · [Security / 安全](SECURITY.md)

## English

Use [GitHub Issues](https://github.com/SuigintouAi/dwg-docx/issues) for **Bug report**, **Feature request** or **Usage feedback**. Sharing a use case is optional. One sentence is enough and no contact details are needed.

For a bug, give the OS version and architecture, Python and dwg-docx versions, the function, input format, expected result and observed behavior. For Linux installation issues, include libc and its version. For a preview issue, specify default fonts, a directory or a mapping. Include only sanitized codes and warnings. Reproduce with the [generated sample](examples/make_sample.py) where possible.

Never upload business drawings, reports, private fonts, identifying paths or credentials. See [Security](SECURITY.md) for confidential reports. Only contribute material you can provide under the [MIT License](LICENSE). Keep third-party notices.

For fixes, add a minimal synthetic test. Check source files, unrelated parts and extracted bytes after document changes. Verify previews separately. Update both guides, the changelog and source manifest when relevant. Run documented examples with fresh paths. Report the environment and any skipped checks.

## 简体中文

可以用中文或英文。在 [GitHub Issues](https://github.com/SuigintouAi/dwg-docx/issues) 选择合适的模板。

| 想说什么 | 选择哪个模板 | 写什么 |
|---|---|---|
| 遇到错误 | 问题反馈 | 环境、最小复现步骤、预期和实际结果 |
| 希望改善某个操作 | 使用建议 | 目前的做法、困难和期望的结果 |
| 分享这个库如何帮到了你 | 使用反馈 | 一句用途即可，完全自愿 |

不用留下联系方式。请把公开留言当作任何人都能看到的内容。涉及安全问题时，请先看[安全说明](SECURITY.md)。

### 如何报告问题

1. 记录操作系统、架构、Python 和 dwg-docx 版本。Linux 安装问题请注明 libc 类型和版本。预览问题请注明使用默认字体、本地目录还是映射。说明使用哪个操作、图纸格式、模型空间中哪些图元受影响。无需提供账号、单位或电脑名。
2. 从 [四孔板示例](examples/make_sample.py) 开始，尽量只添加一个能触发问题的图元。若涉及现有文档，描述段落或单元格的位置即可。
3. 说明预期、实际行为和可复现步骤。只保留必要的错误码和警告。错误详情中可能有完整路径、图中文字或字体名称，请先检查。
4. 请勿公开业务图纸、检测报告、签章、私有字体、真实项目截图、带个人信息的日志或访问凭据。仅改文件名不能清除嵌入内容。可能影响数据安全的问题请阅读[安全说明](SECURITY.md)。

- 保持操作范围明确。涉及用户可见变更时，更新相应说明和 [CHANGELOG](CHANGELOG.md) 的未发布部分。
- 修复问题时附上可复现的合成测试。涉及文档写入时，检查原件、非目标部件、回提的图纸字节及输出冲突。预览变更需分别检查图形和警告。
- 新增公开源码文件时更新 [MANIFEST.in](MANIFEST.in)。请勿提交本地环境、生成的文档、日志、字体或安装包。无需启动 Word 或 AutoCAD。
- 只贡献有权按项目 [MIT 许可证](LICENSE) 提供的内容。保留适用的第三方声明。

同步更新中英文说明。使用新目录核对示例输入输出，注明运行环境、跳过项及原因。

<a name="checks"></a>

## Development checks · 开发验证

Use 64-bit CPython 3.12 with Rust, Cargo, a native linker and the build dependencies. The Windows setup script uses MSVC and the configured package index. Run commands from the repository root. Neither platform needs Word or AutoCAD.

在 Windows x64、CPython 3.12 的 PowerShell 中，先准备 Rust、Cargo 和 MSVC 链接工具，再从源码目录运行。脚本通过已配置的 Python 包源安装依赖。

### Windows PowerShell

```powershell
.\scripts\setup.ps1 -Online
$py = '.\.venv\Scripts\python.exe'
& $py -I -B scripts/verify.py
& $py -I -m unittest discover -s tests -v
```

### Linux x86-64

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
python -m pip install -r requirements/dev.txt
python -I -B scripts/verify.py
python -I -m unittest discover -s tests -v
```

### Existing documents · 已有文档

With the project environment active, run this subset for listing, extraction and fitting. For wheel installation without compilation, see [deployment](docs/writer.md).

激活项目环境后，可单独运行以下子集验证枚举、提取和适配。安装预编译包无需编译工具，见[部署指南](docs/writer.md)。

```text
python -I -B -m unittest discover -s tests -p test_portable.py -v
```

Use a temporary directory that allows hard links on Linux. Windows can skip hard-link checks when the temporary directory denies them. Record the actual skipped tests and reasons.

Linux 临时目录应支持硬链接。Windows 临时目录若禁止硬链接，相关测试可能跳过，请记录实际跳过项与原因。

### Optional formatting checks · 可选格式检查

Run in the active project environment. / 在已激活的项目环境运行。

```console
python -m pip install -r requirements/dev.txt
python -m ruff check src tests scripts examples
python -m ruff format --check src tests scripts examples
```
