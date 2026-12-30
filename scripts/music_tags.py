"""Evidence-backed music descriptors. No audio or network access."""
import math
from collections import Counter

FIELDS=('genre','mood','bpm','timbre','scene','language','decade',
        'instruments','vocals','climax_seconds')
def number(x):
    return type(x) in (int,float) and math.isfinite(x)

def describe(row, extra=None, group=None):
    tags={}
    duration=row.get('Total Time',row.get('durationInMillis'))
    def add(key,value,source,confidence=1.,method='metadata'):
        if key not in FIELDS or not isinstance(source,str) or not source.strip(): return
        if not number(confidence) or not 0<confidence<=1: return
        if method not in ('metadata','manual','estimate','category'): return
        if method=='estimate' and key=='vocals': return
        if key=='climax_seconds':
            if not (number(duration) and number(value) and 0<=value<duration/1000): return
        elif key=='bpm':
            if not (number(value) and 0<value<=400): return
        elif key=='decade':
            if type(value)!=int or not 1000<=value<3000: return
            value=value//10*10
        else:
            items=value if isinstance(value,list) else [value]
            value=sorted({x.strip().casefold() for x in items if isinstance(x,str) and x.strip()})
            if not value: return
        tags[key]=dict(value=value,source=source,confidence=confidence,method=method)
    add('genre',row.get('Genre') or row.get('genreNames') or row.get('genre'),'track metadata')
    year=row.get('Year',row.get('year'))
    if not year and isinstance(row.get('releaseDate'),str):
        y=row['releaseDate'][:4]
        if y.isdigit(): year=int(y)
    add('decade',year,'release year')
    add('bpm',row.get('BPM'),'library BPM')
    add('language',group or row.get('language'),'playlist category',method='category')
    for k,v in (extra or {}).items():
        if not isinstance(v,dict) or k in tags and v.get('method')!='manual': continue
        add(k,v.get('value'),v.get('source'),v.get('confidence'),v.get('method'))
    return tags

def features(tags):
    for k,t in tags.items():
        if k=='genre': continue  # Already scored in listening.py
        value=t['value']
        if k=='bpm': value=int(value//10)*10
        if k=='climax_seconds': value=int(value//30)*30
        for val in value if isinstance(value,list) else [value]:
            yield k,str(val),t['confidence']

def learn(profile,tags,weight):
    for k,v,confidence in features(tags):
        profile.setdefault(k,Counter())[v]+=weight*confidence

def match(profile,tags):
    best={}
    for k,v,confidence in features(tags):
        known=profile.get(k,{})
        if known:
            best[k]=max(best.get(k,0),confidence*known.get(v,0)/max(1,max(known.values())))
    return sum(best.values())

def candidate(row,annotations):
    code=row.get('isrc')
    extra=annotations.get('isrc:'+code,{}) if code else {}
    return describe(row,extra)
