# Drawing size after editing · 为什么编辑后显示大小会变化

[English](#english) · [简体中文](#简体中文) · [Fixed rows and page breaks · 固定行高与临界分页](#layout)

<a name="layout"></a>

## Fixed rows and page breaks · 固定行高与临界分页

A drawing can appear complete and still cover text in the next row. When possible, let the row grow. For an exact row height, measure the usable space after cell margins, paragraph spacing and line layout. Set both limits when inserting. After editing, fit the target in a fresh copy and inspect the next row and page breaks in the target viewer.

图纸显示完整时，仍有可能压到下一行文字。模板允许的话，让行高随内容增加。必须固定行高时，先扣掉单元格边距、段落间距及行内排版需要的空间。插入时同时限制宽高。编辑后可以在新副本中适配指定对象，检查相邻文字和前后页。

Use an `edited.docx` with at least two drawings. The example fits the second object. The 12-point allowance is specific to this example.

请准备至少含两张内嵌图纸的 `edited.docx`，下例适配第二张。12 磅仅为该模板的示例余量。

```python
from dwg_docx import fit_drawings

# 60 pt row, 12 pt reserved for spacing.
# 第 2 张图所在行高 60 磅，本例给排版留出 12 磅。
fit_drawings("edited.docx", "fitted.docx", index=1,
             max_width_pt=180, max_height_pt=48)
```

In a Word 16 test with documents from 0.2.0rc2, a 125.5 pt object intruded into the next row. The example above kept the drawing clear of the text. Word measured the resulting 48 pt box at 48.5 pt. In a separate test, a 200.5 pt object moved to the next page with exactly 200.5 pt left. With 203.5 pt left it stayed on the first page. These margins depend on the template and viewer. Fitting changes the display box and leaves the DWG and preview intact. It cannot promise a page number.

用 0.2.0rc2 生成的文档在 Word 16 实测，125.5 磅高的对象伸进了下一行。按例子适配后不再压字，文件内高 48 磅，Word 实测 48.5 磅。另一份文档中，高 200.5 磅的对象在恰好剩 200.5 磅时换页，剩 203.5 磅时留在第一页。这些余量只适用于当时的模板与软件。适配只调整显示框，保留 DWG 与预览，不保证固定页码。缩小后请核对重要标注是否仍清晰。

## English

A DOCX stores a display box in VML points and a native size in `w:dxaOrig` and `w:dyaOrig`, measured in twips (20 per point). Their ratio sets the initial scale. Desktop editing can replace the preview and change the displayed size.

On one 120 DPI machine, the native size on each axis was approximately the drawing viewport in pixels multiplied by 1,440 and divided by the DPI. Multiplying the original display size by the ratio of that estimate to the effective native declaration predicted the reopened size within one point per axis in 17 trials and three historical comparisons. Three oversized cases used the scale after Word reset the declarations. Other setups may behave differently.

### How the library chooses a size

- The preview canvas has a width-to-height ratio between 1 and 2. Padding preserves the proportions of unusually wide or tall drawings.
- New objects declare 31,680 twips of native width with a proportional rounded height. In 18 save tests on one Word version, setting either axis to 31,681 caused both values to reset. This is an empirical limit.
- `max_width_pt` and `max_height_pt` default to 420 and 580 points. Each must be positive and at most 1,584 points. Limits are rounded down to hundredths of a point. Both axes use one scale. A result that rounds to zero is rejected.

### After an edit

`fit_drawings` uses the placeable WMF bounds or the PNG pixel ratio when available. It can use the native declarations for other formats. It shrinks the VML box in a copy, preserving the native declarations, preview and DWG. Each axis must have exactly one positive point value, even if repeated values agree. Listing returns `None` for an ambiguous axis.

For example, a 3,000 × 1,763 preview fitted to 200 × 117.53 points stays at that size if fitted again with the same limits. Reducing the width limit to 199.999 points requires a width of 199.99 or less. In one editing trial a 420 × 291.5 point object grew to 892 × 441.5. Fitting brought the box to 420 × 207.86. Check the actual shape, text, edges and page after reopening. A page count alone can hide clipping.

## 简体中文

文档中有两套尺寸。VML 的 `width`、`height` 决定初始显示框，单位是磅。对象的 `w:dxaOrig`、`w:dyaOrig` 描述原生尺寸，单位是 twip，20 twip 为 1 磅。两者之比决定了初始缩放。

历史数据中，CAD 回写预览的原生宽高约等于各方向绘图区像素数乘 1440 再除以 DPI。把该数值乘以原有显示尺寸，再除以生效的原生声明，可以估计重开后的大小。17 次本机实验和 3 次历史原生对照回算的单轴误差最多 1 磅。三组超限声明按 Word 重置后的缩放估算。所有记录来自同一台 120 DPI 的机器。

### 当前策略

- 把初始画布宽高比约束在 1 到 2。通过增加留白处理极端比例，模型几何保持等比。
- 新建对象的原生宽度采用 31,680 twip，高度按比例取整。该值来自特定 Word 版本的 18 组重存对照。在测试中任一轴升到 31,681 就使两项声明重置。它是经验边界。
- 初始显示宽高同时受 `max_width_pt` 和 `max_height_pt` 约束，默认 420 和 580。上限须为正数且不超过 1584 磅。按 0.01 磅精度向下取可表示的上限，再用同一比例计算宽高。任一轴取整后变成零时拒绝输出。使用者需要依据实际容器选择，表格内尤其如此。

### 编辑后补救

`fit_drawings` 优先读可定位 WMF 的边界或 PNG 像素比例，其他格式尝试读取文档原生声明。按可用宽高与当前显示框的较小值收缩。仅在副本中重写 VML 的宽、高，保留原生声明、DWG 和预览。重复编辑可能再次改变显示尺寸。

0.2.0 在判断是否需要收缩前，先按属性名检查目标宽、高。每个轴只能声明一次，必须使用明确的正磅值。即使重复值相同，或第二个值使用英寸、百分比，也会拒绝适配该目标。枚举时不确定的轴返回 `None`，另一轴独立读取。

同一张预览重复适配时，先检查现有框的两边是否都在真实上限内，再看能否从其中一边按图像比例算出另一边，精确到 0.01 磅。比如 3000 × 1763 的图缩到 200 × 117.53 磅，第二次不再用取整后的短边反推更窄的宽度。若改用 199.999 磅的宽度上限，则仍须缩到 199.99 磅或更小。

一个实测例子是初始 420 × 291.5 磅的对象在常规视口下变成 892 × 441.5 磅。调用适配后 XML 显示框为 420 × 207.86 磅。Word 重开时的取整读数可能略有差异。

版面验收同时看页码、对象边界、标记形状和文字。仅改尺寸声明可能让红圆变成椭圆。检查总页数也无法识别全部裁切。
