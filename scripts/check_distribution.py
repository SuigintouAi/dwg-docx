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
EGG = f"src/{NAME}.egg-info/"
REPOSITORY = "https://github.com/SuigintouAi/dwg-docx"
PROJECT_URLS = {
    "Homepage": REPOSITORY,
    "Source": REPOSITORY + "/tree/main",
    "Issues": REPOSITORY + "/issues",
}
# Project subset reviewed against https://pypi.org/classifiers/ before publishing.
REVIEWED_CLASSIFIERS = {
    "Development Status :: 4 - Beta",
    "License :: OSI Approved :: MIT License",
    "Operating System :: Microsoft :: Windows",
    "Programming Language :: Python :: 3 :: Only",
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: Implementation :: CPython",
    "Topic :: Office/Business :: Office Suites",
    "Topic :: Scientific/Engineering",
}
UPSTREAM_URLS = {
    "https://github.com/monozukuri-ai/ezdwg",
    "https://github.com/matplotlib/matplotlib",
    "https://github.com/numpy/numpy",
    "https://github.com/python-pillow/Pillow",
    "https://github.com/lxml/lxml",
    "https://github.com/decalage2/olefile",
    "https://github.com/mhammond/pywin32",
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
    if name not in {"LICENSE", SAMPLE} and path.suffix not in {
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
    if name == SAMPLE:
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
    if not set(PROJECT["classifiers"]) <= REVIEWED_CLASSIFIERS:
        raise ValueError("Review new classifiers against the PyPI classifier list")
    _check_description(files[PROJECT["readme"]], STEM)
    for name, data in files.items():
        if name.endswith(".md"):
            _check_links(name, data, files)
    return files


def _check_license_files(files, declaration):
    """Check the file layout only. Permission to distribute requires separate review."""
    if declaration is None and "LICENSE" not in files:
        return
    if declaration != {"file": "LICENSE"} or not files.get("LICENSE", b"").strip():
        raise ValueError("Expected a nonempty LICENSE in the manifest and project metadata")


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
    if f"{stem}-py3-none-any.whl" not in text:
        raise ValueError("Missing current wheel filename in package instructions")
    for url in re.findall(r"\]\(([^)\s]+)\)", text):
        if not url.startswith(("https://", "#")):
            raise ValueError("Package description needs a standalone link: " + url)


def _check_links(name, data, files):
    approved = set(PROJECT_URLS.values()) | UPSTREAM_URLS
    if name in {"README.md", "README.en.md", "README.zh-CN.md", "CHANGELOG.md"}:
        approved.add(f"{REPOSITORY}/releases/tag/v0.1.0")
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


def _license_metadata(info, license_data):
    expected = ["LICENSE"] if license_data else []
    if info.get_all("License-File", []) != expected or "License-Expression" in info:
        raise ValueError("Unexpected license declaration for this build backend")
    values = info.get_all("License", [])
    if not license_data and values:
        raise ValueError("Unexpected license metadata")
    if license_data and (len(values) != 1 or values[0].split() != license_data.decode().split()):
        raise ValueError("License metadata differs from LICENSE")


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
        "Description-Content-Type": "text/markdown",
    }
    for key, value in expected.items():
        if info.get_all(key) != [value]:
            raise ValueError("Wrong metadata field " + key)
    allowed = {
        "Metadata-Version",
        "Classifier",
        "Requires-Python",
        "Requires-Dist",
        "License",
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
    if len(python) != 1 or sorted(python[0].split(",")) != sorted(
        PROJECT["requires-python"].split(",")
    ):
        raise ValueError("Wrong Python requirement")
    if sorted(info.get_all("Requires-Dist", [])) != sorted(PROJECT["dependencies"]):
        raise ValueError("Unexpected runtime requirements")
    _license_metadata(info, files.get("LICENSE"))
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
    generated = {header + k for k in ("WHEEL", "METADATA", "RECORD", "top_level.txt")}
    if "LICENSE" in files:
        source[header + "LICENSE"] = files["LICENSE"]
    _compare(entries, source, generated)
    _metadata(entries[header + "METADATA"], files)
    wheel = BytesParser(policy=policy.default).parsebytes(entries[header + "WHEEL"])
    if wheel.get_all("Tag") != ["py3-none-any"] or wheel.get_all("Root-Is-Purelib") != ["true"]:
        raise ValueError("Unexpected wheel compatibility tags")
    if entries[header + "top_level.txt"].decode().split() != [NAME]:
        raise ValueError("Unexpected import name")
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
    egg = {
        EGG + k
        for k in (
            "PKG-INFO",
            "SOURCES.txt",
            "dependency_links.txt",
            "requires.txt",
            "top_level.txt",
        )
    }
    generated = egg | {"PKG-INFO", "setup.cfg"}
    entries = _read_tar(path, files.keys() | generated)
    _compare(entries, files, generated)
    for name in ("PKG-INFO", EGG + "PKG-INFO"):
        _metadata(entries[name], files)
    if entries[EGG + "top_level.txt"].decode().split() != [NAME]:
        raise ValueError("Unexpected source import name")
    listed = entries[EGG + "SOURCES.txt"].decode("utf8").splitlines()
    if sorted(listed) != sorted(files.keys() | egg):
        raise ValueError("Unexpected source index")
    if entries[EGG + "dependency_links.txt"].strip():
        raise ValueError("Unexpected dependency links")
    if sorted(entries[EGG + "requires.txt"].decode().splitlines()) != sorted(
        PROJECT["dependencies"]
    ):
        raise ValueError("Unexpected source requirements")
    if entries["setup.cfg"].decode().split() != "[egg_info] tag_build = tag_date = 0".split():
        raise ValueError("Unexpected generated setup configuration")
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
