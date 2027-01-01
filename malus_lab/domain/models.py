"""物理配置采用不可变对象；播放、显示和记录不混入物理参数。"""
from dataclasses import dataclass, field, replace
import math

POLARIZATIONS = {'linear', 'circular', 'elliptical', 'unpolarized', 'partial'}
FRAMEWORKS = {'auto', 'jones', 'mueller', 'compare'}


def finite(*values):
    if any(not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) for v in values):
        raise ValueError('参数须为有限数值')


@dataclass(frozen=True)
class SourceConfig:
    polarization: str = 'linear'
    intensity: float = 1.0
    angle: float = 0.0
    ellipticity: float = 0.5
    degree: float = 0.6
    handedness: int = 1

    def validate(self):
        finite(self.intensity, self.angle, self.ellipticity, self.degree)
        if self.polarization not in POLARIZATIONS:
            raise ValueError('不支持的偏振态')
        valid_ratio = (0 <= self.ellipticity <= 1 if self.polarization == 'partial'
                       else 0 < self.ellipticity <= 1)
        if self.intensity < 0 or not valid_ratio or not 0 <= self.degree <= 1:
            raise ValueError('光强应非负，短长轴比在 (0,1] 内（部分偏振允许 0），偏振度在 [0,1] 内')
        if self.handedness not in {-1, 1}:
            raise ValueError('旋向应为 +1 或 −1')

    @property
    def fully_polarized(self):
        return self.polarization in {'linear', 'circular', 'elliptical'}


@dataclass(frozen=True)
class OpticalElement:
    name: str = '检偏器'
    kind: str = 'polarizer'
    angle: float = 45.0
    ideal: bool = True
    transmission_parallel: float = 0.95
    transmission_perpendicular: float = 0.005
    retention: float = 1.0
    retardance: float = 90.0

    def validate(self):
        finite(self.angle, self.transmission_parallel, self.transmission_perpendicular,
               self.retention, self.retardance)
        if self.kind not in {'polarizer', 'waveplate'}:
            raise ValueError('器件类型须为偏振片或波片')
        if not isinstance(self.ideal, bool) or not isinstance(self.name, str) or len(self.name) > 80:
            raise ValueError('器件名称或理想状态无效')
        if not 0 <= self.transmission_perpendicular <= self.transmission_parallel <= 1:
            raise ValueError('透过率须满足 0 ≤ T⊥ ≤ T∥ ≤ 1')
        if not 0 <= self.retention <= 1:
            raise ValueError('偏振保留因子 d 应在 [0,1] 内')
        if self.kind == 'waveplate' and not self.ideal:
            raise ValueError('当前波片采用无损理想模型')


@dataclass(frozen=True)
class ScanConfig:
    start: float = 0.0
    stop: float = 360.0
    step: float = 1.0

    def validate(self):
        finite(self.start, self.stop, self.step)
        if self.stop <= self.start or self.step <= 0:
            raise ValueError('扫描终点须大于起点，步长须大于零')
        if math.ceil((self.stop - self.start) / self.step) + 1 > 10001:
            raise ValueError('每组扫描最多 10,001 个点，请增大步长')


@dataclass(frozen=True)
class MeasurementConfig:
    gain: float = 1.0
    background: float = 0.02
    noise: float = 0.01
    angle_offset: float = 0.0
    angle_noise: float = 0.0
    seed: int = 20270101

    def validate(self):
        finite(self.gain, self.background, self.noise, self.angle_offset, self.angle_noise)
        if self.gain < 0 or self.noise < 0 or self.angle_noise < 0:
            raise ValueError('增益与噪声标准差应非负')
        if isinstance(self.seed, bool) or not isinstance(self.seed, int) or not 0 <= self.seed < 2**32:
            raise ValueError('随机种子应为 0～2³²−1 的整数')


@dataclass(frozen=True)
class ExperimentConfig:
    source: SourceConfig = field(default_factory=SourceConfig)
    elements: tuple[OpticalElement, ...] = field(default_factory=lambda: (
        OpticalElement(name='起偏器', angle=0), OpticalElement()))
    scan: ScanConfig = field(default_factory=ScanConfig)
    measurement: MeasurementConfig = field(default_factory=MeasurementConfig)
    framework: str = 'auto'
    scanned_index: int = -1
    configuration: str = 'double'

    def validate(self):
        self.source.validate()
        self.scan.validate()
        self.measurement.validate()
        if self.framework not in FRAMEWORKS:
            raise ValueError('未知计算框架')
        if not 1 <= len(self.elements) <= 8:
            raise ValueError('光路须包含 1～8 个器件')
        for element in self.elements:
            element.validate()
        if isinstance(self.scanned_index, bool) or not isinstance(self.scanned_index, int):
            raise ValueError('扫描器件索引须为整数')
        if not -len(self.elements) <= self.scanned_index < len(self.elements):
            raise ValueError('扫描器件索引越界')
        if self.framework in {'jones', 'compare'} and not self.jones_compatible:
            raise ValueError('琼斯／双框架模式要求完全偏振源与理想非退偏器件，请选择自动或穆勒')

    @property
    def jones_compatible(self):
        return self.source.fully_polarized and all(e.ideal for e in self.elements)

    @property
    def scan_index(self):
        return self.scanned_index % len(self.elements)

    def with_angle(self, angle):
        elements = list(self.elements)
        elements[self.scan_index] = replace(elements[self.scan_index], angle=float(angle))
        return replace(self, elements=tuple(elements))
