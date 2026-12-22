"""Build a self-contained fallback. Do not interpolate posting HTML into executable code."""
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def read(path):
    return (root/path).read_text()
def data(path):
    return json.loads(read('data/'+path+'.json'))
doc=data('jobs')
values={'__COMPANIES__':data('companies'),'__JOBS__':doc['jobs'],'__META__':doc['meta'],'__COVERAGE__':data('monitoring-coverage')}
resources={key:json.dumps(value,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c') for key,value in values.items()}
resources.update({'__RECOVERY_JS__':read('scripts/recovery.js'),'__STYLE__':read('scripts/atlas.css'),'__CV_MATCH_JS__':read('scripts/cv_match.js'),'__APP_JS__':read('scripts/app.js')})
import re
out=re.sub('|'.join(resources),lambda match:resources[match.group()],read('index.template.html'))
(root/'index.html').write_text(out)
(root/'companies.html').write_text(out)
print('Built Career Atlas')
