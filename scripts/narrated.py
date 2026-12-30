"""The narrated method: one storyteller, one picture per shot, every picture brought to life by Kling 4.5.
Called through studio.py. In episode.json: "method": "narrated", and every shot has its own "id".
  board  -> board/<id>.png      the pictures you approve ARE the first frames of the video
  say    -> v/<id>.wav          each speaker is recorded in one performance, then cut into lines
  music  -> m/<cue>.mp3, m/fx_<id>.mp3
  still  -> animatic.mp4        a moving storyboard with the real sound. Fix the story here
  clips  -> clips/<id>.mp4      fal, a Kling account, or a plan for the Higgsfield connector
  cut    -> out.mp4             1080x1920, both subtitles, music, sound"""
import difflib,hashlib,json,math,mimetypes,os,re,shutil,subprocess,sys,time,urllib.request
from concurrent.futures import ThreadPoolExecutor as Pool
from pathlib import Path
import studio as S
sys.stdout.reconfigure(encoding='utf-8',line_buffering=True)
LEAD=.35; TAIL=.3
MOTION="Theatrical 2D anime, cel shaded, hand-drawn key animation with snappy timing and held poses. Keep the exact drawing style, line, characters and colours of the first frame. One shot, no cuts. The action starts immediately. "
QUIET=" No music, no voices, no speech, no text."
FAL='kling/v4.5-preview/'
PRICE={'480p':.066,'1080p':.246}          # fal, USD a second, December 2026
KLING_CREDITS=15                          # a Kling account, credits a second at 1080p, December 2026
HIGGS_CREDITS=2.5                         # Higgsfield, credits a second at 1080p, December 2026

def ids(E,only=''):
    w=[x for x in only.split(',') if x]; o=[s for s in E['shots'] if not w or s['id'] in w]
    miss=set(w)-{s['id'] for s in o}
    if miss: sys.exit(f'no shot with id {", ".join(sorted(miss))}. Ids: '+' '.join(s['id'] for s in E['shots']))
    return o
def validate(E):
    seen=set()
    for i,s in enumerate(E['shots'],1):
        s.setdefault('id',f'{i:02d}')
        if not re.fullmatch(r'[A-Za-z0-9_-]+',s['id']) or s['id'] in seen: sys.exit(f'shot {i}: every shot needs its own simple id')
        seen.add(s['id'])
        if s.get('cue') and s['cue'] not in E.get('cues',{}): sys.exit(f'shot {s["id"]}: cue "{s["cue"]}" is not described in "cues"')
def episode(d):
    P,C,E=S.episode(d); validate(E); return P,C,E
def timeline(d,E,quiet=True):
    """[shot, start, length, line start, line end]. A shot grows when its line needs more room."""
    t=0;o=[];n=len(E['shots'])
    for i,s in enumerate(E['shots'],1):
        L=float(s['s']); a=b=None; v=d/f'v/{s["id"]}.wav'
        if s.get('ja') and v.exists():
            w=s.get('wait',LEAD); need=round(w+float(S.probe(v))+(1.2 if i==n else TAIL),2)
            if need>L:
                if not quiet: print(f'shot {s["id"]}: {L:g}s is too short for its line, it becomes {need:g}s')
                L=need
            a=round(t+w,2); b=round(t+need-(1.2 if i==n else TAIL),2)
        o.append((s,round(t,3),L,a,b)); t=round(t+L,3)
    return o,t

def board(d,only='',*opt):
    P,C,E=episode(d); sh=S.sheets_of(P,C,E); (d/'board').mkdir(exist_ok=True)
    q=opt[opt.index('--quality')+1] if '--quality' in opt else 'high'
    pics={x['id']:d/x['file'] for x in E.get('images',[]) if (d/x['file']).exists()}
    def go(s):
        act=s['act']; low=act.lower(); refs=[];names=[]
        for w,f,p in sh:                       # only the characters who are in this shot
            if w in s.get('cast',[]) or ('cast' not in s and C[w]['name'].lower() in low):
                refs.append(str(p)); names.append(f'Reference {len(refs)} is {C[w]["name"]}.')
        for k,p in pics.items():
            if '{'+k+'}' in act: refs.append(str(p)); act=act.replace('{'+k+'}',f'reference {len(refs)}')
        act=re.sub(r'\{(\w+)\}',r'the \1',act); o=d/f'board/{s["id"]}.png'
        if o.exists(): shutil.copy(o,d/f'board/{s["id"]}_before.png')
        S.image(o,f"{S.STYLE}. One vertical 9:16 key frame of an anime film: {act} {' '.join(names)} Keep every face, hair, fur and outfit exactly as in its reference; draw each character once. People have exactly two arms and two hands. Big clear shapes, two or three main colours, the lower fifth kept simple for subtitles. No brand logos on clothes, shoes or objects. No text, no letters, no panel borders.",refs,'1152x2048',q)
        return s['id']+' drawn'
    J=ids(E,only)
    if not only: J=[s for s in J if not (d/f'board/{s["id"]}.png').exists()] or sys.exit('every shot has a picture. Name the ids to redraw: board <reel> 03,07')
    print(f'{len(J)} pictures ...',flush=True)
    with Pool(4) as p:
        for r in p.map(go,J): print(r,flush=True)

CUT='silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse'
def say(d,only='',*opt):
    P,C,E=episode(d); (d/'v').mkdir(exist_ok=True); L=[s for s in ids(E,only) if s.get('ja')]
    groups={}
    for s in L:
        if s.get('who') not in C: sys.exit(f'shot {s["id"]}: "who" must be one of the keys in cast.json')
        if s.get('file'): S.ff('-i',d/s['file'],'-af',CUT+',loudnorm=I=-16:TP=-1.5','-ar','48000','-ac','1',d/f'v/{s["id"]}.wav')
        else: groups.setdefault(s['who'],[]).append(s)
    def go(it):
        who,ls=it; txt='';mark=[]
        for s in ls:
            txt+=(s.get('tag') or E.get('direction',''))+' '; a=len(txt); txt+=s['ja'].strip(); mark.append((s,a,len(txt))); txt+=' [pause] '
        r=(S.eleven(f"text-to-speech/{C[who]['voice']}?output_format=mp3_44100_128",{'text':txt.strip(),'model_id':os.environ.get('STUDIO_TTS_MODEL','eleven_v4'),'language_code':'ja','voice_settings':{'stability':.4,'similarity_boost':.8}}))
        f=d/f'v/take_{who}.mp3'; f.write_bytes(r)
        # the reported timings drift, so the cuts are made in the real pauses: the longest silences are the ones between lines
        log=subprocess.run(['ffmpeg','-hide_banner','-i',str(f),'-af','silencedetect=n=-40dB:d=0.18','-f','null','-'],capture_output=True,text=True,errors='replace').stderr
        z=[(float(m[1]),float(m[2])) for m in re.finditer(r'silence_start: ([\d.]+)[\s\S]*?silence_end: ([\d.]+)',log)]; end=float(S.probe(f)); n=len(mark)
        z=[(a,b) for a,b in z if a>.3 and b<end-.15]; gap=sorted(sorted(z,key=lambda q:q[0]-q[1])[:n-1])
        if len(gap)<n-1: sys.exit(f'{who}: too few pauses in the take. Record the lines one by one: say <reel> <id>')
        edge=[0]+[(a+b)/2 for a,b in gap]+[end]
        for k,(s,_,_) in enumerate(mark):
            x,y=edge[k],edge[k+1]
            S.ff('-ss',f'{x:.3f}','-to',f'{y:.3f}','-i',f,'-af',CUT+f",atempo={s.get('tempo',1)},loudnorm=I=-16:TP=-1.5",'-ar','48000','-ac','1',d/f'v/{s["id"]}.wav')
    with Pool(2) as p: list(p.map(go,groups.items()))
    for s in L:
        v=d/'v'/(s['id']+'.wav'); print(f'{s["id"]} {float(S.probe(v)):.2f}s | {s["ja"]}',flush=True)
    # the shared voice check: every line heard back (written / heard / fix); a failing line is recorded again on its own
    if '--no-check' not in opt: S.voice_check(d,[(s['id'],s['ja']) for s in L])
    _,t=timeline(d,E,False); print(f'the reel is now {t:g} s')

def runs(T):
    """neighbouring shots with the same cue share one piece of music"""
    o=[]
    for s,t,L,*_ in T:
        c=s.get('cue')
        if c and o and o[-1][0]==c and abs(o[-1][2]-t)<.01: o[-1][2]=round(t+L,3)
        elif c: o.append([c,t,round(t+L,3)])
    return o
def music(d,only=''):
    P,C,E=episode(d); (d/'m').mkdir(exist_ok=True); T,_=timeline(d,E); J=[]
    for c in dict.fromkeys(r[0] for r in runs(T)):
        n=max(b-a for k,a,b in runs(T) if k==c); J.append((d/f'm/{c}.mp3','music?output_format=mp3_44100_128',{'prompt':E['cues'][c]+' Instrumental, no vocals.','music_length_ms':int(max(6,n+1.5)*1000)}))
    for s,*_ in T:
        if s.get('fx'): J.append((d/f'm/fx_{s["id"]}.mp3','sound-generation?output_format=mp3_44100_128',{'text':s['fx']['prompt'],'duration_seconds':s['fx'].get('s',2),'prompt_influence':.5}))
    if only: J=[j for j in J if j[0].stem in only.split(',')]
    def go(j):
        o,u,b=j
        if o.exists() and not only: return o.name+' kept'
        o.write_bytes(S.eleven(u,b)); return o.name
    with Pool(2) as p:
        for r in p.map(go,J): print(r,flush=True)

def cut(d,*opt):
    still='--still' in opt; P,C,E=episode(d); T,tot=timeline(d,E,False); W=d/'tmp'; W.mkdir(exist_ok=True); F=E.get('finish',{}); ls=[]
    if not still:
        miss=[s['id'] for s,*_ in T if not (d/f'clips/{s["id"]}.mp4').exists()]
        if miss: print('no clip yet, a slow zoom on the picture instead:',' '.join(miss))
    def part(a):
        n,(s,t,L,*_)=a; k=s['id']; o=W/f'{n:02d}.mp4'; m=d/f'clips/{k}.mp4'; fr=round((t+L)*24)-round(t*24); enc=['-an','-frames:v',fr,'-c:v','libx264','-crf',15,'-preset','fast','-pix_fmt','yuv420p',o]
        if m.exists() and not still: S.ff('-ss',s.get('in',0),'-i',m,'-vf',f"setpts=(PTS-STARTPTS)/{s.get('speed',1)},fps=24,tpad=stop_mode=clone:stop_duration=6,scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1",*enc)
        else:
            p=d/f'board/{k}.png'
            if not p.exists(): sys.exit(f'no picture for shot {k}: run board first')
            S.ff('-i',p,'-vf',f"scale=1620:2880:force_original_aspect_ratio=increase,crop=1620:2880,zoompan=z='1+0.10*on/{fr}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={fr}:s=1080x1920:fps=24,setsar=1",*enc)
        return f"file '{n:02d}.mp4'"
    with Pool(3) as p: ls=list(p.map(part,enumerate(T)))
    (W/'l.txt').write_text('\n'.join(ls)); S.ff('-f','concat','-safe',0,'-i',W/'l.txt','-c','copy',W/'v.mp4')
    # subtitles
    tt=lambda s:f"0:{int(s//60):02d}:{s%60:05.2f}"; o=S.HEADER; times={}
    line=lambda a,b,st,al,y,x,f=80:f"Dialogue: 0,{tt(a)},{tt(b)},{st},,0,0,0,,{{\\an{al}\\pos(540,{y})\\fad({f},{f})}}{x}\n"
    lang=C.get('sub_lang','en')
    for s,t,L,a,b in T:
        if a is not None:
            y=F.get('sub_y',{}).get(s['id'],1500); a2,b2=max(t,a-.05),min(t+L,max(b+.35,a+1.2)); times[s['id']]=[round(a2,2),round(b2,2)]
            ja=re.sub(r'[。.]\s*','　',s['ja'].strip().rstrip('。.…')).replace('…','、').replace('、\\N','\\N')
            o+=line(a2,b2,'JA',2,y-20,ja); x=S.subline(s,lang)
            if x: o+=line(a2,b2,'SUB',8,y,S.sub_text(x))
        if s.get('card'):
            c=s['card']; y=c.get('y',360); e=min(t+L,t+c.get('s',2.4)); o+=line(t+.05,e,'JA',2,y-20,c['ja'],150)+line(t+.05,e,'SUB',8,y,S.sub_text(S.subline(c,lang)),150)
    (d/'subs.ass').write_text(o,encoding='utf-8'); S.save(d/'times.json',times); S.save(d/'cues.json',{'total':tot})
    # sound
    inp=[];g=[];bed=[];vo=[]; st='aresample=48000,aformat=channel_layouts=stereo'
    def add(f,flt,at,to,*pre): i=inp.count('-i'); inp.extend([*pre,'-i',f]); g.append(f"[{i}]{flt},adelay={int(at*1000)}:all=1,apad=whole_dur={tot}[a{i}]"); to.append(f'[a{i}]')
    vol=F.get('music',{})
    for c,a,b in runs(T):
        f=d/f'm/{c}.mp3'
        if f.exists(): L=b-a; add(f,f"{st},atrim=0:{L},afade=t=in:d=0.03,afade=t=out:st={max(0,L-.25)}:d=0.25,volume={vol.get(c,.45)}",a,bed)
        else: print(f'no music for "{c}" yet')
    for s,t,L,a,b in T:
        f=d/f'm/fx_{s["id"]}.mp3'
        if s.get('fx') and f.exists(): add(f,f"{st},volume={s['fx'].get('vol',.8)}",t+s['fx'].get('at',0),bed)
        m=d/f'clips/{s["id"]}.mp4'
        if not still and m.exists() and s.get('sound',.45) and S.probe(m,'stream=index','-select_streams','a'): add(m,f"{st},atempo={s.get('speed',1)},atrim=0:{L},afade=t=in:d=0.03,afade=t=out:st={max(0,L-.12)}:d=0.12,volume={s.get('sound',.45)}",t,bed,'-ss',s.get('in',0),'-t',L*s.get('speed',1))
        if a is not None: add(d/f'v/{s["id"]}.wav',f"aresample=48000,aformat=channel_layouts=stereo,volume={s.get('vol',1)}",a,vo)
    for l,n in ((bed,'bed'),(vo,'vox')):
        if not l: g.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{tot}[{n}]")
        else: g.append(''.join(l)+f"amix={len(l)}:normalize=0:duration=first,atrim=0:{tot}[{n}]")
    g.append("[vox]asplit=2[vx][key];[bed][key]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=300[bd];[bd][vx]amix=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[o]")
    S.ff(*inp,'-filter_complex',';'.join(g),'-map','[o]','-t',tot,W/'mix.wav')
    shutil.copytree(S.R/'assets/fonts',d/'fonts',dirs_exist_ok=True); out='animatic.mp4' if still else 'out.mp4'
    logo=C.get('logo') and (P/C['logo']); li=['-i',str(logo)] if logo and logo.exists() else []
    lg='[2]scale=190:-1,format=rgba,colorchannelmixer=aa=0.85[l];[0][l]overlay=W-w-50:110[v0];' if li else '[0]null[v0];'
    subprocess.run([str(x) for x in ['ffmpeg','-v','error','-y','-i','tmp/v.mp4','-i','tmp/mix.wav',*li,'-filter_complex',lg+f'[v0]subtitles=subs.ass:fontsdir=fonts,fade=t=out:st={tot-.5}:d=0.5[v]','-map','[v]','-map','1:a','-t',tot,'-r',24,'-c:v','libx264','-crf',18,'-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',out]],cwd=d,check=True)
    shutil.rmtree(W); print(d/out,f'{tot:g} s')

# ---------- Kling 4.5 ----------
def fal(u,b=None): return json.loads(S.http(u,b,{'Authorization':'Key '+S.key('FAL_KEY'),'Content-Type':'application/json'},120))
def upload(f):
    ct=mimetypes.guess_type(str(f))[0] or 'image/png'; u=fal('https://rest.alpha.fal.ai/storage/upload/initiate?storage_type=fal-cdn-v3',{'content_type':ct,'file_name':Path(f).name})
    S.http(u['upload_url'],Path(f).read_bytes(),{'Content-Type':ct},180,'PUT'); return u['file_url']
def kling(*a):
    exe=shutil.which('kling') or sys.exit('the Kling CLI is not installed. See references/video-engines.md')
    r=subprocess.run([exe,a[0],'--skill-name','kling-cli','--skill-version','0.1.2',*map(str,a[1:])],capture_output=True)
    try: j=json.loads(r.stdout)
    except ValueError: return {'ok':False,'body':(r.stdout[-300:]+r.stderr[-300:]).decode('utf-8','replace')}
    return j
def clips(d,*opt):
    P,C,E=episode(d); T,tot=timeline(d,E); opt=list(opt); only=''
    if opt and not opt[0].startswith('--'): only=opt.pop(0)
    eng=opt[opt.index('--engine')+1] if '--engine' in opt else C.get('engine','fal'); draft='--draft' in opt; go_='--go' in opt; again='--again' in opt
    if go_: S.voice_gate(d,opt)   # nothing is paid for pictures that move to unchecked voices
    if eng not in ('fal','kling','higgsfield'): sys.exit('engine is fal, kling or higgsfield')
    if draft and eng=='kling': sys.exit('drafts work on fal and Higgsfield')
    want={s['id'] for s in ids(E,only)}; (d/'clips').mkdir(exist_ok=True); J=[]; rec=lambda k:d/f'clips/{k}.json'; R={s['id']:S.load(rec(s['id'])) for s in E['shots'] if rec(s['id']).exists()}
    for s,t,L,a,b in T:
        if s['id'] not in want: continue
        k=s['id']; pic=d/f'board/{k}.png'
        if not pic.exists(): sys.exit(f'no picture for shot {k}: run board first')
        if not s.get('motion'): sys.exit(f'shot {k} has no "motion": what moves, how the camera moves, and the sound')
        sec=max(3,math.ceil(s.get('in',0)+L*s.get('speed',1)+.1)); pr=MOTION+s['motion']+QUIET
        h=hashlib.sha1(pic.read_bytes()+pr.encode()).hexdigest()[:12]; old=R.get(k,{}); same=old.get('hash')==h and old.get('seconds',0)>=sec and not again
        if same and old.get('done') and (draft or old['res']=='1080p'): print(k,'ready, unchanged'); continue
        J.append({'id':k,'picture':str(pic),'prompt':pr,'seconds':sec,'hash':h,'end':str(d/s['end']) if s.get('end') else None,'draft_id':old.get('draft_id') if same and not draft and old.get('res')=='480p' and old.get('done') else None})
    if not J: print('nothing to animate'); return
    res='480p' if draft else '1080p'
    paid=lambda j:(o:=R.get(j['id'],{})).get('hash')==j['hash'] and o.get('seconds',0)>=j['seconds'] and o.get('res')==res and not o.get('done') and bool(o.get('wait'))
    sent=[j['id'] for j in J if paid(j)]; n=sum(j['seconds'] for j in J if not paid(j))
    if sent: print('already sent and paid, only waiting for:',' '.join(sent))
    cost={'fal':f'about ${n*PRICE[res]:.2f}','kling':f'about {n*KLING_CREDITS} Kling credits','higgsfield':f'about {n*HIGGS_CREDITS:g} Higgsfield credits at 1080p (ask the connector for the exact quote)'}[eng]
    print(f'{len(J)-len(sent)} clips to send, {n} seconds, {res}, {eng}: {cost}')
    if eng=='higgsfield':
        S.save(d/'clips/higgsfield.json',[{k:v for k,v in j.items() if k in('id','picture','end','prompt','seconds')} for j in J]); print(d/'clips/higgsfield.json','- follow references/video-engines.md; save each result as clips/<id>.mp4'); return
    if not go_: print('Nothing was sent. Tell the member the price, and add --go after their yes.'); return
    if eng=='kling' and shutil.which('kling') is None: kling('')
    def keep(k,**x): R[k]=R.get(k,{})|x; S.save(rec(k),R[k])   # one record per shot: two runs never overwrite each other
    def one(j):
        k=j['id']; o=d/f'clips/{k}.mp4'; old=R.get(k,{})
        try:
            if not(old.get('hash')==j['hash'] and old.get('seconds',0)>=j['seconds'] and old.get('res')==res and not old.get('done') and old.get('wait')):   # else: go on waiting for a clip already paid for
                if eng=='fal':
                    if j['draft_id']: q=fal('https://queue.fal.run/'+FAL+'draft-to-video',{'draft_id':j['draft_id']})
                    else:
                        b={'prompt':j['prompt'],'start_image_url':upload(j['picture']),'duration':j['seconds'],'resolution':res}
                        if j['end']: b['end_image_url']=upload(j['end'])
                        q=fal('https://queue.fal.run/'+FAL+'image-to-video',b)
                    w=[q['status_url'],q['response_url']]
                else:
                    a=['image_to_video','--model','kling-video-v4_5_preview','--image',j['picture'],'--duration',j['seconds'],'--resolution','1080p','--aspect_ratio','9:16','--prompt',j['prompt']]
                    if j['end']: a+=['--tailImage',j['end']]
                    for x in range(6):
                        r=kling(*a); b=r.get('body')
                        if r.get('ok') and isinstance(b,dict) and b.get('generationId'): break
                        if 'many' not in str(b).lower() or x==5: return f'{k} NOT SENT: {str(b)[:250]}'
                        time.sleep(40)
                    w=[b['generationId']]
                keep(k,engine=eng,hash=j['hash'],seconds=j['seconds'],res=res,wait=w,done=False,draft_id=None)
            w=R[k]['wait']; t=time.time(); did=None
            while True:
                if time.time()-t>3000: return f'{k} still waiting: run the same command again, it is not charged twice'
                time.sleep(8)
                if eng=='fal':
                    if fal(w[0])['status']!='COMPLETED': continue
                    r=fal(w[1]); u=r['video']['url']; did=r.get('draft_id')
                else:
                    r=kling('query_tasks',w[0]).get('body')
                    if not isinstance(r,dict): continue
                    x=(r.get('generations') or [r])[0]; x=x.get('result',x); y=(x.get('works') or [{}])[0]; u=y.get('urlWithoutWatermark') or y.get('url')
                    if str(x.get('status','')).upper() in('FAILED','CANCELLED'): keep(k,wait=None); return f'{k} FAILED: {y.get("message","")}'
                    if not u: continue
                tmp=o.with_suffix('.part'); urllib.request.urlretrieve(u,tmp); os.replace(tmp,o); keep(k,done=True,draft_id=did); return k+' done'
        except SystemExit as e: 
            if R.get(k,{}).get('hash')==j['hash']: keep(k,wait=None)
            return f'{k} FAILED: {e}'
    with Pool(3 if eng=='kling' else 6) as p:
        for r in p.map(one,J): print(r,flush=True)
