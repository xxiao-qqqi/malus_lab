import numpy as np
import plotly.graph_objects as go
from ..physics.conversions import stokes_to_coherency
from .plots import layout
from .theme import plot_palette


def field_figure(stage,source_intensity,normalized=False,dark=False,reduced_motion=False):
    palette=plot_palette(dark)
    fig=go.Figure();phase=np.linspace(0,2*np.pi,61)
    scale=np.sqrt(stage.intensity) if normalized and stage.intensity>1e-14 else 1.
    limit=1.1 if normalized else max(.1,1.1*np.sqrt(source_intensity))
    field=stage.field
    # 完全偏振的 Mueller 结果也对应唯一偏振椭圆（整体相位任意）。
    if field is None and stage.intensity > 1e-14 and stage.degree >= 1-1e-10:
        values,vectors=np.linalg.eigh(stokes_to_coherency(stage.stokes))
        field=np.sqrt(max(0,values[-1]))*vectors[:,-1]
    if field is not None:
        field=field/scale
        xy=np.real(np.exp(-1j*phase[:,None])*field[None,:])
        fig.add_scatter(x=xy[:,0],y=xy[:,1],mode='lines',name='电场轨迹',line=dict(color=palette['primary'],width=2))
    else:
        j=stokes_to_coherency(stage.stokes)
        values,vectors=np.linalg.eigh(j)
        generator=np.random.default_rng(20270101)
        weights=np.sqrt(np.maximum(values,0))
        fields=(np.exp(1j*generator.uniform(0,2*np.pi,(120,2)))*weights)@vectors.T
        xy=np.real(fields)/scale
        fig.add_scatter(x=xy[:,0],y=xy[:,1],mode='markers',name='统计电场样本',marker=dict(color=palette['primary'],size=4,opacity=.6))
        xy=xy[:len(phase)]
    limit=max(limit,1.1*float(np.max(np.abs(xy))))
    fig.add_scatter(x=[0,float(xy[0,0])],y=[0,float(xy[0,1])],mode='lines+markers',name='慢放电场',
                    line=dict(color=palette['marker'],width=4),marker=dict(size=[0,7]))
    fig.frames=[go.Frame(name=str(i),data=[go.Scatter(x=[0,float(x)],y=[0,float(y)])],traces=[1]) for i,(x,y) in enumerate(xy)]
    layout(fig,390,dark)
    fig.update_xaxes(range=[-limit,limit],title='Eₓ',zeroline=True,zerolinecolor=palette['grid'])
    fig.update_yaxes(range=[-limit,limit],title='Eᵧ',scaleanchor='x',scaleratio=1,zeroline=True,zerolinecolor=palette['grid'])
    fig.update_layout(updatemenus=[dict(type='buttons',direction='left',x=0,y=-.19,showactive=False,buttons=[
        dict(label='慢放一周期',method='animate',args=[None,dict(frame=dict(duration=50,redraw=False),transition=dict(duration=0),fromcurrent=True,mode='immediate')]),
        dict(label='暂停',method='animate',args=[[None],dict(frame=dict(duration=0,redraw=False),mode='immediate')])])],margin=dict(l=48,r=20,t=35,b=75))
    if reduced_motion:
        fig.frames=[]
        fig.layout.updatemenus=()
        fig.data[1].name='瞬时电场'
    return fig
