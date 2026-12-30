"""Stage the reviewed files or audit an actual wheel and source distribution. Never publish."""

import argparse
import ast
import base64
import csv
import hashlib
import io
import posixpath
import re
import tarfile
import tomllib
import zipfile
from email import policy
from email.parser import BytesParser
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text("utf8"))["project"]
NAME = PROJECT["name"].replace("-", "_")
STEM = f"{NAME}-{PROJECT['version']}"
PLATFORMS = {
    "cp312-abi3-win_amd64": "_native.pyd",
    "cp312-abi3-manylinux_2_28_x86_64": "_native.abi3.so",
}
LICENSE_FILES = ["LICENSE", "writer/THIRD_PARTY.txt", "FONT-LICENSE.txt"]
LICENSE_EXPRESSION = "MIT AND OFL-1.1"
FONT = "src/dwg_docx/render/DwgDocxFallbackSC-Regular.otf"
FONT_DIGEST = "386ef6f66e511de0d5d2b2b843d1122ae78121e562f2b9eaeb98a28719c23692"
FONT_NOTICE_DIGEST = "b00359ab34e215cf80cd0d532230eb7501e39aa9f318567380d7ad18e5b91256"
REPOSITORY = "https://github.com/SuigintouAi/dwg-docx"
PROJECT_URLS = {
    "Homepage": REPOSITORY,
    "Source": REPOSITORY + "/tree/main",
    "Issues": REPOSITORY + "/issues",
}
# Project subset reviewed against https://pypi.org/classifiers/ before publishing.
TARGET_SYSTEMS = {"Operating System :: Microsoft :: Windows", "Operating System :: POSIX :: Linux"}
REVIEWED_CLASSIFIERS = {
    *TARGET_SYSTEMS,
    "Development Status :: 4 - Beta",
    "Programming Language :: Python :: 3 :: Only",
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: Implementation :: CPython",
    "Topic :: Office/Business :: Office Suites",
    "Topic :: Scientific/Engineering",
}
UPSTREAM_URLS = {
    "https://github.com/monozukuri-ai/ezdwg",
    "https://github.com/notofonts/noto-cjk",
    "https://github.com/matplotlib/matplotlib",
    "https://github.com/numpy/numpy",
    "https://github.com/python-pillow/Pillow",
    "https://github.com/lxml/lxml",
    "https://github.com/decalage2/olefile",
    "https://github.com/mhammond/pywin32",
    "https://github.com/mdsteele/rust-cfb",
    "https://github.com/PyO3/pyo3",
}
PUBLISH_WORKFLOW = ".github/workflows/publish-pypi.yml"
REPOSITORY_ONLY = (
    ".gitignore",
    ".gitattributes",
    ".github/ISSUE_TEMPLATE/bug_report.md",
    ".github/ISSUE_TEMPLATE/feature_request.md",
    ".github/ISSUE_TEMPLATE/usage.md",
    ".github/PULL_REQUEST_TEMPLATE.md",
    PUBLISH_WORKFLOW,
    "scripts/native_storage.py",
)
SAMPLE = "docs/four-holes.png"
# Only the reviewed PNG from examples/make_sample.py may enter a source archive.
SAMPLE_DIGEST = "2ae189670ab1df2399533ef3b9b31b0ad5ec81eb850554b99b0ea3d12fa0d037"
FORBIDDEN = re.compile(
    r"(?i)(?:\b[a-z]:[\\/]|\\\\[\w.-]+\\[\w$.-]+|file:[/]{2}|(?<!\*)\.(?:dpapi|qcow2)\b|"
    r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----|pypi-AgEI[\w-]{24,}|"
    r"(?:https?|wss?|ftp)://[^/\s]+@|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|"
    r"\b(?:gh[pousr]_|github_pat_)[a-z0-9_]{20,}|"
    r"\b(?:sk-(?:proj-)?|AKIA|ASIA|xox[baprs]-)[a-z0-9_-]{16,}|"
    r"\b(?:bearer|authorization:[ \t]*basic)[ \t]+[\w.~+/=-]{8,}|"
    r"""(?:^|[^\w])(?:[\w-]*api[_-]?key|[\w-]*token|[\w-]*secret|password|passwd)"""
    r"""['"]?\s*[:=]\s*['"]?[^\s,;'"}]{4,}|"""
    r"(?:https?|wss?|ftp)://(?:localhost\b|[\d.]+[:/]|[^\s/]+\.internal\b)|"
    r"/(?:home|Users)/[^/\s]+/)"
)
NETWORK_IMPORTS = (
    "aiohttp",
    "fastapi",
    "flask",
    "http",
    "httpx",
    "requests",
    "socket",
    "socketserver",
    "urllib.request",
    "urllib3",
    "uvicorn",
    "websockets",
    "xmlrpc",
)
SCHEMA_PATHS = {
    "wordprocessingml/2006/main",
    "officeDocument/2006/relationships",
    "package/2006/relationships",
    "package/2006/content-types",
    "markup-compatibility/2006",
}


def _imports(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and not node.level:
            yield from (f"{node.module}.{alias.name}" for alias in node.names)


def _check_runtime(name, text):
    """Flag network references for review. This is not a runtime sandbox."""
    tree = ast.parse(text, filename=name)
    for module in _imports(tree):
        if any(module == key or module.startswith(key + ".") for key in NETWORK_IMPORTS):
            raise ValueError("Review network import in " + name)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant) or not isinstance(node.value, (str, bytes)):
            continue
        value = node.value
        if isinstance(value, bytes):
            value = value.decode("utf8", "replace")
        if FORBIDDEN.search(value):
            raise ValueError("Review private literal in " + name)
        if re.search(r"(?i)\b(?:https?|wss?|ftp)://", value):
            prefix = "http://schemas.openxmlformats.org/"
            if not value.startswith(prefix) or value[len(prefix) :] not in SCHEMA_PATHS:
                raise ValueError("Review runtime URL in " + name)


def _text(name, data):
    text = data.decode("utf-8-sig")
    scan = text
    if name == PUBLISH_WORKFLOW:
        # This exact Actions permission requests a short-lived identity at run time.
        scan = re.sub(r"(?m)^      id-token:[ ]write$", "", text, count=1)
    if "\x00" in text or FORBIDDEN.search(scan):
        raise ValueError("Review possible private content in " + name)
    if name.startswith(f"src/{NAME}/") and name.endswith(".py"):
        _check_runtime(name, text)
    return text


def _source_name(line):
    match = re.fullmatch(r"include ([a-zA-Z0-9_./-]+)", line)
    if not match:
        raise ValueError("Expected one exact path per include")
    name = match[1]
    path = ROOT / name
    parts = name.split("/")
    if not all(re.fullmatch(r"[\w-][\w.-]*", part) for part in parts):
        raise ValueError("Invalid source path " + name)
    if any(part.lower() in {"_private", "__pycache__"} for part in parts):
        raise ValueError("Private source path " + name)
    if name not in {
        "LICENSE",
        SAMPLE,
        FONT,
        "writer/Cargo.lock",
        "writer/src/lib.rs",
    } and path.suffix not in {
        ".md",
        ".toml",
        ".in",
        ".txt",
        ".py",
        ".ps1",
    }:
        raise ValueError("Unexpected file type " + name)
    return name


def _reviewed_file(name):
    path = ROOT / name
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError("Linked or invalid source " + name)
    data = path.read_bytes()
    if name == FONT:
        if hashlib.sha256(data).hexdigest() != FONT_DIGEST:
            raise ValueError("Unreviewed fallback font")
    elif name == SAMPLE:
        if hashlib.sha256(data).hexdigest() != SAMPLE_DIGEST:
            raise ValueError("Review the synthetic preview before changing its digest")
    else:
        _text(name, data)
    return data


def repository_files(files):
    """Include Git-only files, including the PyPI workflow, outside both archives."""
    extra = {name: _reviewed_file(name) for name in REPOSITORY_ONLY}
    combined = files | extra
    for name, data in extra.items():
        if name.endswith(".md"):
            _check_links(name, data, combined)
    return combined


def public_files():
    """MANIFEST.in is the review list. No wildcards, absolute paths or linked sources."""
    files = {}
    for line in _reviewed_file("MANIFEST.in").decode("utf8").splitlines():
        if not line or line.startswith("#"):
            continue
        name = _source_name(line)
        if name in files:
            raise ValueError("Repeated source " + name)
        files[name] = _reviewed_file(name)
    if len({k.casefold() for k in files}) != len(files):
        raise ValueError("Ambiguous public paths")
    _check_license_files(files, PROJECT.get("license"))
    _check_attribution(files.get("LICENSE", b""), PROJECT.get("authors"))
    if PROJECT.get("urls") != PROJECT_URLS:
        raise ValueError("Review project URLs before building")
    if not TARGET_SYSTEMS <= set(PROJECT["classifiers"]) <= REVIEWED_CLASSIFIERS:
        raise ValueError(
            "Review platform coverage and classifiers against the PyPI classifier list"
        )
    if PROJECT.get("optional-dependencies") or any(
        dep.lower().startswith(("pywin32", "dwg-docx-writer")) for dep in PROJECT["dependencies"]
    ):
        raise ValueError("The writer must be bundled without a separate runtime dependency")
    _check_description(files[PROJECT["readme"]], STEM)
    for name, data in files.items():
        if name.endswith(".md"):
            _check_links(name, data, files)
    return files


def _check_license_files(files, declaration):
    """Pin the reviewed notice alongside the font. Permission requires separate review."""
    if declaration != LICENSE_EXPRESSION or PROJECT.get("license-files") != LICENSE_FILES:
        raise ValueError("Expected MIT code, Rust notices and OFL font terms")
    if not all(files.get(name, b"").strip() for name in (*LICENSE_FILES, FONT)):
        raise ValueError("Expected nonempty license files")
    notice = files["FONT-LICENSE.txt"].replace(b"\r\n", b"\n")
    if hashlib.sha256(notice).hexdigest() != FONT_NOTICE_DIGEST:
        raise ValueError("Review the font copyright and complete OFL notice before changing it")


def _check_attribution(data, authors):
    """Require the reviewed MIT text and one matching public handle, without contact data."""
    if authors != [{"name": "SuigintouAi"}]:
        raise ValueError("Review the public author identity")
    normalized = b" ".join(data.split())
    if (
        hashlib.sha256(normalized).hexdigest()
        != "a5a8b291c6e48949655ead913a85ac2dc4658e03e9c3e3894fd1c0a7b59d2b79"
    ):
        raise ValueError("Review MIT license text and attribution")


def _check_description(data, stem):
    text = data.decode("utf8")
    if not all(f"{stem}-{tag}.whl" in text for tag in PLATFORMS):
        raise ValueError("Missing current wheel filename in package instructions")
    for url in re.findall(r"\]\(([^)\s]+)\)", text):
        if not url.startswith(("https://", "#")):
            raise ValueError("Package description needs a standalone link: " + url)


def _check_links(name, data, files):
    approved = set(PROJECT_URLS.values()) | UPSTREAM_URLS
    if name in {"README.md", "README.en.md", "README.zh-CN.md", "CHANGELOG.md"}:
        approved.add(f"{REPOSITORY}/releases/tag/v0.1.0")
        approved.add(f"{REPOSITORY}/releases/tag/v0.2.0")
    if name == "docs/files.md":
        approved.update(f"{REPOSITORY}/blob/main/{path}" for path in REPOSITORY_ONLY)
    approved.update(
        f"{REPOSITORY}/blob/main/{path}"
        for path in files
        if path.endswith(".md") or path == "LICENSE"
    )
    for url in re.findall(r"\]\(([^)\s]+)\)", data.decode("utf8")):
        if url.startswith("#"):
            continue
        if url.startswith(("https://", "http://")):
            if (name == PROJECT["readme"] or "github.com" in url.lower()) and url not in approved:
                raise ValueError(f"Unreviewed external link in {name}")
            continue
        target = posixpath.join(posixpath.dirname(name), url.partition("#")[0])
        if posixpath.normpath(target) not in files:
            raise ValueError(f"Unpublished link in {name}: {url}")


def stage(folder, files):
    folder.mkdir(parents=True, exist_ok=False)
    for name, raw in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
    print("Staged", len(files), "reviewed files")


def _license_metadata(info):
    if (
        info.get_all("License-File", []) != LICENSE_FILES
        or info.get_all("License-Expression") != [LICENSE_EXPRESSION]
        or "License" in info
    ):
        raise ValueError("Unexpected license declaration")


def _project_url_metadata(info):
    expected = sorted(f"{label}, {url}" for label, url in PROJECT_URLS.items())
    if sorted(info.get_all("Project-URL", [])) != expected:
        raise ValueError("Unexpected project links in package metadata")


def _metadata(raw, files):
    info = BytesParser(policy=policy.default).parsebytes(raw)
    expected = {
        "Name": PROJECT["name"],
        "Author": PROJECT["authors"][0]["name"],
        "Version": PROJECT["version"],
        "Summary": PROJECT["description"],
        "Keywords": ",".join(PROJECT["keywords"]),
        "Description-Content-Type": "text/markdown; charset=UTF-8; variant=GFM",
    }
    for key, value in expected.items():
        if info.get_all(key) != [value]:
            raise ValueError("Wrong metadata field " + key)
    allowed = {
        "Metadata-Version",
        "Classifier",
        "Requires-Python",
        "Requires-Dist",
        "License-Expression",
        "License-File",
        "Project-URL",
    }
    unexpected = set(info.keys()) - expected.keys() - allowed
    if unexpected:
        raise ValueError(f"Review additional distribution fields: {sorted(unexpected)}")
    _project_url_metadata(info)
    if sorted(info.get_all("Classifier", [])) != sorted(PROJECT["classifiers"]):
        raise ValueError("Unexpected classifiers")
    python = info.get_all("Requires-Python", [])
    if len(python) != 1 or sorted(python[0].replace(" ", "").split(",")) != sorted(
        PROJECT["requires-python"].split(",")
    ):
        raise ValueError("Wrong Python requirement")
    if sorted(info.get_all("Requires-Dist", [])) != sorted(PROJECT["dependencies"]):
        raise ValueError("Unexpected runtime requirements")
    _license_metadata(info)
    readme = files[PROJECT["readme"]].decode("utf8").replace("\r\n", "\n")
    payload = info.get_payload(decode=True).decode("utf8").replace("\r\n", "\n")
    if payload.rstrip() != readme.rstrip():
        raise ValueError("Unexpected distribution description")


def _compare(entries, source, generated):
    expected = source.keys() | generated
    if set(entries) != expected:
        raise ValueError(f"Distribution manifest mismatch: {expected ^ entries.keys()}")
    for key, value in source.items():
        if entries[key] != value:
            raise ValueError("Changed source " + key)
    for key in generated:
        _text(key, entries[key])


def _report(kind, path, entries):
    print(kind, "OK", len(entries), "files", hashlib.sha256(path.read_bytes()).hexdigest())


def _extension(name, blob):
    """Reject mismatched platforms and local build paths without importing the binary."""
    if name.endswith(".pyd"):
        offset = int.from_bytes(blob[60:64], "little")
        valid = blob.startswith(b"MZ") and blob[offset : offset + 6] == b"PE\0\0\x64\x86"
    else:
        valid = blob.startswith(b"\x7fELF\x02\x01") and blob[16:20] == b"\x03\0\x3e\0"
    if not valid or b"PyInit__native" not in blob:
        raise ValueError("Unexpected writer binary or architecture")
    for encoding in ("utf-8", "utf-16-le"):
        for marker in ("_private", str(ROOT), ROOT.as_posix(), str(Path.home())):
            if marker.lower().encode(encoding) in blob.lower():
                raise ValueError("Local build path in native writer")
    if re.search(rb"(?i)(?:[a-z]:[\\/](?!/)|/(?:home|users)/)", blob):
        raise ValueError("Review absolute paths in native writer")


def check(path, files=None):
    files = public_files() if files is None else files
    source = {k[4:]: v for k, v in files.items() if k.startswith(f"src/{NAME}/")}
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if archive.comment or any(m.comment or m.extra for m in archive.infolist()):
            raise ValueError("Unexpected wheel comments or extra metadata")
        if archive.testzip() is not None or len(set(names)) != len(names):
            raise ValueError("Damaged or duplicated wheel member")
        entries = {k: archive.read(k) for k in names}
    header = STEM + ".dist-info/"
    generated = {header + k for k in ("WHEEL", "METADATA", "RECORD")}
    for name in LICENSE_FILES:
        source[header + "licenses/" + name] = files[name]
    wheel = BytesParser(policy=policy.default).parsebytes(entries[header + "WHEEL"])
    tag = wheel.get("Tag")
    if (
        tag not in PLATFORMS
        or wheel.get_all("Tag") != [tag]
        or wheel.get_all("Root-Is-Purelib") != ["false"]
        or path.name != f"{STEM}-{tag}.whl"
    ):
        raise ValueError("Unexpected wheel compatibility tags")
    native = f"{NAME}/{PLATFORMS[tag]}"
    _extension(native, entries.get(native, b""))
    source[native] = entries[native]
    _compare(entries, source, generated)
    _metadata(entries[header + "METADATA"], files)
    _check_record(entries, header + "RECORD")
    _report("Wheel", path, entries)


def _check_record(entries, rec):
    rows = list(csv.reader(io.StringIO(entries[rec].decode("utf8"))))
    if len(rows) != len(entries) or {a for a, b, c in rows} != entries.keys():
        raise ValueError("Wheel manifest mismatch")
    for f, h, n in rows:
        if f == rec:
            if h or n:
                raise ValueError("RECORD must not hash itself")
            continue
        digest = base64.urlsafe_b64encode(hashlib.sha256(entries[f]).digest()).decode().rstrip("=")
        if h != "sha256=" + digest or str(len(entries[f])) != n:
            raise ValueError("Record mismatch " + f)


def _read_tar(path, expected):
    prefix = STEM + "/"
    dirs = {str(p) for name in expected for p in PurePosixPath(prefix + name).parents}
    entries = {}
    seen = set()
    with tarfile.open(path, "r:gz") as archive:
        for member in archive:
            if member.uname or member.gname or member.pax_headers.keys() - {"mtime", "path"}:
                raise ValueError("Unexpected source archive identity or extra metadata")
            if member.name in seen:
                raise ValueError("Repeated archive member " + member.name)
            seen.add(member.name)
            if member.isdir() and member.name in dirs and member.name != ".":
                continue
            name = member.name.removeprefix(prefix)
            if not member.isfile() or member.name == name or name not in expected:
                raise ValueError("Unexpected archive member " + member.name)
            entries[name] = archive.extractfile(member).read()
    return entries


def check_sdist(path, files):
    if path.name != STEM + ".tar.gz":
        raise ValueError("Unexpected source archive name")
    entries = _read_tar(path, files.keys() | {"PKG-INFO"})
    _compare(entries, files, {"PKG-INFO"})
    _metadata(entries["PKG-INFO"], files)
    _report("Source", path, entries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path, nargs="?")
    parser.add_argument("--sdist", type=Path)
    staging = parser.add_mutually_exclusive_group()
    staging.add_argument("--stage", type=Path, help="Copy reviewed build inputs to a new directory")
    staging.add_argument(
        "--stage-repository", type=Path, help="Copy reviewed Git files to a new directory"
    )
    parser.add_argument(
        "--require-license", action="store_true", help="Require license packaging in both archives"
    )
    args = parser.parse_args()
    if not (args.wheel or args.sdist or args.stage or args.stage_repository):
        parser.error("provide a wheel, --sdist, --stage or --stage-repository")
    files = public_files()
    if args.require_license and not (args.wheel and args.sdist and "LICENSE" in files):
        parser.error("--require-license needs a wheel, --sdist and a declared LICENSE")
    if args.wheel:
        check(args.wheel, files)
    if args.sdist:
        check_sdist(args.sdist, files)
    if args.stage:
        stage(args.stage, files)
    if args.stage_repository:
        stage(args.stage_repository, repository_files(files))


if __name__ == "__main__":
    main()
