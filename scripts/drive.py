"""Round trip in minutes. Keep unfinished tracks, treat unknown progress conservatively."""
import argparse, json
from collections import Counter
from pathlib import Path
from stations import lang
from taste import recording

PHASES=(('out_start',20),('out_cruise',50),('out_arrive',20),
        ('back_start',20),('back_cruise',50),('back_arrive',20))
TARGET=sum(minutes for _,minutes in PHASES)*60000

def plan(current,pool,history):
    seen=set()
    kept=[]
    fresh=[]
    names=set()
    exposure=Counter(c['isrc'] for c in history if c.get('isrc'))
    languages=Counter()
    counts=Counter()
    total=0
    def take(c,keep):
        nonlocal total
        keys={recording(dict(c,artist=a)) for a in [c['artist']]+c.get('aliases',[])}
        if c['id'] in seen or c['isrc'] in seen or keys & names: return False
        seen.update([c['id'],c['isrc']])
        names.update(keys)
        languages[lang(c)]+=1
        counts[c['artist']]+=1
        (kept if keep else fresh).append(c)
        total+=c['durationInMillis']
        return True
    for c in current:
        if not c.get('isrc') or not c.get('durationInMillis'):
            return dict(ready=False,reason='Incomplete current snapshot')
        if c.get('manual') or c.get('progress') not in ('complete','skipped'):
            if not take(c,True): return dict(ready=False,reason='Review existing duplicate')
    # Never remove an unfinished recording just to rotate the list.
    retired={c['isrc'] for c in current}
    pending=[c for c in pool if c.get('drive_fit') and c.get('playable') and
             c.get('durationInMillis',0)>0 and c.get('isrc') and c['isrc'] not in retired]
    while total<TARGET and pending:
        elapsed=total
        for phase,minutes in PHASES:
            if elapsed<minutes*60000: break
            elapsed-=minutes*60000
        preferred='zh' if languages['zh']<=languages['en'] else 'en'
        def order(c):
            return (exposure[c['isrc']],counts[c['artist']]>=2,
                    phase not in c.get('phases',[]),lang(c)!=preferred,
                    lang(c) not in ('zh','en'),-c.get('preference_points',0))
        best=min(pending,key=order)
        pending.remove(best)
        take(dict(best,phase=phase),False)
    return dict(ready=total>=TARGET,kept=kept,add=fresh,minutes=round(total/60000,1),
                languages=languages,review_only=not fresh)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('current','pool','history'): p.add_argument(key)
    args=p.parse_args()
    def read(path): return json.loads(Path(path).read_text())
    print(json.dumps(plan(read(args.current),read(args.pool),read(args.history)),ensure_ascii=False))
