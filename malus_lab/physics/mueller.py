"""独立解析 Mueller 器件；不由 Jones 矩阵转换生成。"""
import numpy as np


def matrix(element, angle=None):
    a = 2*np.deg2rad(element.angle if angle is None else angle)
    co, si = np.cos(a), np.sin(a)
    shape = np.shape(a)
    q = np.zeros(shape + (4, 4))
    q[..., 0, 0] = q[..., 3, 3] = 1
    q[..., 1, 1] = q[..., 2, 2] = co
    q[..., 1, 2], q[..., 2, 1] = -si, si
    if element.kind == 'waveplate':
        delta = np.deg2rad(element.retardance)
        base = np.array([[1,0,0,0],[0,1,0,0],[0,0,np.cos(delta),-np.sin(delta)],
                         [0,0,np.sin(delta),np.cos(delta)]], dtype=float)
        retention = 1.0
    else:
        tp, ts = (1., 0.) if element.ideal else (element.transmission_parallel, element.transmission_perpendicular)
        av, diff, cross = (tp+ts)/2, (tp-ts)/2, np.sqrt(tp*ts)
        base = np.array([[av,diff,0,0],[diff,av,0,0],[0,0,cross,0],[0,0,0,cross]])
        retention = 1.0 if element.ideal else element.retention
    result = q @ base @ np.swapaxes(q, -1, -2)
    return np.array([1., retention, retention, retention])[..., :, None] * result


def propagate(stokes, elements):
    stages = [np.asarray(stokes, dtype=float).copy()]
    for element in elements:
        stokes = matrix(element) @ stokes
        stages.append(stokes.copy())
    return stages
