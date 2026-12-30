"""Anime reel studio. Every command takes a folder; the project folder holds cast/, each reel is a folder under reels/.
  start                          first run: what is ready, what is missing, and what already works without keys
  demo                           opens the studio page with a finished sample story. No keys needed
  library                        the ready-made characters
  pick    <project> <id> [as]    adds a ready-made character to the project (sheet and voice included)
  page    <project or reel>      the studio page: pick characters, edit and approve the storyboard. Saves by itself
          [--file out.html]      the same page as one file, for a claude.ai artifact or to send
  apply   <project or reel> [picks.json]   takes over what was chosen on the page and lists what is left for you
  doctor                         which keys and tools are ready
  init    <project>              cast/cast.json to fill in, cast/photos/ for real photos
  voices  <project>              lists the voices on your ElevenLabs account (premade ones work for everyone)
  sheet   <project> <who> <outfit> "<clothes>"     anime character sheet -> cast/sheets/<who>_<outfit>.png
  img     <out.png> "<prompt>" [--ref file]... [--size 1152x2048] [--quality high|medium]   one picture with GPT Image
  new     <reel> "Title" [--talking]   reel folder + starter episode.json (narrated, or the talking method)
  board   <reel> [3,7]           storyboard: one picture per shot -> board/NN.png and board.html (about $0.06 a shot)
  say     <reel> [1,8]           Japanese lines -> v/NN.wav, each heard back by the shared voice check (a failing line is redone)

 narrated method (Kling 4.5): board, say, music, then
  still   <reel>                 animatic.mp4: the moving storyboard with the real sound
  clips   <reel> [03,07] [--draft] [--engine fal|kling|higgsfield] [--go]   prints the price; animates only with --go
  cut     <reel>                 out.mp4 (1080x1920)
 talking method (Happy Wan):
  build   <reel>                 prompt.txt, voice.wav, job.json, cues.json (free)
  render  <reel> [--dry-run]     the take with Happy Wan on fal (480p, about $1.13 for 45 s while fal's 50% offer lasts)
  music   <reel>                 battle + divine music
  sound   <reel>                 splits the take into voice and background, finds when each line is really spoken
  finish  <reel>                 mix, two-language subtitles, optional logo -> out.mp4 (1080x1920)

 both methods:
  check   <reel>                 transcript, loudness, frame sheets
  view    <reel>                 two blind viewers (Gemini) watch it and score it
  splice  <reel> <frame> <take.mp4> <newdir>   keep the take up to that frame, continue with another take
"""
import base64,difflib,json,math,mimetypes,os,re,shutil,subprocess,sys,time,urllib.error,urllib.request,uuid
from concurrent.futures import ThreadPoolExecutor as Pool
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
R=Path(__file__).resolve().parent.parent
load=lambda p:json.load(open(p,encoding='utf-8'))
def save(p,o): json.dump(o,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
def ff(*a): subprocess.run(['ffmpeg','-v','error','-y',*map(str,a)],check=True)
def probe(p,w='format=duration',*x): return subprocess.run(['ffprobe','-v','error',*x,'-show_entries',w,'-of','csv=p=0',str(p)],capture_output=True,text=True).stdout.strip().strip(',')
def key(k):
    v=os.environ.get(k)
    if not v: sys.exit(f'{k} is not set. Run "studio.py doctor" to see what is missing.')
    return v
take=lambda d:d/'take.mp4'
RTL=re.compile('[\u0590-\u08ff\ufb1d-\ufdff\ufe70-\ufeff]')

# ---------- project and cast ----------
def project(d):
    for p in [d,*d.parents]:
        if (p/'cast/cast.json').exists(): return p
    sys.exit(f'No cast/cast.json above {d}. Start with: studio.py init <project folder>')
def cast(d):
    P=project(d); C=load(P/'cast/cast.json'); return P,C
def episode(d):
    P,C=cast(d); E=load(d/'episode.json')
    for k,x in E.get('extra',{}).items(): C[k]=x|{'voice':C.get(x.get('voice'),x).get('voice',x.get('voice'))}
    return P,C,E
def subline(s,lang='en'):
    x=s.get('sub',s.get('he',''))
    return x if isinstance(x,str) else x.get(lang) or x.get('en') or next(iter(x.values()),'')

# ---------- outside services ----------
def http(url,body=None,head=None,t=300,method=None):
    data=json.dumps(body).encode() if isinstance(body,(dict,list)) else body
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(url,data,head or {},method=method),timeout=t).read()
        except urllib.error.HTTPError as e:
            msg=e.read()[:500].decode('utf-8','replace')
            if e.code not in (429,500,502,503,504) or k==5: sys.exit(f'{url.split("/")[2]} answered {e.code}: {msg}')
            time.sleep(6+6*k)
def eleven(path,body):
    return http('https://api.elevenlabs.io/v1/'+path,body,{'xi-api-key':key('ELEVEN_API_KEY'),'Content-Type':'application/json'})
def multipart(fields,files):
    b='----studio'+uuid.uuid4().hex; o=b''
    for k,v in fields: o+=f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for k,p in files:
        p=Path(p); o+=f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{p.name}"\r\nContent-Type: {mimetypes.guess_type(p.name)[0] or "application/octet-stream"}\r\n\r\n'.encode()+p.read_bytes()+b'\r\n'
    return o+f'--{b}--\r\n'.encode(),'multipart/form-data; boundary='+b
def stt(f,*extra):
    body,ct=multipart([('model_id','scribe_v2'),('language_code','ja'),*extra],[('file',f)])
    return json.loads(http('https://api.elevenlabs.io/v1/speech-to-text',body,{'xi-api-key':key('ELEVEN_API_KEY'),'Content-Type':ct},t=200))
IMG_MODEL=os.environ.get('STUDIO_IMAGE_MODEL','gpt-image-2.5-sunburst')
def image(out,prompt,refs=(),size='1152x2048',quality='high'):
    """GPT Image: new picture, or from reference pictures (edit mode)."""
    out=Path(out); out.parent.mkdir(parents=True,exist_ok=True); H={'Authorization':'Bearer '+key('OPENAI_API_KEY')}
    if refs:
        body,ct=multipart([('model',IMG_MODEL),('prompt',prompt),('size',size),('quality',quality)],[('image[]',r) for r in refs])
        r=http('https://api.openai.com/v1/images/edits',body,H|{'Content-Type':ct},t=600)
    else: r=http('https://api.openai.com/v1/images/generations',{'model':IMG_MODEL,'prompt':prompt,'size':size,'quality':quality},H|{'Content-Type':'application/json'},t=600)
    out.write_bytes(base64.b64decode(json.loads(r)['data'][0]['b64_json'])); return out

# ---------- setup ----------
def doctor():
    ok=lambda b:'ok     ' if b else 'MISSING'
    for k,w in [('FAL_KEY','video on fal (or a Kling account, or Higgsfield: references/video-engines.md)'),('OPENAI_API_KEY','character sheets, storyboard, scene pictures (GPT Image)'),('ELEVEN_API_KEY','Japanese voices, music, transcripts (ElevenLabs; music needs a paid plan)'),('GEMINI_API_KEY','blind viewers (optional)')]:
        print(ok(os.environ.get(k)),k,'-',w)
    for t in ('ffmpeg','ffprobe'): print(ok(shutil.which(t)),t)

STARTER_CAST={"sub_lang":"en","logo":"","engine":"fal",
 "narrator":{"name":"The unseen narrator","kind":"voice","voice":"nPczCjzI2devNBz1zQrb"}}
def init(d):
    (d/'cast/photos').mkdir(parents=True,exist_ok=True); (d/'cast/sheets').mkdir(exist_ok=True); (d/'reels').mkdir(exist_ok=True)
    if (d/'cast/cast.json').exists(): sys.exit('cast/cast.json already exists')
    save(d/'cast/cast.json',STARTER_CAST); print(d/'cast/cast.json')
def voices(d):
    for v in json.loads(http('https://api.elevenlabs.io/v1/voices',None,{'xi-api-key':key('ELEVEN_API_KEY')}))['voices']:
        l=v.get('labels') or {}; print(v['voice_id'],v['name'],'|',l.get('gender',''),l.get('age',''),l.get('description',''),l.get('accent',''))

STYLE='2D Japanese TV anime, modern high-budget shounen style: crisp clean lineart, flat cel shading with one hard shadow tone, bold outlines, warm rim light'
def sheet(d,who,outfit,wear=''):
    P,C=cast(d); p=C[who]; o=P/f'cast/sheets/{who}_{outfit}.png'
    if o.exists(): sys.exit(f'{o.name} exists: choose another outfit name, or delete it to redraw')
    wear=wear or p.get('outfits',{}).get(outfit,'')
    if not wear and p.get('kind')!='animal': sys.exit(f'say what {p["name"]} wears, or add outfits.{outfit} to cast.json')
    ph=[P/'cast/photos'/x for x in p.get('photos',[])]; animal=p.get('kind')=='animal'; child=p.get('kind')=='child'
    who_txt=('Redraw the real '+('animal' if animal else 'person')+' in the photos as an anime character who is clearly recognisable: same face shape, eyes, nose, marks, '+('fur colours and pattern' if animal else 'eyebrows, hair and proportions')+'. Not beautified, not younger, not slimmer.') if ph else 'An original character.'
    t=f"""{STYLE}. Character reference sheet on a plain mid-grey background. One {'animal' if animal else 'character'} shown three times side by side: full body {'sitting' if child else 'standing'} from the front, a large face from the front, and a side profile. {who_txt} {'Animal' if animal else 'Person'}: {p['look']}. {'' if animal else 'Clothes: '+wear+'. '}The same {'' if animal else 'clothes, '}colours and details in all three views. Flat cel anime, never realistic fur or skin texture. Plain shoes and clothes without any brand logo. Nobody else in the picture. No text."""
    if child: t+=' The child is fully dressed in ordinary clothes.'
    print('drawing',o.name,'...',flush=True); image(o,t,ph,'2048x1152'); print(o)
    if ph: print('Look at it full size. If it drifts toward realism, redraw it from this sheet alone (img with --ref) asking for flat cel anime.')
    if wear: C[who].setdefault('outfits',{})[outfit]=wear; save(P/'cast/cast.json',C)

def img(out,prompt,*a):
    refs=[];size='1152x2048';q='high';a=list(a)
    while a:
        f=a.pop(0); v=a.pop(0)
        if f=='--ref': refs.append(v)
        elif f=='--size': size=v
        elif f=='--quality': q=v
    print(image(Path(out).resolve(),prompt,refs,size,q))

# ---------- the reel ----------
def spans(E):
    t=0;o=[];n=len(E['shots']);tot=math.ceil(sum(s['s'] for s in E['shots'])-.01)
    for i,s in enumerate(E['shots'],1): e=tot if i==n else round(t+s['s'],2); o.append((i,t,e,s)); t=e
    return o,tot
def new(d,title,*a):
    d.mkdir(parents=True,exist_ok=True); cast(d)
    if (d/'episode.json').exists(): sys.exit('episode.json already exists')
    E=load(R/('examples/starter-talking.json' if '--talking' in a else 'examples/starter.json'))|{'title':title}
    if '--talking' not in a:   # start with the people already in the project
        C=cast(d)[1]; W={k:next(iter(v['outfits'])) for k,v in C.items() if isinstance(v,dict) and v.get('outfits')}
        if W:
            t=next((k for k in W if C[k].get('role')=='storyteller'),next(iter(W))); E['wear']=W
            for s in E['shots']: s['cast']=[t]; s['who']=t
    save(d/'episode.json',E); print(d/'episode.json')

def sheets_of(P,C,E):
    o=[]
    for w,f in E['wear'].items():
        if w not in C: sys.exit(f'"{w}" is in "wear" but not in cast.json. Ready-made: pick <project> {w}')
        p=C[w]; s=next((q for q in (P/f'cast/sheets/{w}_{f}.png',P/f'cast/sheets/{w}_{f}.jpg') if q.exists()),None)
        if not s: sys.exit(f'no sheet {w}_{f}: studio.py sheet {P} {w} {f} "<clothes>"')
        o.append((w,f,s))
    return o
def board(d,only=''):
    P,C,E=episode(d); S,tot=spans(E); sh=sheets_of(P,C,E); (d/'board').mkdir(exist_ok=True)
    pics={x['id']:d/x['file'] for x in E.get('images',[]) if (d/x['file']).exists()}
    refs=[str(s) for *_,s in sh]; names=' '.join(f'Reference {k+1} is {C[w]["name"]}.' for k,(w,f,s) in enumerate(sh))
    def go(a):
        i,t,e,s=a; act=s['act']; r=list(refs)
        for k,p in pics.items():
            if '{'+k+'}' in act: r.append(str(p)); act=act.replace('{'+k+'}',f'reference {len(r)}')
        act=re.sub(r'\{(\w+)\}',r'the \1',act)
        pr=f"{STYLE}. One storyboard frame of a vertical 9:16 anime reel, shot {i}: {act} {names} Keep every face, hair and outfit exactly as in its reference. Everybody has exactly two arms and two hands. No text, no subtitles, no panel borders."
        o=d/f'board/{i:02d}.png'; image(o,pr,r,'1024x1536','medium'); return f'{i:02d} drawn'
    J=[x for x in S if not only or str(x[0]) in only.split(',')]
    with Pool(4) as p:
        for r in p.map(go,J): print(r,flush=True)
    rows=''.join(f"<div class=c><img src='board/{i:02d}.png'><b>{i} · {t:g}-{e:g}s{' · '+s['mark'] if s.get('mark') else ''}</b><p>{s['act']}</p>"+(f"<p class=l>{C[s['who']]['name']}: {s.get('ja','')}<br><span dir=auto>{subline(s,C.get('sub_lang','en'))}</span></p>" if s.get('who') else "<p class=l>no line</p>")+"</div>" for i,t,e,s in S)
    open(d/'board.html','w',encoding='utf-8').write(f"<!doctype html><meta charset=utf-8><title>{E['title']}</title><style>body{{font:15px system-ui;background:#111;color:#eee;margin:24px}}.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:18px}}img{{width:100%;border-radius:8px}}.l{{color:#ffd54a}}p{{margin:4px 0}}</style><h1>{E['title']}</h1><div class=g>{rows}</div>")
    print(d/'board.html','| the storyboard is for approval only; the video uses the sheets and the pictures in fig/')

VC=R/'scripts'/'voicecheck'/'vc.mjs'
def voice_check(d,lines,lang='ja'):
    """The shared voice check (scripts/voicecheck, the same one every Sparta skill that speaks uses): every line heard back,
    written / heard / fix, and a failing line is recorded again on its own (2 rounds at most)."""
    node=shutil.which('node')
    if not node: print('voice check skipped: install Node 18+ (nodejs.org) to check the voices'); return 0
    for i,t in lines: (d/f'v/{i}.txt').write_text(t,encoding='utf-8')
    redo=f'"{sys.executable}" "{Path(__file__).resolve()}" say "{d}" {{id}} --no-check'
    return subprocess.run([node,str(VC),'check','--script',str(d/'v'),'--audio',str(d/'v'),'--lang',lang,'--only',','.join(i for i,_ in lines),'--regen','--regen-cmd',redo]).returncode
def voice_gate(d,a=()):
    """Before anything is paid: the voices in v/ passed the voice check (or the member listened and accepted them)."""
    if '--skip-voice-check' in a: return
    node=shutil.which('node')
    if not node: print('voice check skipped: install Node 18+ (nodejs.org)'); return
    if subprocess.run([node,str(VC),'gate','--audio',str(d/'v')]).returncode:
        sys.exit('Stopped before paying: the voices have not passed the voice check. Run say again (it checks every line), or add --skip-voice-check if the member listened and they are right.')

def say(d,only='',*opt):
    P,C,E=episode(d); (d/'v').mkdir(exist_ok=True)
    def go(a):
        i,s=a; o=d/f'v/{i:02d}'
        open(f'{o}.mp3','wb').write(eleven(f"text-to-speech/{C[s['who']]['voice']}?output_format=mp3_44100_128",{'text':(s.get('tag','')+' '+s['ja']).strip(),'model_id':os.environ.get('STUDIO_TTS_MODEL','eleven_v4'),'language_code':'ja','voice_settings':{'stability':.4,'similarity_boost':.8}}))
        cut='silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse'
        ff('-i',f'{o}.mp3','-af',cut+',atempo=1.1,loudnorm=I=-16:TP=-1.5','-ar','48000','-ac','1',f'{o}.wav')
        return f"{i:02d} {float(probe(f'{o}.wav')):.2f}s of {s['s']}s | {s['ja']}"
    J=[(i,s) for i,s in enumerate(E['shots'],1) if s.get('who') and (not only or i in {int(x) for x in only.split(',') if x.isdigit()})]
    with Pool(4) as p:
        for r in p.map(go,J): print(r,flush=True)
    if '--no-check' not in opt: voice_check(d,[(f'{i:02d}',s['ja']) for i,s in J])

def build(d):
    P,C,E=episode(d); S,tot=spans(E); lines=[];Pr=[];T=[];cues={'total':tot}
    if tot>45: sys.exit(f'{tot}s: one take is at most 45 s')
    for i,t,e,s in S:
        say_=' No line.'
        if s.get('who'):
            f=d/f'v/{i:02d}.wav'
            if not f.exists(): sys.exit(f'no voice for line {i}: run say first')
            L=float(probe(f)); at=round(t+s.get('wait',1.6 if i==len(S) else .55),2)
            if at+L>e-.15: print(f'TIGHT: line {i} has {e-at-L:.2f}s left, shorten it or lengthen the shot')
            lines.append({'file':str(f),'at':at,'room':s.get('room','home')}); T.append([i,at,round(at+L,2),e])
            say_=f' {C[s["who"]]["name"]} says, "{s["ja"]}"'
        if s.get('mark'): cues[s['mark']]=t
        Pr.append(f"{t:g}-{e:g}s: {'' if i==1 else 'Hard cut to '}{s['act']}{say_}")
    if not {'silence','divine'}<=cues.keys(): sys.exit('mark one shot "silence" and a later one "divine"')
    imgs=[];refs=[];cs=[]
    for w,f,s in sheets_of(P,C,E):
        p=C[w]; imgs.append(str(s)); refs.append(f'Image {len(imgs)} is {p["name"]}, shown full body, face and side profile.')
        cs.append(f'{p["name"]} is {p["look"]}'+('.' if p.get('kind')=='animal' else f', in {p["outfits"][f]}.'))
    for x in E.get('images',[]):
        if not (d/x['file']).exists(): sys.exit(f'missing picture {x["file"]}')
        imgs.append(str(d/x['file'])); refs.append(f'Image {len(imgs)} is {x["is"]}.')
        Pr=[q.replace('{'+x['id']+'}',f'image {len(imgs)}') for q in Pr]
    left=re.findall(r'\{\w+\}',' '.join(Pr))
    if left: sys.exit(f'unknown picture ids: {left}')
    open(d/'prompt.txt','w',encoding='utf-8').write(f"TONE: {STYLE}, painterly backgrounds, very expressive faces. "+E['tone']+" Japanese voices, real sound effects, no music. Always 2D animation, never photoreal. Only the person speaking moves their lips.\n\nCAST: "+' '.join(cs)+"\n\nAnime editing: each time range is its own shot, joined by clean hard cuts. Slow push-ins inside the shots.\n\n"+'\n'.join(Pr)+"\n\nREFERENCES: "+' '.join(refs)+" Audio 1 is the recorded performance of all the lines, in this order: keep its voices, its words and its timing. Keep each character's face, hair and clothing exactly as in their reference, and stage each scene in its referenced place.\n\nEXCLUDE: No subtitles and no added on-screen text. No logos in the corners. No extra people. Never two copies of the same character. Everybody has exactly two arms and two hands. No blood, no red under the eyes. No music. "+E.get('exclude',''))
    save(d/'track.json',{'out':str(d/'voice.wav'),'seconds':tot,'lines':lines}); save(d/'cues.json',{'lines':T,**cues})
    subprocess.run([sys.executable,str(R/'scripts/track.py'),str(d/'track.json')],check=True)
    save(d/'job.json',{'out':str(d),'jobs':{E.get('take','take'):{'prompt_file':str(d/'prompt.txt'),'images':imgs,'audio':[str(d/'voice.wav')],'duration':tot,'resolution':'480p','aspect_ratio':'9:16'}}})
    print(tot,'s',cues,len(imgs),'pictures. Read prompt.txt as the director before rendering')

def render(d,*a):
    key('FAL_KEY'); n=load(d/'episode.json').get('take','take')
    if '--dry-run' not in a: voice_gate(d,a)
    subprocess.run([sys.executable,str(R/'scripts/submit.py'),str(d/'job.json'),*a],check=True)
    if '--dry-run' not in a and n!='take' and (d/f'{n}.mp4').exists(): shutil.copy(d/f'{n}.mp4',take(d))

def music(d):
    E=load(d/'episode.json'); c=load(d/'cues.json')
    def go(k):
        o=d/f'm_{k}.mp3'
        if o.exists() and o.stat().st_size: return o.name+' kept (delete it to make a new one)'
        s=c['silence']+1 if k=='battle' else c['total']-c['divine']+2
        open(o,'wb').write(eleven('music?output_format=mp3_44100_128',{'prompt':E['music'][k],'music_length_ms':int(s*1000)})); return f'{o.name} {s:.1f}s'
    with Pool(2) as p: print(*p.map(go,['battle','divine']),sep='\n')

def stems(v,out):
    out.mkdir(exist_ok=True); ff('-i',v,'-vn','-ar','44100',out/'track.wav')
    if not os.environ.get('FAL_KEY'):  # Higgsfield users: ElevenLabs keeps the voices, the take's own background is dropped
        body,ct=multipart([],[('audio',out/'track.wav')])
        open(out/'vocals.mp3','wb').write(http('https://api.elevenlabs.io/v1/audio-isolation',body,{'xi-api-key':key('ELEVEN_API_KEY'),'Content-Type':ct},300))
        ff('-i',out/'vocals.mp3','-ar','44100',out/'vocals.wav')
        for s in ('drums','bass','other'): ff('-f','lavfi','-i','anullsrc=r=44100:cl=mono','-t',probe(v),out/f'{s}.wav')
        return
    H={'Authorization':'Key '+os.environ['FAL_KEY'],'Content-Type':'application/json'}
    call=lambda u,b=None:json.loads(http(u,b,H,90))
    u=call('https://rest.alpha.fal.ai/storage/upload/initiate?storage_type=fal-cdn-v3',{'content_type':'audio/wav','file_name':'track.wav'})
    http(u['upload_url'],(out/'track.wav').read_bytes(),{'Content-Type':'audio/wav'},180,'PUT')
    N=['vocals','drums','bass','other']; q=call('https://queue.fal.run/fal-ai/demucs',{'audio_url':u['file_url'],'model':'htdemucs','stems':N}); t=time.time()
    while call(q['status_url'])['status']!='COMPLETED':
        if time.time()-t>400: sys.exit('stems timed out')
        time.sleep(3)
    r=call(q['response_url'])
    for s in N: urllib.request.urlretrieve(r[s]['url'],out/f'{s}.wav')

def sound(d):
    if not take(d).exists(): sys.exit('no take.mp4 yet')
    if not (d/'stems/other.wav').exists(): stems(take(d),d/'stems')
    E=load(d/'episode.json'); C=load(d/'cues.json')['lines']; ff('-i',d/'stems/vocals.wav','-ac','1','-ar','16000',d/'voc16.wav')
    j=stt(d/'voc16.wav',('timestamps_granularity','character')); clean=lambda s:re.sub(r'[\W_ー]','',re.sub(r'\[[^\]]*\]','',s))
    H=[(c,w['start'],w['end']) for w in j['words'] if w['type']=='word' for c in clean(w['text'])]
    X=[(c,k) for k,(i,*_) in enumerate(C) for c in clean(E['shots'][i-1]['ja'])]; hit={}
    for a,b,n in difflib.SequenceMatcher(None,''.join(c for c,_ in X),''.join(c for c,*_ in H),False).get_matching_blocks():
        for q in range(n): hit.setdefault(X[a+q][1],[]).append(H[b+q])
    o={}
    for k,(i,at,en,end) in enumerate(C):
        h=[x for x in hit.get(k,[]) if at-1.5<x[1]<end+1.5]; need=len(clean(E['shots'][i-1]['ja'])); ok=len(h)>=max(1,need*.4)
        a,b=(h[0][1],h[-1][2]) if ok else (at,en)
        z=max(b,min(end,b+1.6)); a=max(min(a,at),min(a-.12,z-1.5)); o[str(i)]=[round(max(0,a),2),round(z,2)]
        print(i,E['shots'][i-1]['ja'],o[str(i)],'planned',at,'' if ok else '<- NOT FOUND in the take: listen, maybe dub')
    save(d/'times.json',o); print('heard:',j.get('text')); print('Corrections go into "finish" in episode.json; they win over times.json')

HEADER="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: JA,Noto Sans JP ExtraBold,64,&H00FFFFFF,&H0,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,6,2,2,80,80,0,1
Style: SUB,Rubik ExtraBold,68,&H0035E1FF,&H0,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,7,2,8,80,80,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
def sub_text(x):
    x=re.sub(r'[.…]','',x).replace('\\n','\n')
    return '\\N'.join(('\u200f'+l+'\u200f') if RTL.search(l) else l for l in x.split('\n'))
def finish(d):
    P,C,E=episode(d); F=E.get('finish',{}); c=load(d/'cues.json'); T=load(d/'times.json')|F.get('times',{}); Y=F.get('sub_y',{}); N=c['total'];S=c['silence'];D=c['divine']
    tt=lambda s:f"0:{int(s//60):02d}:{s%60:05.2f}"; o=HEADER
    for i,(a,b) in sorted(T.items(),key=lambda x:x[1]):
        s=E['shots'][int(i)-1]; y=Y.get(i,1440); ja=re.sub(r'[。.…]+$','',s['ja'].strip()); ja=re.sub(r'[。.]\s*','　',ja.replace('…','、'))  # full stops: none at the end, a space between sentences
        o+=f"Dialogue: 0,{tt(a)},{tt(b)},JA,,0,0,0,,{{\\an2\\pos(540,{y-20})\\fad(60,60)}}{ja}\n"
        if subline(s,C.get('sub_lang','en')): o+=f"Dialogue: 0,{tt(a)},{tt(b)},SUB,,0,0,0,,{{\\an8\\pos(540,{y})\\fad(60,60)}}{sub_text(subline(s,C.get('sub_lang','en')))}\n"
    for x in F.get('cards',[]): o+=f"Dialogue: 0,{tt(x['from'])},{tt(x['to'])},JA,,0,0,0,,{{\\an2\\pos(540,{x.get('y',360)-20})\\fad(150,150)}}{x['ja']}\nDialogue: 0,{tt(x['from'])},{tt(x['to'])},SUB,,0,0,0,,{{\\an8\\pos(540,{x.get('y',360)})\\fad(150,150)}}{sub_text(x.get('sub',x.get('he','')))}\n"
    open(d/'subs.ass','w',encoding='utf-8').write(o)
    B=F.get('dub',[]); X=F.get('sfx',[]); inp=[]; st=d/'stems'
    for f in (st/'vocals.wav',st/'drums.wav',st/'bass.wav',st/'other.wav',d/'m_battle.mp3',d/'m_divine.mp3',*[d/x.get('file',f"v/{x['line']:02d}.wav") for x in B],*[d/x['file'] for x in X]): inp+=['-i',f]
    m='+'.join(f"between(t,{x['mute'][0]},{x['mute'][1]})" for x in B) or '0'; mono='aresample=48000,aformat=channel_layouts=mono'
    lg=''.join(f"if(between(t,{T[k][0]-.25},{T[k][1]+.25}),{10**(v/20):.3f}," for k,v in F.get('line_gain',{}).items() if k in T); lg=lg+'1'+')'*lg.count('if(')
    g=[f"[0]{mono},volume='if({m},0,{lg})':eval=frame[va]"]+[f"[{6+k}]aecho=0.9:0.4:18|33:0.12|0.07,lowpass=f=11000,volume={x.get('vol',.85)},adelay={int(x['at']*1000)}[d{k}]" for k,x in enumerate(B)]
    g+=['[va]'+''.join(f'[d{k}]' for k in range(len(B)))+f"amix={1+len(B)}:normalize=0:duration=longest,apad,atrim=0:{N},asplit[vox][key]",f"[1][2][3]amix=3:normalize=0,{mono},volume={F.get('take_bg',.3)}[bg]",
     f"[4]{mono},atrim=0:{S},afade=t=out:st={S-.08}:d=0.08,volume={F.get('battle',.33)}[mb]",f"[5]{mono},atrim=0:{N-D},afade=t=out:st={N-D-1.5}:d=1.5,adelay={int(D*1000)},volume={F.get('divine',.42)}[md]",
     f"[mb][md]amix=2:normalize=0:duration=longest,apad,atrim=0:{N}[mus]","[mus][key]sidechaincompress=threshold=0.04:ratio=6:attack=10:release=350[mu]",*[f"[{6+len(B)+k}]{mono},volume={x.get('vol',.6)},adelay={int(x['at']*1000)}[x{k}]" for k,x in enumerate(X)],"[vox][bg][mu]"+''.join(f'[x{k}]' for k in range(len(X)))+f"amix={3+len(X)}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=14,volume={F.get('gain',0)}dB,aresample=48000,alimiter=limit=0.84:level=false[o]"]
    ff(*inp,'-filter_complex',';'.join(g),'-map','[o]','-ar','48000','-ac','2',d/'mix.wav')
    shutil.copytree(R/'assets/fonts',d/'fonts',dirs_exist_ok=True)
    O=F.get('over',[]); vi=[y for x in O for y in ('-i',x['file'])]; logo=C.get('logo') and (P/C['logo'])
    li=['-i',str(logo)] if logo and logo.exists() else []; base=2+len(O)
    ov=''.join(f"[{2+k}:v]scale=1080:1920,fps=24,setpts=PTS-STARTPTS+{x['at']}/TB[o{k}];[v{k}][o{k}]overlay=eof_action=pass:enable='between(t,{x['at']-.01},{x['to']-.01})'[v{k+1}];" for k,x in enumerate(O))
    lg_=f"[{base}]scale=190:-1,format=rgba,colorchannelmixer=aa=0.85[l];[v{len(O)}][l]overlay=W-w-50:110[vl];" if li else f"[v{len(O)}]null[vl];"
    subprocess.run(['ffmpeg','-v','error','-y','-i','take.mp4','-i','mix.wav',*vi,*li,'-filter_complex',f"[0:v]scale=1080:1920:flags=lanczos,unsharp=5:5:0.5,setpts=N/24/TB,fps=24,setsar=1[v0];{ov}{lg_}[vl]subtitles=subs.ass:fontsdir=fonts,fade=t=in:d=0.4,fade=t=out:st={N-.6}:d=0.6[o]",'-map','[o]','-map','1:a','-r','24','-t',str(N),'-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-movflags','+faststart','out.mp4'],cwd=d,check=True)
    print(d/'out.mp4')

def check(d,name='out.mp4'):
    v=d/name; T=load(d/'times.json')|load(d/'episode.json').get('finish',{}).get('times',{})
    def words(): ff('-i',v,'-ac','1','-ar','16000',d/'chk.wav'); return 'heard: '+str(stt(d/'chk.wav').get('text'))
    def loud(): return ' '.join(re.findall(r'(?:I:|Peak:)\s+\S+ \S+',subprocess.run(['ffmpeg','-i',str(v),'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True,errors='replace').stderr)[-2:])
    def sheet(): ff('-i',v,'-vf','fps=1,scale=220:-1,tile=12x4','-frames:v','1',d/'chk_all.jpg')
    def subs(): ff('-i',v,'-vf',"select='"+'+'.join(f'eq(n,{int((a+b)/2*24)})' for a,b in T.values())+f"',scale=300:-1,tile=7x{math.ceil(len(T)/7)}",'-frames:v','1',d/'chk_subs.jpg')
    with Pool(4) as p:
        for r in [p.submit(f) for f in (words,loud,sheet,subs)]:
            if r.result(): print(r.result())
    print('length',probe(v),'wanted',load(d/'cues.json')['total'],'| look at',d/'chk_all.jpg','and',d/'chk_subs.jpg')

def gem(body):
    H={'x-goog-api-key':key('GEMINI_API_KEY'),'Content-Type':'application/json'}; A='https://generativelanguage.googleapis.com'
    r=json.loads(http(A+'/v1beta/interactions',body,H)); t=time.time()
    while r.get('status')=='in_progress':
        if time.time()-t>900: sys.exit('Gemini took too long')
        time.sleep(4); r=json.loads(http(f"{A}/v1beta/interactions/{r['id']}",None,H))
    return '\n'.join(c['text'] for s in r.get('steps') or [] if s.get('type')=='model_output' for c in s.get('content') or [] if c.get('text'))
def view(d,name='out.mp4'):
    P,C,E=episode(d); A='https://generativelanguage.googleapis.com'; k=key('GEMINI_API_KEY'); clip=d/'clip.mp4'
    ff('-i',d/name,'-vf','scale=720:-2','-c:v','libx264','-crf','23','-c:a','aac',clip)
    size=clip.stat().st_size
    try: h=urllib.request.urlopen(urllib.request.Request(A+'/upload/v1beta/files',json.dumps({'file':{'display_name':'reel'}}).encode(),{'x-goog-api-key':k,'Content-Type':'application/json','X-Goog-Upload-Protocol':'resumable','X-Goog-Upload-Command':'start','X-Goog-Upload-Header-Content-Length':str(size),'X-Goog-Upload-Header-Content-Type':'video/mp4'})).headers['X-Goog-Upload-URL']
    except urllib.error.HTTPError as e: sys.exit(f'Gemini answered {e.code}'+(': the account behind GEMINI_API_KEY has no credit left' if e.code==402 else ': check GEMINI_API_KEY')+'. The blind test is optional; the reel itself is ready.')
    f=json.loads(http(h,clip.read_bytes(),{'X-Goog-Upload-Command':'upload, finalize','X-Goog-Upload-Offset':'0','Content-Type':'video/mp4'}))['file']
    while f['state']=='PROCESSING': time.sleep(2); f=json.loads(http(f"{A}/v1beta/{f['name']}",None,{'x-goog-api-key':k}))
    q=open(R/'references/blind-viewer.txt',encoding='utf-8').read().replace('{LANG}',C.get('sub_lang','English'))
    part={'type':'video','mime_type':'video/mp4','uri':f['uri']}
    M=[os.environ.get('STUDIO_VIEWER_1','gemini-helium'),os.environ.get('STUDIO_VIEWER_2','gemini-4-neon')]
    with Pool(2) as p: outs=list(p.map(lambda m:(m,gem({'model':m,'input':[part,{'type':'text','text':q}],'background':True})),M))
    try: http(f"{A}/v1beta/{f['name']}",None,{'x-goog-api-key':k},method='DELETE')
    except SystemExit: pass
    for m,o in outs:
        (d/f'view_{m}.md').write_text(o,encoding='utf-8'); print(f'===== {m} =====\n{o}\n')

def splice(d,frame,other,nd):
    f=int(frame); Cc=f/24; nd=Path(nd).resolve(); other=Path(other).resolve(); (nd/'stems').mkdir(parents=True,exist_ok=True)
    n=int(probe(other,'stream=nb_read_frames','-count_frames','-select_streams','v')); tot=round((f+n)/24,3)
    shutil.copytree(d/'v',nd/'v',dirs_exist_ok=True)
    for x in('m_battle.mp3','m_divine.mp3','episode.json','times.json'): shutil.copy(d/x,nd/x)
    save(nd/'cues.json',load(d/'cues.json')|{'total':tot}); wh=probe(take(d),'stream=width,height','-select_streams','v').replace(',',':')
    k='setpts=N/24/TB,fps=24,format=yuv420p,setsar=1'
    ff('-i',take(d),'-i',other,'-filter_complex',f'[0:v]trim=end_frame={f},{k}[a];[1:v]scale={wh},{k}[b];[a][b]concat=2:v=1[o]','-map','[o]','-r','24','-crf','10',take(nd))
    m='aresample=48000,aformat=channel_layouts=mono'
    ff('-i',d/'stems/vocals.wav','-i',other,'-filter_complex',f'[0]{m},atrim=0:{Cc},afade=t=out:st={Cc-.03}:d=0.03[a];[1:a]{m},afade=t=in:d=0.02[b];[a][b]concat=2:v=0:a=1[o]','-map','[o]',nd/'stems/vocals.wav')
    for s in('drums','bass','other'): ff('-i',d/f'stems/{s}.wav','-af',f'atrim=0:{Cc},afade=t=out:st={Cc-.2}:d=0.2,apad=whole_dur={tot}',nd/f'stems/{s}.wav')
    print(f'{nd}: {tot}s, joined at {Cc:.2f}s. Edit its episode.json and "finish.times", then finish')

def narrated(d):
    f=d/'episode.json'; return f.exists() and load(f).get('method')=='narrated'
if __name__=='__main__':
    a=sys.argv[1:]
    if not a: sys.exit(__doc__)
    sys.path.insert(0,str(Path(__file__).parent)); c=a.pop(0); p=Path(a[0]).resolve() if a else None
    if c in ('start','demo','library'): import page; getattr(page,c)(*a)
    elif c in ('page','pick','apply') and a: import page; getattr(page,c+'_' if c=='page' else c)(p,*a[1:])
    elif c=='doctor': doctor()
    elif c=='img': img(*a)
    elif c in ('board','say','music','still','clips','cut') and a and (narrated(p) or c in ('still','clips','cut')):
        import narrated as N
        if not narrated(p): sys.exit(f'{c} is for the narrated method; this reel uses build, render, sound, finish')
        N.cut(p,'--still') if c=='still' else getattr(N,c)(p,*a[1:])
    elif c in ('init','voices','sheet','new','board','say','build','render','music','sound','finish','check','view','splice') and a: globals()[c](p,*a[1:])
    else: sys.exit(__doc__)
