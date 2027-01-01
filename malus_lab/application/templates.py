from dataclasses import replace
from ..domain.models import ExperimentConfig, SourceConfig, OpticalElement

TEMPLATES = {
    'double': ('双偏振片', '光源 → 起偏器 → 检偏器 → 探测器'),
    'single': ('单检偏器', '光源 → 检偏器 → 探测器'),
    'triple': ('三片偏振片', '自然光经过 0° / 45° / 90°，观察透射恢复'),
    'compare': ('双框架校验', '同一完全偏振源，Jones 与 Mueller 独立求解'),
    'partial': ('部分偏振', '用 Stokes 参数观察偏振度与角度扫描'),
    'nonideal': ('非理想器件', '分别改变透过率、漏光与退偏因子'),
    'waveplate': ('波片实验', '线偏振 → 四分之一波片 → 检偏器'),
}


def template(name):
    base=ExperimentConfig()
    if name=='double': return base
    if name=='single': return replace(base,elements=(OpticalElement(),),configuration='single')
    if name=='triple':
        return replace(base,source=SourceConfig(polarization='unpolarized'),configuration='triple',
                       elements=(OpticalElement('起偏器',angle=0),OpticalElement('中间偏振片',angle=45),OpticalElement(angle=90)))
    if name=='compare': return replace(base,framework='compare')
    if name=='partial':
        return replace(base,source=SourceConfig(polarization='partial',ellipticity=0),
                       elements=(OpticalElement(),),configuration='single',framework='mueller')
    if name=='nonideal':
        return replace(base,source=SourceConfig(polarization='unpolarized'),framework='mueller',
                       elements=(OpticalElement('起偏器',angle=0,ideal=False,retention=.8),
                                 OpticalElement(ideal=False)))
    if name=='waveplate':
        return replace(base,configuration='custom',elements=(OpticalElement('四分之一波片',kind='waveplate',angle=45),OpticalElement()))
    raise ValueError('未知实验模板')
