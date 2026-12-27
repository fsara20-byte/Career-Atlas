#!/usr/bin/env python3
"""Truthful employer-by-employer vacancy monitoring coverage audit."""
import json
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
companies=json.loads((ROOT/'data/companies.json').read_text())
config=json.loads((ROOT/'config/sources.json').read_text())
jobs=json.loads((ROOT/'data/jobs.json').read_text())
from update_jobs import source_key
feeds={}
for f in config['feeds']: feeds.setdefault(f['company'],[]).append(f)
health={s.get('sourceKey'):s for s in jobs.get('meta',{}).get('sources',[]) if s.get('sourceKey')}
legacy=jobs.get('meta',{}).get('sources',[])
secondary=config.get('additional_unmonitored_boards',{})
rows=[]
for company in companies:
    name=company['name'];boards=feeds.get(name,[])
    scans=[]
    for f in boards:
        scan=health.get(source_key(f))
        if scan is None and len(boards)==1:
            scan=next((r for r in legacy if r.get('company')==name and not r.get('sourceKey')),None)
        scan=scan or {}
        scans.append({'board':f['board'],'sourceKey':source_key(f),'provider':f['provider'],
                      'url':f.get('url',''),'fastPriority':bool(f.get('fast_priority')),'lastSuccessAt':scan.get('lastSuccessAt'),'status':scan.get('status','awaiting_first_scan'),'checkedAt':scan.get('checkedAt'),
                      'count':scan.get('count'),'error':scan.get('error') or scan.get('warning','')})
    statuses=[s['status'] for s in scans]
    status=('not_configured' if not boards else
            'verified_feed' if all(x=='ok' for x in statuses) else
            'partial_feed' if any(x in ('ok','partial') for x in statuses) else
            'failed' if 'failed' in statuses else 'deferred' if 'deferred' in statuses else 'stale' if 'stale' in statuses else 'awaiting_first_scan')
    if status=='verified_feed' and secondary.get(name):status='partial_feed'
    counts=[s['count'] for s in scans if s['count'] is not None]
    rows.append({'company':name,'careersUrl':company.get('url',''),
                 'provider':', '.join(sorted({f['provider'] for f in boards})) or None,
                 'monitoringStatus':status,
                 'lastCheckedAt':max((s['checkedAt'] for s in scans if s['checkedAt']),default=None),
                 'matchingJobs':sum(counts) if len(counts)==len(scans) and scans else None,
                 'error':'; '.join(s['board']+': '+s['error'] for s in scans if s['error']),
                 'boards':scans,'otherUnmonitoredBoards':secondary.get(name,[])})
result={'generatedAt':datetime.now(timezone.utc).isoformat(),
        'employers':len(rows),
        'verifiedFeeds':sum(x['monitoringStatus']=='verified_feed' for x in rows),
        'notConfigured':sum(x['monitoringStatus']=='not_configured' for x in rows),
        'rows':rows,
        'note':'Verified feed coverage only applies to the configured platform. A partial_feed employer has additional unmonitored official boards, so zero results does not mean zero vacancies.'}
(ROOT/'data/monitoring-coverage.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
print(f"Coverage: {result['verifiedFeeds']}/{result['employers']} verified feeds; {result['notConfigured']} unconfigured")
