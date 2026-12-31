# dwg-docx

[简体中文](README.zh-CN.md) · [Home](README.md) · [API](docs/api.md) · [PyPI](https://pypi.org/project/dwg-docx/) · [GitHub Release](https://github.com/SuigintouAi/dwg-docx/releases/tag/v0.2.0)

**dwg-docx 0.2.0** · CPython 3.12 (64-bit) · Windows x64 · Linux x86-64 (glibc 2.28+)

Embed a DWG in a DOCX file as an AutoCAD OLE object with a PNG preview. List or extract the embedded drawings and resize their display boxes without installing Word or AutoCAD. In-place editing requires compatible desktop software.

[Install](#install) · [Five operations](#run-the-example) · [Fonts](#fonts) · [Insert at a position](#position) · [Resize](#fit) · [Errors](#errors) · [Files](docs/files.md)

> **Check the drawing before sharing the document.** Recipients can extract the entire DWG. Hidden layers, names in the title block and file properties may survive even when they are absent from the preview. Remove sensitive material from a copy and confirm you can share the complete drawing before embedding it. [How to check the final document](SECURITY.md)

<a name="install"></a>

## Install from PyPI

Use a new 64-bit CPython 3.12 environment. A matching wheel includes the Rust writer and requires no compiler or pywin32. [Check download hashes](CHANGELOG.md#packages-020)

**Windows x64 · PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install dwg-docx==0.2.0 --only-binary=:all:
.\.venv\Scripts\python.exe -m pip check
```

**Linux x86-64 · glibc 2.28+**

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install dwg-docx==0.2.0 --only-binary=:all:
.venv/bin/python -m pip check
```

In the examples, `python` means the interpreter with the package installed. Without activation use `.\.venv\Scripts\python.exe` on Windows or `.venv/bin/python` on Linux. Install `dwg-docx` and import `dwg_docx`.

## Run the example

Place a trusted AC1027 or AC1032 file named `drawing.dwg` in the working directory. The preview uses model space. To generate a four-hole plate instead, unpack the matching [source distribution](https://github.com/SuigintouAi/dwg-docx/releases/tag/v0.2.0) and run the following from its root. An installed wheel is sufficient.

```console
python examples/make_sample.py drawing.dwg
```

![Preview of the generated four-hole plate](docs/four-holes.png)

Save this as `demo.py` and run `python demo.py` in that directory. It creates an A4 report, appends a second copy, lists both objects, fits the second to 180 points wide and checks the extracted bytes. Choose new output names and an existing parent directory for each DOCX. Use a fresh directory for a repeat run.

```python
from pathlib import Path
from dwg_docx import create_docx, extract_dwgs, fit_drawings, insert_dwg, list_drawings

source = Path("drawing.dwg")
result = create_docx(source, "first.docx")
print(result.warnings, result.fonts)

added = insert_dwg("first.docx", source, "pair.docx")
print(added.warnings)
for item in list_drawings("pair.docx"):
    print(item.index, item.width_pt, item.height_pt)
fit_drawings("pair.docx", "fitted.docx", index=1, max_width_pt=180)

first, second = extract_dwgs("fitted.docx", "recovered")
assert first.read_bytes() == second.read_bytes() == source.read_bytes()
```

Expect `drawing-001.dwg` and `drawing-002.dwg` under `recovered`. Object indexes start at zero and filenames at one. With no matching drawings, extraction returns an empty list. Check dimensions, tolerances and symbols in the preview separately. [Return fields](docs/api.md#results) · [API reference](docs/api.md)

<a name="fonts"></a>

## Configure preview fonts

Only `create_docx` and `insert_dwg` render new previews. Omit both options to use the defaults. Listing, extraction and fitting use existing previews.

| Task | Option | Rules |
| --- | --- | --- |
| Match files in a directory | `font_dir` | Use an existing directory. Matching ignores case. A name without an extension must match a unique stem. Subdirectories and symbolic links are skipped. |
| Specify a substitute | `font_map` | Use the drawing font name, including any extension but no path, as the key. Map it to a local TTF, OTF or TTC file. Only the first face of a collection is used. |
| Combine settings | Both | An explicit mapping takes priority. Missing glyphs can use a matching local file, system fonts and other candidates. |

**Optional example.** For a drawing that references `TestFont.ttf`, supply a licensed replacement at `fonts/DejaVuSans.ttf`. Adapt both names to your input. Relative mapping paths start in the working directory, independent of `font_dir`. Skip this example without the font file.

```python
from pathlib import Path
from dwg_docx import create_docx

fonts = Path("fonts")
result = create_docx(
    "drawing.dwg",
    "report.docx",
    font_dir=fonts,
    font_map={"TestFont.ttf": fonts / "DejaVuSans.ttf"},
)
print(result.fonts)
print(result.warnings)
```

`result.fonts` lists files used for this preview. Check `font-substitution` in `result.warnings`. Text and dimensions can mix fonts by character. A bundled subset with 6,763 GB2312 Han characters and selected extras loads last. Missing glyphs can still prevent output. Check SHX, BigFont, symbols and tight layouts. Substitution can change text width.

Font settings leave the DWG intact. No fonts are downloaded, installed or embedded. Missing paths can raise `FileNotFoundError`. Check `font-map-unreadable` for an unreadable mapping. [Fallback rules](docs/rendering.md#fonts-en) · [Deployment and layout](docs/writer.md#font-layout)

<a name="position"></a>

## Insert into a template

For this independent example, provide `draft.docx` with an empty third body paragraph and an empty first paragraph in the first cell of row two of table one. Each call creates a separate copy. Omitting `target` appends to the body.

```python
from dwg_docx import insert_dwg, Paragraph, TableCell

insert_dwg("draft.docx", "drawing.dwg", "appended.docx")

insert_dwg("draft.docx", "drawing.dwg", "placed.docx", target=Paragraph(2))
insert_dwg(
    "draft.docx", "drawing.dwg", "cell.docx",
    target=TableCell(table=0, row=1, cell=0, paragraph=0),
    max_width_pt=240,
)
```

Count direct body paragraphs and tables separately from zero. Cells are physical XML cells. A spanning cell counts once. Select the start of a merge. Paragraph properties may remain, but even an empty run, a bookmark or a merge continuation causes `LocationError`. Set size limits explicitly for narrow cells. CAD objects in `mc:AlternateContent` and ambiguous shape associations raise `DocumentError`. Linked objects are skipped. [Position rules](docs/api.md#insert_dwg)

<a name="fit"></a>

## Resize after editing

Use `edited.docx` with at least one embedded drawing, or copy `pair.docx` to that name.

```python
from dwg_docx import fit_drawings

change = fit_drawings(
    "edited.docx", "resized.docx", index=0,
    max_width_pt=240, max_height_pt=135,
)
print(change.changed)
```

Omit `index` to fit all objects. The display box can shrink or stay unchanged. The DWG and preview are preserved. `changed` lists modified indexes as a tuple. Even an empty tuple accompanies a new copy. Size limits default to 420 × 580 points and must be finite, positive and at most 1,584 points. Reserve space for margins and paragraphs. [Fixed rows and page breaks](docs/sizing.md#layout)

<a name="errors"></a>

<a name="before-using-real-documents"></a>

## Errors and recovery

### Recover a drawing

An unusable preview can prevent listing. Try extracting directly if the DWG is intact. A broken DWG stream, external DWG or ambiguous object still stops extraction. Names are checked before writing. A conflict at that stage leaves all files unwritten. Later errors can leave completed files. This example uses `pair.docx` from the first example and a new destination.

```python
from dwg_docx import extract_dwgs

try:
    files = extract_dwgs("pair.docx", "recovered-copy")
except OSError as exc:
    if hasattr(exc, "failed_index"):
        print(exc.completed_paths)
        print(exc.failed_index, exc.failed_path)
    raise
```

Use a fresh directory after a partial extraction. Errors reading the input or creating the destination may lack per-file progress.

### Diagnose a failed preview

Use `code` for decisions. Review paths, text and font names in `source` and `details` before sharing a log.

```python
from dwg_docx import DrawingError, create_docx

try:
    result = create_docx("drawing.dwg", "checked.docx")
except DrawingError as exc:
    print(exc.code, exc.source, exc.index, exc.details, str(exc))
    raise
else:
    print(result.warnings, result.fonts)
```

A DWG is limited to 64 MiB. The DOCX, declared unpacked total and cumulative embedded drawing data are each limited to 512 MiB. The archive may have up to 10,000 members. [Diagnostics](docs/diagnostics.md)

Check `result.warnings` even after success. Python can also issue `PreviewWarning` for subpixel labels during generation or unusable previews during extraction. Handle those cases separately. Existing outputs raise `FileExistsError` and invalid size limits raise `ValueError`. [Strict checks](docs/rendering.md#tiny-dimensions) · [Tested scope](docs/compatibility.md) · [Limitations](docs/known-issues.md)

## Install a downloaded wheel

Choose one command in a fresh CPython 3.12 environment. Pip may download dependencies. [Offline installation](docs/writer.md#english)

Windows x64

```powershell
python -m pip install ./dwg_docx-0.2.0-cp312-abi3-win_amd64.whl
```

Linux x86-64

```sh
python -m pip install ./dwg_docx-0.2.0-cp312-abi3-manylinux_2_28_x86_64.whl
```

## Install from source

The source archive requires Rust, Cargo and a native linker. For an editable checkout and tests, see [Contributing](CONTRIBUTING.md).

```console
python -m pip install ./dwg_docx-0.2.0.tar.gz
```

## Run the example scripts

With the matching library installed, run these from the source directory containing `examples` and `drawing.dwg`. The last command only writes a PNG when small labels require separate review. The four-hole plate produces no review file.

```console
python examples/create_docx.py drawing.dwg demo.docx
python examples/insert_dwg.py demo.docx drawing.dwg demo-pair.docx
python examples/extract_dwg.py demo-pair.docx demo-recovered
python examples/fit_drawing.py demo-pair.docx demo-fit.docx --width 180 --index 1
python -I examples/review_dimensions.py drawing.dwg check.png
```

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
