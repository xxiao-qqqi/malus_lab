"""SVG 光路；数学角度 x 向右、y 向上，屏幕坐标 y 向下。"""
from html import escape
import math

WIDTH,HEIGHT=1000,290


def positions(count):
    return [210+i*(600/max(1,count-1)) for i in range(count)] if count>1 else [500.]


def optical_svg(config,result,selected):
    xs=positions(len(config.elements)); cy=142
    out=['<defs><pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M 24 0 L 0 0 0 24" fill="none" stroke="#ffffff" stroke-opacity=".025"/></pattern></defs>',
         f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#101827"/><rect width="1000" height="290" fill="url(#grid)"/>',
         '<text x="30" y="31" fill="#a8b7cc" font-size="11" letter-spacing="2">POLARIZATION / 偏振光路</text>',
         '<path d="M45 255 h36 m-36 0 v-30" stroke="#a8b7cc" stroke-width="1.5"/>',
         '<text x="85" y="258" fill="#b6c6da" font-size="11">x</text><text x="42" y="218" fill="#b6c6da" font-size="11">y</text>']
    nodes=[85]+xs+[930]
    for i,(x1,x2) in enumerate(zip(nodes,nodes[1:])):
        value=result.stages[i].intensity
        ratio=value/config.source.intensity if config.source.intensity>0 else 0
        out.append(f'<line x1="{x1}" y1="{cy}" x2="{x2}" y2="{cy}" stroke="#41516a" stroke-dasharray="4 6"/>')
        if ratio>1e-12:
            out.append(f'<line x1="{x1}" y1="{cy}" x2="{x2}" y2="{cy}" stroke="#99c6ff" opacity="{.2+.8*ratio:.4f}" stroke-width="{2+9*math.sqrt(ratio):.3f}"/>')
        mid=(x1+x2)/2
        out.append(f'<text x="{mid}" y="{cy+47}" text-anchor="middle" fill="#b6c6da" font-size="12">I = {value:.4f}</text>')
    for i,(x,element) in enumerate(zip(xs,config.elements)):
        a=math.radians(element.angle);dx=48*math.cos(a);dy=-48*math.sin(a)
        color='#c9dfff' if i==selected else '#99aec9'
        out.extend([f'<circle cx="{x}" cy="{cy}" r="58" fill="#1c2a3c" fill-opacity=".85" stroke="{color}" stroke-width="{2 if i==selected else 1}"/>',
            f'<circle cx="{x}" cy="{cy}" r="64" fill="none" stroke="{color}" stroke-dasharray="2 9" opacity=".35"/>',
            f'<line x1="{x-dx}" y1="{cy-dy}" x2="{x+dx}" y2="{cy+dy}" stroke="{color}" stroke-width="4" stroke-linecap="round"/>',
            f'<circle cx="{x+dx}" cy="{cy+dy}" r="7" fill="{color}"/>',
            f'<text x="{x}" y="57" text-anchor="middle" fill="{color}" font-size="15">{element.angle:.1f}°</text>',
            f'<text x="{x}" y="241" text-anchor="middle" fill="#e1ebf8" font-size="13">{escape(element.name)}</text>',
            f'<text x="{x}" y="263" text-anchor="middle" fill="#a8b7cc" font-size="11">{"波片" if element.kind=="waveplate" else "理想偏振片" if element.ideal else "非理想 · Mueller"}</text>'])
    out.extend(['<circle cx="85" cy="142" r="22" fill="#99c6ff" fill-opacity=".12" stroke="#99c6ff"/><circle cx="85" cy="142" r="8" fill="#c9dfff"/>',
                '<text x="85" y="99" text-anchor="middle" fill="#dbe7f7" font-size="12">光源</text>',
                '<rect x="921" y="104" width="18" height="76" rx="4" fill="#27364b" stroke="#a8b7cc"/>',
                '<text x="930" y="99" text-anchor="middle" fill="#dbe7f7" font-size="12">探测器</text>'])
    return ''.join(out)
