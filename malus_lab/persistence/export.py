from dataclasses import asdict
import csv
import io
import json
import zipfile
import importlib.metadata
from ..physics.propagation import scan,simulate
from ..analysis.sampling import MeasurementSeries,MeasurementPoint
from .schema import payload


def csv_content(headers,rows):
    stream=io.StringIO(newline='')
    writer=csv.writer(stream);writer.writerow(headers);writer.writerows(rows)
    return stream.getvalue().encode('utf-8-sig')


def scan_csv(config):
    result=scan(config)
    rows=[]
    for i,a in enumerate(result.angles):
        rows.append([float(a),float(result.intensity[i]),
            float(result.reference[i]) if result.reference is not None else '',
            float(result.jones_intensity[i]) if result.jones_intensity is not None else '',
            float(result.mueller_intensity[i]) if result.mueller_intensity is not None else '',
            *[float(s) for s in result.stokes[i]],result.framework])
    return csv_content(['angle_deg','intensity','reference_intensity','jones_intensity','mueller_intensity',
                         'S0','S1','S2','S3','framework'],rows)


def stage_csv(config):
    result=simulate(config);rows=[]
    for i,stage in enumerate(result.stages):
        for framework,values in [('jones',result.jones_stokes),('mueller',result.mueller_stokes)]:
            if values is not None:
                rows.append([i,stage.name,framework,*[float(v) for v in values[i]]])
    return csv_content(['stage_index','stage_name','framework','S0','S1','S2','S3'],rows)


def measurement_csv(series):
    return csv_content(['angle_deg','intensity','uncertainty','actual_angle_deg','model_intensity','data_kind'],
        [[p.angle,p.value,p.uncertainty if p.uncertainty is not None else '',
          p.actual_angle if p.actual_angle is not None else '',p.model_intensity if p.model_intensity is not None else '',
          series.data_kind] for p in series.points])


def import_measurements(content,config):
    if len(content)>2_000_000:
        raise ValueError('测量 CSV 不能超过 2 MB')
    try:
        reader=csv.DictReader(io.StringIO(content.decode('utf-8-sig')))
        if not {'angle_deg','intensity'}.issubset(reader.fieldnames or []):
            raise ValueError('CSV 须含 angle_deg、intensity，可选 uncertainty')
        points=[]
        import math
        for row in reader:
            a,v=float(row['angle_deg']),float(row['intensity'])
            uncertainty=float(row['uncertainty']) if row.get('uncertainty') else None
            if not math.isfinite(a) or not math.isfinite(v) or (uncertainty is not None and (not math.isfinite(uncertainty) or uncertainty<=0)):
                raise ValueError('角度、强度须有限，标准差须为正')
            points.append(MeasurementPoint(a,None,v,uncertainty,None))
            if len(points)>10001: raise ValueError('单组最多 10,001 个测量点')
        if not points: raise ValueError('CSV 没有数据')
        return MeasurementSeries(config,tuple(points),'imported_measurement')
    except (UnicodeError,TypeError,KeyError) as exc:
        raise ValueError('请检查 CSV 编码和字段') from exc


def fit_payload(fit):
    return {k:(v.tolist() if hasattr(v,'tolist') else v) for k,v in asdict(fit).items()}


def experiment_package(record):
    stream=io.BytesIO();meta=payload(record.config)
    meta.update({'experiment_id':record.id,'name':record.name,'created_at':record.created_at,
                 'package_versions':{p:importlib.metadata.version(p) for p in ['numpy','nicegui','plotly','scipy']}})
    with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as bundle:
        bundle.writestr('experiment.json',json.dumps(meta,ensure_ascii=False,indent=2,allow_nan=False))
        bundle.writestr('scan.csv',scan_csv(record.config))
        bundle.writestr('stages.csv',stage_csv(record.config))
        if record.measurements:
            bundle.writestr('measurements.csv',measurement_csv(record.measurements))
        if record.fit:
            bundle.writestr('fit.json',json.dumps(fit_payload(record.fit),ensure_ascii=False,indent=2,allow_nan=False))
    return stream.getvalue()
