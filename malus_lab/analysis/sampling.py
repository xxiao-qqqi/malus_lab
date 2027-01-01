from dataclasses import dataclass
import numpy as np
from ..physics.propagation import scan


@dataclass(frozen=True)
class MeasurementPoint:
    angle: float
    actual_angle: float | None
    value: float
    uncertainty: float | None
    model_intensity: float | None


@dataclass(frozen=True)
class MeasurementSeries:
    config: object
    points: tuple[MeasurementPoint, ...]
    data_kind: str = 'simulated_measurement'


def sample(config, angles, start_index=0):
    """每个样本独立随机子流；逐点与整段采样可重现同一序列。"""
    config.validate()
    angles = np.asarray(angles, dtype=float)
    if angles.ndim != 1 or not 1 <= len(angles) <= 10001 or not np.all(np.isfinite(angles)):
        raise ValueError('测量须包含 1～10,001 个有限角度')
    if not isinstance(start_index, int) or start_index < 0:
        raise ValueError('样本起始编号须为非负整数')
    draws = []
    m = config.measurement
    for i, angle in enumerate(angles):
        generator = np.random.default_rng(np.random.SeedSequence([m.seed, start_index+i]))
        actual = float(angle)+m.angle_offset+generator.normal(0,m.angle_noise)
        draws.append((actual, generator.normal(0,m.noise)))
    model_values = scan(config, np.array([d[0] for d in draws])).intensity
    points = []
    for angle, (actual, noise), model in zip(angles, draws, model_values):
        value = m.gain*model+m.background+noise
        points.append(MeasurementPoint(float(angle),actual,float(value),m.noise or None,float(model)))
    return MeasurementSeries(config,tuple(points))
