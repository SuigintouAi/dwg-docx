# dwg-docx

Embed DWG drawings in DOCX files as native OLE objects with PNG previews, extract the drawings and fit their display size. The Python library runs on Windows without Word or AutoCAD.

**Windows x64 · CPython 3.12 · MIT · 0.1.0**

只需一份 DWG，就能生成带预览的 DOCX。文档保留原图，提取时无需重新绘制。交互编辑需要能激活嵌入对象的桌面软件。

[中文说明](https://github.com/SuigintouAi/dwg-docx/blob/main/README.zh-CN.md) · [English guide](https://github.com/SuigintouAi/dwg-docx/blob/main/README.en.md) · [API](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/api.md) · [已知限制](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/known-issues.md) · [GitHub Issues](https://github.com/SuigintouAi/dwg-docx/issues)

> **分享前检查原图。** 收件人可从 DOCX 中提取完整 DWG。预览里看不见的图层、姓名和文件属性可能仍在原图中。请先清理图纸副本，确认可对外提供，再嵌入。详见[交付前检查](https://github.com/SuigintouAi/dwg-docx/blob/main/SECURITY.md)。
>
> **Check the DWG before sharing.** Recipients can recover the entire drawing, including layers and metadata invisible in the preview. Remove sensitive content from a copy before embedding it.

## 安装 · Installation

在 Windows x64 上使用 64 位 CPython 3.12。以下命令创建独立环境，从 PyPI 安装 0.1.0，再检查依赖。

```powershell
python -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install dwg-docx==0.1.0
& $py -m pip check
```

### 使用本地 wheel

将经过核对的 wheel 放在当前目录，在 PowerShell 中运行。以下命令从 PyPI 获取运行依赖。

```powershell
python -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install --index-url https://pypi.org/simple/ .\dwg_docx-0.1.0-py3-none-any.whl
& $py -m pip check
```

## 从图纸到文档，再取回原图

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

## 范围与限制

- 目前验证了 AC1027、AC1032 图纸的模型空间，以及常规 DOCX 正文及表格中的内嵌 AutoCAD.Drawing 对象。对象从 0 编号。指定插入位置时需要已有空段落。
- 预览受字体、标注、填充和图块结构影响。请检查返回的警告，重要尺寸对照原图。尺寸适配只缩小或保持显示框。
- 输出不覆盖已有文件。库处理失败抛出 `DrawingError` 的子类，可检查 `code`。文件系统错误保留 Python 异常类型。批量提取中途失败时，已写入的文件会保留。

## 作者寄语和许可 · A note from the author

我从事特种设备检验。以前写检测报告，光是一页页往 Word 里插 CAD 对象，就经常把我搞得焦头烂额。有时候图都画好了，Word 或者 AutoCAD 一报错，直接没保存上。我就琢磨，能不能直接把 DWG 图纸插进去？

试了不少办法，最后有了这个库。希望写报告的人能方便地插图，读报告的人打开就能看图，接手修改的人也能从同一份报告里取回原图。

如果它帮上了忙，欢迎在 [GitHub Issues](https://github.com/SuigintouAi/dwg-docx/issues) 说说你用它解决了什么问题。反馈完全自愿，请不要公开业务文件或个人信息。

I work in special equipment inspection. Adding CAD objects to Word page after page used to drive me up the wall, especially when a drawing I'd just finished didn't get saved. I wondered if I could just drop the DWG files straight into the report. After quite a few tries, I put together this library so you can add a drawing, see it when you open the report and get the original back out later.

— SuigintouAi

可免费用于闭源商业产品，无需登记、通知或反馈。请按 [MIT 许可证](https://github.com/SuigintouAi/dwg-docx/blob/main/LICENSE) 在本库的副本或实质性部分中保留版权声明和许可声明。

Commercial use is welcome under the MIT License, including in closed-source products. Feedback is optional.

## 致谢 · Acknowledgements

特别感谢 [ezdwg](https://github.com/monozukuri-ai/ezdwg) 的贡献者为 DWG 读取和预览提供支持。也感谢 [Matplotlib](https://github.com/matplotlib/matplotlib)、[NumPy](https://github.com/numpy/numpy)、[Pillow](https://github.com/python-pillow/Pillow)、[lxml](https://github.com/lxml/lxml)、[olefile](https://github.com/decalage2/olefile) 和 [pywin32](https://github.com/mhammond/pywin32) 的贡献者。[依赖与许可](https://github.com/SuigintouAi/dwg-docx/blob/main/docs/dependencies.md)
