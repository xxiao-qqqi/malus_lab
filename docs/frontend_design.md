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

字体采用系统无衬线栈。桌面标题 30px、正文 15px、控件 13px、说明 12px，均以 rem 定义；读数使用等宽数字。移动标题为 24px，窄屏表单输入为 16px。22px 容器圆角、10px 控件圆角和 4／8／12／16／24 间距基于 skill 的 Web 建议。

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
