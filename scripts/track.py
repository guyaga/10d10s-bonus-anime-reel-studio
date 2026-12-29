"""One voice track laid out on the beats: python track.py track.json
{"out":"voice.wav","seconds":45,"lines":[{"file":"v/01.wav","at":0.5,"room":"garage"}, ...]}
Rooms: dry lab street sun bath car hall flat garage home. Prints overlaps and the free time after each line."""
import sys,json,subprocess
R={'dry':'anull','lab':'aecho=0.9:0.4:28|52:0.12|0.07,lowpass=f=10500','street':'aecho=0.9:0.35:70|130:0.10|0.05,lowpass=f=10500','sun':'lowpass=f=13000','bath':'aecho=0.9:0.5:22|41|70:0.20|0.13|0.07,lowpass=f=11000','car':'aecho=0.9:0.3:8:0.10,lowpass=f=8500','hall':'aecho=0.9:0.5:50|95|160:0.20|0.13|0.08,lowpass=f=9500','flat':'aecho=0.9:0.35:18|33:0.09|0.05,lowpass=f=12000','garage':'aecho=0.9:0.5:45|90|150:0.16|0.10|0.06,lowpass=f=9500','home':'aecho=0.9:0.4:18|33:0.12|0.07,lowpass=f=11000'}
j=json.load(open(sys.argv[1],encoding='utf-8')); L=j['lines']; D=min(j['seconds'],45)-.1; inp=[];f=[]
dur=lambda p:float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],capture_output=True,text=True).stdout)
for i,l in enumerate(L):
    inp+=['-i',l['file']]; f.append(f"[{i}:a]{R[l.get('room','dry')]},adelay={int(l['at']*1000)}[a{i}]")
    e=l['at']+dur(l['file']); n=L[i+1]['at'] if i+1<len(L) else D; print(f"{l['file']} {l['at']:.1f}-{e:.1f}  free {n-e:.2f}s"+('  OVERLAP' if n<e else ''))
f.append(f'anoisesrc=d={D}:c=brown:a=0.012:r=48000,lowpass=f=500[n]'); m=len(L)
f.append(''.join(f'[a{i}]' for i in range(m))+f'[n]amix=inputs={m+1}:normalize=0:duration=longest,atrim=0:{D},alimiter=limit=0.85:level=false[o]')
subprocess.run(['ffmpeg','-v','error','-y',*inp,'-filter_complex',';'.join(f),'-map','[o]','-ar','48000','-ac','1',j['out']],check=True); print('wrote',j['out'])
