"""The studio page: pick characters, write the story, edit and approve the storyboard. Called through studio.py."""
import base64,hashlib,io,json,os,secrets,shutil,subprocess,sys,threading,webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import studio as S
LIB=S.R/'cast-library'; DEMO=S.R/'examples/demo'
def lib(): return S.load(LIB/'library.json')
def small(p,box=None,w=360,q=80):
    """a picture as a small data URI: Pillow, else ffmpeg, else the file as it is"""
    p=Path(p)
    try:
        from PIL import Image
        im=Image.open(p).convert('RGB')
        if box: im=im.crop([int(b*(im.width if i%2==0 else im.height)) for i,b in enumerate(box)])
        im.thumbnail((w,w*3)); b=io.BytesIO(); im.save(b,'JPEG',quality=q); b=b.getvalue()
    except ImportError:
        c=f"crop=iw*{box[2]-box[0]}:ih*{box[3]-box[1]}:iw*{box[0]}:ih*{box[1]}," if box else ''
        try: b=subprocess.run(['ffmpeg','-v','error','-i',str(p),'-vf',f'{c}scale={w}:-2','-frames:v','1','-f','mjpeg','-q:v','4','-'],capture_output=True,check=True).stdout
        except (OSError,subprocess.CalledProcessError): return 'data:image/'+('png' if p.suffix=='.png' else 'jpeg')+';base64,'+base64.b64encode(p.read_bytes()).decode()
    return 'data:image/jpeg;base64,'+base64.b64encode(b).decode()
FACE=(.3,0,.68,1)
def find(d):
    d=Path(d).resolve(); P=S.project(d); return P,(d if (d/'episode.json').exists() else None)
def state(P,reel):
    C=S.load(P/'cast/cast.json'); L=lib(); chars=[{'id':k,'lib':1,**{x:v[x] for x in('name','name_he','kind','line','line_he')},'face':small(LIB/f'{k}.jpg',FACE)} for k,v in L.items()]
    for k,v in C.items():
        if not isinstance(v,dict) or v.get('kind')=='voice' or (k in L and v.get('from')=='library'): continue
        s=next((q for o in v.get('outfits',{}) for e in('png','jpg') if (q:=P/f'cast/sheets/{k}_{o}.{e}').exists()),None)
        if s: chars.insert(0,{'id':k,'lib':0,'name':v['name'],'name_he':v['name'],'kind':v['kind'],'line':'','face':small(s,FACE)})
    o={'lang':C.get('sub_lang','en'),'chars':chars,'starters':S.load(S.R/'examples/starters.json'),'shots':[],'title':'','cast':[],'audio':None,'reel':reel.name if reel else None}
    pk=(reel or P)/'picks.json'; o['picks']=S.load(pk) if pk.exists() else None
    if reel:
        E=S.load(reel/'episode.json'); o['title']=E['title']; o['method']=E.get('method','talking'); times={}
        if o['method']=='narrated':
            import narrated as N; N.validate(E); f=reel/'timing.json'
            times={k:tuple(v) for k,v in S.load(f).items()} if f.exists() else {s['id']:(L,a-t if a else None,b-t if a else None) for s,t,L,a,b in N.timeline(reel,E)[0]}
        for i,s in enumerate(E['shots'],1):
            k=s.get('id',f'{i:02d}'); p=next((q for q in(reel/f'board/{k}.png',reel/f'board/{k}.jpg') if q.exists()),None); t=times.get(k,(s['s'],None,None))
            o['shots'].append({'id':k,'s':round(t[0],2),'a':t[1],'b':t[2],'act':s['act'],'who':C.get(s.get('who'),{}).get('name',''),'ja':s.get('ja',''),'sub':S.subline(s,o['lang']),'pic':small(p,None,460,78) if p else None})
        o['cast']=[{'id':w,'name':C[w]['name'],'role':C[w].get('role','')} for w in E.get('wear',{}) if w in C]
        au=reel/'animatic.mp3'
        if not au.exists() and (reel/'animatic.mp4').exists() and shutil.which('ffmpeg'): S.ff('-i',reel/'animatic.mp4','-vn','-b:a','80k',reel/'tmp.mp3'); a=(reel/'tmp.mp3').read_bytes(); (reel/'tmp.mp3').unlink()
        else: a=au.read_bytes() if au.exists() else None
        if a: o['audio']='data:audio/mpeg;base64,'+base64.b64encode(a).decode()
    o['rev']=hashlib.sha1(json.dumps([o['title'],o['shots']]).encode()).hexdigest()[:12]
    return o
def html(st,token=''):
    t=(S.R/'assets/studio.html').read_text(encoding='utf-8')
    return t.replace('/*STATE*/null','/**/'+json.dumps(st,ensure_ascii=False).replace('<','\\u003c')).replace('__TOKEN__',token)

def page_(d,*a):
    P,reel=find(d); st=state(P,reel)
    if '--file' in a:
        f=Path(a[a.index('--file')+1]).resolve(); f.write_text(html(st),encoding='utf-8'); print(f,f'{f.stat().st_size/1e6:.1f} MB'); return
    serve(st,(reel or P)/'picks.json','--no-open' not in a)
def serve(st,out,op=True):
    tok=secrets.token_urlsafe(18); body=lambda:html(st|{'picks':S.load(out) if out.exists() else st['picks']},tok).encode(); done=threading.Event(); lock=threading.Lock()
    class H(BaseHTTPRequestHandler):
        def log_message(*a): pass
        def say(self,code,b=b'',ct='text/plain'):
            self.send_response(code); self.send_header('Content-Type',ct+'; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(b)
        def do_GET(self): self.say(200,body(),'text/html') if self.path.split('?')[0]=='/' else self.say(404)
        def do_POST(self):
            n=int(self.headers.get('Content-Length') or 0)
            if self.path!='/save' or self.headers.get('X-Studio')!=tok or n>2_000_000: return self.say(403)
            try: j=json.loads(self.rfile.read(n))
            except ValueError: return self.say(400)
            with lock: S.save(out,j)
            self.say(200,b'ok')
            if j.get('sent'): done.set()
    for port in (*range(8790,8800),0):
        try: srv=ThreadingHTTPServer(('127.0.0.1',port),H); break
        except OSError: continue
    u=f'http://127.0.0.1:{srv.server_port}/'; print('The studio page is open at',u,'\nWaiting for the member to press "Send to Claude" ...',flush=True)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    if op: webbrowser.open(u)
    try: done.wait()
    except KeyboardInterrupt: pass
    srv.shutdown(); print('Saved',out); report(S.load(out))

def report(p):
    y=p.get('story',{}); print('\nSTORY'); [print(f'  {k}: {v}') for k,v in y.items() if v]
    print('CAST'); [print(f"  {c['id']} as {c.get('role') or '(role not chosen)'}, called {c.get('name')}"+(f" | OWN CHARACTER, {c.get('source')}: {c.get('desc','')}" if c.get('own') else '')) for c in p.get('cast',[])]
    if p.get('shots'):
        print('STORYBOARD'); [print(f"  {s['id']}: {s.get('status') or 'not looked at'}"+(f" | {s['note']}" if s.get('note') else '')) for s in p['shots']]
def pick(P,k,as_=None,name=None):
    P=S.project(Path(P)); L=lib()
    if k not in L: sys.exit('ready-made characters: '+' '.join(L))
    v=L[k]; C=S.load(P/'cast/cast.json'); C.pop('_help',None); key=as_ or k
    C[key]={'name':name or v['name'],'kind':v['kind'],'look':v['look'],'photos':[],'voice':v['voice'],'outfits':{'everyday':v['wears']},'from':'library'}
    (P/'cast/sheets').mkdir(parents=True,exist_ok=True); shutil.copy(LIB/f'{k}.jpg',P/f'cast/sheets/{key}_everyday.jpg'); S.save(P/'cast/cast.json',C); print(f'{key} is in the cast: {C[key]["name"]}')
def apply(d,f=None):
    P,reel=find(d); p=S.load(f or (reel or P)/'picks.json'); L=lib(); todo=[]
    C=S.load(P/'cast/cast.json'); y=p.get('story',{})
    for k,v in (('sub_lang',y.get('sub_lang')),('engine',y.get('engine'))):
        if v: C[k]=v
    S.save(P/'cast/cast.json',C)
    for c in p.get('cast',[]):
        if c.get('own'): todo.append(f"own character \"{c.get('name')}\" ({c.get('source')}): {c.get('desc','')}")
        elif c['id'] in L and c['id'] not in S.load(P/'cast/cast.json'): pick(P,c['id'],None,c.get('name'))
        C=S.load(P/'cast/cast.json')
        if c['id'] in C:
            C[c['id']]|={x:c[x] for x in('name','role') if c.get(x)}; S.save(P/'cast/cast.json',C)
    if reel and p.get('shots'):
        E=S.load(reel/'episode.json'); lang=C.get('sub_lang','en'); by={s.get('id',f'{i:02d}'):s for i,s in enumerate(E['shots'],1)}; order=[]
        for s in p['shots']:
            e=by.get(s['id'])
            if not e: continue
            if s.get('status')=='cut': print('shot',s['id'],'taken out'); continue
            order.append(e)
            if e.get('ja') and s.get('sub') is not None and s['sub']!=S.subline(e,lang):
                e['sub']=(e['sub']|{lang:s['sub']}) if isinstance(e.get('sub'),dict) else s['sub']; todo.append(f"shot {s['id']}: the subtitle changed to \"{s['sub']}\". If the meaning changed, change the Japanese line too and record it again (say <reel> {s['id']})")
            if s.get('status')=='redo' or s.get('note'): todo.append(f"shot {s['id']} {'must be redrawn' if s.get('status')=='redo' else 'has a note'}: {s.get('note') or '(no note: ask what is wrong)'}")
        order+=[e for k,e in by.items() if k not in {s['id'] for s in p['shots']}]
        if E.get('method')=='narrated': E['shots']=order
        elif [id(x) for x in order]!=[id(x) for x in E['shots']]: todo.append('the order changed: rearrange the shots by hand, the talking method numbers its files by position')
        S.save(reel/'episode.json',E)
    report(p); print('\nLEFT FOR YOU'); [print(' -',t) for t in todo] or print('  nothing, everything was taken over')

def library():
    for k,v in lib().items(): print(f"{k:8} {v['name']:14} {v['kind']:7} {v['line']}")
def start():
    print('ANIME REEL STUDIO\n\nWorks right now, without any key:\n  the demo page (studio.py demo), the 12 ready-made characters, writing the story and the script\n'); S.doctor()
    kl=bool(shutil.which('kling')); fal=bool(os.environ.get('FAL_KEY'))
    print('ok     ' if kl else '-      ','Kling CLI - a Kling account of your own (optional)')
    try: import PIL; print('ok      Pillow')
    except ImportError: print('-       Pillow - optional, makes the page lighter: pip install pillow')
    print('\nVideo engine to suggest:','fal' if fal else 'kling' if kl else 'higgsfield if its connector is in this Claude, otherwise a fal key')
def demo(*a):
    st=state(DEMO,DEMO/'reels/01-the-last-slice'); st['demo']=1
    if '--lang' in a: st['lang']=a[a.index('--lang')+1]
    if '--file' in a: f=Path(a[a.index('--file')+1]).resolve(); f.write_text(html(st),encoding='utf-8'); return print(f)
    serve(st,Path.cwd()/'demo-picks.json','--no-open' not in a)
