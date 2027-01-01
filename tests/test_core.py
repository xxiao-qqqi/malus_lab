"""解析基准、双框架、非理想极限、数据与会话不变量。"""
import csv
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from dataclasses import replace
import numpy as np
from malus_lab.domain.models import SourceConfig,OpticalElement,ScanConfig,MeasurementConfig
from malus_lab.application.templates import template
from malus_lab.application.controller import LabController
from malus_lab.physics.propagation import simulate,scan,angle_grid
from malus_lab.physics.comparison import compare_stages
from malus_lab.physics.conversions import stokes_to_coherency,jones_to_stokes
from malus_lab.physics.sources import jones_source,stokes_source
from malus_lab.analysis.sampling import sample
from malus_lab.analysis.fitting import fit_malus,fit_series
from malus_lab.persistence.schema import dumps,loads
from malus_lab.persistence.export import experiment_package,import_measurements,scan_csv
from malus_lab.persistence.repository import ExperimentRepository
from malus_lab.application.curriculum import LESSONS,lesson_config
from malus_lab.ui.field_view import field_figure


class ModelTests(unittest.TestCase):
    def test_malus_and_natural_light(self):
        c=template('single')
        np.testing.assert_allclose(scan(c,[0,45,90,180]).intensity,[1,.5,0,1],atol=1e-12)
        natural=replace(template('double'),source=SourceConfig(polarization='unpolarized'))
        r=simulate(natural)
        self.assertEqual(r.framework,'mueller')
        self.assertAlmostEqual(r.before_analyzer,.5)
        self.assertAlmostEqual(r.transmitted,.25)

    def test_ideal_scan_matches_reference_and_conserves_energy(self):
        for kind in ['linear','circular','elliptical','unpolarized']:
            for name in ['single','double']:
                with self.subTest(polarization=kind,configuration=name):
                    base=template(name)
                    config=replace(base,source=SourceConfig(polarization=kind,angle=32,intensity=2.3),
                                   elements=tuple(replace(e,angle=71) for e in base.elements))
                    result=scan(config,np.linspace(0,360,73))
                    self.assertIsNotNone(result.reference)
                    np.testing.assert_allclose(result.intensity,result.reference,atol=1e-12)
                    self.assertTrue(np.all(result.intensity>=0))
                    self.assertTrue(np.all(result.intensity<=config.source.intensity+1e-12))

    def test_three_polarizers_and_inserted_axis(self):
        c=template('triple')
        self.assertAlmostEqual(simulate(c).transmitted,.125)
        self.assertAlmostEqual(simulate(replace(c,source=SourceConfig())).transmitted,.25)

    def test_circular_and_natural_same_intensity_different_state(self):
        c=template('single')
        for kind in ['circular','unpolarized']:
            np.testing.assert_allclose(scan(replace(c,source=SourceConfig(polarization=kind))).intensity,.5,atol=1e-12)
        self.assertEqual(stokes_source(SourceConfig(polarization='unpolarized'))[3],0)
        self.assertAlmostEqual(stokes_source(SourceConfig(polarization='circular'))[3],1)

    def test_partial_light_extremes(self):
        c=template('single')
        for p in [0,.3,1]:
            config=replace(c,source=SourceConfig(polarization='partial',ellipticity=.5,degree=p))
            s=stokes_source(config.source)
            self.assertAlmostEqual(np.linalg.norm(s[1:])/s[0],p)
            values=scan(config,[0,90]).intensity
            np.testing.assert_allclose(values,p*np.array([.8,.2])+(1-p)/2,atol=1e-12)

    def test_partially_linear_formula(self):
        c=template('partial')
        angles=np.arange(0,361,5)
        for p in [0,.25,1]:
            config=replace(c,source=replace(c.source,degree=p))
            expected=(1+p*np.cos(2*np.deg2rad(angles)))/2
            np.testing.assert_allclose(scan(config,angles).intensity,expected,atol=1e-12)

    def test_independent_frameworks_random_states_and_waveplates(self):
        rng=np.random.default_rng(20270101)
        for _ in range(100):
            src=SourceConfig(polarization='elliptical',angle=float(rng.uniform(-360,360)),
                             ellipticity=float(rng.uniform(.01,1)),handedness=int(rng.choice([-1,1])))
            elements=tuple(OpticalElement(kind=kind,angle=float(rng.uniform(-360,360)),retardance=float(rng.uniform(0,360)))
                           for kind in ['waveplate','polarizer','waveplate'])
            c=replace(template('compare'),source=src,elements=elements)
            self.assertTrue(compare_stages(simulate(c))['passed'])
            s=scan(c,np.linspace(0,360,37))
            self.assertLess(s.max_stokes_difference,1e-12)

    def test_waveplate_conserves_intensity(self):
        c=replace(template('compare'),elements=(OpticalElement(kind='waveplate',angle=45,retardance=90),))
        r=simulate(c)
        self.assertAlmostEqual(r.transmitted,1)
        self.assertAlmostEqual(abs(r.stages[-1].stokes[3]),1)

    def test_finite_extinction_formula(self):
        c=replace(template('single'),elements=(OpticalElement(ideal=False,transmission_parallel=.9,transmission_perpendicular=.02),))
        angles=np.linspace(0,360,91)
        expected=.9*np.cos(np.deg2rad(angles))**2+.02*np.sin(np.deg2rad(angles))**2
        np.testing.assert_allclose(scan(c,angles).intensity,expected,atol=1e-12)

    def test_nonideal_double_formula_and_last_depolarization(self):
        c=template('nonideal')
        a,b=c.elements;angles=np.linspace(0,360,361)
        av1=(a.transmission_parallel+a.transmission_perpendicular)/2
        bv1=(a.transmission_parallel-a.transmission_perpendicular)/2
        av2=(b.transmission_parallel+b.transmission_perpendicular)/2
        bv2=(b.transmission_parallel-b.transmission_perpendicular)/2
        expected=av1*av2+a.retention*bv1*bv2*np.cos(2*np.deg2rad(angles-a.angle))
        np.testing.assert_allclose(scan(c).intensity,expected,atol=1e-12)
        changed=replace(c,elements=(a,replace(b,retention=0)))
        np.testing.assert_allclose(scan(changed).intensity,expected,atol=1e-12)
        self.assertAlmostEqual(simulate(changed).stages[-1].degree,0)

    def test_nonideal_ideal_limit(self):
        ideal=template('single')
        other=replace(ideal,elements=(OpticalElement(ideal=False,transmission_parallel=1,transmission_perpendicular=0,retention=1),))
        np.testing.assert_allclose(scan(ideal).intensity,scan(other).intensity,atol=1e-12)

    def test_passive_and_legal_stokes(self):
        c=template('nonideal')
        s=scan(c).stokes
        self.assertTrue(np.all(s[:,0]>=-1e-12))
        self.assertTrue(np.all(np.linalg.norm(s[:,1:],axis=1)<=s[:,0]+1e-12))
        r=simulate(c)
        self.assertTrue(all(y.intensity<=x.intensity+1e-12 for x,y in zip(r.stages,r.stages[1:])))

    def test_conversion(self):
        e=jones_source(SourceConfig(polarization='elliptical',angle=33))
        np.testing.assert_allclose(stokes_to_coherency(jones_to_stokes(e)),np.outer(e,e.conj()),atol=1e-12)

    def test_rotation_period_and_zero(self):
        c=template('double');rotated=replace(c,source=replace(c.source,angle=51),elements=tuple(replace(e,angle=e.angle+51) for e in c.elements))
        self.assertAlmostEqual(simulate(c).transmitted,simulate(rotated).transmitted)
        self.assertAlmostEqual(simulate(c.with_angle(225)).transmitted,simulate(c).transmitted)
        z=simulate(replace(c,source=replace(c.source,intensity=0)))
        self.assertEqual(z.transmitted,0);self.assertTrue(np.isnan(z.stages[-1].degree))

    def test_grid_and_invalid_configuration(self):
        np.testing.assert_allclose(angle_grid(ScanConfig(0,10,3)),[0,3,6,9,10])
        for c in [replace(template('partial'),framework='jones'),replace(template('nonideal'),framework='compare'),
                  replace(template('single'),source=SourceConfig(intensity=-1)),
                  replace(template('single'),source=SourceConfig(intensity=float('nan'))),
                  replace(template('single'),source=SourceConfig(polarization='invalid')),
                  replace(template('single'),scan=ScanConfig(step=.0001))]:
            with self.assertRaises(ValueError):c.validate()


class AnalysisTests(unittest.TestCase):
    def test_least_squares_recovery(self):
        angles=np.arange(0,181,15)
        y=.7*np.cos(np.deg2rad(angles-23))**2+.08
        f=fit_malus(angles,y)
        np.testing.assert_allclose([f.amplitude,f.background,f.angle],[.7,.08,23],atol=1e-10)
        self.assertAlmostEqual(f.r_squared,1);self.assertLess(f.rmse,1e-12)

    def test_constrained_fit_and_negative_r2(self):
        angles=np.arange(0,181,15)
        values=.3*np.cos(np.deg2rad(angles-17))**2-.7
        fit=fit_malus(angles,values)
        self.assertGreaterEqual(fit.amplitude,0);self.assertGreaterEqual(fit.background,0)
        self.assertLess(fit.r_squared,0)
        self.assertIn('有边界',fit.method)

    def test_robust_fit_resists_outlier(self):
        angles=np.arange(0,181,5)
        values=.8*np.cos(np.deg2rad(angles-28))**2+.05
        values[4]+=1.2
        normal=fit_malus(angles,values,uncertainty=np.full_like(angles,.01,dtype=float))
        robust=fit_malus(angles,values,uncertainty=np.full_like(angles,.01,dtype=float),robust=True)
        self.assertLess(abs(robust.amplitude-.8),abs(normal.amplitude-.8))
        self.assertLess(abs(robust.angle-28),abs(normal.angle-28))

    def test_near_constant_r2_undefined(self):
        angles=np.arange(0,181,15)
        result=fit_malus(angles,1+1e-14*np.cos(np.deg2rad(angles)))
        self.assertIsNone(result.r_squared);self.assertIsNone(result.angle)

    def test_constant_data_r2_and_axis_undefined(self):
        f=fit_malus(np.arange(0,181,15),np.full(13,.5))
        self.assertIsNone(f.r_squared);self.assertIsNone(f.angle);self.assertLess(f.rmse,1e-12)

    def test_insufficient_distinct_angles(self):
        with self.assertRaises(ValueError):fit_malus([0,0,90,90],[1,1,0,0])

    def test_noise_reproducible_per_sample(self):
        c=template('single');angles=[0,45,90]
        a=sample(c,angles);b=sample(c,angles)
        self.assertEqual(a,b)
        for i,angle in enumerate(angles):self.assertEqual(a.points[i],sample(c,[angle],i).points[0])

    def test_measurement_input_limits(self):
        for angles in [[],[float('nan')],np.zeros(10002)]:
            with self.assertRaises(ValueError):sample(template('single'),angles)

    def test_negative_readings_preserved(self):
        c=replace(template('single'),measurement=MeasurementConfig(background=-1,noise=0))
        self.assertLess(sample(c,[90]).points[0].value,0)

    def test_series_fit_and_parameter_snapshot(self):
        c=LabController();series=c.measure(np.arange(0,181,15));fit=c.fit_measurements()
        self.assertIsNotNone(fit.r_squared)
        c.set_config(replace(c.config,source=replace(c.config.source,intensity=2)))
        self.assertEqual(series.config.source.intensity,1)
        with self.assertRaises(ValueError):c.snapshot()

    def test_fit_requires_terminal_analyzer(self):
        config=replace(template('triple'),scanned_index=1)
        series=sample(config,np.arange(0,181,15))
        with self.assertRaises(ValueError):fit_series(series)


class DataTests(unittest.TestCase):
    def test_zero_intensity_scan_export(self):
        config=replace(template('double'),source=SourceConfig(intensity=0))
        rows=list(csv.DictReader(io.StringIO(scan_csv(config).decode('utf-8-sig'))))
        self.assertEqual(simulate(config).transmitted,0)
        np.testing.assert_array_equal([float(row['angle_deg']) for row in rows],angle_grid(config.scan))
        for field in ['intensity','reference_intensity','S0']:
            np.testing.assert_array_equal([float(row[field]) for row in rows],np.zeros(len(rows)))

    def test_all_curriculum_scenarios_are_valid(self):
        for code in LESSONS:
            config=lesson_config(code)
            self.assertEqual(loads(dumps(config)),config)
            self.assertTrue(np.all(np.isfinite(scan(config).intensity)))
        self.assertEqual(len(scan(lesson_config('E05')).angles),181)

    def test_mueller_pure_field_has_deterministic_ellipse(self):
        config=replace(template('single'),framework='mueller',source=SourceConfig(polarization='circular'))
        result=simulate(config)
        source_plot=field_figure(result.stages[0],1)
        self.assertEqual(source_plot.data[0].name,'电场轨迹')
        natural=simulate(replace(config,source=SourceConfig(polarization='unpolarized')))
        self.assertEqual(field_figure(natural.stages[0],1).data[0].name,'统计电场样本')

    def test_reduced_motion_preserves_field_without_playback(self):
        stage=simulate(template('single')).stages[-1]
        animated=field_figure(stage,1)
        static=field_figure(stage,1,dark=True,reduced_motion=True)
        np.testing.assert_allclose(static.data[0].x,animated.data[0].x)
        np.testing.assert_allclose(static.data[0].y,animated.data[0].y)
        self.assertEqual(len(static.frames),0)
        self.assertEqual(len(static.layout.updatemenus),0)

    def test_json_roundtrip(self):
        for name in ['single','double','triple','partial','nonideal','waveplate','compare']:
            c=template(name);self.assertEqual(loads(dumps(c)),c)

    def test_schema_rejects_invalid(self):
        for content in [b'{}',b'[]',b'invalid',b'{"schema_version":2,"config":{}}']:
            with self.assertRaises(ValueError):loads(content)

    def test_import_measurements(self):
        s=import_measurements(b'angle_deg,intensity,uncertainty\n0,1,0.1\n45,0.5,0.1\n90,-0.02,0.1\n',template('single'))
        self.assertEqual(len(s.points),3);self.assertEqual(s.data_kind,'imported_measurement')
        self.assertEqual(s.points[-1].value,-.02)
        with self.assertRaises(ValueError):import_measurements(b'angle_deg,intensity\n0,nan\n',s.config)

    def test_record_immutable_and_sessions_independent(self):
        a,b=LabController(),LabController();r=a.snapshot()
        a.set_angle(90)
        self.assertEqual(r.config.elements[-1].angle,45)
        self.assertEqual(b.config.elements[-1].angle,45)
        self.assertEqual(len(b.records),0)

    def test_package_and_sqlite_owner_isolation(self):
        a=LabController();a.measure(np.arange(0,181,15));a.fit_measurements();record=a.snapshot('测试实验')
        with zipfile.ZipFile(io.BytesIO(experiment_package(record))) as z:
            self.assertEqual(set(z.namelist()),{'experiment.json','scan.csv','stages.csv','measurements.csv','fit.json'})
            self.assertIn('r_squared',json.loads(z.read('fit.json')))
        with tempfile.TemporaryDirectory() as tmp:
            repo=ExperimentRepository(Path(tmp)/'lab.sqlite3');repo.save('alice',record)
            self.assertEqual(repo.list('bob'),[])
            with self.assertRaises(ValueError):repo.load('bob',record.id)
            loaded=repo.load('alice',record.id)
            self.assertEqual(loaded.config,record.config)
            self.assertEqual(loaded.measurements,record.measurements)
            self.assertAlmostEqual(loaded.fit.r_squared,record.fit.r_squared)

    def test_nonangle_change_invalidates_scan_cache(self):
        c=LabController();first=c.sweep();c.set_angle(90)
        self.assertIs(c.sweep(),first)
        c.set_config(replace(c.config,source=replace(c.config.source,intensity=2)))
        self.assertIsNot(c.sweep(),first)


if __name__=='__main__':unittest.main()
