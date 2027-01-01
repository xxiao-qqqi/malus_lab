# 前端设计改造记录

## Design review · Malus Lab

### Summary · 概述

平台为 NiceGUI／Plotly 桌面网页，面向普通物理教学与自主实验。核心任务是转动光轴、理解状态、比较数据；视觉识别集中在蓝色偏振光路，其余界面保持安静。改造采用 Apple Design Skill 的分组、层级、语义颜色和自适应方法；当前复核评级为 Good。

已安装用户指定的 skill：

- 来源：[dickwu/apple-design-skill](https://github.com/dickwu/apple-design-skill)
- 设计参考：开发时安装的 `apple-design/SKILL.md`；应用运行不依赖该 skill。
- 使用模式：Design improvement，设计原则适配 NiceGUI 与 Plotly。
- 图标保留框架本地提供的 Material Icons；字体采用系统栈。

### Improvements · 已落实的改进

| 改动 | 原因与所读依据 | NiceGUI 中的落实 |
| --- | --- | --- |
| 将角度操作放在检查器前部，源与高级计算折叠 | `sidebars.md › Best practices`：分组、简洁标题与可隐藏；原文短句“Group hierarchy with disclosure controls” | 检查器可显隐；保存折叠状态；窄屏默认收起，由工具栏打开 |
| 合并实时数据为一条读数带 | `layout.md › Best practices`：一致层级与随空间调整；本项目的排版选择 | 轴角、前级强度、输出、DOP，窄屏转为 2×2 |
| 统一按钮层级 | `buttons.md › Style`：每视图突出少量主要操作 | 播放、拟合／保存使用 prominent；导出位于工具栏，采用 secondary |
| 保持输入、快捷角度与键盘入口 | `accessibility.md › Mobility`：“Offer alternatives to gestures.” | 图形拖动保留；数值框和滑块提供等价操作；曲线支持左右键每次 1° |
| 简化图表与颜色职责 | `charts.md › Best practices`、`charts.md › Color`：数据优先，多种标记辅助辨识 | 矩阵实线、解析虚线、测量菱形、拟合长虚线；颜色不单独承担区分 |
| 深浅色统一适配 | `color.md › Best practices`、`typography.md › Using system fonts` 与 skill 的 tokens | CSS 语义色；Plotly 使用同一颜色角色；系统字体，无外部字体请求 |
| 缩小布局时保持功能 | `layout.md › Size classes` | 899px 以下导航移至底部，参数可展开；小光路保留比例，文字改为可读的路径说明 |
| 遵循减少动态／透明度与增强对比偏好 | `accessibility.md › Cognitive`；材料降级是本项目实现选择 | CSS 媒体查询；减少动态时保留静态轨迹并移除播放帧和动画按钮 |

### Craft notes · 设计取舍

唯一的强视觉区域是偏振光路：深蓝底、蓝色光束、真实轴角和随强度变化的光束。统一读数带与分段导航帮助使用者在“光路—数据—分析”之间往返。去掉旧版无明确含义的编号、重复品牌标记和运行会话编号。

工具栏可以使用轻透明材质；数据、表格和记录使用实色背景。圆角、布局间距、具体颜色和断点是 skill 的 Web 建议及本项目选择，并非 Apple 对 NiceGUI 的固定参数。

### What works · 保留的内容

双框架、标准光路、非理想参数、动态扫描、测量、拟合、历史记录和文件导出均沿用原业务层。图形显示按实际传播结果更新，零强度时仍采用无光判据。

### Platform notes · 平台适配

宽屏采用桌面实验工具的检查器与内容分区；窄屏采用固定底部导航。常用移动按钮至少 44px 高，底部留出安全空间；桌面展示保持较紧凑的控件密度。

正常页面根据系统外观自动切换。开发验收可以临时通过 `MALUS_UI_PREVIEW=light/dark`、`MALUS_UI_PREVIEW_MOTION=reduce` 和 `MALUS_UI_PREVIEW_TEXT_SCALE=2` 复现外观／静态／大字号场景；这些参数用于验收，页面没有外观切换控件。

## 设计令牌

六类角色的主色如下，具体值为 skill 建议的适配选择；对比度为实际计算结果。

| 角色 | 浅色 | 深色 | 用途 |
| --- | --- | --- | --- |
| 页面 | `#f2f2f7` | `#101012` | 工作区背景 |
| 内容 | `#ffffff` | `#1c1c1e` | 检查器、读数、表格 |
| 主文字 | `#1d1d1f` | `#f5f5f7` | 标题、读数、标签 |
| 次文字 | `#62626a` | `#b8b8c0` | 说明、图表坐标 |
| 操作 | `#0071ec` | `#0974df` | 突出按钮底色，文字为白色 |
| 强调文字 | `#0062ce` | `#63afff` | 输出读数、数据曲线与交互状态 |

字体采用系统无衬线栈。当前一屏布局的桌面标题 24px、正文 15px、控件 13px、说明 12px，均以 rem 定义；读数使用等宽数字。移动标题为 20px，窄屏表单输入为 16px。22px 容器圆角、10px 控件圆角和基础间距延续已有设计令牌。

宽屏：

```text
[ Malus Lab                         参数    导出 ]
[ 偏振光实验室                        公式     ]
[ 实验设置      ][ 角度 | 前级 | 输出 | DOP      ]
[ 模板／任务    ][          偏振光路             ]
[ 器件与角度    ][ 播放 · 重置      扫描摘要      ]
[ 光源 · 高级   ][ 曲线 / 校验 / 拟合 / 偏振 / 记录 ]
```

窄屏：

```text
[ Malus Lab              参数    导出 ]
[ 实验标题                            ]
[ 参数检查器：按需展开                  ]
[ 轴角       | 前级强度                 ]
[ 输出       | DOP                    ]
[ 保持比例的光路与文字路径               ]
[ 播放 · 重置                         ]
[ 当前分析内容                        ]
[ 固定底部：曲线 校验 拟合 偏振 记录      ]
```

## 代码位置

- `malus_lab/ui/assets/lab.css`：颜色、布局、控件和媒体查询。
- `malus_lab/ui/theme.py`：CSS 载入、Plotly 调色板与开发预览参数。
- `malus_lab/ui/components.py`：按语义角色着色的按钮基础组件。
- `malus_lab/ui/browser.py`：系统偏好、窗口变化与曲线键盘事件桥接。
- `malus_lab/ui/pages.py`：检查器、读数、工作区和动作布局。
- `malus_lab/ui/optical_stage.py`：光路配色与标注。
- `malus_lab/ui/plots.py`、`field_view.py`：图表层级、深色配色和静态模式。

## 桌面一屏布局

目标是让参数、四项指标、光路、光强曲线和主要操作在同一桌面视口中完整显示。本次沿用语义配色、页面文案和实验业务逻辑，使用 Flex/Grid 调整空间，不使用整体缩放。

| 文件 | 布局实现 |
| --- | --- |
| `ui/assets/lab.css` | 根容器 `height: 100dvh`；框架容器取消整页溢出；主体和工作区 `flex: 1 1 0`、`min-height: 0`；桌面侧栏 268px、内部滚动；四项指标继续使用 Grid |
| `ui/pages.py` | 现有 InteractiveImage 外增加光路视口；标签页区标记可伸缩与内部滚动容器；课程说明、物理边界和页脚移入侧栏 |
| `ui/plots.py` | 光强曲线不再指定固定高度，使用 `autosize`；图例锚定在绘图区上方，避免小高度时遮住曲线 |
| `ui/browser.py` | ResizeObserver 观察工作区和分析容器，通过 requestAnimationFrame 合并尺寸事件，继续只调整可见且已完成初始化的图表 |

导航约 50px，标题、按钮与卡片间距压缩；光路卡片和分析卡片按剩余高度分配空间。光路保留 1000:290 比例，图像与交互表面同步变化，透振轴拖动仍使用原始图像坐标。

课程任务选中后在侧栏展开。光强曲线在小于 700px 高度时提供图表内部滚动；其他分析标签页采用下文的内容展开布局。窄于 900px 时设置栏作为可切换的覆盖面板，保留原底部导航。

### 实际视口验收

在本地 8080 服务上，通过浏览器视口设置、DOM 几何尺寸和截图检查，得到以下 CSS 像素测量值。三个目标尺寸下，设置栏、指标、光路、曲线、播放、重置、CSV、SVG 与实验包导出均在视口内。

| 视口 | 页面 scrollHeight | 整页溢出 | 光路卡片高度 | 曲线画布高度 |
| --- | ---: | --- | ---: | ---: |
| 1440×900 | 900 | 无横向／纵向溢出 | 335.48px | 183.15px |
| 1536×864 | 864 | 无横向／纵向溢出 | 316.22px | 166.41px |
| 1920×1080 | 1080 | 无横向／纵向溢出 | 431.76px | 266.86px |

补充检查 1366×600：页面 scrollHeight 为 600，滚动后页面 scrollTop 保持 0，侧栏 scrollTop 为 323.33，曲线所在面板 scrollTop 为 94.67。390×844 下整页无溢出，设置面板可正常开关。

交互检查包含 90°消光、播放／暂停、重置、光路拖动、E05 的 13 点采样与最小二乘，以及五个标签页切换。拖动接近 90°时轴角约 89.9°；E05 拟合 R²=0.99966。浏览器未记录 error。原始摘要见 [desktop_layout.json](validation/desktop_layout.json)。

布局遵循已阅读的 `layout.md › Visual hierarchy / Adaptability`、`sidebars.md › Best practices` 与 `scroll-views.md › Best practices`。具体高度、宽度、比例与断点是根据本项目目标视口确定的实现选择。

### 分析标签页按内容展开

根据实际浏览反馈，状态校验、测量拟合、电场偏振和实验记录不再限制在下方固定高度的小滚动框内。选择这些标签页时，`pages.py` 为右侧工作区设置 `lab-workspace-expanded`：分析卡片、Quasar 面板及内容页使用自然高度，纵向溢出统一交由完整右侧工作区滚动。左侧参数、上方导航和标题继续保留；桌面标签栏吸附于右侧可视区顶部，方便切换。

文字、控件和表格仍按实际宽度排布，内容换行时自然增加高度；图表保持原有绘制高度。切回光强曲线时恢复剩余空间分配，并通过浏览器桥接复位工作区滚动位置，避免曲线页面停在之前长内容的中部。

在 1440×900、1536×864、1920×1080 下逐一切换五个标签页，四个详情面板均为 `overflow-y: visible`，内容完整参与高度计算。E05 采样并拟合 13 点后，测量面板高度约 1107.69px；390px 宽度下因换行增至 1374.68px。两种宽度下都只滚动右侧主内容，详情面板自身不产生纵向滚动。返回光强曲线后，工作区 scrollHeight 与可见高度一致，scrollTop 为 0。36 项回归测试通过，浏览器无 error。

## 验证

- 自动回归：当前分层接口的 **36 项通过**，包含减少动态时电场数据与播放状态的检查。
- 对比度：调用 skill 自带 `scripts/contrast.mjs` 逐对复核，本项目检查器也独立计算；**36 组通过，最低 4.59:1**。明细见 [ui_contrast.json](validation/ui_contrast.json)。
- 浏览器：默认桌面、390px 窄屏、深色与减少动态预览，以及 200% 字号预览。
- 操作：轴角数值框、正交消光、曲线左右键、E05 的 13 点采样、最小二乘和实验包下载。
- 图表生命周期：首次完成绘制后才允许尺寸／当前点增量调用，加载时禁用 SVG 导出。

重新检查：

```powershell
python -s scripts/check_ui_contrast.py
python -s -m unittest discover -s tests -v
```

使用已安装 skill 进行第二套计算：

```powershell
python -s scripts/check_ui_contrast.py --skill-checker "$env:USERPROFILE/.codex/skills/apple-design/scripts/contrast.mjs"
```
