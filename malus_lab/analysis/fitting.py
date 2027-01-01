from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class FitResult:
    amplitude: float
    background: float
    angle: float | None
    r_squared: float | None
    rmse: float
    sse: float
    sst: float
    rank: int
    condition_number: float
    method: str
    prediction: np.ndarray
    residuals: np.ndarray
    constant: bool

    def predict(self, angles):
        return self.amplitude*np.cos(np.deg2rad(np.asarray(angles)-(self.angle or 0)))**2+self.background


def fit_malus(angles, values, uncertainty=None, robust=False):
    x, y = np.asarray(angles,dtype=float),np.asarray(values,dtype=float)
    if x.ndim != 1 or x.shape != y.shape or not 4 <= len(x) <= 10001:
        raise ValueError('拟合需要 4～10,001 个角度与光强配对样本')
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
        raise ValueError('拟合数据须为有限数值')
    a = 2*np.deg2rad(x)
    design = np.column_stack((np.ones_like(x),np.cos(a),np.sin(a)))
    sigma = np.ones_like(y) if uncertainty is None else np.asarray(uncertainty,dtype=float)
    if sigma.shape != y.shape or not np.all(np.isfinite(sigma)) or np.any(sigma <= 0):
        raise ValueError('每个标准差须为正的有限值')
    coefficients,_,rank,singular = np.linalg.lstsq(design/sigma[:,None], y/sigma,rcond=None)
    if rank < 3:
        raise ValueError('采样角度不足以辨识幅值、背景和轴角，请增加不同角度')
    c0,c1,c2 = coefficients
    depth = np.hypot(c1,c2)
    amplitude,background = 2*depth,c0-depth
    phase = .5*np.arctan2(c2,c1)
    method = '加权线性最小二乘' if uncertainty is not None else '线性最小二乘'
    if background < -1e-12 or robust:
        from scipy.optimize import least_squares
        initial = np.array([max(amplitude,1e-12),phase,max(background,1e-12)])
        def residual(params):
            return (params[0]*np.cos(np.deg2rad(x)-params[1])**2+params[2]-y)/sigma
        solution = least_squares(residual,initial,bounds=([0,-np.inf,0],[np.inf,np.inf,np.inf]),
                                 loss='soft_l1' if robust else 'linear',max_nfev=2000)
        if not solution.success:
            raise ValueError('拟合尚未收敛，请检查采样角度和测量数据')
        amplitude,phase,background = solution.x
        method = '有边界稳健最小二乘' if robust else '有边界最小二乘'
    background = max(0.,float(background))
    prediction = amplitude*np.cos(np.deg2rad(x)-phase)**2+background
    residuals = y-prediction
    sse=float(residuals@residuals)
    sst=float(np.sum((y-y.mean())**2))
    threshold=len(y)*(1e-12*max(1.,float(np.max(abs(y)))))**2
    constant=sst <= threshold
    identifiable = not constant and amplitude > 1e-10*max(1.,float(np.max(abs(y))))
    return FitResult(float(amplitude),background,float(np.rad2deg(phase)%180) if identifiable else None,
                     None if constant else 1-sse/sst,float(np.sqrt(sse/len(y))),sse,sst,
                     int(rank),float(singular[0]/singular[-1]),method,prediction,residuals,constant)


def fit_series(series, robust=False):
    config=series.config
    if config.scan_index!=len(config.elements)-1 or config.elements[-1].kind!='polarizer':
        raise ValueError('马吕斯拟合需扫描末级检偏器，请选中末级偏振片后重新采样')
    sigma=[p.uncertainty for p in series.points]
    uncertainty=np.array(sigma,dtype=float) if all(s is not None and s>0 for s in sigma) else None
    return fit_malus([p.angle for p in series.points],[p.value for p in series.points],uncertainty,robust)
