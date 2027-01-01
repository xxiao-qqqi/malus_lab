"""角度：度；E(t)=Re[E exp(i(kz−ωt))]；S3=−2 Im(<Ex Ey*>)。"""
import numpy as np


def rotation(angle):
    a = np.deg2rad(angle)
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s], [s, c]])


def stokes_rotation(angle):
    a = 2 * np.deg2rad(angle)
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1.]])
