"""Public league feed and stats. No browser credentials or HAR required at runtime."""
import argparse, json, math, os, tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from zoneinfo import ZoneInfo
import requests
from bs4 import BeautifulSoup

URL='https://amuta-sport.org.il/leagues/basketball-c/'
SEASON='2026-2027'
TZ=ZoneInfo('Asia/Jerusalem')
GAME_COLS=['מחזור','קבוצה מארחת','קבוצה אורחת','תאריך','יום','שעה','מקום','תוצאה 1','תוצאה 2']
TABLE_COLS=['#','קבוצה','מש׳','נצ׳','תיקו','הפ׳','הפ׳ טכני','זכות','חובה','הפרש','נק׳']

class DataError(ValueError): pass

def require(ok, msg):
    if not ok: raise DataError(msg)

def descriptors(html, page_url=URL):
    soup=BeautifulSoup(html,'html.parser')
    result={}
    for i,cols in [(1,GAME_COLS),(2,TABLE_COLS)]:
        desc=soup.find(id=f'table_{i}_desc'); nonce=soup.find(id=f'wdtNonceFrontendServerSide_{i}')
        require(desc and nonce and nonce.get('value'),f'Missing table descriptor or fresh nonce: {i}')
        config=json.loads(desc['value'])['dataTableParams']
        actual=[x['name'] for x in config['columnDefs']]
        require(actual==cols,f'Unexpected table {i} columns: {actual}')
        endpoint=config['ajax']['url']; parsed=urlparse(endpoint); q=parse_qs(parsed.query)
        require(parsed.scheme=='https' and parsed.netloc==urlparse(page_url).netloc and parsed.path=='/wp-admin/admin-ajax.php' and q.get('action')==['get_wdtable'] and q.get('table_id')==[str(i)] and q.get('wdt_var1')==['כדורסל'] and q.get('wdt_var2')==['ג'] and q.get('wdt_var3')==[SEASON],f'Unexpected table {i} feed')
        result[i]=(endpoint,nonce['value'])
    return result

def payload(i,nonce,start,draw):
    d={'draw':str(draw),'start':str(start),'length':'20' if i==1 else '-1','search[value]':'','search[regex]':'false','wdtNonce':nonce}
    if i==1: d.update({'order[0][column]':'0','order[0][dir]':'asc'})
    for k,name in enumerate(GAME_COLS if i==1 else TABLE_COLS):
        for suffix,val in {'data':str(k),'name':name,'searchable':'true','orderable':'true' if i==1 else 'false','search][value':'','search][regex':'false'}.items():
            d[f'columns[{k}][{suffix}]']=val
    return d

def fetch(session=None):
    s=session or requests.Session()
    page=s.get(URL,timeout=30); page.raise_for_status(); configs=descriptors(page.text)
    rows={}
    for i,(endpoint,nonce) in configs.items():
        out=[]; total=None; draw=1
        while True:
            r=s.post(endpoint,data=payload(i,nonce,len(out),draw),headers={'Referer':URL,'X-Requested-With':'XMLHttpRequest','Origin':'https://amuta-sport.org.il','Accept':'application/json, text/javascript, */*; q=0.01'},timeout=30)
            r.raise_for_status(); j=r.json(); n=int(j['recordsFiltered']); batch=j['data']
            require(int(j['draw'])==draw and isinstance(batch,list) and 0<n<=500,'Invalid feed response')
            require(total is None or total==n,'Feed changed during paging')
            total=n; require(batch and len(out)+len(batch)<=total,'Incomplete or oversized feed page')
            out.extend(batch)
            if len(out)==total: break
            draw+=1
        rows[i]=out
    return rows[1],rows[2]

def score(v):
    if v is None or str(v).strip()=='': return None
    n=int(v); require(n>=0,'Negative score'); return n

def normalized(s): return ' '.join(str(s).split())

def build(games, standings, captured_at, source):
    asof=datetime.fromisoformat(captured_at).astimezone(TZ)
    official={}
    for r in standings:
        require(len(r)==11,'Standings column count changed')
        rank,name,*v=r; name=normalized(name)
        require(name not in official and name,'Duplicate/blank team')
        official[name]=dict(zip(['games','wins','draws','losses','technical_losses','points_for','points_against','difference','league_points'],map(int,v)),rank=int(rank))
    require(len(official)>=2 and sorted(t['rank'] for t in official.values())==list(range(1,len(official)+1)),'Invalid ranks')
    stats={n:dict(played=0,wins=0,losses=0,technical_wins=0,technical_losses=0,points_for=0,points_against=0,elo=1500.,form=[],results=[],all_for=0,all_against=0) for n in official}
    matches=[]; keys=set()
    for r in games:
        require(len(r)==9,'Games column count changed')
        rnd,home,away,date,day,time,venue,a,b=r; home,away=normalized(home),normalized(away)
        require(home in official and away in official and home!=away,'Unknown/invalid team')
        rnd=int(rnd); key=(rnd,*sorted((home,away))); require(key not in keys,'Duplicate fixture'); keys.add(key)
        dt=datetime.strptime(f'{date} {time}','%d/%m/%Y %H:%M').replace(tzinfo=TZ)
        a,b=score(a),score(b); require((a is None)==(b is None),'Partial score')
        if a is None: status='pending' if dt>asof else 'overdue'
        elif (a,b) in ((20,0),(0,20)): status='technical'
        else:
            require(a!=b,'Unexpected tie or double technical loss; verify rule before publishing')
            status='played'
        matches.append(dict(id='|'.join(map(str,key)),round=rnd,home=home,away=away,datetime=dt.isoformat(),day=day,venue=venue.strip(),home_score=a,away_score=b,status=status))
    # The official schedule may add a second full round robin for active teams.
    # Require each leg to be complete, and never treat a missing fixture as a bye.
    names=set(official)
    first_rounds=len(names)-1+(len(names)%2)
    def pair(m):
        return tuple(sorted((m['home'],m['away'])))
    def complete_leg(leg,participants,offset):
        expected={tuple(sorted((a,b))) for a in participants for b in participants if a!=b}
        require(len(leg)==len(expected) and {pair(m) for m in leg}==expected,
                f'Incomplete or repeated fixture in leg after round {offset}: got {len(leg)}, expected {len(expected)}')
        limit=len(participants)-1+(len(participants)%2)
        require({m['round'] for m in leg}==set(range(offset+1,offset+limit+1)),
                f'Unexpected rounds in leg after round {offset}')
        for rnd in range(offset+1,offset+limit+1):
            teams_in_round=[n for m in leg if m['round']==rnd for n in (m['home'],m['away'])]
            require(len(teams_in_round)==2*(len(participants)//2) and len(teams_in_round)==len(set(teams_in_round)),
                    f'Invalid fixture assignments in round {rnd}')
    first=[m for m in matches if m['round']<=first_rounds]
    second=[m for m in matches if m['round']>first_rounds]
    print("Feed structure:",json.dumps({"games":len(matches),"teams":len(names),"first_leg":len(first),"second_leg":len(second)},ensure_ascii=False),flush=True)
    complete_leg(first,names,0)
    if second:
        active={n for m in second for n in (m['home'],m['away'])}
        require(len(active)>=2,'Invalid second leg participants')
        for name in names-active:
            excluded=[m for m in first if name in (m['home'],m['away'])]
            require(all(m['status']=='technical' and ((m['home']==name and m['home_score']==0) or (m['away']==name and m['away_score']==0)) for m in excluded),
                    f'Team omitted from second leg without all first-leg technical losses: {name}')
        complete_leg(second,active,first_rounds)
    matches.sort(key=lambda m:(m['datetime'],m['id']))
    for m in matches:
        h,a=m['home'],m['away']; x,y=m['home_score'],m['away_score']; status=m['status']
        if status not in ('played','technical'): continue
        for team,opp,pf,pa in [(h,a,x,y),(a,h,y,x)]:
            s=stats[team]; win=pf>pa; s['all_for']+=pf;s['all_against']+=pa
            if status=='technical': s['technical_wins' if win else 'technical_losses']+=1
            else:
                s['played']+=1;s['wins' if win else 'losses']+=1;s['points_for']+=pf;s['points_against']+=pa;s['form'].append('W' if win else 'L');s['results'].append(dict(game_id=m['id'],opponent=opp,points_for=pf,points_against=pa))
        if status=='played':
            eh=1/(1+10**((stats[a]['elo']-stats[h]['elo'])/400)); delta=32*((1 if x>y else 0)-eh)
            stats[h]['elo']+=delta;stats[a]['elo']-=delta
    for name,s in stats.items():
        n=s['played'];w=s['wins'];l=s['losses'];tw=s['technical_wins'];tl=s['technical_losses'];pf=s['all_for'];pa=s['all_against']
        expected=dict(games=n+tw+tl,wins=w+tw,draws=0,losses=l,technical_losses=tl,points_for=pf,points_against=pa,difference=pf-pa,league_points=2*(w+tw)+l)
        discrepancies={k:(v,official[name][k]) for k,v in expected.items() if v!=official[name][k]}
        require(not discrepancies,f'Standings mismatch {name}: {discrepancies}')
        s.update(win_pct=round(100*w/n,2) if n else None,avg_for=round(s['points_for']/n,2) if n else None,avg_against=round(s['points_against']/n,2) if n else None,avg_difference=round((s['points_for']-s['points_against'])/n,2) if n else None,elo=round(s['elo'],2) if n else None)
        s['last5']=s['form'][-5:]; streak=0
        if s['form']:
            last=s['form'][-1]
            for v in reversed(s['form']):
                if v!=last: break
                streak+=1
            if last=='L':streak=-streak
        s['streak']=streak
        s['next_game']=next((m['id'] for m in matches if name in (m['home'],m['away']) and m['status']=='pending'),None)
        del s['all_for'],s['all_against']
    return dict(season=SEASON,source_url=URL,source=source,captured_at=asof.isoformat(),validation='matched_official_standings',counts=dict(Counter(m['status'] for m in matches)),games=matches,teams=[dict(name=n,official=official[n],professional=stats[n]) for n in sorted(official,key=lambda n:official[n]['rank'])])

def write_atomic(data,path):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.league-',suffix='.json')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f: json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--fixture',type=Path,help='Replay captured public response rows (offline)');p.add_argument('--out',type=Path,default=Path('data/league.json'));a=p.parse_args()
    if a.fixture:
        f=json.loads(a.fixture.read_text(encoding='utf-8')); games,standings,ts=f['games'],f['standings'],f['captured_at']; source='har_snapshot'
    else:
        games,standings=fetch();ts=datetime.now(TZ).isoformat();source='live'
    data=build(games,standings,ts,source);write_atomic(data,a.out);print('Validated:',len(data['games']),'games;',len(data['teams']),'teams;',data['counts'])

if __name__=='__main__':main()
