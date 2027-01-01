"""应用入口：conda activate malus_lab; python app.py。"""
import argparse
import os
from nicegui import ui
from malus_lab.ui import pages  # noqa: F401 注册页面

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='偏振光虚拟实验室 2.0')
    parser.add_argument('--port', type=int, default=8080)
    parser.add_argument('--host', default='127.0.0.1')
    args = parser.parse_args()
    ui.run(title='Malus Lab · 偏振光虚拟实验室', host=args.host, port=args.port,
           show=False, reload=False,
           storage_secret=os.environ.get('MALUS_STORAGE_SECRET', 'malus-local-lab-v2'))
