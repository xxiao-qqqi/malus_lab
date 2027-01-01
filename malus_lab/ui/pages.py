"""独立会话控制器驱动各工作区；物理计算与持久化由对应层负责。"""
from dataclasses import replace
from pathlib import Path
import math
import secrets
import time
import sqlite3
import numpy as np
from nicegui import ui, app
from ..application.controller import LabController, ExperimentRecord
from ..application.templates import TEMPLATES
from ..application.curriculum import LESSONS,lesson_config
from ..domain.models import OpticalElement
from ..physics.comparison import compare_stages
from ..persistence import schema
from ..persistence.export import scan_csv,stage_csv,measurement_csv,import_measurements,experiment_package
from ..persistence.repository import ExperimentRepository
from .optical_stage import optical_svg,positions
from .plots import intensity_figure,residual_figure,poincare_figure
from .field_view import field_figure
from .theme import CSS,PREVIEW_APPEARANCE,PREVIEW_REDUCED_MOTION
from .plot_widget import LabPlot
from .browser import BROWSER_SCRIPT
from .components import button

ROOT=Path(__file__).resolve().parents[2]
REPOSITORY=ExperimentRepository(ROOT/'data/experiments.sqlite3')
POLARIZATIONS={'linear':'线偏振光','unpolarized':'自然光','circular':'圆偏振光','elliptical':'椭圆偏振光','partial':'部分偏振光'}
MODES={'auto':'自动选择','jones':'Jones 琼斯','mueller':'Mueller 穆勒','compare':'Jones / Mueller 双框架校验'}


def fmt(value,digits=4):
    return '—' if value is None or not math.isfinite(value) else f'{value:.{digits}f}'


@ui.page('/')
def lab_page():
    lab=LabController()
    owner=app.storage.browser.setdefault('lab_owner',secrets.token_urlsafe(24))
    view={'syncing':False,'curve_key':None,'last_tick':time.monotonic(),'drag':False,'field_stage':-1,'normalized':False,
          'session_id':secrets.token_hex(4),'lesson':None,'dark':False,
          'reduced_motion':False,'compact':False,'inspector':True,
          'source_open':False,'element_open':True,'compute_open':False,'ready_plots':set()}
    controls={};measurement_controls={}
    ui.colors(primary='#0071ec',secondary='#62626a',accent='#0062ce')
    ui.add_css(CSS)

    def guarded(action):
        try:return action()
        except (ValueError,TypeError,OverflowError,sqlite3.Error,OSError) as exc:
            ui.notify(str(exc),type='warning',position='top')

    def commit(config,rebuild=False):
        if view['syncing']:return
        if config.framework in {'jones','compare'} and not config.jones_compatible:
            config=replace(config,framework='auto');rebuild=True
            ui.notify('当前源／器件使用穆勒框架，已切换自动选择',type='info')
        def action():
            lab.set_config(config)
            if rebuild:sidebar.refresh()
            render()
        guarded(action)

    def source_change(key,value,rebuild=False):
        commit(replace(lab.config,source=replace(lab.config.source,**{key:value})),rebuild)

    def element_change(key,value,rebuild=False):
        elements=list(lab.config.elements);idx=lab.config.scan_index
        elements[idx]=replace(elements[idx],**{key:value})
        commit(replace(lab.config,elements=tuple(elements)),rebuild)

    def numeric(label,value,callback,**kwargs):
        return ui.number(label,value=value,on_change=lambda e:callback(e.value) if e.value is not None else None,
                         **kwargs).props('outlined dense').classes('w-full')

    def template_change(name):
        lab.load_template(name);view['curve_key']=None;view['lesson']=None
        sidebar.refresh();lesson_view.refresh();records_view.refresh();render(force=True)

    def load_lesson(code):
        lab.playing=False;lab.clear_measurements();lab.set_config(lesson_config(code));view['lesson']=code
        sidebar.refresh();lesson_view.refresh();render(force=True)

    @ui.refreshable
    def lesson_view():
        code=view['lesson']
        if code is None:return
        task=LESSONS[code]
        with ui.expansion(f'{code} · {task.title}',icon='school',value=True).classes('lab-note lab-lesson'):
            ui.label(task.question).classes('font-bold text-sm')
            ui.label(task.actions).classes('text-sm my-2')
            with ui.expansion('对照解析',icon='lightbulb_outline').classes('w-full text-sm'):
                ui.label(task.reference)

    def set_framework(value):
        guarded(lambda:(lab.set_config(replace(lab.config,framework=value)),render(force=True)))
        if lab.config.framework!=value:sidebar.refresh()

    def choose_scan(index):commit(replace(lab.config,scanned_index=int(index)),True)

    def remove_element():
        if len(lab.config.elements)==1:
            ui.notify('光路至少保留一个器件',type='warning');return
        es=list(lab.config.elements);es.pop(lab.config.scan_index)
        commit(replace(lab.config,elements=tuple(es),scanned_index=-1,configuration='custom'),True)

    def insert_element(kind='polarizer'):
        if len(lab.config.elements)>=8:
            ui.notify('光路最多 8 个器件',type='warning');return
        es=list(lab.config.elements);idx=lab.config.scan_index
        es.insert(idx,OpticalElement('新增波片' if kind=='waveplate' else '中间偏振片',kind=kind,angle=45))
        commit(replace(lab.config,elements=tuple(es),scanned_index=idx,configuration='custom'),True)

    @ui.refreshable
    def sidebar():
        config=lab.config;src=config.source;el=config.elements[config.scan_index];controls.clear()
        with ui.column().classes('lab-inspector-heading w-full gap-0'):
            ui.label('实验设置').classes('lab-inspector-title')
            ui.label('选择场景，再探索每一个参数。').classes('lab-inspector-caption')
        with ui.column().classes('lab-settings-group'):
            ui.label('开始实验').classes('lab-section')
            ui.select({k:f'{k} · {v.title}' for k,v in LESSONS.items()},value=view['lesson'],label='课程任务',
                      on_change=lambda e:load_lesson(e.value) if e.value and not view['syncing'] else None).props('outlined dense').classes('w-full')
            ui.select({k:v[0] for k,v in TEMPLATES.items()},value=None,label='实验模板',
                      on_change=lambda e:template_change(e.value) if e.value else None).props('outlined dense').classes('w-full')
        with ui.expansion('器件与角度',icon='tune',value=view['element_open'],on_value_change=lambda e:view.update(element_open=e.value)).classes('lab-settings-expansion'):
            with ui.column().classes('lab-expansion-fields w-full'):
                ui.select({i:f'{i+1}. {e.name}' for i,e in enumerate(config.elements)},value=config.scan_index,
                          label='选中 / 扫描器件',on_change=lambda e:choose_scan(e.value)).props('outlined dense').classes('w-full')
                controls['angle']=numeric('透振轴角 β (°)',el.angle,lambda v:element_change('angle',v),step=.1)
                controls['slider']=ui.slider(min=0,max=360,step=.1,value=el.angle%360,on_change=lambda e:element_change('angle',e.value)).props('label aria-label=透振轴角度').classes('w-full')
                controls['quick']={}
                with ui.row().classes('lab-quick-angles'):
                    for angle in [0,45,90,180]:
                        controls['quick'][angle]=button(f'{angle}°',on_click=lambda a=angle:element_change('angle',a)).props('flat dense no-caps aria-pressed=false')
                if el.kind=='polarizer':
                    ui.switch('理想偏振片',value=el.ideal,on_change=lambda e:element_change('ideal',e.value,True)).classes('w-full')
                    if not el.ideal:
                        for key,label,step in [('transmission_parallel','平行透过率 T∥',.01),('transmission_perpendicular','正交透过率 T⊥',.001),('retention','偏振保留因子 d',.05)]:
                            numeric(label,getattr(el,key),lambda v,k=key:element_change(k,v),min=0,max=1,step=step)
                        controls['er']=ui.label('').classes('lab-caption')
                        ui.label('二向色透射 → 各向同性退偏').classes('lab-caption')
                else:numeric('主轴相位延迟 δ (°)',el.retardance,lambda v:element_change('retardance',v),step=15)
                with ui.row().classes('lab-device-actions'):
                    button('偏振片',icon='add',on_click=lambda:insert_element()).props('flat dense no-caps').tooltip('在选中器件前插入偏振片')
                    button('波片',icon='add',on_click=lambda:insert_element('waveplate')).props('flat dense no-caps')
                    button(icon='delete_outline',on_click=remove_element).props('flat dense aria-label=移除选中器件').tooltip('移除选中器件')
        with ui.expansion('光源',icon='wb_sunny',value=view['source_open'],on_value_change=lambda e:view.update(source_open=e.value)).classes('lab-settings-expansion'):
            with ui.column().classes('lab-expansion-fields w-full'):
                ui.select(POLARIZATIONS,value=src.polarization,label='初始偏振态',
                          on_change=lambda e:source_change('polarization',e.value,True)).props('outlined dense').classes('w-full')
                numeric('光源平均强度',src.intensity,lambda v:source_change('intensity',v),min=0,step=.1)
                if src.polarization not in {'unpolarized','circular'}:
                    numeric('偏振方向 / 主轴角 α (°)',src.angle,lambda v:source_change('angle',v),step=1)
                if src.polarization in {'elliptical','partial'}:
                    numeric('椭圆短长轴比',src.ellipticity,lambda v:source_change('ellipticity',v),min=0 if src.polarization=='partial' else .01,max=1,step=.05)
                if src.polarization=='partial':numeric('源偏振度 p',src.degree,lambda v:source_change('degree',v),min=0,max=1,step=.1)
                if src.polarization in {'circular','elliptical','partial'}:
                    ui.select({1:'相位差 +90°',-1:'相位差 −90°'},value=src.handedness,label='分量相位约定',
                              on_change=lambda e:source_change('handedness',e.value)).props('outlined dense').classes('w-full')
        with ui.expansion('计算与扫描',icon='settings',value=view['compute_open'],on_value_change=lambda e:view.update(compute_open=e.value)).classes('lab-settings-expansion'):
            with ui.column().classes('lab-expansion-fields w-full'):
                ui.select(MODES,value=config.framework,label='计算框架',on_change=lambda e:set_framework(e.value)).props('outlined dense').classes('w-full')
                for key,label in [('start','扫描起点 (°)'),('stop','扫描终点 (°)'),('step','网格步长 (°)')]:
                    numeric(label,getattr(config.scan,key),lambda v,k=key:commit(replace(lab.config,scan=replace(lab.config.scan,**{k:v}))),step=1)
                numeric('机械扫描速度 (°/s)',lab.speed,lambda v:setattr(lab,'speed',max(1.,v)),min=1,max=180,step=5)
        with ui.column().classes('lab-settings-group'):
            ui.label('单色 · 正入射 · 平均光强').classes('lab-caption')

    def toggle_inspector():
        view['inspector']=not view['inspector']
        inspector.set_visibility(view['inspector'])
        inspector_button.props(f'aria-expanded={str(view["inspector"]).lower()}')
        ui.timer(.15,resize_visible,once=True)

    def toggle_play():
        lab.playing=not lab.playing;view['last_tick']=time.monotonic()
        timer.active=lab.playing
        play_button.set_text('暂停扫描' if lab.playing else '播放扫描')
        play_button.props(f'icon={"pause" if lab.playing else "play_arrow"}')

    def reset():
        lab.load_template('double');view['curve_key']=None;view['lesson']=None;sidebar.refresh();lesson_view.refresh();render(force=True)
        ui.notify('当前实验已重置，保存的对比组仍保留',type='info')

    def drag(e):
        xs=positions(len(lab.config.elements));nearest=min(range(len(xs)),key=lambda i:abs(xs[i]-e.image_x))
        if e.type=='mousedown' and abs(xs[nearest]-e.image_x)<72 and abs(e.image_y-142)<75:
            view['drag']=True;lab.playing=False
            if nearest!=lab.config.scan_index:commit(replace(lab.config,scanned_index=nearest),True)
        if view['drag'] and (e.buttons==1 or e.type in {'mousedown','mouseup','mouseleave'}):
            angle=math.degrees(math.atan2(142-e.image_y,e.image_x-xs[lab.config.scan_index]))%360
            if e.shift:angle=round(angle/15)*15
            guarded(lambda:(lab.set_angle(angle),render()))
        if e.type in {'mouseup','mouseleave'}:view['drag']=False

    def save_record():
        def action():
            record=lab.snapshot(record_name.value.strip() or None)
            try:REPOSITORY.save(owner,record)
            except (sqlite3.Error,OSError):
                lab.records.remove(record)
                raise
            record_name.value='';view['curve_key']=None;records_view.refresh();render(force=True)
            ui.notify('实验已保存，可在本浏览器恢复',type='positive')
        guarded(action)

    def download_package():
        if lab.series is not None and lab.series.config.with_angle(0)!=lab.config.with_angle(0):
            ui.notify('参数与测量条件不同，请恢复测量条件后导出实验包',type='warning');return
        from uuid import uuid4
        from datetime import datetime,timezone
        record=ExperimentRecord(uuid4().hex,'当前实验',datetime.now(timezone.utc).isoformat(),lab.config,lab.series,lab.fit)
        guarded(lambda:ui.download.content(experiment_package(record),'malus_experiment.zip','application/zip'))

    async def load_scene(e):
        content=await e.file.read()
        def action():
            lab.set_config(schema.loads(content));lab.playing=False;lab.clear_measurements()
            view['lesson']=None;sidebar.refresh();lesson_view.refresh();render(force=True);ui.notify('场景已载入',type='positive')
        guarded(action)

    async def load_measurement(e):
        content=await e.file.read()
        def action():
            lab.series=import_measurements(content,lab.config);lab.fit=None;render(force=True)
            ui.notify(f'已载入 {len(lab.series.points)} 个测量点',type='positive')
        guarded(action)

    def do_measure(batch=False):
        def action():
            if batch:
                if (lab.config.scan.stop-lab.config.scan.start)/15>10000:raise ValueError('测量范围过大')
                angles=np.arange(lab.config.scan.start,lab.config.scan.stop+1e-8,15.)
                if len(angles)>10001:raise ValueError('测量范围过大')
                lab.measure(angles)
            else:lab.measure_point()
            render(force=True)
        guarded(action)

    def do_fit():guarded(lambda:(lab.fit_measurements(robust.value),render(force=True)))
    def clear_measurements():lab.clear_measurements();render(force=True)

    @ui.refreshable
    def records_view():
        if lab.records:
            for record in list(lab.records):
                with ui.row().classes('lab-record items-center justify-between'):
                    with ui.column().classes('gap-0'):
                        ui.label(record.name).classes('lab-record-title')
                        ui.label(f'{POLARIZATIONS[record.config.source.polarization]} · {len(record.config.elements)} 个器件 · {record.config.framework}').classes('lab-caption')
                    with ui.row().classes('gap-1'):
                        button('恢复',on_click=lambda r=record:restore_record(r)).props('flat dense no-caps')
                        button(icon='close',on_click=lambda r=record:remove_record(r)).props('flat dense aria-label=移除对比组')
        else:
            with ui.column().classes('lab-empty'):
                ui.icon('bookmark_border').props('aria-hidden=true')
                ui.label('留住一个实验，比较更多可能。').classes('lab-empty-title')
                ui.label('输入名称并保存，将不同偏振态与器件条件叠加在同一张曲线上。').classes('lab-empty-copy')
        with ui.expansion('从本浏览器历史恢复',icon='history').classes('w-full'):
            history=REPOSITORY.list(owner)
            if not history:ui.label('暂无本地保存记录').classes('lab-caption')
            for rid,name,created in history[:20]:
                button(f'{name} · {created[:16]}',on_click=lambda r=rid:load_history(r)).props('flat dense no-caps').classes('text-xs')

    def restore_record(record):
        lab.restore(record);view['lesson']=None;sidebar.refresh();lesson_view.refresh();render(force=True)
    def remove_record(record):lab.records.remove(record);view['curve_key']=None;records_view.refresh();render(force=True)
    def load_history(rid):guarded(lambda:restore_record(REPOSITORY.load(owner,rid)))

    def table(columns):
        return ui.table(columns=[{'name':k,'label':v,'field':k,'align':'left'} for k,v in columns],rows=[],row_key=columns[0][0]).classes('lab-data-table').props('flat bordered dense')

    with ui.column().classes('lab-app w-full gap-0'):
        with ui.row().classes('lab-appbar items-center justify-between').props('role=banner'):
            with ui.row().classes('items-center gap-3 no-wrap'):
                with ui.element('div').classes('lab-app-icon'):
                    ui.icon('filter_tilt_shift',size='24px').props('aria-hidden=true')
                ui.label('Malus Lab').classes('lab-wordmark')
                ui.label('光学 · 交互实验').classes('lab-appbar-caption')
            with ui.row().classes('items-center gap-2 no-wrap'):
                inspector_button=button(icon='tune',on_click=toggle_inspector).props('flat aria-label=实验设置 aria-expanded=true').classes('lab-toolbar-button').tooltip('显示或隐藏实验设置')
                button('导出实验包',icon='file_download',on_click=download_package).props('unelevated no-caps').classes('lab-secondary')
        with ui.column().classes('lab-shell'):
            with ui.row().classes('lab-heading'):
                with ui.column().classes('gap-0'):
                    ui.label('偏振光实验室').classes('lab-title').props('role=heading aria-level=1')
                    ui.label('转动透振轴，观察光强与偏振态的变化。').classes('lab-subtitle')
                with ui.column().classes('lab-formula'):
                    ui.label('马吕斯定律')
                    ui.html('I = I<sub>0</sub> cos² θ',sanitize=True).classes('lab-formula-value')
            with ui.row().classes('lab-body'):
                with ui.column().classes('lab-panel lab-sidebar').props('role=complementary aria-label=实验参数') as inspector:
                    sidebar()
                    lesson_view()
                    with ui.expansion('物理约定与适用边界',icon='menu_book').classes('lab-disclosure'):
                        ui.markdown('''**两套计算路径**：完全偏振＋理想器件使用 Jones；自然光、部分偏振、非理想器件使用 Mueller。理想完全偏振时可开启双路径校验。

**理想关系**：线偏振入射时 I = I_before cos²θ。自然光经第一片理想偏振片后平均强度减半。

**非理想器件**：分别设置 T∥、T⊥ 与偏振保留因子 d；采用“二向色透射 → 各向同性退偏”的等效模型。消光比与退偏是不同参数。

**拟合**：A cos²(β−β₀)+B。R² 为决定系数，常量数据标为不适用。结合残差、DOP 和参数解释系统偏差。

**范围**：单色、正入射、固定光轴；透过率表示集总损耗。斜入射、空间衍射、多次反射、角分布散射需扩展模型。''')
                    ui.label('Malus Lab · 探索偏振，理解光。').classes('lab-footer')
                with ui.column().classes('lab-workspace').props('role=main') as workspace:
                    with ui.element('div').classes('lab-panel lab-metrics'):
                        metrics=[]
                        for index,label in enumerate(['扫描轴角 β','末级前光强 I₀','透射光强 I','输出偏振度 DOP']):
                            with ui.column().classes('lab-metric'+(' lab-metric-output' if index==2 else '')):
                                ui.label(label).classes('lab-metric-label');metrics.append(ui.label('—').classes('lab-number'))
                    with ui.column().classes('lab-stage'):
                        with ui.row().classes('lab-bench-toolbar items-center justify-between'):
                            with ui.row().classes('items-center gap-2'):
                                ui.icon('linear_scale',size='18px').props('aria-hidden=true')
                                ui.label('光路与器件').classes('lab-bench-title')
                            ui.label('拖动透振轴 · Shift 吸附 15°').classes('lab-bench-hint')
                        with ui.element('div').classes('lab-bench-viewport'):
                            stage=ui.interactive_image(size=(1000,290),content='',on_mouse=drag,events=['mousedown','mousemove','mouseup','mouseleave']).classes('lab-bench-image').props('role=img aria-label=可交互光路图，请使用实验设置中的角度输入框或滑块调整器件')
                        bench_path=ui.label('').classes('lab-bench-path')
                        with ui.row().classes('lab-bench-footer'):
                            bench_state=ui.label('').classes('lab-bench-caption')
                            mode_badge=ui.label('Jones · 琼斯').classes('lab-bench-chip')
                    with ui.row().classes('lab-actionbar'):
                        with ui.row().classes('lab-play-actions'):
                            play_button=button('播放扫描',icon='play_arrow',on_click=toggle_play).props('unelevated no-caps').classes('lab-primary')
                            button('重置实验',icon='restart_alt',on_click=reset).props('flat no-caps').classes('lab-toolbar-button')
                        summary=ui.label('').classes('lab-caption')
                    with ui.column().classes('lab-panel lab-analysis'):
                        with ui.tabs().classes('lab-tabs').props('align=justify no-caps') as tabs:
                            for name,label,icon in [('explore','光强曲线','show_chart'),('compare','状态校验','rule'),('measure','测量拟合','science'),('field','电场偏振','waves'),('records','实验记录','inventory_2')]:
                                ui.tab(name,label=label,icon=icon)
                        with ui.tab_panels(tabs,value='explore',animated=False).classes('lab-analysis-panels w-full bg-transparent'):
                            with ui.tab_panel('explore').classes('lab-curve-panel'):
                                with ui.row().classes('lab-chart-heading'):
                                    with ui.column().classes('gap-0'):
                                        ui.label('光强与轴角').classes('lab-chart-title')
                                        ui.label('连续扫描 · 理论对照 · 点击曲线定位').classes('lab-chart-subtitle')
                                    with ui.row().classes('lab-chart-exports'):
                                        button('CSV',icon='file_download',on_click=lambda:guarded(lambda:ui.download.content(scan_csv(lab.config),'malus_scan.csv'))).props('flat dense no-caps aria-label=导出扫描CSV')
                                        svg_export=button('SVG',icon='image',on_click=lambda:curve.run_plot_method('downloadImage',{'format':'svg','filename':'malus_scan'})).props('flat dense no-caps aria-label=导出曲线SVG')
                                        svg_export.disable()
                                curve=LabPlot({}).classes('lab-plot lab-curve').props('tabindex=0 role=group aria-label=光强曲线，按左右方向键调整轴角')
                                scan_note=ui.label('').classes('lab-note w-full')
                            with ui.tab_panel('compare').classes('lab-scroll-panel'):
                                ui.label('逐级 Stokes 状态').classes('text-sm font-bold mb-3')
                                stage_table=table([('stage','位置'),('intensity','光强'),('dop','DOP'),('s1','S₁'),('s2','S₂'),('s3','S₃')]);stage_table.props('hide-bottom')
                                comparison_note=ui.label('').classes('lab-note w-full mt-4')
                                comparison_table=table([('stage','位置'),('jones','Jones 光强'),('mueller','Mueller 光强'),('error','最大 Stokes 分量差')]);comparison_table.props('hide-bottom')
                                button('逐级状态 CSV',on_click=lambda:ui.download.content(stage_csv(lab.config),'stages.csv')).props('flat no-caps').classes('mt-3')
                            with ui.tab_panel('measure').classes('lab-scroll-panel'):
                                ui.label('模拟测量 / 导入实测 → 最小二乘 → 参数与残差').classes('text-sm font-bold mb-4')
                                with ui.element('div').classes('lab-measurement-settings'):
                                    for key,label,step in [('noise','读出噪声 σ',.005),('background','背景',.01),('gain','增益',.1),('angle_offset','角度零偏 (°)',.5),('angle_noise','角度噪声 (°)',.1),('seed','种子',1)]:
                                        measurement_controls[key]=numeric(label,getattr(lab.config.measurement,key),lambda v,k=key:commit(replace(lab.config,measurement=replace(lab.config.measurement,**{k:int(v) if k=='seed' else v}))),step=step).classes('w-full')
                                with ui.row().classes('w-full items-center gap-2 my-3'):
                                    button('记录当前点',icon='add',on_click=lambda:do_measure(False)).props('outline no-caps')
                                    button('每 15° 采样',icon='scatter_plot',on_click=lambda:do_measure(True)).props('outline no-caps')
                                    button('最小二乘拟合',icon='query_stats',on_click=do_fit).props('unelevated no-caps').classes('lab-primary')
                                    robust=ui.switch('稳健损失',value=False)
                                    button('清空测量',on_click=clear_measurements).props('flat no-caps')
                                measurement_note=ui.label('尚无测量点').classes('lab-caption mb-3')
                                fit_note=ui.label('采样后点击拟合，查看 R²、RMSE 和参数。').classes('lab-note w-full')
                                residual=LabPlot(residual_figure(None,None)).classes('lab-plot')
                                measurement_table=table([('index','序号'),('angle','名义轴角 / °'),('value','测量强度'),('uncertainty','标准差')]);measurement_table.props(':pagination="{rowsPerPage:10}"')
                                with ui.row().classes('w-full items-start gap-4 mt-3'):
                                    ui.upload(label='导入测量 CSV',on_upload=load_measurement,auto_upload=True,max_file_size=2_000_000).props('accept=.csv flat bordered color=transparent text-color=inherit').classes('w-72')
                                    button('测量 CSV',icon='download',on_click=lambda:ui.download.content(measurement_csv(lab.series),'measurements.csv') if lab.series else ui.notify('请先测量')).props('flat no-caps')
                                    button('恢复该组测量条件',on_click=lambda:restore_measurement_config()).props('flat no-caps')
                                ui.label('CSV 字段：angle_deg、intensity，可选 uncertainty。原始负读数会保留。').classes('lab-caption mt-2')
                            with ui.tab_panel('field').classes('lab-scroll-panel'):
                                with ui.row().classes('w-full items-center gap-4'):
                                    field_stage=ui.select({},value=None,label='观察位置',on_change=lambda e:change_field_stage(e.value)).props('outlined dense').classes('w-48')
                                    ui.switch('归一化看形状',value=False,on_change=lambda e:change_normalized(e.value))
                                field_plot=LabPlot({}).classes('lab-plot')
                                field_motion_note=ui.label('已按系统偏好显示静态电场轨迹。').classes('lab-note w-full')
                                field_motion_note.set_visibility(False)
                                ui.label('电场慢放与机械扫描独立控制；自然光和退偏状态展示统计样本。').classes('lab-caption')
                                with ui.expansion('庞加莱球 / Stokes 状态',icon='public').classes('w-full mt-3') as sphere_expansion:
                                    sphere=LabPlot({}).classes('lab-plot')
                                ui.label('约定：光沿 +z 传播，0°沿 +x，S₃=−2 Im(Ex Ey*)；球内半径为 DOP。').classes('lab-caption')
                            with ui.tab_panel('records').classes('lab-scroll-panel'):
                                with ui.row().classes('w-full items-center gap-3 mb-4'):
                                    record_name=ui.input('实验名称',placeholder='如：自然光 / 双偏振片').props('outlined dense').classes('flex-1')
                                    button('保存并加入对比',icon='bookmark_add',on_click=save_record).props('unelevated no-caps').classes('lab-primary')
                                records_view();ui.separator().classes('my-5')
                                with ui.row().classes('w-full items-start gap-4'):
                                    button('导出场景 JSON',on_click=lambda:ui.download.content(schema.dumps(lab.config),'malus_scene.json')).props('outline no-caps')
                                    ui.upload(label='载入场景 JSON',on_upload=load_scene,auto_upload=True,max_file_size=2_000_000).props('accept=.json flat bordered color=transparent text-color=inherit').classes('w-72')
                                ui.label('在当前浏览器恢复实验，或通过场景和实验包分享条件与结果。').classes('lab-caption mt-3')

    def restore_measurement_config():
        if lab.series:lab.set_config(lab.series.config);sidebar.refresh();render(force=True)

    def change_field_stage(value):
        if view['syncing'] or value is None:return
        view['field_stage']=int(value);render_field()

    def change_normalized(value):view['normalized']=value;render_field()

    def render_field():
        result=lab.result();index=view['field_stage']
        if not -len(result.stages)<=index<len(result.stages):index=-1
        field_plot.figure=field_figure(result.stages[index],lab.config.source.intensity,view['normalized'],
                                       view['dark'],view['reduced_motion']);field_plot.update()
        field_motion_note.set_visibility(view['reduced_motion'])
        sphere.figure=poincare_figure(result,view['dark']);sphere.update()

    def render(force=False):
        result=lab.result();sweep=lab.sweep();config=lab.config
        for label,value in zip(metrics,[f'{config.elements[config.scan_index].angle:.1f}°',fmt(result.before_analyzer),fmt(result.transmitted),fmt(result.stages[-1].degree,3)]):label.set_text(value)
        mode_badge.set_text({'jones':'Jones · 琼斯','mueller':'Mueller · 穆勒','compare':'Jones / Mueller · 双框架'}[result.framework])
        stage.content=optical_svg(config,result,config.scan_index)
        bench_state.set_text(f'{POLARIZATIONS[config.source.polarization]} · {len(config.elements)} 个光学器件')
        bench_path.set_text(' → '.join(['光源']+[e.name for e in config.elements]+['探测器']))
        summary.set_text(f'{config.scan.start:g}°–{config.scan.stop:g}° · 步长 {config.scan.step:g}° · {len(sweep.angles)} 点')
        play_button.set_text('暂停扫描' if lab.playing else '播放扫描')
        play_button.props(f'icon={"pause" if lab.playing else "play_arrow"}')
        view['syncing']=True
        try:
            if 'angle' in controls:controls['angle'].set_value(config.elements[config.scan_index].angle)
            if 'slider' in controls:controls['slider'].set_value(config.elements[config.scan_index].angle%360)
            for angle,button in controls.get('quick',{}).items():
                selected=math.isclose(config.elements[config.scan_index].angle%360,angle,abs_tol=.01)
                button.props(f'aria-pressed={str(selected).lower()}')
            if 'er' in controls:
                element=config.elements[config.scan_index]
                er=element.transmission_parallel/element.transmission_perpendicular if element.transmission_perpendicular else math.inf
                controls['er'].set_text(f'消光比 ER：{er:.1f}' if math.isfinite(er) else '消光比 ER：∞')
            for name,control in measurement_controls.items():control.set_value(getattr(config.measurement,name))
            field_stage.options={i:s.name for i,s in enumerate(result.stages)}
            field_stage.set_value(view['field_stage']%len(result.stages));field_stage.update()
        finally:view['syncing']=False
        key=(config.with_angle(0),tuple(r.id for r in lab.records),id(lab.series),id(lab.fit),view['dark'])
        if force or key!=view['curve_key']:
            figure,index=intensity_figure(config,sweep,result,lab.records,lab.series,lab.fit,view['dark'])
            curve.figure=figure;curve.update();view['current_trace']=index;view['curve_key']=key
        else:
            index=view['current_trace'];x=config.elements[config.scan_index].angle;y=result.transmitted
            curve.figure.data[index].x=[x];curve.figure.data[index].y=[y]
            if curve.id in view['ready_plots']:
                curve.run_plot_method('restyle',{'x':[[x]],'y':[[y]]},[index])
        error=float(np.sqrt(np.mean((sweep.intensity-sweep.reference)**2))) if sweep.reference is not None else None
        text=f'独立解析对照 RMSE：{error:.2e}' if error is not None else '当前为非理想／波片模型，曲线由相应矩阵计算。'
        if sweep.max_stokes_difference is not None:text+=f' · 两框架最大 Stokes 差：{sweep.max_stokes_difference:.2e}'
        scan_note.set_text(text)
        stage_table.rows=[{'stage':s.name,'intensity':fmt(s.intensity),'dop':fmt(s.degree,3),'s1':fmt(float(s.stokes[1])),'s2':fmt(float(s.stokes[2])),'s3':fmt(float(s.stokes[3]))} for s in result.stages];stage_table.update()
        comparison=compare_stages(result);comparison_table.set_visibility(comparison is not None)
        if comparison:
            comparison_note.set_text(f'{"通过" if comparison["passed"] else "需检查"} · 强度 RMSE {comparison["rmse"]:.2e} · 最大 Stokes 差 {comparison["max_stokes_difference"]:.2e} · 容差 1e−12')
            comparison_table.rows=[{'stage':s.name,'jones':fmt(float(result.jones_stokes[i,0])),'mueller':fmt(float(result.mueller_stokes[i,0])),
                'error':f'{np.max(abs(result.jones_stokes[i]-result.mueller_stokes[i])):.2e}'} for i,s in enumerate(result.stages)];comparison_table.update()
        else:comparison_note.set_text('选择“双框架校验”可比较理想完全偏振光的逐级 Jones / Mueller 状态。')
        measurement_note.set_text(f'{len(lab.series.points)} 个点 · {"导入测量" if lab.series.data_kind=="imported_measurement" else "模拟测量"} · 参数为采样时快照' if lab.series else '尚无测量点')
        if view.get('measurement_key')!=id(lab.series):
            measurement_table.rows=[{'index':i+1,'angle':fmt(p.angle,2),'value':fmt(p.value,6),'uncertainty':fmt(p.uncertainty)} for i,p in enumerate(lab.series.points)] if lab.series else []
            measurement_table.update();view['measurement_key']=id(lab.series)
        if lab.fit:
            f=lab.fit;score=fmt(f.r_squared,5) if f.r_squared is not None else '不适用（常量数据）'
            fit_note.set_text(f'A = {f.amplitude:.5f} · B = {f.background:.5f} · β₀ = {fmt(f.angle,2)}° · R² = {score} · RMSE = {f.rmse:.3e} · {f.method}')
        else:fit_note.set_text('采样后点击最小二乘拟合，查看幅值 A、背景 B、轴角 β₀、R² 与 RMSE。')
        if force or view.get('residual_key')!=(id(lab.series),id(lab.fit)):
            residual.figure=residual_figure(lab.series,lab.fit,view['dark']);residual.update();view['residual_key']=(id(lab.series),id(lab.fit))
        if tabs.value=='field':render_field()
        timer.active=lab.playing

    def tick():
        now=time.monotonic();dt=min(now-view['last_tick'],.2);view['last_tick']=now
        if lab.playing:
            scan_config=lab.config.scan
            current=lab.config.elements[lab.config.scan_index].angle
            lab.set_angle(scan_config.start+(current+lab.speed*dt-scan_config.start)%(scan_config.stop-scan_config.start));render()

    def curve_click(e):
        points=e.args.get('points',[])
        if points:
            lab.playing=False;guarded(lambda:(lab.set_angle(float(points[0]['x'])),render()))

    def resize_visible():
        for plot in {'explore':[curve],'measure':[residual],
                     'field':[field_plot]+([sphere] if sphere_expansion.value else [])}.get(tabs.value,[]):
            if plot.id in view['ready_plots']:
                plot.run_plot_method('relayout',{'autosize':True})

    def plot_ready(plot):
        if plot.id in view['ready_plots']:return
        view['ready_plots'].add(plot.id)
        plot.update()
        if plot is curve:svg_export.enable()
        ui.timer(.05,resize_visible,once=True)

    def tab_change(e):
        if e.value=='explore':workspace.classes(remove='lab-workspace-expanded')
        else:workspace.classes(add='lab-workspace-expanded')
        ui.run_javascript('window.malusUI?.resetWorkspaceScroll()')
        if e.value=='field':render_field()
        ui.timer(.12,resize_visible,once=True)

    def disconnect():
        lab.playing=False;timer.deactivate()

    def preferences(e):
        data=e.args
        if not isinstance(data,dict):return
        compact=bool(data.get('compact',False))
        if compact!=view['compact']:
            view['compact']=compact;view['inspector']=not compact
            inspector.set_visibility(view['inspector'])
            inspector_button.props(f'aria-expanded={str(view["inspector"]).lower()}')
        dark=PREVIEW_APPEARANCE=='dark' if PREVIEW_APPEARANCE else bool(data.get('dark'))
        reduced_motion=PREVIEW_REDUCED_MOTION or bool(data.get('reduced_motion'))
        changed=(view['dark'],view['reduced_motion'])!=(dark,reduced_motion)
        view['dark']=dark;view['reduced_motion']=reduced_motion
        if changed:render(force=True)
        ui.timer(.15,resize_visible,once=True)

    def chart_step(e):
        delta=e.args.get('delta',0)
        if delta not in {-1,1}:return
        lab.playing=False
        guarded(lambda:(lab.set_angle(lab.config.elements[lab.config.scan_index].angle+delta),render()))

    def connect():
        render(force=True)
        ui.run_javascript('window.malusUI?.syncPreferences()')

    curve.on('plotly_click',curve_click,args=['points'])
    for plot in [curve,residual,field_plot,sphere]:
        plot.on('plotly_afterplot',lambda p=plot:plot_ready(p),args=[])
    tabs.on_value_change(tab_change)
    sphere_expansion.on_value_change(lambda:ui.timer(.15,resize_visible,once=True))
    ui.add_body_html(BROWSER_SCRIPT)
    ui.on('lab_resize',resize_visible,throttle=.15)
    ui.on('lab_preferences',preferences)
    ui.on('lab_chart_step',chart_step)
    timer=ui.timer(.1,tick,active=False)
    ui.context.client.on_disconnect(disconnect)
    ui.context.client.on_connect(connect)
    render(force=True)
