"""Main-part OPC access. Preserve unrelated payloads and avoid extracting ZIP paths."""

import errno
import io
import os
import posixpath
import tempfile
import warnings
import zipfile
import zlib
from functools import cached_property
from pathlib import Path
from urllib.parse import unquote

from lxml import etree as E

from . import _limits
from ._template import CT, PR, R, W
from .errors import DocumentError

MAIN = "word/document.xml"
RELS = "word/_rels/document.xml.rels"
TYPES = "[Content_Types].xml"


def xml(data):
    parser = E.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False)
    try:
        elem = E.fromstring(data, parser)
    except E.XMLSyntaxError as e:
        raise DocumentError("Invalid document XML") from e
    if elem.getroottree().docinfo.doctype:
        raise DocumentError("Unsupported document type declaration")
    return elem


def output_path(file):
    dest = Path(file).absolute()
    if os.path.lexists(dest):
        raise _conflict(dest)
    if not dest.parent.is_dir():
        raise FileNotFoundError(dest.parent)
    return dest


def _conflict(dest):
    return FileExistsError(errno.EEXIST, "Output already exists", os.fspath(dest))


class _CleanupWarning(RuntimeWarning):
    """A complete destination and its leftover temporary name refer to the same file."""

    def __init__(self, dest, tmp):
        super().__init__(f"Output committed. Could not remove temporary hard link {tmp.name}")
        self.completed_paths = (dest,)
        self.temporary_path = tmp


def _commit(tmp, dest):
    try:
        if os.name == "nt":
            os.rename(tmp, dest)
        else:
            os.link(tmp, dest)
    except OSError as exc:
        if isinstance(exc, FileExistsError) or os.path.lexists(dest):
            raise _conflict(dest) from exc
        raise


def publish(dest, data):
    """Publish a complete file exclusively. Existing output always wins a race."""
    f = tempfile.NamedTemporaryFile(prefix=".dwg-", dir=dest.parent, delete=False)
    tmp = Path(f.name)
    try:
        with f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        _commit(tmp, dest)
    except BaseException as primary:
        try:
            tmp.unlink(missing_ok=True)
        except OSError as cleanup:
            primary.add_note(f"Temporary file cleanup failed for {tmp}: {cleanup}")
        raise
    # The destination already exists. Never retry, roll back or report a failed write.
    if os.name != "nt":
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            warnings.warn(_CleanupWarning(dest, tmp), stacklevel=2)


def fresh(prefix, used, start=1, suffix=""):
    index = start
    while f"{prefix}{index}{suffix}" in used:
        index += 1
    return f"{prefix}{index}{suffix}"


def _part_name(target, base):
    raw = unquote(target)
    if not raw or raw.startswith("//") or any(c in raw for c in ("\\", ":", "?", "#", "\0")):
        raise DocumentError("Unsupported relationship target")
    name = posixpath.normpath(raw[1:] if raw.startswith("/") else posixpath.join(base, raw))
    if name == ".." or name.startswith("../"):
        raise DocumentError("Relationship target outside package")
    return name


def _internal_targets(relationships, base):
    if relationships.tag != "{" + PR + "}Relationships":
        raise DocumentError("Invalid package relationships")
    for rel in relationships.findall("{" + PR + "}Relationship"):
        if rel.get("TargetMode", "Internal") == "External":
            continue
        path = rel.get("Target", "").partition("#")[0]
        if path:
            yield _part_name(path, base).casefold()


class Package:
    def __init__(self, data: bytes):
        if len(data) > _limits.DOCX_BYTES:
            raise DocumentError(f"DOCX exceeds {_limits.DOCX_BYTES} bytes", code="docx-too-large")
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                names = z.namelist()
                _limits.check_package(len(names), sum(i.file_size for i in z.infolist()))
                if len(set(x.casefold() for x in names)) != len(names) or any(
                    n.startswith("/") or "\\" in n or ".." in n.split("/") for n in names
                ):
                    raise DocumentError("Ambiguous ZIP part name")
                if any(i.flag_bits & 1 for i in z.infolist()):
                    raise DocumentError("Encrypted ZIP members are unsupported")
                self.parts = {k: z.read(k) for k in names}
        except (zipfile.BadZipFile, NotImplementedError, zlib.error, EOFError) as exc:
            raise DocumentError("Unreadable DOCX") from exc
        if not {MAIN, TYPES, "_rels/.rels"} <= self.parts.keys():
            raise DocumentError("Expected a conventional DOCX package")
        root = xml(self.parts["_rels/.rels"])
        main = [
            rel
            for rel in root.findall("{" + PR + "}Relationship")
            if rel.get("Type") == R + "/officeDocument"
        ]
        if (
            root.tag != "{" + PR + "}Relationships"
            or len(main) != 1
            or main[0].get("TargetMode", "Internal") != "Internal"
            or _part_name(main[0].get("Target", ""), "") != MAIN
        ):
            raise DocumentError("Expected a unique internal Word main document")
        self.document = xml(self.parts[MAIN])
        bodies = self.document.findall("{" + W + "}body")
        self.types = xml(self.parts[TYPES])
        self.rels = (
            xml(self.parts[RELS])
            if RELS in self.parts
            else E.Element("{" + PR + "}Relationships", nsmap={None: PR})
        )
        if (
            self.document.tag != "{" + W + "}document"
            or len(bodies) != 1
            or self.rels.tag != "{" + PR + "}Relationships"
            or self.types.tag != "{" + CT + "}Types"
        ):
            raise DocumentError("Unsupported DOCX schema")
        self.body = bodies[0]
        self.by_id = {}
        for rel in self.rels.findall("{" + PR + "}Relationship"):
            key = rel.get("Id")
            if not key or key in self.by_id:
                raise DocumentError("Missing or duplicate relationship ID")
            self.by_id[key] = rel

    def writable(self):
        if any(
            n.lower().startswith("_xmlsignatures/") or n.lower().endswith("vbaproject.bin")
            for n in self.parts
        ) or any("macroenabled" in e.get("ContentType", "").lower() for e in self.types):
            raise DocumentError("Cannot modify signed or macro-enabled documents")

    def target(self, key, kind):
        link = self.by_id.get(key)
        if link is not None and link.get("TargetMode", "Internal") != "Internal":
            raise DocumentError(f"Expected an internal {kind} relationship", code="external-target")
        if link is None or link.get("Type") != R + "/" + kind:
            raise DocumentError("Unknown or mismatched relationship", code="invalid-relationship")
        part = _part_name(link.get("Target", ""), "word")
        if part not in self.parts:
            raise DocumentError("Missing document part")
        return part

    @cached_property
    def _reserved_targets(self):
        # Relationship IDs are local, but even missing targets reserve package-wide names.
        # Only the main relationships change during insertion. New targets are in parts.
        targets = set(_internal_targets(self.rels, "word"))
        for name, data in self.parts.items():
            folder, leaf = posixpath.split(name)
            base, container = posixpath.split(folder)
            if name != RELS and container.lower() == "_rels" and leaf.lower().endswith(".rels"):
                targets.update(_internal_targets(xml(data), base))
        return targets

    def attach(self, prefix, suffix, kind, mime, data):
        occupied = self._reserved_targets.union(k.casefold() for k in self.parts)
        occupied.update(unquote(x.get("PartName", "")).lstrip("/").casefold() for x in self.types)
        part = fresh("word/" + prefix.lower(), occupied, suffix=suffix)
        part = "word/" + prefix + part[len("word/" + prefix) :]
        reserved = {
            value
            for node in self.document.iter()
            for key, value in node.attrib.items()
            if key.startswith("{" + R + "}")
        }
        rid = fresh("rId", self.by_id.keys() | reserved)
        self.by_id[rid] = E.SubElement(
            self.rels, "{" + PR + "}Relationship", Id=rid, Target=part[5:], Type=R + "/" + kind
        )
        E.SubElement(self.types, "{" + CT + "}Override", PartName="/" + part, ContentType=mime)
        self.parts[part] = data
        return rid

    def encode(self, *, added=False):
        self.writable()
        changed = {MAIN: self.document}
        if added:
            changed.update({TYPES: self.types, RELS: self.rels})
        parts = {name: blob for name, blob in self.parts.items() if name not in changed}
        for name, element in changed.items():
            parts[name] = E.tostring(
                element.getroottree(), xml_declaration=True, encoding="utf-8", standalone=True
            )
        _limits.check_package(len(parts), sum(map(len, parts.values())))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for name, blob in parts.items():
                z.writestr(name, blob)
        return buf.getvalue()
