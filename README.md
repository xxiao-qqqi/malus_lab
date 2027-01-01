# Malus Lab · 偏振光虚拟实验室

基于 Python、NiceGUI、NumPy、SciPy 和 Plotly 的交互式偏振实验平台。前端采用 Apple Design Skill 的分组、语义颜色和自适应设计，支持系统深浅色与减少动态偏好，详见 [前端设计改造记录](docs/frontend_design.md)。当前代码按领域配置、物理求解、数据分析、应用控制、持久化和界面六层组织，支持从理想马吕斯定律到非理想器件偏差分析的完整实验流程。

## 快速开始

使用 Python 3.12 和 Conda。首次从仓库安装：

```powershell
git clone https://github.com/xxiao-qqqi/malus_lab.git
cd malus_lab
conda env create -f environment.yml
conda activate malus_lab
python -s -m pip check
python -s app.py
```

浏览器访问 `http://127.0.0.1:8080`。更换端口使用 `python -s app.py --port 8082`。

已有 `malus_lab` 环境时，直接启动：

```powershell
conda activate malus_lab
python -s app.py
```

Windows 用户也可在环境创建完成后双击 `启动实验室.bat`。更新依赖：

```powershell
conda activate malus_lab
python -s -m pip install -r requirements-lock.txt
```

`requirements.txt` 记录兼容范围，`requirements-lock.txt` 固定本次验证的依赖版本。应用默认监听本机；同网段演示可使用 `--host 0.0.0.0`。运行参数、数据位置和维护流程见 [项目说明](docs/项目说明.md)。

## 文档导航

| 文档 | 内容 |
| --- | --- |
| [项目说明](docs/项目说明.md) | 当前版本定位、安装配置、课程操作、数据文件和维护流程 |
| [分层架构](docs/architecture.md) | 代码职责、状态管理与更新链路 |
| [模型约定](docs/model_conventions.md) | 坐标、相位、Jones／Mueller、非理想模型与拟合指标 |
| [开发与验收记录](docs/development_status.md) | 自动测试、数值校验、浏览器验收和阶段进度 |
| [前端设计记录](docs/frontend_design.md) | 界面布局、配色、自适应和可访问性设计 |
| [规模化建设方案](docs/项目规模化建设方案.md) | 项目调研、建设路线与后续课堂部署目标 |

课题原始 Word 与流程图保留在 `docs/references/`；早期详细说明 Word 保留在 `docs/`。当前功能与代码组织以本 README 和上述 Markdown 文档为准。

## 当前功能

| 功能 | 实现与操作入口 |
| --- | --- |
| 两套偏振框架 | Jones 与 Stokes–Mueller 分别构造矩阵并传播；“状态与校验”逐级比较强度和 Stokes，扫描另报最大分量差 |
| 五种光源 | 线、圆、椭圆、自然光、部分偏振；可调光强、主轴、轴比、偏振度和分量相位符号 |
| 标准与组合光路 | 单检偏器、起偏器＋检偏器、三片偏振片；可增删器件并选择扫描对象，最多 8 个器件 |
| 非理想偏振片 | 独立设置平行／正交强度透过率与偏振保留因子，显示消光比；使用 Mueller 求解 |
| 实时交互 | 数值框、滑块、快捷角度、光路轴线拖动、Shift 吸附、曲线定位、机械扫描、暂停与重置 |
| 自适应实验布局 | 光强曲线采用 100dvh 一屏布局；状态、拟合、电场和记录按内容展开，右侧主内容整体滚动，设置栏独立保留 |
| 静态与动态显示 | 扫描曲线、当前点、逐级光强、Stokes、DOP、电场轨迹与慢放；自然／部分偏振显示统计样本 |
| 测量与拟合 | 逐点／每 15°采样、CSV 实测导入、增益、背景、读出／角度噪声、角度零偏、固定随机种子 |
| 拟合评价 | 加权最小二乘、非负参数边界、可选稳健损失；输出 A、B、β₀、R²、RMSE 与残差 |
| 实验保存与比较 | 最多 8 组会话对比；SQLite 历史恢复；保存参数、测量及拟合快照 |
| 数据与图形导出 | 场景 JSON、扫描／逐级状态／测量 CSV、完整 ZIP 实验包；曲线 SVG 与图表 PNG |
| 进阶与课程 | 理想波片、庞加莱球；E01～E10 任务、预测问题、操作与折叠解析；附可导入场景 |

### 两套模型怎样选择

- **Jones：**线、圆、椭圆等完全偏振源与理想偏振片／理想波片。
- **Mueller：**自然光、部分偏振、有限消光比与退偏器件；也可计算完全偏振的理想光路。
- **双框架校验：**在理想完全偏振条件下分别传播，再将 Jones 结果转换为 Stokes，逐级核对同一物理量。转换仅用于结果比较。

自动模式按配置选择求解器。切换到自然光或非理想器件时，界面会同步更新框架标签。

## 建议体验顺序

1. 在“课程任务”选择 **E01**。设置 0°、45°、90°、180°，观察输出 1、0.5、0、1。
2. 选择 **E02**，比较自然光源强度 1、起偏器后 0.5 和 45°检偏器后 0.25。
3. 选择 **E07**，进入“状态与校验”，检查 Jones／Mueller 的逐级差值。
4. 选择 **E09**，分别改变漏光、退偏、角度零偏和探测器背景，保存各组并比较曲线和 DOP。
5. 选择 **E05**，进入“测量与拟合”，每 15°采样得到 13 点，再拟合、观察残差、保存和导出实验包。
6. 选择 **E10**，在“电场与偏振”选择波片后位置，观察椭圆、圆偏振及庞加莱球。

加载模板／课程会重置当前测量，已保存的对比组保留。刷新页面创建新的运行状态；保存过的实验可从同一浏览器的历史中恢复。不同页面的实时参数彼此独立，同一浏览器共享自己的历史记录。

## 目录与职责

```text
malus_lab/
├─ app.py                         # 服务入口与命令行参数
├─ .gitattributes                 # 跨平台文本换行与二进制文件规则
├─ .gitignore                     # 本地环境、实验数据与缓存排除规则
├─ malus_lab/                     # Python 业务包
│  ├─ domain/models.py            # 不可变配置、参数范围与校验
│  ├─ physics/                    # 独立 Jones/Mueller、源、转换、传播和解析基准
│  ├─ analysis/                   # 可复现采样、拟合与指标
│  ├─ application/                # 控制器、模板、课程任务和实验快照
│  ├─ persistence/                # 场景版本、CSV、ZIP 与 SQLite
│  └─ ui/                         # 页面、光路 SVG、图表、电场和主题
├─ examples/scenarios/            # E01～E10 可导入 JSON
├─ scripts/                      # 课程配置生成、物理校验、对比度检查与性能基准
├─ tests/                        # 当前分层接口的物理、分析、持久化与交互回归
├─ docs/                         # 建设方案、架构、模型约定和验收记录
├─ data/                         # 运行时生成的 SQLite 与日志
├─ environment.yml
├─ requirements.txt
├─ requirements-lock.txt
└─ 启动实验室.bat
```

`app.py` 是唯一服务入口。物理计算从 `malus_lab.physics.propagation` 导入，配置从 `malus_lab.domain.models` 导入，图表和导出分别使用 `malus_lab.ui` 与 `malus_lab.persistence`。

## 数据与复现

场景采用 `schema_version=2`，保存光源、器件链、求解框架、扫描网格、测量参数、模型约定和随机数方案。示例见 `examples/scenarios/`。

扫描 CSV 的 `angle_deg` 为**所选器件的绝对轴角**，还包含矩阵强度、可用的解析基准、Jones／Mueller 强度、S₀～S₃ 和计算框架。两片理想偏振片的相对夹角为两轴角之差。自定义光路应结合场景 JSON 解释。

测量 CSV 必须包含 `angle_deg,intensity`，可附 `uncertainty`。导入保留负读数。模拟数据还记录实际角度、模型真值和来源标签。拟合所用数据与采样时配置绑定，改变参数后可先恢复测量条件再保存。

ZIP 实验包包含 `experiment.json`、`scan.csv`、`stages.csv`；有测量／拟合时另含 `measurements.csv`、`fit.json`。`experiment.json` 可作为场景配置导入；测量 CSV 可单独重新导入。

SQLite 默认位于 `data/experiments.sqlite3`。浏览器令牌用于区分本地记录；这是本机实验记录机制，课堂账号与教师管理在后续部署阶段建设。

## 物理定义与适用范围

光沿 +z 传播，图中 +x 向右、+y 向上，0°轴沿 +x，逆时针为正。采用 `E(t)=Re[E exp(i(kz−ωt))]`，`S₃=−2 Im(Ex Ey*)`。强度为归一化的时间平均量；零光强下 DOP 显示“—”。完整定义见 [模型约定](docs/model_conventions.md)。

线偏振光经过理想检偏器时 `I_out=I_before cos²θ`；`I_before` 是检偏器前强度。界面卡片在自定义光路中始终显示末级器件前强度。

非理想偏振片采用“二向色透射 → 各向同性退偏”：`0≤T⊥≤T∥≤1`、`0≤d≤1`，`ER=T∥/T⊥`。d 保持本层 S₀、缩放偏振分量。有限消光比与退偏分开控制；损耗已通过透过率计入。

拟合模型为 `I(β)=A cos²(β−β₀)+B`，A、B 非负，扫描对象需为末级检偏器。R² 是决定系数，可为负；常量／近常量数据不报告 R² 和不可辨识的轴角。扫描中间器件可能包含更高次谐波，应直接分析完整矩阵曲线。

当前模型描述单色、正入射、固定光轴的集总器件链；斜入射、空间衍射、角分布散射、多次反射和光谱平均属于后续扩展。真实偏差分析应结合实验器件与探测器的标定参数。

## 验证与后续工作

```powershell
python -s -m unittest discover -s tests -v
python -s scripts/benchmark.py
python -s scripts/validate_models.py
python -s scripts/check_ui_contrast.py
python -s scripts/export_scenarios.py
```

当前已通过 **36 项自动测试**，覆盖解析基准、100 组随机态双路径对照、非理想极限、部分偏振、参数恢复、稳健拟合、常量／负 R²、记录隔离、数据往返及零强度导出。测试统一调用当前分层接口。浏览器完成了主流程人工自动化验收，详见 [开发与验收记录](docs/development_status.md)。

本机 100 次基准中，三片偏振片 3601 点扫描 P95：Jones 0.74 ms、Mueller 1.86 ms、双路径 2.81 ms；八组 361 点曲线与 Plotly 对象组装 P95 为 18.31 ms。原始环境及计时见 [benchmark.json](docs/validation/benchmark.json)。这里衡量计算与对象组装，浏览器绘制和网络延迟另行测量。

下一阶段按[建设方案](docs/项目规模化建设方案.md)继续开展：第三方偏振库交叉验证、30 个浏览器会话持续 20 分钟容量测试、教师模板分发与课堂试用。当前版本适合本机教学演示、实验探索和数据分析。
