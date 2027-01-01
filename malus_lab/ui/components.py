"""按语义角色着色的基础组件，避免框架的固定 primary 色覆盖外观。"""
from nicegui import ui


def button(*args, **kwargs):
    kwargs.setdefault('color', None)
    return ui.button(*args, **kwargs)
