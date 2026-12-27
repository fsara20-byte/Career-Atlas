#!/usr/bin/env python3
"""Truthful employer-by-employer coverage audit.

Configured feed health is canonical. Discovery evidence is a separate layer and
never upgrades employer vacancy coverage or translates unknown scans to zero.
"""
from __future__ import annotations
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def read(path,default):
    try:return json.loads(path.read_text())
    except (OSError,ValueError):return default

def parse(value):
    try:
        dt=datetime.fromisoformat(str(value).replace('Z','+00:00'))
        return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
    except (ValueError,TypeError):return None

def newest(values):
    actual=[(parse(v),v) for v in values if parse(v)]
    return max(actual,key=lambda x:x[0])[1] if actual else None

def earliest(values):
    actual=[(parse(v),v) for v in values if parse(v)]
    return min(actual,key=lambda x:x[0])[1] if actual else None

def recent(value,now,hours=24):
    ts=parse(value)
    return bool(ts and now-timedelta(hours=hours)<=ts<=now+timedelta(minutes=5))

def audit(companies,config,jobs,discovery,source_key,now=None):
    now=now or datetime.now(timezone.utc)
    feeds={}
    for f in config.get('feeds',[]):feeds.setdefault(f['company'],[]).append(f)
    legacy=jobs.get('meta',{}).get('sources',[])
    health={s.get('sourceKey'):s for s in legacy if s.get('sourceKey')}
    secondary=config.get('additional_unmonitored_boards',{})
    discoveries={}
    for row in discovery.get('results',[]):discoveries.setdefault(row.get('company'),[]).append(row)
    rows=[];follow_up=[]
    for company in companies:
        name=company['name'];boards=feeds.get(name,[]);scans=[]
        for f in boards:
            scan=health.get(source_key(f))
            if scan is None and len(boards)==1:
                scan=next((r for r in legacy if r.get('company')==name and not r.get('sourceKey')),None)
            scan=scan or {}
            # Deferred entries record scheduling but not an actual HTTP attempt.
            attempt=scan.get('lastAttemptAt') or scan.get('checkedAt')
            if scan.get('status')=='deferred':attempt=scan.get('checkedAt') or scan.get('lastSuccessAt')
            scans.append({'board':f['board'],'sourceKey':source_key(f),'provider':f['provider'],
                          'url':f.get('url',''),'fastPriority':bool(f.get('fast_priority')),'lastSuccessAt':scan.get('lastSuccessAt'),
                          'lastAttemptAt':attempt,'status':scan.get('status','awaiting_first_scan'),'checkedAt':scan.get('checkedAt'),
                          'nextEligibleAt':scan.get('nextEligibleAt'),'count':scan.get('count'),'error':scan.get('error') or scan.get('warning','')})
        statuses=[s['status'] for s in scans]
        status=('not_configured' if not boards else
                'verified_feed' if all(x=='ok' for x in statuses) else
                'partial_feed' if any(x in ('ok','partial') for x in statuses) else
                'failed' if 'failed' in statuses else 'deferred' if 'deferred' in statuses else 'stale' if 'stale' in statuses else 'awaiting_first_scan')
        if status=='verified_feed' and secondary.get(name):status='partial_feed'
        # Retain historic field semantics; never add discovery counts and never
        # render an overall zero for a partial or stale/failed employer.
        counts=[s['count'] for s in scans if s['count'] is not None]
        matching=sum(counts) if status=='verified_feed' and len(counts)==len(scans) and scans else None
        if status=='partial_feed' and counts and sum(counts)>0:matching=sum(counts)
        ds=discoveries.get(name,[])
        # Old handled_by_configured_feed entries did not fetch anything.
        actual=[r for r in ds if r.get('status')!='handled_by_configured_feed' and r.get('status')!='invalid_official_url']
        attempts=[r.get('lastAttemptAt') or r.get('checkedAt') for r in actual]
        latest=max(ds,key=lambda r:parse(r.get('lastAttemptAt') or r.get('checkedAt')) or datetime.min.replace(tzinfo=timezone.utc),default={})
        last_discovery=newest(attempts)
        last_discovery_success=newest(r.get('lastSuccessAt') or (r.get('checkedAt') if r.get('status')=='structured_jobs_found' else None) for r in actual)
        last_discovery_reachable=newest(r.get('lastReachableAt') or (r.get('checkedAt') if r.get('status') in ('structured_jobs_found','page_reachable_no_verified_feed','routes_identified_unverified','listing_evidence_found_no_verified_match') else None) for r in actual)
        last_feed_attempt=newest(s['lastAttemptAt'] for s in scans)
        last_feed_success=newest(s['lastSuccessAt'] for s in scans)
        last_attempt=newest([last_feed_attempt,last_discovery])
        last_success=newest([last_feed_success,last_discovery_success])
        routes={};evidence=[];errors=[]
        for r in ds:
            for route in r.get('routes',[]):
                if route.get('url'):
                    routes.setdefault(route['url'],route)
            for signal in r.get('detectedPlatforms',[]):
                if signal.get('example'):
                    routes.setdefault(signal['example'],{'url':signal['example'],'provider':signal.get('platform'),'evidence':'legacy_platform_signal','foundOn':r.get('careersUrl'),'previouslySeen':True})
            evidence.extend(r.get('evidence',[]))
            if r.get('error'):errors.append(r['error'])
            errors.extend(x.get('error','') for x in r.get('failures',[]) if x.get('error'))
        discovery_status=latest.get('status','awaiting_first_scan')
        if last_discovery and not recent(last_discovery,now,48):discovery_status='stale'
        feed_fresh=bool(scans and all(s['status']=='ok' and recent(s['lastSuccessAt'] or s['checkedAt'],now,48) for s in scans))
        if not feed_fresh and status=='verified_feed':matching=None
        if status=='verified_feed' and feed_fresh:state='verified'
        elif status=='verified_feed':state='stale'
        elif status=='partial_feed':state='partial' if any(recent(s['lastSuccessAt'] or s['checkedAt'],now,48) for s in scans) else 'stale'
        elif not last_attempt:state='awaiting_first_scan'
        elif not recent(last_attempt,now,48):state='stale'
        elif status in ('failed','deferred') or discovery_status in ('fetch_failed','robots_blocked','robots_unavailable','rate_limited','untrusted_redirect','budget_deferred','invalid_official_url'):state='retry_needed'
        else:state='unverified'
        # A verified configured board does not itself establish that other
        # discovered recruitment routes are integrated.
        retry=state!='verified' or bool(secondary.get(name)) or any(r.get('retryRecommended') for r in ds)
        retry_at=earliest([r.get('nextRetryAt') for r in ds]+[s.get('nextEligibleAt') for s in scans])
        if retry:
            reason=('Integrate or validate additional official boards' if secondary.get(name) else
                    'Validate discovered official board / retry failed access' if routes or actual else
                    'Find official board and perform first scan' if not boards else 'Refresh configured board health')
            if not retry_at:retry_at=(now+timedelta(hours=6)).isoformat()
            follow_up.append({'company':name,'reason':reason,'lastAttemptAt':last_attempt,'nextRetryAt':retry_at})
        rows.append({'company':name,'careersUrl':company.get('url',''),
                     'provider':', '.join(sorted({f['provider'] for f in boards})) or None,
                     'monitoringStatus':status,
                     'lastCheckedAt':last_attempt,
                     'matchingJobs':matching,
                     'error':'; '.join(s['board']+': '+s['error'] for s in scans if s['error']),
                     'boards':scans,'otherUnmonitoredBoards':secondary.get(name,[]),
                     'lastAttemptAt':last_attempt,'lastSuccessAt':last_success,'lastFeedAttemptAt':last_feed_attempt,'lastFeedSuccessAt':last_feed_success,
                     'discoveryStatus':discovery_status,'discoveryLastAttemptAt':last_discovery,'discoveryLastSuccessAt':last_discovery_success,
                     'discoveryLastReachableAt':last_discovery_reachable,
                     'discoveryRoutes':list(routes.values())[:30],'discoveryEvidence':evidence[:30],
                     'discoveryError':'; '.join(dict.fromkeys(errors))[:800],
                     'coverageState':state,'retryRecommended':retry,'nextRetryAt':retry_at,'attempted24h':recent(last_attempt,now)})
    return {'generatedAt':now.isoformat(),'employers':len(rows),
            'verifiedFeeds':sum(x['monitoringStatus']=='verified_feed' for x in rows),
            'freshVerifiedFeeds':sum(x['coverageState']=='verified' for x in rows),
            'notConfigured':sum(x['monitoringStatus']=='not_configured' for x in rows),
            'employersAttempted':sum(bool(x['lastAttemptAt']) for x in rows),
            'employersAttempted24h':sum(x['attempted24h'] for x in rows),
            'employersWithoutAttempt':sum(not x['lastAttemptAt'] for x in rows),
            'discoveryEvidenceEmployers':sum(bool(x['discoveryLastSuccessAt']) for x in rows),
            'followUpQueue':follow_up,
            'attemptedDefinition':'A saved actual configured-feed or official-route attempt, success or failure. A deferred or skipped attempt alone does not count; neither does it establish vacancy completeness.',
            'rows':rows,
            'note':'Attempted coverage is not complete vacancy coverage. Verified feed coverage applies only to configured platforms. Discovery and incomplete, stale, restricted or failed boards never establish zero vacancies.'}

def main():
    from update_jobs import source_key
    result=audit(read(ROOT/'data/companies.json',[]),read(ROOT/'config/sources.json',{}),
                 read(ROOT/'data/jobs.json',{}),read(ROOT/'data/discovery.json',{}),source_key)
    dst=ROOT/'data/monitoring-coverage.json';tmp=dst.with_suffix('.tmp')
    tmp.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');tmp.replace(dst)
    print(f"Coverage: {result['employersAttempted']}/{result['employers']} attempted lifetime; {result['employersAttempted24h']} in 24h; {result['freshVerifiedFeeds']} fresh verified feeds; {len(result['followUpQueue'])} follow-ups")
if __name__=='__main__':main()
