"""课程任务与初始配置；答案由界面折叠展示。"""
from dataclasses import dataclass, replace
from ..domain.models import SourceConfig, ScanConfig, MeasurementConfig
from .templates import template


@dataclass(frozen=True)
class Lesson:
    title: str
    question: str
    actions: str
    reference: str


LESSONS = {
    'E01': Lesson('单检偏器与夹角', '轴角从 0° 转到 90°，哪一分量决定透射光强？',
        '依次设置 0°、45°、90°、180°；开启双框架校验；导出扫描 CSV。',
        '源沿 0°且强度为 1 时，四个位置依次为 1、0.5、0、1；周期为 180°。'),
    'E02': Lesson('自然光与双偏振片', '自然光强度为 1，检偏器在 45°时最终光强是多少？',
        '查看逐级 Stokes 表；比较源强度、起偏器后强度和最终输出。',
        '第一片后平均光强为 1/2；第二片后为 (1/2) cos²45° = 1/4。'),
    'E03': Lesson('三片偏振片', '在正交的两片之间插入 45°偏振片，输出为何恢复？',
        '观察 0°／45°／90°光路；选中中间片并扫描；切换为线偏振源比较。',
        '自然光输出为 1/8；沿 0°的线偏振源输出为 1/4。改变中间片时需逐级相乘。'),
    'E04': Lesson('四种初始偏振态', '圆偏振和自然光的单检偏器曲线相同，它们是同一状态吗？',
        '依次选择线、圆、椭圆和自然光；各保存一组；比较曲线、电场及 Stokes。',
        '圆偏振与自然光均恒为 0.5，但 DOP 分别为 1 和 0；轴比 0.5 的椭圆光范围为 0.2～0.8。'),
    'E05': Lesson('采样与最小二乘', '噪声、背景与轴角零偏分别怎样影响拟合？',
        '每 15°采样得到 13 点；拟合；记录 A、B、β₀、R²、RMSE 和残差；保留种子。',
        '模型为 A cos²(β−β₀)+B。当前初始背景为 0.02、读出噪声标准差为 0.01；参数应结合随机误差解释。'),
    'E06': Lesson('模型与参数检验', '整体旋转所有光轴和只转动检偏器的效果相同吗？',
        '改变源强度；整体旋转源与器件；比较 1°与 0.1°网格；保存对比。',
        '线性模型中强度随源强度等比例变化；整体旋转不改变相对角，输出不变。'),
    'E07': Lesson('Jones / Mueller 一致性', '两套独立传播为什么应在理想完全偏振条件下一致？',
        '比较逐级光强和 Stokes；更换线、圆、椭圆源；导出逐级 CSV。',
        '比较转换后的同一物理量，采用归一化强度 atol=rtol=1e−12；自然光使用 Mueller。'),
    'E08': Lesson('部分偏振与偏振度', 'p 从 0 增加到 1 时，单检偏器曲线的可见度怎样变化？',
        '保持部分偏振的轴比为 0、主轴为 0°；改变 p；观察源 DOP 和曲线极值。',
        '初始任务为线偏振分量与自然光的混合：I=(1+p cos2β)/2；p=0 为常量，p=1 回到 cos²β。'),
    'E09': Lesson('非理想器件与偏差', '漏光、退偏、角度零偏和探测器背景能否仅凭一条曲线区分？',
        '先保存基准；分别改变 T⊥、d、背景与角度零偏；比较极小值、DOP 和残差。',
        '有限消光比抬高正交残余；第一片后的退偏降低后续调制度；末级退偏保持本级 S₀，却降低输出 DOP。背景也可抬高极小值，需结合状态和独立标定归因。'),
    'E10': Lesson('波片与庞加莱球', '四分之一波片怎样把 45°入射线偏振变为圆偏振？',
        '观察波片后的电场；切换 δ=90°与 180°；比较两框架和逐级强度。',
        '理想波片改变相对相位，保持强度与完全偏振度；线偏振的等幅正交分量在相差 90°时形成圆偏振。'),
}


def lesson_config(code):
    if code not in LESSONS:
        raise ValueError('未知课程任务')
    config=template({'E01':'single','E02':'double','E03':'triple','E04':'single','E05':'single',
                     'E06':'double','E07':'compare','E08':'partial','E09':'nonideal','E10':'waveplate'}[code])
    if code=='E02':config=replace(config,source=SourceConfig(polarization='unpolarized'))
    if code=='E05':config=replace(config,scan=ScanConfig(stop=180),measurement=MeasurementConfig())
    if code=='E10':config=replace(config,framework='compare')
    config.validate()
    return config
