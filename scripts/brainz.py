"""Optional lookup for individual public catalog recordings, never user history."""
import argparse, json, re, subprocess, uuid
from music_tags import number

AGENT='AppleMusicPlaylistOrganizer/1.6 (https://github.com/huangfeifelipe/apple-music-playlist-organizer)'

def fetch(url):
    raw=subprocess.check_output(['curl','-fsS','--max-time','12','-A',AGENT,url])
    return json.loads(raw)

def lookup(code,ms,get=fetch):
    if not re.fullmatch('[A-Z]{2}[A-Z0-9]{3}[0-9]{7}',code) or not number(ms) or ms<=0:
        raise ValueError('Expected ISRC and duration in milliseconds')
    result=get('https://musicbrainz.org/ws/2/isrc/'+code+'?inc=artist-credits&fmt=json')
    if result.get('isrc')!=code: return {}
    rows=[r for r in result['recordings'] if not r.get('video') and
          number(r.get('length')) and abs(r['length']-ms)<=2000]
    if len(rows)!=1: return {}
    root='https://acousticbrainz.org/api/v1/'+str(uuid.UUID(rows[0]['id']))+'/'
    tags={}
    for level in ('low-level','high-level'):
        url=root+level
        try:
            data=get(url)
            seconds=data['metadata']['audio_properties']['length']
            if not number(seconds) or abs(seconds*1000-ms)>2000: continue
            if level=='low-level':
                bpm=data['rhythm']['bpm']
                if number(bpm) and 0<bpm<=400:
                    tags['bpm']=dict(value=round(bpm,2),source=url,method='estimate',confidence=.7)
            else:
                moods={}
                for label in ('happy','sad','aggressive','relaxed','party'):
                    info=data['highlevel'].get('mood_'+label,{})
                    prob=info.get('probability')
                    if info.get('value')==label and number(prob) and .8<=prob<=1:
                        moods[label]=prob
                if moods:
                    tags['mood']=dict(value=sorted(moods),source=url,method='estimate',confidence=min(moods.values()))
        except (subprocess.CalledProcessError,ValueError,KeyError,TypeError,AttributeError):
            continue
    return tags

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('isrc')
    parser.add_argument('duration_ms',type=int)
    args=parser.parse_args()
    try:
        tags=lookup(args.isrc,args.duration_ms)
    except (subprocess.CalledProcessError,ValueError,KeyError,TypeError,AttributeError):
        parser.exit(1,'Lookup unavailable or invalid. Keep existing labels.\n')
    print(json.dumps({'isrc:'+args.isrc:tags} if tags else {},indent=2))
