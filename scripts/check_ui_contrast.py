"""检查实际 CSS 语义色和科学图表文字；可与 skill 的独立检查器对照。"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from malus_lab.ui.theme import plot_palette


def luminance(color):
    channels=[int(color[i:i+2],16)/255 for i in (1,3,5)]
    linear=[c/12.92 if c<=.03928 else ((c+.055)/1.055)**2.4 for c in channels]
    return sum(weight*value for weight,value in zip([.2126,.7152,.0722],linear))


def contrast(fg,bg):
    low,high=sorted([luminance(fg),luminance(bg)])
    return (high+.05)/(low+.05)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--skill-checker',type=Path,help='可选：已安装 apple-design 的 scripts/contrast.mjs')
    args=parser.parse_args()
    css=(ROOT/'malus_lab/ui/assets/lab.css').read_text(encoding='utf-8')
    blocks=re.findall(r':root\s*\{(.*?)\}',css,re.S)
    results=[]
    for mode,block in zip(['light','dark'],blocks[:2]):
        tokens=dict(re.findall(r'(--[\w-]+)\s*:\s*(#[\da-fA-F]{6})',block))
        pairs=[]
        for text in ['--label','--label-2']:
            for surface in ['--bg','--bg-2','--bg-grouped','--fill-2','--segment-selected']:
                pairs.append((f'{text} / {surface}',tokens[text],tokens[surface]))
        for surface in ['--bg','--fill-2','--accent-soft']:
            pairs.append((f'--accent-text / {surface}',tokens['--accent-text'],tokens[surface]))
        pairs.extend([('primary button','#ffffff',tokens['--accent-fill']),
                      ('bench label',tokens.get('--bench-label','#dbe7f7'),'#101827'),
                      ('bench caption',tokens.get('--bench-secondary','#a8b7cc'),'#101827'),
                      ('bench badge','#dbe7f7','#26354b')])
        palette=plot_palette(mode=='dark')
        pairs.append(('plot labels',palette['text'],palette['surface']))
        for name,fg,bg in pairs:
            ratio=contrast(fg,bg)
            result={'mode':mode,'pair':name,'foreground':fg,'background':bg,'ratio':round(ratio,3),'passed':ratio>=4.5}
            if args.skill_checker:
                check=subprocess.run(['node',str(args.skill_checker),'--fg',fg,'--bg',bg],
                                     capture_output=True,text=True,encoding='utf-8')
                result['skill_checker_passed']=check.returncode==0
                if check.returncode:print(check.stdout,file=sys.stderr)
            results.append(result)
    passed=all(r['passed'] and r.get('skill_checker_passed',True) for r in results)
    report={'minimum_required':4.5,'checked_pairs':len(results),'minimum_ratio':min(r['ratio'] for r in results),
            'passed':passed,'results':results}
    target=ROOT/'docs/validation/ui_contrast.json'
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='results'},indent=2))
    if not passed:
        for result in results:
            if not result['passed']:print(result)
        raise SystemExit(1)


if __name__=='__main__':main()
