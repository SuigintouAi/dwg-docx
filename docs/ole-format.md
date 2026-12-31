# How a DWG is stored in a DOCX · 一个 CAD 对象如何存进 DOCX

[English](#english) · [简体中文](#简体中文) · [API](api.md) · [Compatibility / 兼容范围](compatibility.md)

## English

In the main document, `w:object` pairs a VML shape with an `o:OLEObject` through `ShapeID`. Resolve both relationships from the document. Do not assume that an image and an attachment with matching numbers belong together.

The library creates `AutoCAD.Drawing` objects with root CLSID `{0063BC47-A0C5-44BC-ACC3-50962CA5E9C2}`. Older documents can have versioned ProgIDs such as `.19` and `.25` and other CLSIDs. Reading checks the embedded type, ProgID, internal relationship and DWG stream together.

| Root stream | Contents |
| --- | --- |
| `\x01Ole` | 20 bytes of native object flags |
| `\x03ObjInfo` | 6 bytes of object information |
| `Contents` | The complete original DWG bytes |

The PNG preview is a separate document part. A desktop edit can replace it with a WMF. Extraction reads `Contents` directly. Compare an unedited DWG byte for byte. In one set of 113 historical saves, the root timestamp could change while all three streams stayed identical. After editing, reopen the copy and verify the intended change, preview and retained properties. Reading should never activate a desktop application. Direct calls to close an object through its raw OLE vtable caused a native crash in earlier experiments.

## 简体中文

Word 正文中的 `w:object` 同时包含一个 VML 形状和一个 `o:OLEObject`。前者的 `v:imagedata` 指向预览，后者引用复合文件。`ShapeID` 与 VML 形状 ID 配对。两个关系 ID 都要在正文关系表中解析，媒体名和附件名没有固定的对应编号。

创建时使用 `AutoCAD.Drawing`，根 CLSID 为 `{0063BC47-A0C5-44BC-ACC3-50962CA5E9C2}`。这是已验证的兼容选择。历史文档还见过 `.19` 和 `.25` 后缀及其他 CLSID。读取时通过嵌入类型、ProgID、内置关系和 DWG 流判别，不要求所有历史对象采用新建时的 CLSID。

| 根数据流 | 作用 |
|---|---|
| `\x01Ole` | 20 字节原生对象标志，常量在 `writer/src/lib.rs` 中 |
| `\x03ObjInfo` | 6 字节对象信息 |
| `Contents` | 输入 DWG 的完整二进制内容 |

初始预览作为 PNG 媒体部件存放在复合文件之外。CAD 回写后可能变成 WMF。回提时使用 `Contents`，无需重新构图，也不从预览反推原图。

### 验收口径

- 未编辑时，以流中的 DWG 与源文件逐字节相等为准。另验预览、关系、尺寸和已有对象。
- 普通 Word 重存可能改变复合文件根目录时间戳。历史 113 份样本在普通重存后只有该时间字段变化，三条流相同。
- 修改图纸后应核验预期新增图元、原有选定属性、预览更新和保存后重开。修改后的图纸哈希自然会变化。
### Historical desktop experiment · 历史桌面实验

An early attempt to close objects through the raw OLE virtual table crashed a desktop process. The library reads stored data without activating objects.

早期试验曾因直接调用 OLE 虚表关闭对象而导致桌面进程崩溃。运行库直接读取存储数据，不激活桌面应用。
