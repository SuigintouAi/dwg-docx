//! Write one embedded drawing to memory and re-open it before returning to Python.
#![forbid(unsafe_code)]
use cfb::{CompoundFile, Version};
use pyo3::{exceptions::PyValueError, prelude::*, types::PyBytes};
use std::io::{self, Cursor, Read, Seek, Write};
const CAP: usize = 64 << 20;
const CID: &str = "0063bc47-a0c5-44bc-acc3-50962ca5e9c2";
const OLE: &[u8] = &[1, 0, 0, 2, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0];
const INFO: &[u8] = &[0, 0, 3, 0, 4, 0];
fn guard(ok: bool, why: &'static str) -> io::Result<()> {
    if ok {
        Ok(())
    } else {
        Err(io::Error::new(io::ErrorKind::InvalidData, why))
    }
}
fn start<T: Read + Write + Seek>(storage: T) -> io::Result<CompoundFile<T>> {
    let mut c = CompoundFile::create_with_version(Version::V3, storage)?;
    c.set_storage_clsid(
        "/",
        CID.parse()
            .map_err(|_| io::Error::other("invalid class ID"))?,
    )?;
    for (name, bytes) in [("\x01Ole", OLE), ("\x03ObjInfo", INFO)] {
        let mut s = c.create_new_stream(name)?;
        s.write_all(bytes)?;
        s.flush()?;
    }
    Ok(c)
}
fn check(buf: &[u8], data: &[u8]) -> io::Result<()> {
    guard(!data.is_empty() && data.len() <= CAP, "size")?;
    let mut c = CompoundFile::open_strict(Cursor::new(buf))?;
    guard(
        c.version() == Version::V3 && c.root_entry().clsid().to_string() == CID,
        "root",
    )?;
    guard(c.read_root_storage().count() == 3, "directory")?;
    let mut block = [0u8; 65536];
    for (name, want) in [("\x01Ole", OLE), ("\x03ObjInfo", INFO), ("Contents", data)] {
        let e = c.entry(name)?;
        guard(
            e.name() == name && e.is_stream() && e.len() == want.len() as u64,
            "stream",
        )?;
        let mut s = c.open_stream(name)?;
        for part in want.chunks(block.len()) {
            s.read_exact(&mut block[..part.len()])?;
            guard(part == &block[..part.len()], "payload")?;
        }
    }
    Ok(())
}
fn build(data: &[u8]) -> io::Result<Vec<u8>> {
    guard(!data.is_empty() && data.len() <= CAP, "size")?;
    let mut c = start(Cursor::new(Vec::with_capacity(
        data.len() + data.len() / 100 + 8192,
    )))?;
    {
        let mut stream = c.create_new_stream("Contents")?;
        stream.write_all(data)?;
        stream.flush()?;
    }
    c.flush()?;
    let buf = c.into_inner().into_inner();
    check(&buf, data)?;
    Ok(buf)
}

#[pyfunction]
fn build_ole<'py>(py: Python<'py>, data: &Bound<'py, PyBytes>) -> PyResult<Bound<'py, PyBytes>> {
    let bytes = data.as_bytes();
    let blob = py
        .detach(|| build(bytes))
        .map_err(|_| PyValueError::new_err("CFB build refused"))?;
    Ok(PyBytes::new(py, &blob))
}

#[pymodule]
fn _native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add("API_VERSION", 1)?;
    m.add_function(wrap_pyfunction!(build_ole, m)?)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sizes_and_stream_boundaries() {
        assert!(build(&[]).is_err());
        for n in [1, 63, 64, 65, 511, 512, 513, 4095, 4096, 4097, 7_085_568] {
            let data = vec![42; n];
            let blob = build(&data).unwrap();
            check(&blob, &data).unwrap();
            assert!(check(&blob, &vec![43; n]).is_err());
            assert!(check(&blob[..512], &data).is_err());
        }
    }

    #[test]
    fn rejects_oversized_input() {
        assert!(build(&vec![0; CAP + 1]).is_err());
    }
}
