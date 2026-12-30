"""Windows IStorage reference for independent acceptance. Never part of dwg_docx."""

from __future__ import annotations

import contextlib
import gc
from collections.abc import Mapping
from typing import Any
from uuid import UUID

from dwg_docx.errors import StorageError as CadOleError

DEFAULT_PROGID = "AutoCAD.Drawing"
OLE_STREAM = bytes.fromhex("0100000208000000000000000000000000000000")
OBJINFO_STREAM = bytes.fromhex("000003000400")
_STGM_READ = 32
_STGM_CREATE = 18 | 4096
_STGM_SHARE_EXCLUSIVE = 16


def _canonical_clsid(value: str) -> str:
    try:
        guid = UUID(value)
    except (ValueError, AttributeError, TypeError) as exc:
        raise CadOleError("invalid AutoCAD Drawing CLSID") from exc
    if not guid.int:
        raise CadOleError("empty AutoCAD Drawing CLSID")
    return "{" + str(guid).upper() + "}"


def _load_pythoncom():
    """Import ``pythoncom`` plus the module its STATSTG conversion needs.

    pywintypes converts the FILETIME fields of every ``IStorage.Stat()`` /
    ``IEnumSTATSTG.Next()`` result through the pure-Python ``win32timezone``
    module.  The import is stated explicitly here (not only implied inside
    pywintypes) so a PyInstaller build of this package always bundles it;
    without it every Stat/EnumElements call in the frozen worker fails with
    ``No module named 'win32timezone'``.
    """
    import pythoncom
    import win32timezone  # noqa: F401

    return pythoncom


def _new_lockbytes(data: bytes = b""):
    """Create an in-memory ``ILockBytes``, optionally pre-filled with data."""
    pythoncom = _load_pythoncom()
    lockbytes = pythoncom.CreateILockBytesOnHGlobal(None, True)
    if data:
        lockbytes.WriteAt(0, data)
    return lockbytes


def _lockbytes_bytes(lockbytes) -> bytes:
    """Read the committed byte length back from an in-memory ``ILockBytes``."""
    size = lockbytes.Stat(0)[2]
    if size <= 0:
        return b""
    return bytes(lockbytes.ReadAt(0, size))


@contextlib.contextmanager
def _memory_storage(ole_bin: bytes):
    """Open ``ole_bin`` as an in-memory CFB root storage (no disk file)."""
    pythoncom = _load_pythoncom()
    lockbytes = _new_lockbytes(ole_bin)
    storage = None
    try:
        storage = pythoncom.StgOpenStorageOnILockBytes(lockbytes, None, _STGM_READ, 0)
        yield storage
    finally:
        storage = None
        lockbytes = None
        gc.collect()


def _clsid_iid(clsid: str):
    pythoncom = _load_pythoncom()
    try:
        import pywintypes

        return pywintypes.IID(clsid)
    except (AttributeError, ImportError):
        return pythoncom.MakeIID(clsid)


def _walk_storage(node: Any, prefix: str, streams: dict[str, bytes]) -> None:
    """Flatten one storage tree; every enum/child/stream is released promptly."""
    enum = node.EnumElements()
    try:
        while True:
            element = enum.Next(1)
            if not element:
                break
            stat = element[0]
            if stat[1] == 1:
                child = node.OpenStorage(stat[0], None, _STGM_READ, None, 0)
                try:
                    _walk_storage(child, prefix + stat[0] + "/", streams)
                finally:
                    child = None
            else:
                stream = node.OpenStream(stat[0], None, _STGM_SHARE_EXCLUSIVE, 0)
                try:
                    size = stat[2]
                    streams[prefix + stat[0]] = bytes(stream.Read(size)) if size > 0 else b""
                finally:
                    stream = None
    finally:
        enum = None


def read_bin_streams(ole_bin: bytes) -> dict[str, bytes]:
    """Flatten an OLE CFB payload into ``{stream_name: bytes}``.

    Parsing happens through an in-memory ``ILockBytes``; no ``ole.bin``
    temporary file (and no system Temp entry) is ever created.
    """
    streams: dict[str, bytes] = {}
    try:
        with _memory_storage(ole_bin) as storage:
            _walk_storage(storage, "", streams)
    except CadOleError:
        raise
    except Exception as exc:
        raise CadOleError(f"cannot read the OLE compound file: {exc}") from exc
    return streams


def read_root_clsid(ole_bin: bytes) -> str:
    """Return the CFB root storage CLSID as ``{...}`` (empty when unset)."""
    try:
        with _memory_storage(ole_bin) as storage:
            clsid = storage.Stat()[8]
    except CadOleError:
        raise
    except Exception as exc:
        raise CadOleError(f"cannot read the OLE compound file: {exc}") from exc
    text = str(clsid) if clsid else ""
    if text in ("", "{00000000-0000-0000-0000-000000000000}"):
        return ""
    return text


def build_ole_bin(dwg: bytes, clsid: str) -> bytes:
    """Build a clean native AutoCAD OLE bin with ``Contents = dwg``.

    The two marker streams are the constants observed across every real
    ``AutoCAD.Drawing.19/.25`` object inspected in the PoC.  The root CLSID is
    set on the same in-memory storage that holds the streams (no
    "write file, reopen, then set class"), and the output is verified
    (streams, byte-identical Contents, root CLSID) before returning.
    """
    clsid = _canonical_clsid(clsid)
    streams = {"\x01Ole": OLE_STREAM, "\x03ObjInfo": OBJINFO_STREAM, "Contents": dwg}
    try:
        built = _build_memory_cfb(streams, clsid)
    except CadOleError:
        raise
    except Exception as exc:
        raise CadOleError(f"cannot build the OLE compound file: {exc}") from exc
    check = read_bin_streams(built)
    if check != streams:
        raise CadOleError(f"build_ole_bin self-check failed: stream mismatch {sorted(check)}")
    if _canonical_clsid(read_root_clsid(built)) != clsid:
        raise CadOleError(f"build_ole_bin self-check failed: root CLSID != {clsid}")
    return built


def _build_memory_cfb(streams: Mapping[str, bytes], clsid: str) -> bytes:
    """Create the three-stream root storage in memory and return its bytes."""
    pythoncom = _load_pythoncom()
    lockbytes = _new_lockbytes()
    try:
        storage = pythoncom.StgCreateDocfileOnILockBytes(lockbytes, _STGM_CREATE, 0)
        try:
            for name, data in streams.items():
                stream = storage.CreateStream(name, _STGM_CREATE, 0)
                try:
                    stream.Write(data)
                finally:
                    stream = None
            storage.SetClass(_clsid_iid(clsid))
            storage.Commit(0)
        finally:
            storage = None
        return _lockbytes_bytes(lockbytes)
    finally:
        lockbytes = None
        gc.collect()


def main() -> None:
    """Compare the reference storage, Rust bytes and both readers in memory."""
    from dwg_docx._template import CID
    from dwg_docx._writer import select_writer
    from dwg_docx.extract import read_contents

    write = select_writer()
    lengths = (256, 4095, 4096, 4097, 65536, 7_085_568)
    for size in lengths:
        data = b"AC1032" + bytes(5) + b"X" * (size - 11)
        reference = build_ole_bin(data, CID)
        rust = write(data)
        expected = {"Contents": data, "\x01Ole": OLE_STREAM, "\x03ObjInfo": OBJINFO_STREAM}
        for blob in (reference, rust):
            if read_root_clsid(blob) != CID or read_bin_streams(blob) != expected:
                raise RuntimeError(f"Unexpected Windows storage at {size} bytes")
            if read_contents(blob) != data:
                raise RuntimeError(f"Unexpected recovered payload at {size} bytes")
    print(f"Windows IStorage and Rust agree on {len(lengths)} synthetic inputs.")


if __name__ == "__main__":
    main()
