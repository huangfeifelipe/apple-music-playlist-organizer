"""Rank discovery candidates locally. No account access."""
import argparse, json, datetime as dt
from pathlib import Path
from collections import Counter
from taste import load, recording, weight

def discover(tracks, pool, history, events, now, limit=20, policy=None):
    artists, genres, traits = Counter(), Counter(), Counter()
    known = set()
    for t in tracks:
        w = weight(t, now)
        a = t.get('Artist','')
        # Library membership is a preference, not a cross-playlist veto.
        if a: artists[a.casefold()] += w
        if t.get('Genre'): genres[t['Genre']] += w
        for tag in t.get('traits',[]): traits[tag] += w
    related=Counter()
    if events:
        from listening import update, evaluate
        dated=[dict(e,date=e.get('date',now.date().isoformat())) for e in events]
        m=update({},dated,{},now)
        pool=[dict(c,preference_points=value) for c in pool if (value:=evaluate(c,m)) is not None]
        for a,v in m['behavior'].items():
            if v>0: related[a]+=v
    for e in events:
        if e.get('automatic') or e['kind'] not in ('share','follow'): continue
        w = {'follow':4,'share':3}[e['kind']]
        if e.get('artist'): artists[e['artist'].casefold()] += w
        if e.get('genre'): genres[e['genre']] += w
        for tag in e.get('traits',[]): traits[tag] += w
    def affinity(table, keys):
        return max((table[k] for k in keys), default=0) / (max(table.values(),default=0) or 1)
    def rank(c):
        artist = affinity(artists, [a.casefold() for a in [c['artist']]+c.get('aliases',[])])
        neighbors=[a.casefold() for a in c.get('similar',[])]
        similar = max(affinity(artists,neighbors),affinity(related,neighbors))
        genre = affinity(genres,[c['genre']])
        mood = affinity(traits,c.get('traits',[]))
        return c.get("preference_points",0) + 40*genre + 30*similar + 20*mood + 10*artist + (10 if not artist and genre else 0)
    ids = {c['id'] for c in history}
    codes = {c['isrc'] for c in history if c.get('isrc')}
    known.update(recording(c) for c in history if 'artist' in c and 'title' in c)
    used, picks = set(), []
    ordered=sorted(pool,key=rank,reverse=True)
    if policy is not None:
        from discovery_policy import rerank
        ordered=rerank([dict(c,score=rank(c)) for c in ordered if rank(c)>0 and c.get('isrc')
                        and c['isrc'] not in codes and c['id'] not in ids and recording(c) not in known],
                       artists,genres,policy,now.date())
    for c in ordered:
        names = [c['artist']]+c.get('aliases',[])
        keys = {recording(dict(c,artist=a)) for a in names}
        acts = {a.casefold() for a in names}
        if (rank(c)<=0 or acts & used or keys & known or c['id'] in ids
                or not c.get('isrc') or c['isrc'] in codes): continue
        picks.append(dict(c,score=round(c.get("score",rank(c)),4)))
        used.update(acts)
        known.update(keys)
        ids.add(c['id'])
        codes.add(c['isrc'])
        if len(picks)>=limit: break
    return picks

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('zh','other','pool','history'): p.add_argument(key)
    p.add_argument('--policy')
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--memory')
    mode.add_argument('--events')
    a=p.parse_args()
    def read(path): return json.loads(Path(path).read_text())
    tracks=list(load(a.zh).values())+list(load(a.other).values())
    from listening import enrich
    pool=enrich(read(a.pool),a.memory) if a.memory else read(a.pool)
    print(json.dumps(discover(tracks,pool,read(a.history),
                              read(a.events) if a.events else [],dt.datetime.now(),policy=read(a.policy) if a.policy else None),ensure_ascii=False))
