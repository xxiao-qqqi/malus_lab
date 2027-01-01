from dataclasses import dataclass
import numpy as np
from . import jones, mueller
from .sources import jones_source, stokes_source
from .conversions import jones_to_stokes, degree_of_polarization
from .reference import ideal_reference


@dataclass(frozen=True)
class StageResult:
    name: str
    stokes: np.ndarray
    field: np.ndarray | None

    @property
    def intensity(self):
        return max(0., float(self.stokes[0]))

    @property
    def degree(self):
        return float(degree_of_polarization(self.stokes))


@dataclass(frozen=True)
class OpticalResult:
    framework: str
    stages: tuple[StageResult, ...]
    jones_stokes: np.ndarray | None = None
    mueller_stokes: np.ndarray | None = None

    @property
    def transmitted(self):
        return self.stages[-1].intensity

    @property
    def before_analyzer(self):
        return self.stages[-2].intensity


@dataclass(frozen=True)
class ScanResult:
    angles: np.ndarray
    intensity: np.ndarray
    stokes: np.ndarray
    framework: str
    reference: np.ndarray | None
    jones_intensity: np.ndarray | None
    mueller_intensity: np.ndarray | None
    max_stokes_difference: float | None


def framework_for(config):
    config.validate()
    if config.framework == 'auto':
        return 'jones' if config.jones_compatible else 'mueller'
    return config.framework


def simulate(config):
    framework = framework_for(config)
    names = ['光源'] + [e.name for e in config.elements]
    fields = jones.propagate(jones_source(config.source), config.elements) if framework in {'jones', 'compare'} else None
    sm = np.array(mueller.propagate(stokes_source(config.source), config.elements)) if framework in {'mueller','compare'} else None
    sj = np.array([jones_to_stokes(f) for f in fields]) if fields is not None else None
    stokes = sj if sj is not None else sm
    stages = tuple(StageResult(name, s, fields[i] if fields is not None else None)
                   for i,(name,s) in enumerate(zip(names,stokes)))
    return OpticalResult(framework, stages, sj, sm)


def angle_grid(scan):
    scan.validate()
    count = int(np.floor((scan.stop-scan.start)/scan.step+1e-10))
    values = scan.start + np.arange(count+1)*scan.step
    if values[-1] < scan.stop-1e-9:
        values = np.append(values, scan.stop)
    else:
        values[-1] = scan.stop
    return values


def scan(config, angles=None):
    framework = framework_for(config)
    angles = angle_grid(config.scan) if angles is None else np.asarray(angles, dtype=float)
    if angles.ndim != 1 or not 1 <= len(angles) <= 10001 or not np.all(np.isfinite(angles)):
        raise ValueError('角度网格应包含 1～10,001 个有限数值')
    count = len(angles)
    field = np.broadcast_to(jones_source(config.source),(count,2)).copy() if framework in {'jones','compare'} else None
    stokes = np.broadcast_to(stokes_source(config.source),(count,4)).copy() if framework in {'mueller','compare'} else None
    max_difference = 0.0 if framework == 'compare' else None
    for i,element in enumerate(config.elements):
        axis = angles if i == config.scan_index else None
        if field is not None:
            field = np.einsum('...ij,...j->...i', jones.matrix(element,axis),field)
        if stokes is not None:
            stokes = np.einsum('...ij,...j->...i', mueller.matrix(element,axis),stokes)
        if framework == 'compare':
            max_difference = max(max_difference,float(np.max(abs(jones_to_stokes(field)-stokes))))
    sj = jones_to_stokes(field) if field is not None else None
    final = sj if sj is not None else stokes
    intensity = np.maximum(0,final[:,0])
    return ScanResult(angles,intensity,final,framework,ideal_reference(config,angles),
                      sj[:,0] if sj is not None else None,stokes[:,0] if stokes is not None else None,max_difference)
