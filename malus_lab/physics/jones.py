"""复电场传播；完全偏振、理想非退偏器件。"""
import numpy as np


def matrix(element, angle=None):
    if not element.ideal:
        raise ValueError('非理想器件请使用穆勒框架')
    a = np.deg2rad(element.angle if angle is None else angle)
    u = np.stack((np.cos(a), np.sin(a)), axis=-1)
    v = np.stack((-np.sin(a), np.cos(a)), axis=-1)
    uu = u[..., :, None] * u[..., None, :]
    if element.kind == 'polarizer':
        return uu.astype(complex)
    vv = v[..., :, None] * v[..., None, :]
    delta = np.deg2rad(element.retardance)
    return np.exp(-.5j*delta)*uu + np.exp(.5j*delta)*vv


def propagate(field, elements):
    stages = [np.asarray(field, dtype=complex).copy()]
    for element in elements:
        field = matrix(element) @ field
        stages.append(field.copy())
    return stages
