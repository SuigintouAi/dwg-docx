# How the evidence was collected · 实验索引与证据强度

**Historical scope · 早期记录**　The table covers early experiments through P10. See [current compatibility](compatibility.md) and [later development](../CHANGELOG.md#development).

表格记录截至 P10 的早期实验。当前系统与验证条件见[兼容范围](compatibility.md)，后续修改与复验见[开发记录](../CHANGELOG.md#development)。

## English overview

An object visible during editing may disappear after saving. The key check was to close the report, reopen it and recover the intended change from the DWG. The experiments below trace this work in Chinese. The [bilingual development notes](../CHANGELOG.md#development) give the release context.

To repeat the check, use a trusted synthetic drawing and a clean environment. Verify the package digest and import location. Give the generator only the DWG. Keep reference previews and expected results separate. Check relationships, streams, extracted bytes, preview, size and warnings independently. Then use a copy on a desktop to add a recognizable entity, save, close, reopen and extract again. Record the software versions and any failures. Only share synthetic examples cleared for publication.

## 历史实验

本页用于解释设计由来。历史实验程序、P8 独立包、未来发布包分开记账。

| 阶段 | 问题与观察 | 对当前代码的影响 |
|---|---|---|
| 2026 年 9 月 | 直接注入内存不能证明保存。普通 Package 回写不符合要求。原生 OLE 的 Contents 替换、重开与回提通过 | 复合文件保留完整 DWG，初始预览作为独立文档部件 |
| P0–P3 | 用历史对象检查流和显示尺寸，在没有桌面启动的情况下完成第一张图 | 把生成、渲染、封装和复核拆开 |
| P4 | 实际编辑、更新、保存、重开。两种自动生成预览均可行 | 优先走 PNG，删除手工 WMF 前提 |
| P5、P5.1 | 原生插入同样受绘图区影响。只看页数会漏检 | 显示尺寸和原生尺寸分开管理 |
| P6 | 41 份保留样本，38 张简单轮廓，复杂图存在错误 | 扩大图元覆盖，加入诊断 |
| P6.1、P6.2 | 扩至 113 份，修正近空白嵌套块、样条和复杂标注，保留两张的警告 | 限定预览承诺，保存风险信息 |
| P7、P7.1-C | 调查本机应用、注册、字体和 Python 依赖，先进行隔离预检 | 独立预检与真实未安装系统分项记录 |
| B0、B1 | 选择断网虚拟机，准备中文 Windows Server 2022 的独立基线 | 只通过只读输入和单独输出介质交换文件，保留环境证据 |
| B2、B3 | 在未装两款桌面软件的虚拟机上各跑同一批 113 份，回提与输入一致。缺字和字体替代另测 | 确认离线技术路线，限制字体查找与替代 |
| B4 | 113 份 Word 阅读，另有 113 份普通重存。5 张图的 17 次实际编辑，包括对照与报告。自动方案在本机 5 张均容纳，另有一份表格通过 | 增加保守初始尺寸和可选编辑后修正 |
| P8 | 独立安装后 113 份重新生成和回提，PNG、尺寸、警告与 B4 自动方案一致。复核 2 份报告、17 组旧回写及 5 组尺寸参考 | 可以作为独立开发基线。未在 P8 重跑虚拟机或桌面编辑 |
| P10 离线 | 在本机和无 Word、无 AutoCAD 的 Windows Server 2022 x64 虚拟机分别离线安装同一开发 wheel。两次 68 项公开测试通过，113 份图纸的 PNG、尺寸、警告及回提结果一致，2 份报告、17 组旧回写与 5 组参考均相符 | 该阶段验证离线生成与处理能力。整包哈希不同，未验证公开来源安装 |
| P10 桌面 | 113 份 Word 普通重存通过。7 次实际编辑回提到新增圆，含 6 个 B4 对应案例和 1 个不同绘图区。14 份适配副本重开后内容和页码保持 | 尺寸受绘图区影响，Word 读取表格宽度时可有偏差。AutoCAD 退出残留复现 |

## 重建实验的最小方案

1. 新建干净 Windows x64 测试环境，记录 Python、字体、系统版本和软件安装清单。断网核查安装项、程序文件、32 位与 64 位注册信息及进程。若只发现旧文档类的 `PersistentHandler`，还要检查是否注册了实际 OLE 服务。测试前后各做一次核对。不复制用户配置、私有字体或激活凭据。
2. 校对 wheel 哈希，在全新环境中离线安装。记录实际导入路径，先单独验证运行依赖，再补装测试依赖。仅向生成器提供 DWG。输入摘要和期望结果由验证程序读取，不能让渲染器读取旧预览。输出新文档后独立解析关系、流和预览。分别核对源 DWG 与回提文件、PNG 哈希、画布、原生尺寸和警告。整包哈希单列。
3. 在有应用的独立工位使用测试副本，依次执行普通打开、普通保存、默认 OLE 操作、加可识别的测试图元、返回保存、关闭与重开。分别验证 DWG、预览、页码、宽高、内容可读性和退出状态。
4. 记录各版本、失败样本和差异。仅共享经确认可公开的合成样例。旧的虚拟机镜像、凭据和桌面控制工具不属于项目。

案例来源和时间见 [技术沿革](../CHANGELOG.md)。后续仍需采用独立盲测检查泛化能力。
