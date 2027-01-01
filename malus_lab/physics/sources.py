import numpy as np
from .conventions import rotation


def source_ratio(source):
    if source.polarization == 'linear':
        return 0.0
    return (1.0 if source.polarization == 'circular' else source.ellipticity) * source.handedness


def jones_source(source):
    source.validate()
    if not source.fully_polarized:
        raise ValueError('自然光与部分偏振光使用斯托克斯—穆勒框架')
    ratio = source_ratio(source)
    return np.sqrt(source.intensity) * rotation(source.angle) @ np.array([1., 1j*ratio]) / np.sqrt(1+ratio**2)


def stokes_source(source):
    """直接构造 Stokes，不调用 Jones 路径。"""
    source.validate()
    if source.polarization == 'unpolarized':
        return np.array([source.intensity, 0., 0., 0.])
    ratio = source_ratio(source)
    linear = (1-ratio**2)/(1+ratio**2)
    alpha = 2*np.deg2rad(source.angle)
    p = source.degree if source.polarization == 'partial' else 1.0
    return source.intensity * np.array([1., p*linear*np.cos(alpha),
                                        p*linear*np.sin(alpha), p*2*ratio/(1+ratio**2)])
