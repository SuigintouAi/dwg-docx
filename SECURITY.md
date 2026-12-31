# 安全与隐私 · Security and privacy

[简体中文](#对外发送-docx-前) · [English](#before-sharing-a-docx) · [Extraction / 提取](docs/api.md#extract_dwgs)

只处理来源可信的文件。渲染子进程、文件大小限制和格式检查不能保证恶意输入安全。打开文档中的嵌入对象前，请确认来源。

## 对外发送 DOCX 前

隐藏图层或缩小显示框都不会从嵌入的 DWG 中删除数据。只要收件人拿到文档，就可能提取完整原图。

1. 在副本中检查隐藏或冻结的图层、图框、块属性、批注和文件属性。删除不应交付的内容，确认允许分享整个副本。
2. 用清理过的副本生成文档。向已有 DOCX 追加图纸时，原有对象仍会保留。
3. 交付前可用 `extract_dwgs` 将最终文档中支持的图纸提取到新目录，逐份复核。它不会检查文档里所有类型的附件，也不负责自动脱敏。若只允许分享预览，请只交付经核对的静态图片，避免嵌入原图。

## 报告安全问题

如果发现文件覆盖、意外访问外部资源或信息泄露等风险，请先查看仓库的 Security 页面。若提供 **Report a vulnerability**，请通过该入口私下说明受影响版本、现象及最小复现步骤。若该入口不可用，请只请求私下联系渠道，公开讨论中不要提供敏感细节。不要附上实际业务数据或凭据。

## Before sharing a DOCX

Recipients can extract the complete DWG. Hiding layers or resizing the preview leaves the underlying drawing intact. Review a copy, including hidden layers, title blocks, attributes and file properties. Remove sensitive data before embedding. Existing objects remain when you append a drawing.

Extract the supported drawings from the final document into a fresh directory with `extract_dwgs` and review each one. The library cannot sanitize a drawing or audit every attachment. If recipients may only see a preview, share a reviewed static image without the embedded DWG.

## Reporting security issues

Use trusted inputs. Rendering in a separate process does not make untrusted files safe. If the repository offers **Report a vulnerability** under Security, use it to send a minimal, sanitized report privately. Otherwise, request a private reporting channel without disclosing sensitive details. Keep real documents, access tokens and identifying information out of public reports.
