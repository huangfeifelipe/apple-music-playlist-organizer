"""Small, local ranking adjustments. No fabricated feedback."""
from collections import Counter

def rerank(rows,artists,genres,policy,today):
    ranked=[]
    for row in rows:
        c=row.copy()
        known=any(artists.get(a.casefold()) for a in [c['artist']]+c.get('aliases',[]))
        c['novel']=not known
        close=any(artists.get(a.casefold()) for a in c.get('similar',[]))
        c['strategy']='similar_artist' if close else 'similar_genre' if genres.get(c['genre']) else 'explore'
        changes=policy.get('bonus',{})
        src=[changes.get('platform/'+k,0) for k in set(c.get('platforms',[]))]
        c['score']+=changes.get('strategy/'+c['strategy'],0)+sum(src)/max(1,len(src))
        ranked.append(c)
    ranked.sort(key=lambda c:c['score'],reverse=True)
    order=['similar_artist','similar_genre']
    if today.toordinal()%2: order.reverse()
    ab=[]
    for strategy in order:
        c=next((r for r in ranked if r['strategy']==strategy),None)
        if c: ab.append(c)
    if len(ab)==2:
        for c in ab:
            c['arm']='A' if c['strategy']=='similar_artist' else 'B'
            ranked.remove(c)
    else: ab=[]
    need=max(0,policy.get('slots',4)-sum(c['novel'] for c in ab))
    reserve=[r for r in ranked if r['novel']][:need]
    priority=ab+reserve
    counts=Counter(c['genre'] for c in priority)
    rest=[]
    for c in ranked:
        if c in reserve: continue
        if counts[c['genre']]>=6: rest.append(c)
        else:
            priority.append(c)
            counts[c['genre']]+=1
    return priority+rest
