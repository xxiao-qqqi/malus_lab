from dataclasses import asdict
import json
from .. import __version__
from ..domain.models import ExperimentConfig,SourceConfig,OpticalElement,ScanConfig,MeasurementConfig

SCHEMA_VERSION=2
MAX_BYTES=2_000_000


def payload(config):
    config.validate()
    return {'schema_version':SCHEMA_VERSION,'model_version':__version__,'convention_version':'x-right-y-up-s3-negative-im-v1',
            'depolarization_model':'isotropic_after_diattenuator','rng':'numpy.PCG64/SeedSequence(seed,sample_index)',
            'config':asdict(config)}


def dumps(config):
    return json.dumps(payload(config),ensure_ascii=False,indent=2,allow_nan=False).encode('utf-8')


def from_dict(data):
    try:
        if data.get('schema_version')!=SCHEMA_VERSION:
            raise ValueError('不支持的场景版本，请使用 schema_version=2 的配置')
        raw=data['config']
        config=ExperimentConfig(source=SourceConfig(**raw['source']),
                    elements=tuple(OpticalElement(**e) for e in raw['elements']),
                    scan=ScanConfig(**raw.get('scan',{})),measurement=MeasurementConfig(**raw.get('measurement',{})),
                    framework=raw.get('framework','auto'),scanned_index=raw.get('scanned_index',-1),
                    configuration=raw.get('configuration','custom'))
        config.validate()
        return config
    except (KeyError,TypeError,AttributeError) as exc:
        raise ValueError('场景字段不完整或类型不正确') from exc


def loads(content):
    if len(content)>MAX_BYTES:
        raise ValueError('场景文件不能超过 2 MB')
    try:
        return from_dict(json.loads(content))
    except (json.JSONDecodeError,UnicodeError,RecursionError) as exc:
        raise ValueError('请上传有效的场景 JSON') from exc
