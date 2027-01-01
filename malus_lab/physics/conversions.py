import numpy as np


def jones_to_stokes(field):
    x, y = np.asarray(field, dtype=complex)[..., 0], np.asarray(field, dtype=complex)[..., 1]
    cross = x * y.conj()
    return np.stack((abs(x)**2 + abs(y)**2, abs(x)**2 - abs(y)**2,
                     2 * cross.real, -2 * cross.imag), axis=-1)


def stokes_to_coherency(stokes):
    s0, s1, s2, s3 = np.moveaxis(np.asarray(stokes, dtype=float), -1, 0)
    row1 = np.stack((s0 + s1, s2 - 1j*s3), axis=-1)
    row2 = np.stack((s2 + 1j*s3, s0 - s1), axis=-1)
    return .5 * np.stack((row1, row2), axis=-2)


def degree_of_polarization(stokes):
    values = np.asarray(stokes, dtype=float)
    intensity = values[..., 0]
    degree = np.divide(np.linalg.norm(values[..., 1:], axis=-1), intensity,
                       out=np.full_like(intensity, np.nan), where=intensity > 1e-14)
    return np.clip(degree, 0, 1)
