"""记录扫描内核与八组图形组装的耗时；不代替浏览器容量测试。"""
import argparse
from dataclasses import replace
from datetime import datetime, timezone
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import time
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from malus_lab.application.controller import LabController
from malus_lab.application.templates import template
from malus_lab.domain.models import SourceConfig,ScanConfig
from malus_lab.physics.propagation import scan,simulate
from malus_lab.ui.plots import intensity_figure


def timing(action,repeats):
    for _ in range(5):action()
    times=[]
    for _ in range(repeats):
        start=time.perf_counter();action();times.append((time.perf_counter()-start)*1000)
    return {'repeats':repeats,'median_ms':float(np.median(times)),
            'p95_ms':float(np.percentile(times,95)),'max_ms':max(times)}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--repeats',type=int,default=100)
    parser.add_argument('--output',default='docs/validation/benchmark.json')
    args=parser.parse_args()
    if args.repeats<100:parser.error('性能验收至少重复 100 次')
    base=replace(template('triple'),source=SourceConfig(),scan=ScanConfig(step=.1))
    report={'generated_at':datetime.now(timezone.utc).isoformat(),'python':sys.version,
            'platform':platform.platform(),'processor':platform.processor(),
            'packages':{p:importlib.metadata.version(p) for p in ['numpy','nicegui','plotly','scipy']},
            'results':{}}
    for mode in ['jones','mueller','compare']:
        config=replace(base,framework=mode)
        report['results'][f'3601_points_3_polarizers_{mode}']=timing(lambda:scan(config),args.repeats)
    lab=LabController()
    for i in range(8):
        lab.set_config(replace(lab.config,source=replace(lab.config.source,angle=i*10)))
        lab.snapshot(f'组 {i+1}')
    config=lab.config
    report['results']['361_points_8_records_and_plotly_assembly']=timing(
        lambda:intensity_figure(config,scan(config),simulate(config),lab.records),args.repeats)
    target=ROOT/args.output;target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report['results'],ensure_ascii=False,indent=2))


if __name__=='__main__':main()
