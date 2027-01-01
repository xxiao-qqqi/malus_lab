# 分层架构

```mermaid
flowchart TD
    U[ui：控件、光路、曲线、电场、课程] --> A[application：控制器与实验快照]
    A --> D[domain：不可变配置与校验]
    A --> P[physics：独立 Jones / Mueller 传播]
    A --> N[analysis：采样与拟合]
    N --> P
    P --> D
    N --> D
    U --> R[persistence：JSON / CSV / ZIP / SQLite]
    R --> D
    R --> A
```

| 层 | 文件与职责 | 扩展位置 |
| --- | --- | --- |
| 配置 | `domain/models.py`：源、器件、扫描、测量和实验配置 | 新参数、合法范围、可序列化配置 |
| 物理 | `physics/jones.py`、`mueller.py` 独立定义矩阵；`propagation.py` 统一路由与批量扫描 | 新器件的两套矩阵与逐级传播 |
| 解析与校验 | `reference.py`、`comparison.py`，不调用矩阵传播来产生解析答案 | 新解析关系、结构不变量 |
| 分析 | `analysis/sampling.py`、`fitting.py` | 测量模型、拟合、统计评价 |
| 应用 | `application/controller.py` 管理页面状态与记录；`templates.py`、`curriculum.py` 提供实验入口 | 新任务、新命令、业务规则 |
| 持久化 | `persistence/schema.py`、`export.py`、`repository.py` | 数据版本、导入导出、仓储 |
| 展示 | `ui/pages.py` 连接命令；`optical_stage.py`、`plots.py`、`field_view.py` 生成视图 | 页面、可视化、主题与交互 |

## 状态与更新

每次页面打开创建独立的 `LabController`。物理配置是冻结 dataclass；播放状态、记录列表、图表缓存属于控制器；标签页、显示归一化和观察位置属于页面视图。`revision` 随配置提交递增。

当前计算同步执行，没有异步计算回写。扫描使用 NumPy 批量角度维度；所选轴角变化命中整段曲线缓存，只重新计算当前位置。当前点使用 `restyle`，服务器端图表对象同步更新。

机械扫描以 10 Hz 更新，暂停时停用定时器；断开页面连接时暂停。电场的一周期慢放由 Plotly 帧在浏览器播放，独立于机械扫描。光路 SVG 由逐级真实强度生成，零光强隐藏实际光束，保留几何基线。

`LabPlot` 关闭隐藏标签页的自动尺寸观察；页面切换与窗口缩放只调整可见图，避免隐藏容器触发 Plotly resize 错误。

页面使用 `100dvh` 固定视口，外层禁用整页滚动。标题和指标按内容占高，主体左右分栏，268px 设置栏独立滚动。光强曲线视图通过纵向 Flex 分配剩余高度，收缩链路统一设置 `min-height: 0`，小高度下曲线可内部滚动。状态校验、测量拟合、电场与记录视图则按实际内容自然展开，取消标签页内的固定高度与纵向滚动，由右侧主内容统一承接滚动；桌面标签栏在滚动时吸附顶部。切回曲线时恢复一屏布局并复位滚动位置。课程说明、物理边界与页脚置于侧栏。

光路外增加尺寸自适应视口，保持原 1000:290 图像比例与鼠标坐标映射。光强曲线移除固定布局高度，采用 Plotly `autosize`；浏览器观察工作区和分析容器尺寸变化，合并到每帧一次的可见图表调整事件。尺寸与交互验收见 [前端设计记录](frontend_design.md)。

## 数据流

1. 控件提交新配置；领域层校验；控制器更新版本。
2. `simulate` 给出逐级 Stokes、可用的 Jones 电场与实际采用框架；`scan` 给出完整角度网格。
3. 页面基于同一配置更新卡片、光路、当前点、表格和电场。
4. 采样保存配置快照和逐样本随机子流，拟合只消费该组数据。
5. 保存记录固定参数、测量与拟合；SQLite 以浏览器拥有者令牌检索。
6. 导出从配置及快照重新构造 CSV／实验包。

## 运行布局

`app.py` 是唯一服务入口；业务包可脱离 NiceGUI 调用物理和分析层。`scripts/benchmark.py` 测内核与图形组装，`tests/` 使用 unittest，`examples/scenarios/` 提供版本化课程配置。

当前采用单进程应用与 SQLite 短事务。多机路由、后台任务队列、账号和课堂容量由后续部署阶段引入。
