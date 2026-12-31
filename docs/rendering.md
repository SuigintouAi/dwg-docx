# Preview and fonts · 自动预览与字体

[English](#english) · [简体中文](#简体中文) · [Strict mode / 写出前检查](#tiny-dimensions) · [API](api.md#fonts) · [Diagnostics / 错误码](diagnostics.md)

## English

Check the reported `warnings` and `fonts` along with the actual PNG. A correct DWG round trip only verifies the recovered data. Inspect these details at the size that readers will see.

- [Dimension readings](#dimension-readings) and [tiny labels](#tiny-dimensions) can affect the meaning of a report. Check symbols, decimal points and tolerances against the original.
- [Blocks, text width and splines](#preview-accuracy) affect the shape and bounds. For `pattern-fill`, inspect spacing and holes. For `review-MULTILEADER`, check text, leaders and arrows.
- Configure [local fonts](#fonts-en) when substitution changes the result. A missing glyph can stop generation. An isolated worker renders one drawing at a time with a 120-second timeout. See [diagnostics](diagnostics.md) before retrying.

<a name="fonts-en"></a>

### Fonts and local substitutions

`create_docx` and `insert_dwg` render model space as a PNG. Existing objects retain their previews during listing, extraction and fitting. See the [optional example](../README.en.md#fonts).

1. Map the source name, including any extension, to a trusted local TTF, OTF or TTC in `font_map`. Keys ignore case and cannot contain a path. Values resolve against the working directory. Only the first face of a TTC is used. An invalid explicit file is an error.
2. If there is no mapping or a glyph is missing, try a matching filename in `font_dir`. A name without an extension requires a unique matching stem. Only direct regular files are considered. Matching ignores case and skips symbolic links.
3. Check local system candidates, including script preferences on Windows and DejaVu Sans from Matplotlib. Other files in the supplied directory can fill remaining gaps in filename order.
4. Load the [bundled Simplified Chinese subset](../FONT-LICENSE.txt) on demand. Missing required glyphs can still stop rendering.

The subset includes all 6,763 GB2312 Han characters and selected extra characters. For example, DejaVu Sans can supply ⌀ in `直径⌀32` when the subset supplies the Chinese. Fallback can change spacing. Keep the [font notice](../FONT-LICENSE.txt) when redistributing this build.

The tests cover selected Simplified Chinese characters, English letters, digits, common engineering symbols and stacked tolerances. The renderer checks the original Unicode characters. A diameter sign `⌀`, a Greek letter `Φ` and the empty set `∅` remain distinct. A font that covers one may lack another. Text can draw from several verified fonts. Dimension labels can use several verified faces while retaining one anchor and rotation. Unsupported characters stop rendering. Other languages, complex shaping, bidirectional text and vertical layout have no general guarantee. Supply appropriate local fonts and review the result.

Look for `font-substitution` and entries such as `simsun.ttc->simhei.ttf`. An unreadable directory candidate can generate `font-unreadable`. A broken explicit mapping can prevent output. `review-shx`, `review-bigfont` and `review-font-runs` flag stroke, encoding or formatting differences. The renderer does not fetch or install fonts, attach font files or edit the DWG.

<a name="dimension-readings"></a>

### Dimension readings

**0.2.0.** An explicit reading may differ from a measured length. For example, the preview should show `L=40` even when the geometry measures 36.656. A verified, matching anonymous-block MTEXT takes priority. If its linework is incomplete, the fallback drawing routine must still preserve the reading.

Without an MTEXT candidate, an override containing `=` must be a single Latin letter or one of `⌀ Ø ∅ Φ φ`, followed by the equals sign, a signed or unsigned decimal number and an optional unit from `mm cm m in ft ° 毫米 厘米 米`. Examples include `R=0.50 mm` and `D=12,5`. Unconfirmed expressions such as `KEYwidth=40`, conflicting MTEXT and unresolved placeholders such as `L=<>` stop the preview with `preview-rejected` and `unresolved-dimension`. Check the source drawing. Existing DOCX previews are unchanged.

<a name="preview-accuracy"></a>

### Preview accuracy

The changes in 0.2.0 affect newly generated previews. The original DWG and existing previews are preserved.

- **Text.** A single-line TEXT entity uses its local width factor before rotation, mirroring and block scaling. The insertion point stays fixed. Recheck tight layouts when a label determines the outer bounds. Font substitution, oblique text and special alignment modes can still affect appearance.

- **Splines.** Open, planar, non-rational cubic fits with three or more points and matching chord-length fit data can use one or both end directions. An unspecified end retains its natural boundary. The code checks the fit points and applies the directions before any block transform. Two-point fits and control-point splines keep their separate paths. Matching an endpoint direction does not guarantee identical curvature between fit points.

The field definitions follow the [Open Design Specification, section 20.4.40](https://static.opendesign.com/files/guestdownloads/OpenDesign_Specification_for_.dwg_files.pdf#page=141). The unit derivative in chord-length coordinates is a preview approximation.

- **Visibility.** Explicitly invisible INSERT entities and attributes linked to those instances are omitted. Hidden splines do not count toward the required visible total. Visible missing blocks, unsupported geometry and empty output still fail validation. This covers decoded entity visibility only.

For pattern fills, compare islands, spacing, curved edges and short dashes. Check multileader text, arrowheads and line breaks. Wide polylines inside blocks may be approximated by their centerlines. The renderer does not download linked images. Unresolved block attributes or geometry can prevent output.

### Small dimensions

A mirrored block or distant geometry can legitimately make a drawing much larger than its dimensions. The preview keeps the full model, including remote geometry. Zooming a PNG cannot recover ink that never reached a pixel. Do not rely on the preview alone for engineering decisions.

- `review-small-dimension` flags a nominal or measured height below 6 pixels. The measurement follows the text baseline, including rotated and fitted labels. This is a review threshold, not a readability guarantee.
- `review-subpixel-dimension` also flags outlines narrower or shorter than one pixel. Both writing calls issue `PreviewWarning` before writing. The default policy still returns the full drawing and the warning codes.
- `review-no-ink-dimension` means that hiding **all** subpixel labels in a separate draw left the full raster unchanged. The check costs at most one extra draw. If one label changes a pixel, others may still be invisible. A visible pixel does not prove the value can be read.

Each drawing runs in a separate process with a 120-second rendering limit. Isolation controls side effects and does not make untrusted input safe. Check warnings even on success. [Strict mode and separate review](#tiny-dimensions)

## 简体中文

预览用于在 DOCX 中查看模型空间。新建和插入时生成 PNG，枚举、提取和适配时沿用原有预览。请同时检查图形、标注读数和原图回提结果。

<a name="fonts-zh"></a>

<a name="font-fallback-in-020--字体回退范围"></a>

### 字体配置与缺字回退

[可选示例](../README.zh-CN.md#fonts) · [参数及返回字段](api.md#results) · [服务器部署](writer.md#font-layout-zh)

**查找顺序。** 先用 [`font_map` 指定的本地文件](api.md#fonts)，映射不存在或缺字时按图中字体名在 `font_dir` 直接查找。文件名忽略大小写，声明没有扩展名时匹配唯一同名文件。子目录和符号链接不参与用户目录匹配。仅接受可信的 TTF、OTF 或 TTC，目前只使用集合中的第一个字体。图纸中的路径只提取最后的名称，不能指定搜索目录。映射不改变 DWG。字体不会被安装或打入 DOCX。

**系统和备用字体。** 同名本地文件之后检查系统候选。Windows 没有用户匹配时保留原有中西文默认选字顺序，再检查其他同名系统文件。英文和符号可用 Matplotlib 附带的 DejaVu Sans，中文可用本地 Noto、思源黑体等已识别文件。还有缺字时，按文件名尝试指定目录的其他字体。最后才按需打开 `DwgDocxFallbackSC-Regular.otf`。无需联网，也不会向系统安装字体。建议服务器为需要原字体、专业符号或其他文字的报告挂载可信的只读目录，通过 `font_dir` 指定，核查 `result.fonts` 和 `result.warnings`。

随包字体保留 GB2312 的 6,763 个汉字并补充部分字符。比如“直径⌀32”可由随包字体提供汉字，DejaVu Sans 提供直径符号。缺字时可以替换字体，不能替换字符。不同字体可能改变字宽。仅枚举、回提和尺寸适配无需加载预览字体。

**测试范围。** 部分简体中文、英文字母、数字、工程符号和上下偏差。比如 `⌀32 ±0.2`、`Φ60`、`45°`、`≤5 ≥3`、`−0.1`、`25℃`、`10²`。按原始字符查字形，直径符号 `⌀`、希腊字母 `Φ`、空集 `∅` 不互换。普通文字可以按字形选用不同文件。尺寸标注可组合多种字体，整条标注仍围绕同一锚点排版和旋转。仍然缺字时停止生成。字形存在不代表文字排版正确。其他语言、复杂连写、双向文字和竖排尚未系统验证。

**SHX、大字体和局部格式。** `review-shx` 和 `review-bigfont` 表示引用了 SHX 或大字体样式。这里处理的是已解码文字和轮廓字体替代，原笔画、编码和字宽未复现。单个开头字体指令可用于整段文字。复杂局部格式保留 `review-font-runs` 提示，需要核对。不能从样式表中出现某个名称就断定实际画过它。

### 尺寸标注读数

**0.2.0。** 图纸上写的是 `L=40`，即使几何长度为 36.656，预览也应显示 `L=40`。优先采用核验通过且与原标注相符的匿名块 MTEXT。即使线组不完整，需要走备用绘制路径，也要保留该读数。

没有候选 MTEXT 时，含等号的覆盖文字只接受简单形式。等号左边为单个英文字母或 `⌀ Ø ∅ Φ φ` 之一，右边为可带正负号的整数或小数，可附 `mm cm m in ft ° 毫米 厘米 米` 中的一种单位。例如 `R=0.50 mm`、`D=12,5`。对于含等号且未核实的约束表达式、与该读数冲突的候选文字或未解析的 `L=<>`，预览会停止，错误码为 `preview-rejected`，详情包含 `unresolved-dimension`。请回到原图检查标注。已有 DOCX 的预览不会自动更改。

### 预览准确性

0.2.0 中的以下修复仅影响新生成的预览，保留原始 DWG 和已有预览。

**文字。** 单行 TEXT 先在自身坐标中应用宽度系数，再进行旋转、镜像和块缩放。沿用原插入点。文字靠近边界时，请复核预览比例和紧凑的表格版面。字体替代、倾斜文字和特殊对齐方式仍可能影响显示。

**样条。** 对至少三个拟合点的平面、开放、非有理三次样条，核对同一对象的弦长参数和拟合点后，分别使用指定的起点、终点方向。未指定方向的一端沿用自然边界。在块变换前完成局部曲线计算。两点拟合和控制点样条沿用各自算法。端点方向正确仍不能保证各拟合点之间的曲率与客户端完全相同。

字段含义见[Open Design Alliance DWG 规范](https://static.opendesign.com/files/guestdownloads/OpenDesign_Specification_for_.dwg_files.pdf#page=141)第 20.4.40 节。用弦长参数下的单位导数表达给定方向，是本库用于预览的近似处理。

**可见性。** 对明确标为不可见的 INSERT，跳过该实例及能确认归属的属性文字。隐藏样条不计入应绘制的可见数量。缺失定义的可见块、不受支持的几何和空画面仍受原有保护。此处仅处理解码后明确的图元可见性，未模拟完整的图层、视口或打印规则。

### 填充、多重引线和块内图元

- 图案使用已解码的线族参数，逐行与闭合边界求交，按奇偶规则处理孔洞。虚线与点以各行基点定位。对块内图案先在局部坐标裁剪，再应用块变换。曲线边界受解码精度限制，未保证所有岛屿样式一致。单个图案的扫描和虚线运算设有预算，上限为 100,000 个笔画与点。无定义、边界未闭合或超预算时拒绝处理。
- 平面多重引线支持文字内容、显式换行、直线分支、折线末段、圆点及常用实心箭头。保留没有引线段的文字。曲线引线、自定义箭头、遮罩以及行内混合样式仍需复核。块内容型多重引线暂不支持。普通文字及支持的引线按解析后的索引色或真彩色绘制，过亮的颜色会调暗，尺寸标注仍可能使用黑色。
- 块内轻量及普通二维多段线在变换前采样圆弧，非零宽度按中心线近似并给出 `review-polyline-width`。还可处理平面实心图元、点、椭圆、受支持的样条和文字。可变属性按所属插入对象及标签匹配，使用实际值，避免重复绘制定义。缺少匹配值时返回 `unsupported-geometry`，详情为 `block-attribute-value`。
- [Autodesk 对动态与标注约束的说明](https://help.autodesk.com/cloudhelp/2025/ENU/AutoCAD-Core/files/GUID-F7ED2587-8F25-4770-BD13-C7C95456E707.htm)指出动态约束不会随图纸打印。对块内位于 `*ADSK_CONSTRAINTS` 且没有匿名标注块的尺寸对象，当前按编辑辅助信息处理，省略并给出 `review-block-constraint`。这是基于解码字段的判断，使用者应复核。其他块内尺寸对象仍会被拒绝。模型空间未解析的标注继续阻止输出。

### 尺寸标注、属性和大图

- 优先使用当前尺寸对象所关联的匿名块。要求能确定唯一的文字记录，核验平面、方向、锚点和原有文字覆盖值。支持对齐控制符、角度、半径、直径、英尺英寸、双单位、常用公差和分数。使用存储的读数，不用几何长度猜测单位、精度或公差。缺少可靠读数且只有占位符时，继续拒绝生成。
- 支持从标注块绘制线、圆弧、实心箭头及部分块箭头。上下限和公差分行排版。分数线、复杂箭头、字体及行内样式可能近似。只有标注文字居中、同一直线上两侧都有明确的留白边界且宽度不足时，才压缩文字的横向宽度。保留读数、锚点、旋转角、字高和线段位置。
- 属性按当前插入对象及标签匹配。仅在确认实例明确没有属性、定义文字为空时，允许省略对应空值。若同一实例的关联清单完整，且编号后缀为下划线加三位数字、只存在一个候选、不与其他字段冲突，可识别该标签。显示实际存储的文字。无法确定归属时拒绝猜配。
- 对两点三次拟合样条，仅在有匹配的端点、均匀参数及有效的两端切向量时计算曲线，缺少信息仍拒绝处理。多于 4,096 条模型及展开后直线时采用批量绘制，各线段沿用自身颜色、线宽及虚线相位。120 秒子进程时限与画布上限保持不变。

| 警告 | 复核内容 |
|---|---|
| `review-dimension-stack` | 公差上下行、分数和行内字号 |
| `review-dimension-arrow` | 箭头块中的宽线近似 |
| `review-dimension-width` | 标注文字已按现有尺寸线间隙收窄 |
| `review-small-dimension` | 名义字高或沿文字本身方向量得的轮廓高度低于 6 像素，或触发下面的亚像素检查 |
| `review-subpixel-dimension` | 至少一条标注的文字轮廓宽或高不足 1 像素。默认保留全幅，生成前另发 `PreviewWarning` |
| `review-no-ink-dimension` | 一起隐藏上述极小标注后，整张预览的 RGBA 像素完全不变。请在交付前复核 |
| `review-empty-attribute` | 空定义和明确无附属属性的实例 |
| `review-attribute-tag` | 同一实例中唯一匹配的编号后缀标签 |

<a name="如何判断预览是否可用"></a>

### 警告与复核

每次调用把输入字节写入独占临时目录，使用当前解释器以隔离模式运行单张渲染。120 秒超时后返回错误。子进程只为本次绘制设置 Matplotlib 缓存、字体和线程数。这个隔离主要用于控制副作用，不提供安全沙箱。

- 用 ezdwg 解码模型空间。曲线、样条、块变换、线型、填充和文字处理集中在 render 子包。画布最长边按 3000 像素估算，随后必要时补白。

- 字形替代情况会进入结果的 `warnings` 和 `fonts`。`font-substitution` 和形如 `simsun.ttc->simhei.ttf` 的记录表示使用了替代字体。`font-unreadable:文件名` 表示指定目录中的候选文件存在但未能加载，程序继续尝试系统候选。`unknown-font` 表示原图使用了未识别的字体样式。
- 缺字、空模型、边缘触碰、过于稀疏、标注未解析或图块异常等可能中止生成。普通文字缺字时尽可能提供图元句柄和缺少的码位。详情见 [错误码与处理建议](diagnostics.md)。
- `pattern-fill` 提醒复核图案、孔洞和密度，`empty-pattern` 表示没有生成可见图案笔画。`tiny-dash` 表示极短虚线在当前分辨率下可能显示不准。
- `review-MULTILEADER` 提醒核对文字、引线和箭头。`review-IMAGE` 提醒核对外部图片。库不会获取外部图片。请结合[独立图纸验收范围](compatibility.md#独立来源图纸)判断预览是否适合交付。
- `renderer-warning` 表示绘图组件产生了其他需要留意的提示。渲染器识别到实际缺字时会拒绝生成。子进程仅返回结构化结果，父进程检查字段、PNG 摘要及画布宽高。结果 JSON 最多 1 MiB，PNG 最多 48 MiB，每轴最多 3000 像素。

下表是报告使用建议，不改变返回字段、警告顺序或例外处理。多条提示同时出现时，先核对可能影响图纸含义的内容。

| 情况 | 示例 | 建议 |
|---|---|---|
| 未生成文档 | 缺字、标注读数无法确定、图块范围异常、样条不完整、画面过疏或触边 | 按[错误码](diagnostics.md)检查原图与字体，保留原文件 |
| 已生成，优先核对内容 | `review-small-dimension`、`review-dimension-stack`、`text-too-wide`、`review-empty-attribute`、`empty-pattern`、`review-IMAGE`、未知图元的 `review-*` | 对照原图确认关键读数、文字、属性、图片和区域是否完整。无法确认时不要直接交付 |
| 已生成，核对样式 | `unknown-font`、`font-substitution`、`pattern-fill`、`tiny-dash`、`complex-linetype` | 核对字形、孔洞、间距和线型。若图案或线型承担工程含义，同样优先核对 |

成功取回 DWG 可以验证嵌入数据的一致性。预览是否能表达原图的全部含义还需单独判断。

### 极小尺寸标注

镜像放大的图块、远处的图元都可能属于原图。自动预览保留完整模型，不移动文字、不修改标注值、不删除远端对象。如果标注在生成 PNG 时就没有可见像素，放大 PNG 也无法恢复读数。请对照 DWG 原件核实重要尺寸。

- `review-small-dimension` 提示标称或实测字高不足 6 像素。
- `review-subpixel-dimension` 提示字形轮廓的宽或高不足 1 像素。新建或插入会在写出前发出 `PreviewWarning`。
- `review-no-ink-dimension` 表示分组隐藏所有亚像素标注后整张图像的像素未变化，需对照原图检查。

极小标注分组比较只额外绘制一次，原 PNG 已在比较前生成。组内仅一条改变像素时，其他标注仍可能完全不可见。实际字形边界按文字自身方向测量，6 像素是提醒值。这里检查的是 PNG，文档排版缩小后还要再看。旧文档的枚举、提取和尺寸适配不重新渲染。

<a name="tiny-dimensions"></a>

## Tiny dimensions · 极小尺寸标注

**Stop before writing · 自动化交付前阻止输出**

Use a fresh directory with a trusted `drawing.dwg`. The example rejects Python preview warnings during creation. It does not turn every entry in `result.warnings` into an exception.

请在新目录准备可信的 `drawing.dwg`。下例将此次新建过程的 Python 预览警告转为异常，返回值中的一般提示仍需另行检查。

```python
import warnings
from dwg_docx import PreviewWarning, create_docx

with warnings.catch_warnings():
    warnings.simplefilter("error", PreviewWarning)
    result = create_docx("drawing.dwg", "reviewed.docx")
```

Apply the same guard to `insert_dwg`. Scope the filter to these calls. Python warning filters can affect other threads. In a concurrent service configure the policy at worker startup. The guard raises `PreviewWarning` before creating a DOCX for subpixel dimensions. It does not reject every small label. Check `result.warnings` even when the call succeeds.

同样适用于 `insert_dwg`。触发亚像素提示时，以上策略会在写入前抛出 `PreviewWarning`，不会生成目标 DOCX。它不阻止所有偏小标注。成功时仍请检查返回的警告。Python 警告过滤可能影响其他线程，并发服务建议在独立工作进程启动时设置。不要把策略意外扩展到允许坏预览的原图提取。

**Optional local proof · 可选的独立核对图**

From the matching source tree or unpacked source distribution, run the [example](../examples/review_dimensions.py) with the installed package. Use the same fonts as the report. The optional `--font-dir` takes a local directory. For custom mappings pass `font_map` to the example’s `review` function.

```console
python -I examples/review_dimensions.py drawing.dwg check.png
```

The separate PNG shows the original label outlines at individual magnifications, with hexadecimal DWG handles and measured pixel heights. It retains orientation but omits surrounding geometry. No file is produced when nothing is flagged. The example refuses to overwrite a file or silently omit labels beyond the 64-label limit. Treat the PNG as sensitive.

从相同版本源码目录运行示例，使用与报告一致的本地字体。单独的核对图按每条标注的实际轮廓等比放大，保留方向，附十六进制对象句柄和预览字形高度。它不包括周围几何，无法单独判断尺寸对应的位置。没有小标注时不写文件，超过 64 条时明确报错，不交付不完整的核对图。正常调用不会额外生成图片。核对图包含业务信息，请留在本地。

### Maintenance · 维护记录

In 0.1.0, `font_dir` searched a fixed list. That list does not restrict the 0.2.0 matching rules above.

历史版本 0.1.0 可通过 `font_dir` 在系统候选之前查找 simsun.ttc、seguisym.ttf、simhei.ttf、cambria.ttc、arial.ttf、msyh.ttc，并可回退到 Matplotlib 附带的 DejaVu Sans。

目前使用了 ezdwg 的内部表解码函数及绘制函数，调用集中在 `render/_adapter.py`。升级前先运行合成图、字体、块和样条对照，再跑全量私有回归。不同字体或库版本可以导致像素差异。先找出变化原因，再决定是否重新建立基线。此阶段不要用自动更新基线的方式消除失败。
