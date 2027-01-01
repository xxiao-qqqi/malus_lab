"""生成独立解析基准和两套业务求解器的一致性报告。"""
from dataclasses import replace
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from malus_lab.application.templates import template
from malus_lab.domain.models import SourceConfig,OpticalElement
from malus_lab.physics.propagation import scan,simulate
from malus_lab.physics.comparison import compare_stages


def main():
    rng=np.random.default_rng(20270101)
    angles=np.linspace(0,360,361)
    worst_stokes=worst_intensity=worst_nonideal=0.
    for _ in range(256):
        source=SourceConfig(polarization='elliptical',angle=float(rng.uniform(-180,180)),
            ellipticity=float(rng.uniform(.01,1)),handedness=int(rng.choice([-1,1])))
        elements=tuple(OpticalElement(name=f'器件 {i+1}',kind=kind,angle=float(rng.uniform(-180,180)),
                                     retardance=float(rng.uniform(0,360)))
                       for i,kind in enumerate(['waveplate','polarizer','waveplate']))
        config=replace(template('compare'),source=source,elements=elements)
        current=compare_stages(simulate(config));sweep=scan(config,angles)
        worst_stokes=max(worst_stokes,current['max_stokes_difference'],sweep.max_stokes_difference)
        worst_intensity=max(worst_intensity,float(np.max(abs(sweep.jones_intensity-sweep.mueller_intensity))))
    for _ in range(512):
        elements=[]
        for i in range(2):
            low,high=sorted(rng.uniform(0,1,2))
            elements.append(OpticalElement(name=f'偏振片 {i+1}',ideal=False,angle=float(rng.uniform(0,180)),
                transmission_parallel=float(high),transmission_perpendicular=float(low),retention=float(rng.uniform(0,1))))
        a,b=elements
        config=replace(template('nonideal'),elements=tuple(elements))
        av1=(a.transmission_parallel+a.transmission_perpendicular)/2
        bv1=(a.transmission_parallel-a.transmission_perpendicular)/2
        av2=(b.transmission_parallel+b.transmission_perpendicular)/2
        bv2=(b.transmission_parallel-b.transmission_perpendicular)/2
        expected=av1*av2+a.retention*bv1*bv2*np.cos(2*np.deg2rad(angles-a.angle))
        worst_nonideal=max(worst_nonideal,float(np.max(abs(scan(config,angles).intensity-expected))))
    natural=replace(template('double'),source=SourceConfig(polarization='unpolarized'))
    report={'generated_at':datetime.now(timezone.utc).isoformat(),'seed':20270101,
        'tolerance':{'atol':1e-12,'rtol':1e-12},
        'single_analyzer_special_angles':{'angles':[0,45,90,180],
            'actual':scan(template('single'),[0,45,90,180]).intensity.tolist(),'expected':[1,.5,0,1]},
        'natural_double_45':{'actual':simulate(natural).transmitted,'expected':.25},
        'natural_triple_0_45_90':{'actual':simulate(template('triple')).transmitted,'expected':.125},
        'independent_frameworks':{'random_configurations':256,'scan_points_each':361,
            'max_stage_or_scan_stokes_error':worst_stokes,'max_scan_intensity_error':worst_intensity},
        'nonideal_analytic':{'random_configurations':512,'scan_points_each':361,'max_intensity_error':worst_nonideal}}
    report['passed']=max(worst_stokes,worst_intensity,worst_nonideal)<1e-12
    target=ROOT/'docs/validation/model_validation.json';target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if not report['passed']:raise SystemExit(1)


if __name__=='__main__':main()
