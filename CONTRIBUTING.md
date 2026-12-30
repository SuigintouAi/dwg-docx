# 反馈与贡献 · Contributing

可以用中文或英文。在 [GitHub Issues](https://github.com/SuigintouAi/dwg-docx/issues) 选择合适的模板。

| 想说什么 | 选择哪个模板 | 写什么 |
|---|---|---|
| 遇到错误 | 问题反馈 | 环境、最小复现步骤、预期和实际结果 |
| 希望改善某个操作 | 使用建议 | 目前的做法、困难和期望的结果 |
| 分享这个库如何帮到了你 | 使用反馈 | 一句用途即可，完全自愿 |

不用留下联系方式。请把公开留言当作任何人都能看到的内容。涉及安全问题时，请先看[安全说明](SECURITY.md)。

## 如何报告问题

1. 记录 Windows、Python 和 dwg-docx 版本。说明使用哪个操作、图纸格式、模型空间中哪些图元受影响。无需提供账号、单位或电脑名。
2. 从 [四孔板示例](examples/make_sample.py) 开始，尽量只添加一个能触发问题的图元。若涉及现有文档，描述段落或单元格的位置即可。
3. 说明预期、实际行为和可复现步骤。只保留必要的错误码和警告。错误详情中可能有完整路径、图中文字或字体名称，请先检查。
4. 请勿公开业务图纸、检测报告、签章、真实项目截图、带个人信息的日志或访问凭据。仅改文件名不能清除嵌入内容。可能影响数据安全的问题请阅读[安全说明](SECURITY.md)。

## 在本机验证改动

在 Windows x64、CPython 3.12 的 PowerShell 中，先准备 Rust、Cargo 和 MSVC 链接工具，再从源码目录运行。脚本通过已配置的 Python 包源安装依赖。

```powershell
.\scripts\setup.ps1 -Online
$py = '.\.venv\Scripts\python.exe'
& $py -I -B scripts/verify.py
& $py -I -m unittest discover -s tests -v
```

### Existing documents · 已有文档的独立验证

Source builds use Rust, Cargo and maturin. On Linux, use CPython 3.12 and a suitable native linker. Install with `python -m pip install -e .` and `python -m pip install -r requirements/dev.txt`. See [wheel installation](docs/writer.md) to skip compilation. The quick check exercises the bundled writer. The following subset only reads and fits existing objects.

Linux 源码安装需 CPython 3.12、Rust、Cargo 和链接工具。安装 [wheel](docs/writer.md) 无需编译。两端快检均会调用内置扩展。以下子集只检查已有文档的枚举、提取与适配。

```text
python -I -B -m unittest discover -s tests -p test_portable.py -v
```

Use a temporary directory that supports hard links to exercise exclusive output on Linux. A filesystem that refuses hard links must leave the existing destination intact. On Windows, two additional hard-link checks can be skipped if the temporary directory denies this operation.

Linux 验证需选择允许硬链接的临时目录。文件系统拒绝硬链接时，已有文件应保持不变。Windows 的临时目录若禁止硬链接，两项额外的硬链接检查会显示跳过。

如需检查格式，可在上述环境运行以下命令。

```powershell
& $py -m pip install -r requirements/dev.txt
& .\.venv\Scripts\ruff.exe check src tests scripts examples
& .\.venv\Scripts\ruff.exe format --check src tests scripts examples
```

- 保持操作范围明确。涉及用户可见变更时，更新相应说明和 [CHANGELOG](CHANGELOG.md) 的未发布部分。
- 修复问题时附上可复现的合成测试。涉及文档写入时，检查原件、非目标部件、回提的图纸字节及输出冲突。预览变更需分别检查图形和警告。
- 新增公开源码文件时更新 [MANIFEST.in](MANIFEST.in)。请勿提交本地环境、生成的文档、日志、字体或安装包。无需启动 Word 或 AutoCAD。
- 只贡献有权按项目 [MIT 许可证](LICENSE) 提供的内容。保留适用的第三方声明。

## English

Use [GitHub Issues](https://github.com/SuigintouAi/dwg-docx/issues) for **Bug report**, **Feature request** or **Usage feedback**. Sharing a use case is optional. One sentence is enough and no contact details are needed.

For bugs, include versions, minimal steps, expected behavior and sanitized warnings. Reproduce with the generated sample when possible. Never attach customer drawings, reports, identifying paths or credentials. See [Security](SECURITY.md) for sensitive reports.

Run the commands above on 64-bit Windows with CPython 3.12. Add a synthetic regression test for fixes. Check that source files, unrelated document parts and extracted drawing bytes are preserved. Update the changelog and source manifest when appropriate. Only contribute material you can supply under the project’s MIT license.
