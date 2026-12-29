"""Run Happy Wan jobs on fal: python submit.py job.json [--dry-run]
Prints the price, uploads local files, submits, waits, downloads.

job.json: {"out": dir, "jobs": {name: {"prompt_file": .., "images": [path|url], "audio": [..], "videos": [..],
           "duration": 8, "resolution": "480p", "aspect_ratio": "9:16"}}}
Each job does one thing, chosen by its keys (or set "task" yourself):
  reference  images / audio / videos as references (the default)
  image      "first_frame" and/or "last_frame"
  edit       "edit": clip, what changes goes in the prompt; length follows the clip
  extend     "extend": clip; the file you get holds only the new part
  text       none of the above
Other keys: "sound": false for a silent video, "duration": null to let the model choose.
Submitted ids are saved in <out>/requests.json; a name already there is never submitted again,
so running the same command twice only resumes waiting."""
import sys, os, json, time, mimetypes, subprocess, urllib.request, urllib.error

K = {'Authorization': 'Key ' + os.environ.get('FAL_KEY', ''), 'Content-Type': 'application/json'}
B = 'https://queue.fal.run/alibaba/happy-wan/requests/'
EP = {'reference': 'reference-to-video', 'image': 'image-to-video', 'edit': 'edit-video',
      'extend': 'extend-video', 'text': 'text-to-video'}
PRICE = {'480p': .05, '720p': .10, '1080p': .20}  # fal list price per second, December 2026
cache = {}


def call(u, d=None):
    data = json.dumps(d).encode() if d is not None else None
    return json.load(urllib.request.urlopen(urllib.request.Request(u, data, K), timeout=90))


def up(p):
    if p.startswith('http'):
        return p
    if p not in cache:
        ct = 'audio/wav' if p.endswith('.wav') else mimetypes.guess_type(p)[0]
        j = call('https://rest.alpha.fal.ai/storage/upload/initiate?storage_type=fal-cdn-v3',
                 {'content_type': ct, 'file_name': os.path.basename(p)})
        req = urllib.request.Request(j['upload_url'], open(p, 'rb').read(), {'Content-Type': ct}, method='PUT')
        urllib.request.urlopen(req, timeout=180)
        cache[p] = j['file_url']
    return cache[p]


def seconds(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                       capture_output=True, text=True)
    try:
        return float(r.stdout)
    except ValueError:
        sys.exit(f'Cannot read the length of {p}')


def task(j):
    if j.get('task'):
        return j['task']
    for k in ('edit', 'extend'):
        if j.get(k):
            return k
    if j.get('first_frame') or j.get('last_frame'):
        return 'image'
    return 'reference' if j.get('images') or j.get('audio') or j.get('videos') else 'text'


def plan(n, j):
    """Check one job before anything is paid for. Returns (task, seconds of input video, price or None)."""
    t = task(j)
    bad = []
    if t not in EP:
        bad.append(f'unknown task "{t}"')
    if t in ('edit', 'extend') and not j.get(t):
        bad.append(f'"{t}" needs the clip')
    if t == 'image' and (j.get('images') or j.get('audio') or j.get('videos')):
        bad.append('first_frame/last_frame cannot be mixed with images, audio or videos; '
                   'list the picture in images and write "Image 1 is the first frame"')
    if t == 'extend' and (j.get('images') or j.get('audio')):
        bad.append('extend takes only clips and a prompt')
    d = j.get('duration', 5)
    if t != 'edit' and d is not None and not 2 <= d <= 45:
        bad.append('duration must be 2-45 seconds')
    res = j.get('resolution', '480p')
    if res not in PRICE:
        bad.append('resolution must be 480p, 720p or 1080p')
    for k, m in (('images', 50), ('audio', 10), ('videos', 10)):
        if len(j.get(k) or []) > m:
            bad.append(f'at most {m} {k}')
    files = [*(j.get('images') or []), *(j.get('audio') or []), *(j.get('videos') or []), j['prompt_file'],
             *[j[k] for k in ('edit', 'extend', 'first_frame', 'last_frame') if j.get(k)]]
    bad += [f'missing file {f}' for f in files if not f.startswith('http') and not os.path.exists(f)]
    if bad:
        sys.exit(f'{n}: ' + ' · '.join(bad))
    a = sum(map(seconds, j.get('audio') or []))
    v = sum(map(seconds, [*(j.get('videos') or []), *([j[t]] if t in ('edit', 'extend') else [])]))
    for k, s in (('audio', a), ('video', v)):
        if s > 45:
            sys.exit(f'{n}: {s:.1f} s of {k} references, the limit is 45 s in total')
    o = seconds(j['edit']) if t == 'edit' else d
    return t, v, None if o is None else (o + v) * PRICE[res]


dry = '--dry-run' in sys.argv
job = json.load(open([x for x in sys.argv[1:] if not x.startswith('--')][0], encoding='utf-8'))
out = job['out']
os.makedirs(out, exist_ok=True)
rp = out + '/requests.json'
reqs = json.load(open(rp)) if os.path.exists(rp) else {}
todo = [n for n in job['jobs'] if n not in reqs]
plans = {n: plan(n, job['jobs'][n]) for n in todo}
for n, (t, v, c) in plans.items():
    print(f"{n}: {t}, {job['jobs'][n].get('resolution', '480p')}, " +
          ('length chosen by the model, price unknown until it ends' if c is None else f'${c:.2f} at list price') +
          (f' (includes {v:.1f} s of input video)' if v else ''), flush=True)
if dry:
    sys.exit('dry run, nothing sent')
for n in todo:
    j, t = job['jobs'][n], plans[n][0]
    d = {'prompt': open(j['prompt_file'], encoding='utf-8').read().strip(),
         'resolution': j.get('resolution', '480p'), 'audio': j.get('sound', True)}
    if t != 'edit':
        d['duration'] = j.get('duration', 5)
    if t not in ('edit', 'extend'):
        d['aspect_ratio'] = j.get('aspect_ratio', '9:16')
    for k, f in (('images', 'image'), ('audio', 'audio'), ('videos', 'video')):
        if j.get(k):
            d[f'reference_{f}_urls'] = [up(x) for x in j[k]]
    if t in ('edit', 'extend'):
        d['video_url'] = up(j[t])
    for k, f in (('first_frame', 'start_image_url'), ('last_frame', 'end_image_url')):
        if j.get(k):
            d[f] = up(j[k])
    reqs[n] = call('https://queue.fal.run/alibaba/happy-wan/' + EP[t], d)['request_id']
    json.dump(reqs, open(rp, 'w'), indent=1)
    print(n, 'submitted', reqs[n], flush=True)

todo = {n: reqs[n] for n in job['jobs'] if not os.path.exists(f'{out}/{n}.mp4')}
t0 = time.time()
while todo and time.time() - t0 < 1500:
    for n, i in list(todo.items()):
        try:
            if call(B + i + '/status')['status'] == 'COMPLETED':
                todo.pop(n)
                urllib.request.urlretrieve(call(B + i)['video']['url'], f'{out}/{n}.mp4')
                print(n, 'done', round(time.time() - t0), flush=True)
        except urllib.error.HTTPError as e:
            print(n, e.code, e.read()[:400], flush=True)
            todo.pop(n, None)
        except OSError as e:
            print(n, 'retrying', e, flush=True)
    time.sleep(10)
print('pending', list(todo))
