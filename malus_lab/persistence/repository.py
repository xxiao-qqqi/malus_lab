"""本地 SQLite 仓储；会话令牌只访问自己的实验。"""
from contextlib import contextmanager, closing
from pathlib import Path
import sqlite3
import json
from dataclasses import asdict
from ..application.controller import ExperimentRecord
from ..analysis.sampling import MeasurementSeries,MeasurementPoint
from ..analysis.fitting import FitResult
from .schema import payload,from_dict
from .export import fit_payload


class ExperimentRepository:
    def __init__(self,path): self.path=Path(path)

    @contextmanager
    def connect(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.path,timeout=10)) as connection:
            with connection:
                connection.execute('PRAGMA journal_mode=WAL')
                connection.execute('CREATE TABLE IF NOT EXISTS experiments (id TEXT PRIMARY KEY, owner TEXT, name TEXT, created TEXT, content TEXT)')
                yield connection

    def save(self,owner,record):
        data=payload(record.config)
        data['measurements']={'kind':record.measurements.data_kind,'points':[asdict(p) for p in record.measurements.points]} if record.measurements else None
        data['fit']=fit_payload(record.fit) if record.fit else None
        with self.connect() as db:
            db.execute('INSERT INTO experiments VALUES (?,?,?,?,?)',
                (record.id,owner,record.name,record.created_at,json.dumps(data,ensure_ascii=False,allow_nan=False)))

    def list(self,owner):
        with self.connect() as db:
            return db.execute('SELECT id,name,created FROM experiments WHERE owner=? ORDER BY created DESC LIMIT 100',(owner,)).fetchall()

    def load(self,owner,record_id):
        with self.connect() as db:
            row=db.execute('SELECT name,created,content FROM experiments WHERE owner=? AND id=?',(owner,record_id)).fetchone()
        if row is None: raise ValueError('未找到该实验')
        name,created,content=row;data=json.loads(content);config=from_dict(data)
        series=None;fit=None
        if data.get('measurements'):
            m=data['measurements'];series=MeasurementSeries(config,tuple(MeasurementPoint(**p) for p in m['points']),m['kind'])
        if data.get('fit'):
            import numpy as np
            values=data['fit'];values['prediction']=np.array(values['prediction']);values['residuals']=np.array(values['residuals'])
            fit=FitResult(**values)
        return ExperimentRecord(record_id,name,created,config,series,fit)
