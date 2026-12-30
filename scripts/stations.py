"""Local selection. Only use verified catalog rows and evidence from the indicated scene."""
import argparse, datetime as dt, json
from collections import Counter
from pathlib import Path

LIMITS={'night':12,'study':4,'gym':20,'weekly':20}

def due(scene,day,anchor=None):
    if scene=='gym':
        if anchor is None: raise ValueError('Provide the first training date')
        return day>=anchor and (day-anchor).days%4==0
    if scene=='study': return day.weekday()<5
    if scene in ('drive','weekly'): return day.weekday()==0
    return True

def lang(c):
    code=c.get('sung','').lower().split('-')[0]
    if code in ('zh','yue','cmn'): return 'zh'
    if code=='en': return 'en'
    if code: return 'other'
    return 'zh' if c.get('language')=='中文' else 'unknown'

def balanced(rows,existing,target):
    # Reserve both languages first, then offer the rest in original rank order.
    counts=Counter(map(lang,existing))
    buckets=[]
    for code in ('zh','en'):
        missing=max(0,target-counts[code])
        buckets.append([r for r in rows if lang(r)==code][:missing])
    priority=[]
    for i in range(target):
        for bucket in buckets:
            if i<len(bucket): priority.append(bucket[i])
    chosen={id(c) for c in priority}
    return priority+[r for r in rows if id(r) not in chosen]

def choose(scene,pool,history=()):
    from taste import recording
    limit=LIMITS[scene]
    seen={r['id'] for r in history}
    recordings={r.get('isrc') for r in history}
    names={recording(r) for r in history if 'artist' in r and 'title' in r}
    artists=Counter()
    picked=[]
    def rank(c):
        if scene=='weekly': return c.get('trend_rank',9999)
        return -c.get('preference_points',0)
    rows=sorted(pool,key=rank)
    if scene=='weekly': rows=balanced(rows,[],9)
    for row in rows:
        if not row.get('playable') or not row.get('isrc') or row['id'] in seen: continue
        if scene=='night' and (lang(row)!='zh' or not row.get('night_fit')): continue
        if scene=='study' and not (row.get('white_noise') and row.get('no_voice')): continue
        if scene=='gym' and not row.get('workout_fit'): continue
        if scene=='weekly' and not row.get('trend_rank'): continue
        keys={recording(dict(row,artist=a)) for a in [row['artist']]+row.get('aliases',[])}
        acts={a for a,_ in keys}
        if keys & names or row['isrc'] in recordings or any(artists[a]>=2 for a in acts): continue
        picked.append(row)
        artists.update(acts)
        names.update(keys)
        recordings.add(row['isrc'])
        seen.add(row['id'])
        if len(picked)==limit: break
    return dict(picks=picked,ready=len(picked)==limit,languages=Counter(map(lang,picked)))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('scene',choices=LIMITS)
    p.add_argument('pool',nargs='?')
    p.add_argument('--memory')
    p.add_argument('--history')
    p.add_argument('--anchor',type=dt.date.fromisoformat)
    a=p.parse_args()
    def read(path): return json.loads(Path(path).read_text())
    if not a.pool:
        print(json.dumps({'due':due(a.scene,dt.date.today(),a.anchor)}))
    else:
        from listening import enrich
        pool=read(a.pool)
        if a.memory: pool=enrich(pool,a.memory)
        print(json.dumps(choose(a.scene,pool,read(a.history) if a.history else []),ensure_ascii=False))
