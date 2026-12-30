# dwg-docx

[Home](README.md) · [简体中文](README.zh-CN.md) · [API](docs/api.md) · [File guide](docs/files.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT](LICENSE)

> [Deploy on Windows or Linux](docs/writer.md) with the bundled Rust writer and [OFL 1.1 fallback font](FONT-LICENSE.txt). For template reports, check [fixed rows and page breaks](docs/sizing.md#layout).

**Windows x64 · Linux x86-64 · CPython 3.12 · dwg-docx 0.2.0**

Embed a DWG drawing as a native AutoCAD OLE object in a DOCX document. Readers see a generated PNG preview and can recover the embedded drawing. All five Python operations work without Word or AutoCAD. Interactive editing requires desktop software that can activate the object.

## Install from [PyPI](https://pypi.org/project/dwg-docx/)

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

On Linux use `.venv/bin/python` for the examples below. The local wheel example uses Windows PowerShell.

Already have a trusted `plate.dwg`? Save the Python example below as `demo.py` and run `.\.venv\Scripts\python.exe demo.py`. To generate a sample, start from an unpacked [source release](https://github.com/SuigintouAi/dwg-docx/releases/tag/v0.2.0) and follow the source instructions below.

> **Check the drawing before sharing the document.** Recipients can extract the entire DWG. Hidden layers, names in the title block and file properties may survive even when they are absent from the preview. Remove sensitive material from a copy and confirm you can share the complete drawing before embedding it. [How to check the final document](SECURITY.md)

[Why do the GitHub and PyPI checksums differ?](CHANGELOG.md#packages-020)

## Run the example

To run from source, start PowerShell in the source directory with 64-bit CPython 3.12 on your path. The setup script creates a project-local environment and installs pinned dependencies from your configured Python index.

```powershell
.\scripts\setup.ps1 -Online
$py = '.\.venv\Scripts\python.exe'
& $py examples/make_sample.py plate.dwg
```

Save the following as `demo.py` in the same directory and run `& $py demo.py`. The example creates a document, appends the drawing again, fits the second object to a maximum width of 180 points, and verifies both recovered files.

```python
from pathlib import Path

from dwg_docx import create_docx, extract_dwgs, fit_drawings, insert_dwg, list_drawings

plate = Path("plate.dwg")
created = create_docx(plate, "report.docx")
added = insert_dwg("report.docx", plate, "two.docx")
print(created.warnings, added.warnings)

for drawing in list_drawings("two.docx"):
    print(drawing.index, drawing.width_pt, drawing.height_pt)

fit_drawings("two.docx", "fitted.docx", index=1, max_width_pt=180)
first, second = extract_dwgs("fitted.docx", "recovered")
assert first.read_bytes() == second.read_bytes() == plate.read_bytes()
```

![PNG preview stored in the DOCX for the generated four-hole plate](docs/four-holes.png)

Use new output paths for each run. For a local wheel, create a fresh virtual environment, install the wheel with the following commands and supply your own `plate.dwg`. Only the source distribution includes the example scripts.

```powershell
python -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install --index-url https://pypi.org/simple/ .\dwg_docx-0.2.0-cp312-abi3-win_amd64.whl
& $py -m pip check
```

## Before using real documents

- Use trusted input. Tested drawings use model space in AC1027 or AC1032 files. A DWG is limited to 64 MiB. The library targets standard Transitional DOCX files and the main document body.
- Omit `target` to append. For an existing empty paragraph, pass `target=Paragraph(2)` or `target=TableCell(table=0, row=1, cell=0)` to `insert_dwg`. Import the location classes from `dwg_docx`. Positions count direct XML children from zero. Merged continuation cells and ambiguous objects are rejected.
- Inspect warnings and verify critical dimensions against the original. Fonts, hatches, blocks and annotations can differ from the CAD display. Fitting only shrinks or preserves an object's display box.
- Catch `DrawingError` for library errors and inspect its `code`. A damaged preview can produce a `PreviewWarning` during extraction if the DWG is recoverable. Existing files are protected. An interrupted batch may leave completed files in place. Check `completed_paths` and `failed_index` when present on an `OSError`.
- For more detail, see the Chinese guides to [compatibility](docs/compatibility.md), [diagnostics](docs/diagnostics.md) and [known limitations](docs/known-issues.md).

## License and commercial use

You can use dwg-docx free of charge, including in closed-source commercial products. No registration, notification or feedback is required. Keep the copyright and permission notices in copies or substantial portions of the software as required by the [MIT License](LICENSE). [Third-party dependencies](docs/dependencies.md) have their own licenses.

## A note from the author

I work in special equipment inspection. Inserting CAD objects into Word, page after page, used to drive me up the wall when I was writing inspection reports. Sometimes I'd finish a drawing, only for Word or AutoCAD to throw an error. And just like that, the drawing hadn't been saved.

So I thought, what if I finished all the drawings first and then put them in one at a time? I still ran into all sorts of errors when I tried to save.

That got me wondering. Couldn't I just drop the DWG files straight into the report and stop fighting with Word and AutoCAD over compatibility?

I wanted three things out of one document. Whoever writes the report should be able to add a DWG easily. Whoever reads it should see the drawing as soon as they open it. And whoever needs to make changes later should be able to get the original drawing back out of that same report.

I've tried quite a few ways to make that simple. In the end, I put the bits that worked for me into this library. I hope it saves you some trial and error.

If it helped, I'd love to hear what you used it for. Choose **Usage feedback** in [GitHub Issues](https://github.com/SuigintouAi/dwg-docx/issues). Even a sentence like “I used it to get the drawings back out of an old report” would make my day.

Feedback is entirely up to you. You don't have to register or let me know if you use the library commercially. Your rights under the MIT License are the same either way. Issues are public, so please leave out personal, company and client details and keep work files private.

— SuigintouAi

## Acknowledgements

Thanks to the [Noto CJK](https://github.com/notofonts/noto-cjk) project for the fallback font. Keep FONT-LICENSE.txt with the subset.

Special thanks to the [ezdwg](https://github.com/monozukuri-ai/ezdwg) contributors. Your work makes it possible for dwg-docx to read DWG entities and draw previews.

Thank you also to everyone who contributes to [Matplotlib](https://github.com/matplotlib/matplotlib), [NumPy](https://github.com/numpy/numpy), [Pillow](https://github.com/python-pillow/Pillow), [lxml](https://github.com/lxml/lxml), [olefile](https://github.com/decalage2/olefile) and [pywin32](https://github.com/mhammond/pywin32), which powered the original Windows writer. I couldn't have built this little tool without the work you've shared.

Thanks to [cfb](https://github.com/mdsteele/rust-cfb) and [PyO3](https://github.com/PyO3/pyo3) for making the cross-platform writer possible.
