"""逐级与扫描的双框架验收指标。"""
import numpy as np


def compare_stages(result):
    if result.jones_stokes is None or result.mueller_stokes is None:
        return None
    delta = result.jones_stokes-result.mueller_stokes
    return {'rmse':float(np.sqrt(np.mean(delta[:,0]**2))),
            'max_intensity_difference':float(np.max(abs(delta[:,0]))),
            'max_stokes_difference':float(np.max(abs(delta))),
            'passed':bool(np.allclose(result.jones_stokes,result.mueller_stokes,atol=1e-12,rtol=1e-12))}
