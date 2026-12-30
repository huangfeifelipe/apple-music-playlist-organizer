"""Local, verified playlist placements and listening snapshots. No network calls."""
import argparse, collections, datetime as dt, json, os, sqlite3
from pathlib import Path

def connect(path='listening.sqlite3'):
    db=sqlite3.connect(path,timeout=20)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS picks (
      day TEXT, listname TEXT, code TEXT, artist TEXT, title TEXT, lang TEXT,
      genre TEXT, sources TEXT, strategy TEXT, arm TEXT, novel INTEGER,
      PRIMARY KEY(day,listname,code));
    CREATE TABLE IF NOT EXISTS feedback (
      day TEXT,listname TEXT,code TEXT,kind TEXT, PRIMARY KEY(day,listname,code,kind));
    CREATE TABLE IF NOT EXISTS plays (
      day TEXT,pid TEXT,artist TEXT,title TEXT,genre TEXT,lang TEXT,n INTEGER,
      PRIMARY KEY(day,pid));
    """)
    return db

def snapshot(db,lists,day):
    for group,tracks in lists.items():
        for pid,t in tracks.items():
            db.execute('INSERT OR REPLACE INTO plays VALUES (?,?,?,?,?,?,?)',
                       (day,pid,t.get('Artist',''),t.get('Name',''),t.get('Genre',''),
                        group,t.get('Play Count',0)))

def verified(db,day,listname,items,actual):
    from stations import lang
    codes=[c['isrc'] for c in items]
    if not codes or not all(codes) or len(set(codes))!=len(codes) or sorted(codes)!=sorted(actual):
        raise ValueError('Verified recording list must match the additions exactly')
    for c in items:
        sources=sorted(set(c.get('platforms',[])))
        db.execute('INSERT OR IGNORE INTO picks VALUES (?,?,?,?,?,?,?,?,?,?,?)',
          (day,listname,c['isrc'],c['artist'],c['title'],lang(c),c.get('genre',''),
           json.dumps(sources),c.get('strategy',c.get('source','unknown')),
           c.get('arm',''),int(c.get('novel',False))))

def feedback(db,events):
    for e in events:
        if e.get('automatic') or not e.get('isrc') or e['kind'] not in ('like','complete','skip','dislike','play'): continue
        when=e.get('recommendation_day')
        matches=db.execute("""SELECT day,listname FROM picks WHERE code=? AND
          julianday(?)-julianday(day) BETWEEN 0 AND 13
          AND (? IS NULL OR listname=?) AND (? IS NULL OR day=?)""",
          (e['isrc'],e['date'],e.get('playlist'),e.get('playlist'),when,when)).fetchall()
        if len(matches)==1:
            db.execute('INSERT OR IGNORE INTO feedback VALUES (?,?,?,?)',
                       (*matches[0],e['isrc'],e['kind']))

def stats(db,start,end):
    groups=collections.defaultdict(lambda:[0,0,0])
    for sources,strategy,arm,novel,heard,liked in db.execute("""SELECT sources,strategy,arm,novel,
        count(kind),max(CASE WHEN kind='like' THEN 1 ELSE 0 END)
        FROM picks LEFT JOIN feedback USING(day,listname,code)
        WHERE day BETWEEN ? AND ? AND listname IN ('daily','weekly','explore')
        GROUP BY day,listname,code""",(start,end)):
        labels=['strategy/'+strategy]+['platform/'+s for s in json.loads(sources)]
        if arm: labels.append('AB/'+arm)
        if novel: labels.append('novel')
        for key in labels:
            a=groups[key]
            a[0]+=1
            a[1]+=int(heard>0)
            a[2]+=liked
    return {k:dict(shown=n,observed=h,likes=l,rate=round(l/h,4) if h else None)
            for k,(n,h,l) in groups.items()}

def policy(db,today):
    s=stats(db,(today-dt.timedelta(days=27)).isoformat(),today.isoformat())
    novel=s.get('novel',{})
    slots=4
    if novel.get('observed',0)>=10:
        slots=6 if novel['rate']>=.4 else 2 if novel['rate']<.15 else 4
    changes={k:round((v['rate']-.25)*6,2) for k,v in s.items() if v['observed']>=10}
    return dict(slots=slots,bonus=changes,stats=s)

def report(db,year):
    start,end=f'{year}-01-01',f'{year}-12-31'
    period=(start,end)
    span=db.execute('SELECT min(day),max(day),count(distinct day) FROM plays WHERE day BETWEEN ? AND ?',period).fetchone()
    lines=[f'# 我的音乐年报 · {year}', '',f'资料库快照 {span[2]} 天，范围 {span[0]} 至 {span[1]}' if span[2] else '尚无资料库快照',
           '仅统计同一年内同一资料库编号两次快照之间的正增量，按观察月份归档。首次出现不计入播放。']
    blocks={k:collections.Counter() for k in ['歌手','歌曲','曲风','语言分类','月份']}
    for day,artist,title,genre,lang,n in db.execute("""SELECT day,artist,title,genre,lang,
        n-lag(n) OVER (PARTITION BY pid ORDER BY day)
        FROM plays WHERE day BETWEEN ? AND ?""",period):
        if not n or n<=0: continue
        for counter,value in zip(blocks.values(),[artist,artist+' · '+title,genre,lang,day[:7]]):
            counter[value]+=n
    for header,counts in blocks.items():
        lines+=['','## '+header]
        rows=sorted(counts.items()) if header=='月份' else counts.most_common(10)
        lines+=([f'- {k} · {v} 次' for k,v in rows] or ['暂无可核实的播放增量'])
    lines+=['','## 歌单记录']
    rows=db.execute('SELECT listname,count(*) FROM picks WHERE day BETWEEN ? AND ? GROUP BY listname',period)
    lines+=([f'- {k} · 已核验 {n} 次歌曲推荐' for k,n in rows] or ['暂无核验记录'])
    lines+=['','## 已确认反馈']
    outcomes=db.execute('SELECT kind,count(*) FROM feedback WHERE day BETWEEN ? AND ? GROUP BY kind',period)
    labels={'like':'主动收藏','skip':'跳过','complete':'完整播放','dislike':'明确不喜欢','play':'播放'}
    lines+=([f'- {labels.get(k,k)} · {n} 首' for k,n in outcomes] or ['暂无可核实的反馈'])
    lines+=['','## 推荐反馈','收藏率以有反馈的推荐为分母。跨平台曲目分平台展示，不合计。A/B 为观察性试验。']
    for k,v in sorted(stats(db,start,end).items()):
        rate='暂无数据' if v['rate'] is None else format(v['rate'],'.1%')
        lines.append(f"- {k} · 推荐 {v['shown']}，有反馈 {v['observed']}，收藏 {v['likes']}，收藏率 {rate}")
    return '\n'.join(lines)+'\n'

if __name__=='__main__':
    os.umask(0o077)
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['report','log','snapshot','policy'])
    p.add_argument('arg',nargs='?')
    p.add_argument('--picks')
    p.add_argument('--verified')
    args=p.parse_args()
    today=dt.date.today()
    def read(path): return json.loads(Path(path).read_text())
    with connect() as db:
        if args.action=='log':
            if not args.arg: p.error('Specify a playlist key')
            verified(db,today.isoformat(),args.arg,read(args.picks),read(args.verified))
        if args.action=='snapshot':
            from taste import load
            files=['zh.xml','other.xml']
            day=dt.date.fromtimestamp(min(Path(f).stat().st_mtime for f in files))
            snapshot(db,{'中文':load(files[0]),'外语':load(files[1])},day.isoformat())
        if Path('signals.json').exists(): feedback(db,read('signals.json'))
        if args.action=='report':
            year=int(args.arg or today.year)
            Path(f'music-{year}.md').write_text(report(db,year))
        if args.action=='policy':
            print(json.dumps(policy(db,today),ensure_ascii=False))
