"""Private per-account listening memory. Never inspect browser activity."""
import datetime as dt
import json, os, tempfile
from collections import Counter, defaultdict
from pathlib import Path
from music_tags import describe, candidate, learn, match, FIELDS

POINTS = {'like': 50, 'search': 20, 'complete': 30}

def norm(s):
    return ' '.join(s.casefold().split())

def update(tracks, events, previous, now, annotations=None):
    annotations=annotations or {}
    preferences, coverage = {}, Counter(dict.fromkeys(FIELDS,0))
    long, recent, genres, traits = (Counter() for _ in range(4))
    plays = defaultdict(set)

    muted, blocked, cooling, old = set(), set(), set(), []
    asked = {}
    searches = []
    behavior = Counter()
    song_points = defaultdict(Counter)
    dislikes = defaultdict(Counter)
    streak_artist, streak = None, 0
    styles=defaultdict(Counter)
    genre_feedback=Counter()
    streak_penalty=Counter()
    searched=set()
    seen = set()
    for e in sorted(events,key=lambda x:(x['date'],x.get('time',''))):
        age = (now.date()-dt.date.fromisoformat(e['date'])).days
        if age<0 or e.get('automatic'): continue
        if e.get('event_id'):
            if e['event_id'] in seen: continue
            seen.add(e['event_id'])
        a, k = norm(e.get('artist','')), e['kind']
        title = norm(e.get('title',''))
        if k=='asked' and age<30: asked[a]=e['date']
        if k=='dislike' and a:
            if title: blocked.add((a,title))
            else: muted.add(a)
        if k=='undo' and a:
            if title: blocked.discard((a,title))
            else: muted.discard(a)
        if age>=30: continue
        decay=2**(-age/7)
        if k in ('play','complete','break'):
            streak_artist, streak = None, 0
        if k=='skip':
            if not a or not title:
                streak_artist, streak = None, 0
                continue
            if age<14: cooling.add((a,title))
            seconds, duration = e.get('played_seconds'), e.get('duration_seconds')
            if isinstance(seconds,(float,int)) and seconds>=0:
                if seconds<10:
                    song_points[a][title]-=30*decay
                elif isinstance(duration,(float,int)) and 0<duration/2<=seconds<duration:
                    song_points[a][title]-=10*decay
            # Only an observed, uninterrupted playback sequence is reliable.
            if e.get('consecutive') is True and a==streak_artist:
                streak+=1
            else:
                streak_artist, streak = a, 1
            if streak==3:
                behavior[a]-=50*decay
                streak_penalty[a]+=50*decay
                searched.discard(a)
                streak=0
        if k=='unlike' and a and title:
            song_points[a][title]-=40*decay
        if k=='dislike' and a and title:
            song_points[a][title]-=100*decay
            dislikes[a][title]+=100*decay
        if k=='undo' and a and title:
            # Undo only the explicit dislike, not independent skip penalties.
            song_points[a][title]+=dislikes[a].pop(title,0)

        if k=='search':
            searches.append(e)
            if a: searched.add(a)
        if k=='like' and a in searched and streak_penalty[a]:
            behavior[a]+=streak_penalty.pop(a)
        if e.get('genre') and k in ('like','search','complete','skip','unlike'):
            g=norm(e['genre'])
            genre_feedback[g]+=dict(like=5,search=2,complete=3,skip=-1,unlike=-4)[k]*decay
            if a and k in POINTS: styles[a][g]+=POINTS[k]*decay/10
        if k in POINTS and age<30 and a:
            behavior[a]+=POINTS[k]*2**(-age/7)
        if k in ('follow','share') and age<30:
            w = dict(follow=4,share=3)[k]*2**(-age/7)
            if a: recent[a]+=w
            for tag in e.get('traits',[]): traits[norm(tag)]+=w
            if e.get('genre'): genres[norm(e['genre'])]+=w
    for label,group in tracks.items():
        for pid,t in group.items():
            a,title = norm(t.get('Artist','')),norm(t.get('Name',''))
            if not a or not title: continue
            date = t.get('Play Date UTC')
            skip = t.get('Skip Date')
            n = t.get('Play Count',0)
            if t.get('Disliked'): blocked.add((a,title))
            if skip and 0 <= (now-skip).days < 14 and (not date or skip>date):
                cooling.add((a,title))
            if a in muted or (a,title) in blocked: continue
            factor = .25 if (a,title) in cooling else 1
            w = (1+min(n,10)/3)*factor
            tags=describe(t,annotations.get('pid:'+str(pid)),label)
            coverage.update(tags.keys())
            learn(preferences,tags,w)
            long[a]+=w
            for g in tags.get('genre',{}).get('value',[]):
                styles[a][g]+=min(n,10)*factor
            if t.get('Genre'): genres[norm(t['Genre'])]+=w
            if not date: continue
            age = (now-date).days
            if 0<=age<30:
                recent[a]+=factor*2**(-age/7)
                if age<7: plays[a].add(date.date().isoformat())
            if age>=90 and n>=3 and factor==1:
                old.append(dict(artist=t['Artist'],title=t['Name'],language=label,plays=n,days=age))
    for a,days in previous.get('days',{}).items():
        plays[a].update(d for d in days if 0<=(now.date()-dt.date.fromisoformat(d)).days<7)
    prompts = [a for a in recent if len(plays[a])>=3 and a not in asked and a not in muted]
    return dict(styles=dict(styles),genre_feedback=genre_feedback,music_preferences=preferences,coverage=coverage,
                catalog_tags={k:v for k,v in annotations.items() if k.startswith('isrc:')},
                song_points=dict(song_points),behavior=behavior,long=long,recent=recent,genres=genres,traits=traits,searches=searches,
                muted=sorted(muted),blocked=list(map(list,sorted(blocked))),cooling=list(map(list,sorted(cooling))),
                days={a:sorted(d) for a,d in plays.items() if d},
                ask=sorted(prompts,key=recent.get,reverse=True),
                old=sorted(old,key=lambda t:t['plays'],reverse=True))

def evaluate(c,m):
    names = [norm(a) for a in [c['artist']]+c.get('aliases',[])]
    title = norm(c['title'])
    if any(a in m['muted'] or [a,title] in m['blocked'] or [a,title] in m['cooling'] for a in names):
        return None
    def affinity(group,keys):
        table=m[group]
        return max((table.get(k,0) for k in keys),default=0)/(max(table.values(),default=0) or 1)
    base = (35*affinity('long',names)+40*affinity('recent',names)
            +15*affinity('genres',[norm(c['genre'])])
            +10*affinity('traits',[norm(t) for t in c.get('traits',[])]))
    artists = set(names)
    points = sum(m.get('behavior',{}).get(a,0) for a in artists)
    points += sum(m.get('song_points',{}).get(a,{}).get(title,0) for a in artists)
    tags=candidate(c,m.get("catalog_tags",{}))
    styles=tags.get('genre',{}).get('value',[])
    style_points=0
    for a in artists:
        played=m.get('styles',{}).get(a,{})
        if played and styles:
            style_points=max(style_points,12*max(played.get(g,0) for g in styles)/max(1,max(played.values())))
    correction=m.get('genre_feedback',{}).get(norm(c['genre']),0)
    points+=style_points+max(-8,min(8,correction))
    return base + points + match(m.get("music_preferences",{}),candidate(c,m.get("catalog_tags",{})))

def enrich(pool, path, daily=False):
    m=json.loads(Path(path).read_text())
    result=[]
    for c in pool:
        score=evaluate(c,m)
        if score is None: continue
        item=dict(c,preference_points=score,music_tags=candidate(c,m.get("catalog_tags",{})))
        if daily and c.get('revisit'):
            if not c.get('isrc') or not any(norm(t['title'])==norm(c['title']) and
                norm(t['artist']) in [norm(a) for a in [c['artist']]+c.get('aliases',[])] for t in m['old']):
                continue
            item['hot_rank']=0
        result.append(item)
    return result

if __name__=='__main__':
    from taste import load
    path=Path('memory.json')
    events=Path('signals.json')
    annotations=Path('annotations.json')
    data=update({'中文':load('zh.xml'),'外语':load('other.xml')},
                json.loads(events.read_text()) if events.exists() else [],
                json.loads(path.read_text()) if path.exists() else {},dt.datetime.utcnow(),
                json.loads(annotations.read_text()) if annotations.exists() else {})
    with tempfile.NamedTemporaryFile('w',dir='.',delete=False) as f:
        json.dump(data,f,ensure_ascii=False)
    os.replace(f.name,path)
    print({k:len(data[k]) for k in ('long','recent','old','ask','searches','cooling')})
