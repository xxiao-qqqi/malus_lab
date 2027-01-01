"""界面设计令牌：CSS 负责系统外观，图表读取相同语义色。"""
from pathlib import Path
import os

CSS = (Path(__file__).parent / 'assets' / 'lab.css').read_text(encoding='utf-8')
# 仅供本地视觉验收，正式服务不设置这些环境变量；页面无外观切换控件。
PREVIEW_APPEARANCE = os.environ.get('MALUS_UI_PREVIEW', '')
if PREVIEW_APPEARANCE not in {'light', 'dark'}:
    PREVIEW_APPEARANCE = ''
PREVIEW_REDUCED_MOTION = os.environ.get('MALUS_UI_PREVIEW_MOTION', '') == 'reduce'
if PREVIEW_APPEARANCE:
    CSS = CSS.replace('@media (prefers-color-scheme: dark)',
                      '@media all' if PREVIEW_APPEARANCE == 'dark' else '@media not all')
if PREVIEW_REDUCED_MOTION:
    CSS = CSS.replace('@media (prefers-reduced-motion: reduce)', '@media all')
if os.environ.get('MALUS_UI_PREVIEW_TEXT_SCALE') == '2':
    CSS += '\nhtml { font-size: 200%; }\n'
FONT = '-apple-system, BlinkMacSystemFont, Segoe UI, Microsoft YaHei, sans-serif'


def plot_palette(dark=False):
    return {
        'text': '#b8b8c0' if dark else '#62626a',
        'grid': '#38383c' if dark else '#e8e8ed',
        'primary': '#63afff' if dark else '#0062ce',
        'reference': '#b8b8c0' if dark else '#62626a',
        'marker': '#f6be61' if dark else '#996000',
        'measurement': '#c1b7ff' if dark else '#6352a2',
        'fit': '#ef9d89' if dark else '#ae4f3d',
        'surface': '#1c1c1e' if dark else '#ffffff',
    }
