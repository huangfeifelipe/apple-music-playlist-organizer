"""Local Apple Music taste model. Reads exported playlist XML, never audio."""
import os, tempfile, argparse, collections, datetime as dt, json, math, plistlib
from pathlib import Path
from stations import balanced, lang

def load(path):
    with open(path,'rb') as f:
        tracks=plistlib.load(f)['Tracks'].values()
    return {t['Persistent ID']:t for t in tracks}

def weight(t,now,favorite=False):
    played=t.get('Play Count',0)
    skips=t.get('Skip Count',0)
    last=t.get('Play Date UTC')
    fresh=2**(-max(0,(now-last).total_seconds()/86400)/30) if last else 0
    # Last play receives the recency boost, not the whole lifetime count.
    repeat=min(2,math.log2(1+played)/3)
    penalty=0.35*skips/(skips+played+5)
    return (1+repeat+2*fresh)*(1-penalty)+2*favorite

def profile(lists,now):
    seen=set()
    result={}
    favorites=lists.get('favorites',{})
    for label in ('中文','外语'):
        tracks=lists[label]
        if seen.intersection(tracks): raise ValueError('两组有重复曲目，请核实语言归类')
        seen.update(tracks)
        artists,genres=collections.Counter(),collections.Counter()
        recent=0
        for key,t in tracks.items():
            w=weight(t,now,key in favorites)
            if t.get('Artist'): artists[t['Artist']]+=w
            if t.get('Genre'): genres[t['Genre']]+=w
            last=t.get('Play Date UTC')
            if last and dt.timedelta(0)<=now-last<=dt.timedelta(days=30): recent+=1
        def shares(c):
            return {k:round(v/sum(c.values()),6) for k,v in c.most_common()}
        result[label]=dict(count=len(tracks),recent=recent,artists=shares(artists),genres=shares(genres))
    return result

def select(model, pool, known, blocked, hot=6, prior=()):
    """Candidates: id, artist, genre, language, optional hot_rank (1=best), aliases."""
    if not 0<=hot<=20: raise ValueError('hot must be 0..20')
    def score(c):
        p=model[c['language']]
        def norm(group,key):
            d=p[group]
            return d.get(key,0)/(max(d.values(),default=0) or 1)
        if 'preference_points' in c:
            return c['preference_points']
        return 55*max(norm('artists',a) for a in [c['artist']]+c.get('aliases',[]))+45*norm('genres',c['genre'])
    selected=list(prior)
    ids=set(blocked)
    names=set(known)
    artists=collections.Counter()
    recordings=set()
    for c in prior:
        ids.add(c['id'])
        names.add(recording(c))
        artists[c['artist']]+=1
        if c.get('isrc'): recordings.add(c['isrc'])
    def pick(items,n,kind):
        if n:
            target=round(hot*.45) if kind=='热门' else 9
            items=balanced(items,selected,target)
        n=max(0,n-sum(c['source']==kind for c in selected))
        for cap in (1,2):
            n=take(items,n,kind,cap)
    def take(items,n,kind,cap):
        for c in items:
            if not n: break
            key=recording(c)
            familiar = key in names or any(recording(dict(c,artist=a)) in names for a in c.get('aliases',[]))
            if familiar and not c.get('revisit'): continue
            if (c.get('isrc') and c['isrc'] in recordings) or c['id'] in ids or artists[c['artist']]>=cap: continue
            recordings.add(c.get('isrc')); ids.add(c['id']); names.add(key); artists[c['artist']]+=1
            selected.append(dict(c,source=kind,score=round(score(c),4)))
            n-=1
        return n
    pick(sorted((c for c in pool if c.get('hot_rank',0)>0),key=lambda c:c['hot_rank']-c.get('preference_points',0)),hot,'热门')
    if sum(c["source"]=="口味" for c in selected)<20-hot and not any(c.get('revisit') for c in prior) and len(selected)<20:
        take(sorted((c for c in pool if c.get('revisit') and score(c)>0),key=score,reverse=True),1,'口味',1)
    pick(sorted((c for c in pool if score(c)>0 and not c.get("hot_rank") and not c.get('revisit')),key=score,reverse=True),20-hot,'口味')
    return selected

def recording(c):
    return tuple(' '.join(c[k].casefold().split()) for k in ('artist','title'))

def save_history(path,history,picks,today):
    rows=[c for c in history if 0<(today-dt.date.fromisoformat(c['date'])).days<30]
    rows.extend(dict(c,date=today.isoformat()) for c in picks)
    with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False) as f:
        json.dump(rows,f,ensure_ascii=False,indent=2)
    os.replace(f.name,path)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('zh');ap.add_argument('other')
    ap.add_argument('--memory')
    ap.add_argument('--verified',help='JSON array of actual Apple Music song IDs read back after update')
    ap.add_argument('--favorites');ap.add_argument('--pool')
    ap.add_argument('--hot',type=int,default=6,choices=range(21))
    ap.add_argument('--history',help='JSON list of verified additions: id, date (YYYY-MM-DD)')
    a=ap.parse_args()
    now=dt.datetime.utcnow()
    today=dt.date.today()
    lists={'中文':load(a.zh),'外语':load(a.other)}
    if a.favorites and not a.memory: lists['favorites']=load(a.favorites)
    model=profile(lists,now)
    output={'as_of_utc':now.isoformat(),'profile':model}
    if a.pool:
        history=json.loads(Path(a.history).read_text()) if a.history else []
        blocked={c['id'] for c in history if (today-dt.date.fromisoformat(c['date'])).days<30}
        known=set()  # Scope history to this destination only.
        known.update(recording(c) for c in history if c["id"] in blocked and "title" in c and "artist" in c)
        pool=json.loads(Path(a.pool).read_text())
        from listening import enrich
        if a.memory:
            past={recording(c) for c in history if 'artist' in c and 'title' in c}
            pool=[c for c in enrich(pool,a.memory,True) if not c.get('revisit') or recording(c) not in past]
        else:
            pool=[c for c in pool if not c.get('revisit')]
        for c in pool:
            if not isinstance(c['id'],str) or not c['id'].isdigit(): ap.error('use string catalog IDs')
        prior=[c for c in history if c['date']==today.isoformat()]
        codes={c.get('isrc') for c in history if c['id'] in blocked and c.get('isrc')}
        picks=select(model,[c for c in pool if c.get('isrc') not in codes],known,blocked,a.hot,prior)
        output['picks']=picks
        output['languages']=collections.Counter(map(lang,picks))
        output['ready']=len(picks)==20 and len({c["id"] for c in picks})==20 and sum(c['source']=='热门' for c in picks)==a.hot
        if a.verified:
            actual=json.loads(Path(a.verified).read_text())
            if not a.history or not output['ready'] or sorted(actual)!=sorted(c['id'] for c in picks):
                ap.error('readback differs or history missing; no history written')
            if len(prior)<20:
                save_history(Path(a.history),history,picks,today)
    print(json.dumps(output,ensure_ascii=False,indent=2))
