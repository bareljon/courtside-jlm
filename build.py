"""Build a self-contained site from the latest validated public snapshot."""
import argparse,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=ROOT/'public'/'index.html');a=p.parse_args()
data=json.loads((ROOT/'data/league.json').read_text(encoding='utf-8'))
assert data['validation']=='matched_official_standings'
encoded=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
template=(ROOT/'template.html').read_text(encoding='utf-8')
assert template.count('__LEAGUE_JSON__')==1
html=template.replace('__LEAGUE_JSON__',encoded)
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(html,encoding='utf-8')
print('Built',a.out)
