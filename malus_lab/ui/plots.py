import numpy as np
import plotly.graph_objects as go
from ..physics.propagation import scan
from .theme import plot_palette,FONT

COLORS=['#0062ce','#996000','#6352a2','#ae4f3d','#327559','#486f88','#7f5b86','#6b6b70']


def layout(fig,height=330,dark=False):
    palette=plot_palette(dark)
    fig.update_layout(template='plotly_white',height=height,autosize=True,margin=dict(l=48,r=20,t=35,b=42),
        font=dict(family=FONT,color=palette['text'],size=12),
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
        legend=dict(orientation='h',y=1.14,font=dict(size=11)),
        xaxis=dict(gridcolor=palette['grid'],zeroline=False,automargin=True),
        yaxis=dict(gridcolor=palette['grid'],zeroline=False,automargin=True),
        hoverlabel=dict(bgcolor=palette['surface'],font_color=palette['text'],bordercolor=palette['grid']),
        uirevision='preserve-view')
    return fig


def intensity_figure(config,sweep,result,records=(),series=None,fit=None,dark=False):
    palette=plot_palette(dark)
    fig=go.Figure()
    fig.add_scatter(x=sweep.angles,y=sweep.intensity,name='矩阵计算 · '+sweep.framework,mode='lines',line=dict(color=palette['primary'],width=2.6))
    if sweep.reference is not None:
        fig.add_scatter(x=sweep.angles,y=sweep.reference,name='解析基准',line=dict(color=palette['reference'],width=1.3,dash='dash'))
    if sweep.framework=='compare':
        fig.add_scatter(x=sweep.angles[::15],y=sweep.mueller_intensity[::15],name='Mueller 校验',mode='markers',marker=dict(color=palette['marker'],size=6,symbol='circle-open'))
    current_index=len(fig.data)
    fig.add_scatter(x=[config.elements[config.scan_index].angle],y=[result.transmitted],name='当前状态',mode='markers',marker=dict(color=palette['marker'],size=11,line=dict(color=palette['surface'],width=2)))
    for i,record in enumerate(records):
        saved=scan(record.config)
        saved_color=['#63afff','#f6be61','#c1b7ff','#ef9d89','#90cbaa','#91b4d1','#d5acd8','#c7c7cc'][i] if dark else COLORS[(i+1)%len(COLORS)]
        fig.add_scatter(x=saved.angles,y=saved.intensity,name=record.name,line=dict(color=saved_color,width=1.5,dash=['dot','dash','dashdot'][i%3]))
    if series:
        fig.add_scatter(x=[p.angle for p in series.points],y=[p.value for p in series.points],name='测量点',mode='markers',
            marker=dict(color=palette['measurement'],size=7,symbol='diamond'),error_y=dict(type='data',array=[p.uncertainty or 0 for p in series.points],visible=True))
        if fit:
            grid=np.linspace(min(p.angle for p in series.points),max(p.angle for p in series.points),361)
            fig.add_scatter(x=grid,y=fit.predict(grid),name='最小二乘拟合',line=dict(color=palette['fit'],width=2,dash='longdash'))
    layout(fig,height=None,dark=dark)
    fig.update_layout(legend=dict(y=1.02,yanchor='bottom'))
    fig.update_xaxes(title='扫描器件轴角 β / °',range=[config.scan.start,config.scan.stop])
    fig.update_yaxes(title='平均光强 / 归一化单位')
    return fig,current_index


def residual_figure(series,fit,dark=False):
    palette=plot_palette(dark)
    fig=go.Figure()
    if series and fit:
        fig.add_scatter(x=[p.angle for p in series.points],y=fit.residuals,mode='markers',name='测量 − 拟合',marker=dict(color=palette['fit'],size=7))
    fig.add_hline(y=0,line_color=palette['reference'],line_dash='dash')
    layout(fig,240,dark);fig.update_xaxes(title='轴角 β / °');fig.update_yaxes(title='残差')
    return fig


def poincare_figure(result,dark=False):
    palette=plot_palette(dark)
    fig=go.Figure()
    u=np.linspace(0,2*np.pi,32);v=np.linspace(0,np.pi,20)
    fig.add_surface(x=np.outer(np.cos(u),np.sin(v)),y=np.outer(np.sin(u),np.sin(v)),z=np.outer(np.ones_like(u),np.cos(v)),
                    opacity=.08,showscale=False,colorscale=[[0,palette['primary']],[1,palette['primary']]],hoverinfo='skip')
    for i,stage in enumerate(result.stages):
        if stage.intensity<=1e-14: continue
        s=stage.stokes[1:]/stage.intensity
        fig.add_scatter3d(x=[0,s[0]],y=[0,s[1]],z=[0,s[2]],mode='lines+markers',name=stage.name,
                         line=dict(color=COLORS[i%len(COLORS)],width=4),marker=dict(size=[0,5]))
    layout(fig,430,dark)
    axis=dict(range=[-1.1,1.1],backgroundcolor=palette['surface'],gridcolor=palette['grid'],color=palette['text'])
    fig.update_layout(scene=dict(xaxis=dict(title='S₁/S₀',**axis),yaxis=dict(title='S₂/S₀',**axis),
                                  zaxis=dict(title='S₃/S₀',**axis),aspectmode='cube',bgcolor='rgba(0,0,0,0)'))
    return fig
