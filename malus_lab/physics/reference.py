"""可独立核验的解析光强关系。"""
import numpy as np


def single_projection(source, angle):
    delta = np.deg2rad(np.asarray(angle)-source.angle)
    if source.polarization in {'unpolarized', 'circular'}:
        return np.full_like(delta, source.intensity/2, dtype=float)
    r = 0 if source.polarization == 'linear' else source.ellipticity
    pure = (np.cos(delta)**2+r*r*np.sin(delta)**2)/(1+r*r)
    p = source.degree if source.polarization == 'partial' else 1.
    return source.intensity*(p*pure+(1-p)/2)


def ideal_reference(config, angles):
    if any(e.kind != 'polarizer' or not e.ideal for e in config.elements):
        return None
    axes = [np.full_like(np.asarray(angles, dtype=float), e.angle) for e in config.elements]
    axes[config.scan_index] = np.asarray(angles, dtype=float)
    values = single_projection(config.source, axes[0])
    for previous, current in zip(axes, axes[1:]):
        values *= np.cos(np.deg2rad(current-previous))**2
    return values
