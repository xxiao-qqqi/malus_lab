"""生成与界面课程任务一致的可导入配置。"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from malus_lab.application.curriculum import LESSONS,lesson_config
from malus_lab.persistence.schema import dumps


if __name__=='__main__':
    target=ROOT/'examples/scenarios';target.mkdir(parents=True,exist_ok=True)
    for code in LESSONS:
        (target/f'{code}.json').write_bytes(dumps(lesson_config(code)))
    print(f'已生成 {len(LESSONS)} 个课程场景：{target}')
