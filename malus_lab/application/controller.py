from dataclasses import dataclass, replace
from datetime import datetime, timezone
from uuid import uuid4
from ..physics.propagation import simulate, scan
from ..analysis.sampling import sample, MeasurementSeries
from ..analysis.fitting import fit_series
from .templates import template


@dataclass(frozen=True)
class ExperimentRecord:
    id: str
    name: str
    created_at: str
    config: object
    measurements: MeasurementSeries | None
    fit: object | None


class LabController:
    def __init__(self):
        self.config=template('double')
        self.revision=0
        self.playing=False
        self.speed=30.
        self.series=None
        self.fit=None
        self.records=[]
        self._cache_key=None
        self._scan=None

    def set_config(self,config):
        config.validate()
        self.config=config
        self.revision+=1

    def load_template(self,name):
        self.playing=False
        self.series=None
        self.fit=None
        self.set_config(template(name))

    def set_angle(self,angle):
        self.set_config(self.config.with_angle(angle))

    def result(self): return simulate(self.config)

    def sweep(self):
        key=self.config.with_angle(0.)
        if key!=self._cache_key:
            self._scan=scan(self.config)
            self._cache_key=key
        return self._scan

    def measure(self,angles):
        self.series=sample(self.config,angles)
        self.fit=None
        return self.series

    def measure_point(self):
        config=self.config
        if self.series is not None and (self.series.data_kind!='simulated_measurement' or
                self.series.config.with_angle(0)!=config.with_angle(0)):
            raise ValueError('参数已变化，请清空测量或重新整段采样，以保持一组测量条件一致')
        previous=self.series.points if self.series else ()
        if len(previous)>=10001:
            raise ValueError('单组测量最多 10,001 点')
        one=sample(config,[config.elements[config.scan_index].angle],len(previous))
        self.series=MeasurementSeries(config,previous+one.points)
        self.fit=None

    def fit_measurements(self,robust=False):
        if self.series is None:
            raise ValueError('请先采样或导入测量 CSV')
        self.fit=fit_series(self.series,robust)
        return self.fit

    def clear_measurements(self):
        self.series=None;self.fit=None

    def snapshot(self,name=None):
        if len(self.records)>=8:
            raise ValueError('当前会话最多保存 8 组，请先移除一组')
        if self.series is not None and self.series.config.with_angle(0)!=self.config.with_angle(0):
            raise ValueError('当前参数与测量组不同，请恢复测量条件或清空测量后保存')
        record=ExperimentRecord(uuid4().hex,name or f'实验 {len(self.records)+1}',
                                datetime.now(timezone.utc).isoformat(),self.config,self.series,self.fit)
        self.records.append(record)
        return record

    def restore(self,record):
        self.playing=False
        self.set_config(record.config)
        self.series=record.measurements
        self.fit=record.fit
