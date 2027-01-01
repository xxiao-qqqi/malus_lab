"""隐藏标签页不触发 Plotly 自动 resize；可见图由页面事件调整尺寸。"""
from nicegui.elements.plotly.plotly import Plotly


class LabPlot(Plotly):
    def _get_figure_json(self):
        options = super()._get_figure_json()
        options.setdefault('config', {}).update(responsive=False, displaylogo=False)
        return options
