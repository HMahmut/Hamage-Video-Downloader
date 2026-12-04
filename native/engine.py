from processes import OwnedProcess,run as run_owned
import json,time,uuid,threading,tempfile,subprocess,os,math
from pathlib import Path
from host import Host,Failure,find_tool,safe_name,MAX_PLAYLIST,FLAGS,HOME
from dash import parse_mpd,DashError
from security import valid_message,publish_no_replace
from artifacts import Workspace,recover
from identity import HELPER_VERSION

FORMATS={'mp4','webm','mp3','m4a','wav'}
def probe(path):
 p=run_owned([find_tool('ffprobe'),'-v','error','-protocol_whitelist','file','-show_streams','-show_format','-of','json',str(path)],capture_output=True,timeout=30,creationflags=FLAGS)
 if p.returncode:raise Failure('verification_failed')
 return json.loads(p.stdout)
def codecs(format,video,audio):
 if format=='mp3':return ['-vn','-c:a','copy' if audio=='mp3' else 'libmp3lame',*([] if audio=='mp3' else ['-b:a','192k'])],audio!='mp3'
 if format=='m4a':return ['-vn','-c:a','copy' if audio in ('aac','alac') else 'aac',*([] if audio in ('aac','alac') else ['-b:a','192k'])],audio not in ('aac','alac')
 if format=='wav':return ['-vn','-c:a','copy' if audio=='pcm_s16le' else 'pcm_s16le'],audio!='pcm_s16le'
 vc=video in (('vp8','vp9','av1') if format=='webm' else ('h264','hevc','av1','mpeg4','vp9'))
 ac=audio is None or audio in (('opus','vorbis') if format=='webm' else ('aac','mp3','ac3','eac3','alac','opus'))
 args=['-c:v','copy' if vc else 'libvpx-vp9' if format=='webm' else 'libx264']
 if not vc:args+=['-threads','2',*(['-deadline','good','-cpu-used','4'] if format=='webm' else ['-preset','veryfast','-crf','20'])]
 args+=['-c:a','copy' if ac else 'libopus' if format=='webm' else 'aac']
 if not ac:args+=['-b:a','128k' if format=='webm' else '192k']
 if format=='mp4':args+=['-movflags','+faststart']
 return args,not(vc and ac)

class Coordinator:
 def __init__(self,config,emit):
  self.config=config;self.emit=emit;self.lock=threading.RLock();self.dialog_lock=threading.Lock();self.plans={};self.jobs={};self.settings_path=HOME/'settings.json'
  try:self.settings=json.loads(self.settings_path.read_text(encoding='utf-8'))
  except Exception:self.settings={}
  self.analysis_lock=threading.Lock();self.requests=threading.BoundedSemaphore(8)
  recover(self.directory())
 def save(self,directory=None,file_record=None):
  import msvcrt
  with open(HOME/'settings.lock','a+b') as guard:
   guard.seek(0,2)
   if guard.tell()==0:guard.write(b'0');guard.flush()
   guard.seek(0);msvcrt.locking(guard.fileno(),msvcrt.LK_LOCK,1)
   try:
    try:latest=json.loads(self.settings_path.read_text(encoding='utf-8'))
    except Exception:latest={}
    if directory is not None:latest['directory']=directory
    files=latest.setdefault('files',{})
    if file_record:files[file_record[0]]=file_record[1]
    while len(files)>100:files.pop(next(iter(files)))
    temp=self.settings_path.with_suffix('.tmp');temp.write_text(json.dumps(latest,ensure_ascii=False),encoding='utf-8');os.replace(temp,self.settings_path);self.settings=latest
   finally:guard.seek(0);msvcrt.locking(guard.fileno(),msvcrt.LK_UNLCK,1)
 def directory(self):
  try:settings=json.loads(self.settings_path.read_text(encoding='utf-8'))
  except Exception:settings=self.settings
  return Path(settings.get('directory') or self.config.get('testDirectory') or Path.home()/'Downloads'/'Hamage')
 def analyze(self,m):
  find_tool('ffmpeg');find_tool('ffprobe');h=Host(self.config,lambda _:None);url=m['url'];allowed=m['allowed'];kind=m.get('kind','HLS');plans=[]
  if kind=='DASH':
   response,connection,final=h.response(url,allowed)
   try:
    data=response.read(MAX_PLAYLIST+1)
    if len(data)>MAX_PLAYLIST:raise Failure('limit')
    mpd=parse_mpd(data.decode('utf-8-sig'),final)
   finally:connection.close()
   for video in mpd['videos']:plans.append({'kind':'DASH','video':video,'audios':mpd['audios'],'width':video['width'],'height':video['height'],'duration':mpd['duration'],'codec':video['codec'],'audioUrl':None})
  elif kind in ('MP4','WEBM','DIRECT'):plans=[{'kind':'DIRECT','url':url,'width':None,'height':None,'duration':None,'audioUrl':None}]
  else:plans=[{**p,'kind':'HLS'} for p in h.analyze(url,allowed)]
  result=[]
  with self.lock:
   self.plans={k:p for k,p in self.plans.items() if time.monotonic()-p['created']<1800}
   if len(self.plans)+len(plans)>128:raise Failure('plan_limit')
   for p in plans:
    token=uuid.uuid4().hex;self.plans[token]={**p,'allowed':allowed,'created':time.monotonic()}
    audio=[{k:a.get(k) for k in ('id','codec','bandwidth','sampleRate','language')} for a in p.get('audios',[])]
    result.append({k:p.get(k) for k in ('width','height','duration','codec')}|{'planId':token,'audioOptions':audio,'separateAudio':bool(audio or p.get('audioUrl'))})
  return {'variants':result,'ffmpeg':True,'version':HELPER_VERSION}
 def download(self,m,h):
  with self.lock:plan=self.plans.get(m.get('planId'))
  if not plan or time.monotonic()-plan['created']>1800:raise Failure('analyze_again')
  allowed=[o for o in plan['allowed'] if o in m.get('allowed',[])];fmt=m.get('format','mp4')
  if fmt not in FORMATS:raise Failure('unsupported_format')
  vp=ap=None;duration=plan.get('duration')
  if plan['kind']=='HLS':
   vp=h.playlist(plan['url'],allowed);ap=h.playlist(plan['audioUrl'],allowed) if plan.get('audioUrl') else None
   if 'segments' not in vp or ap and 'segments' not in ap:raise Failure('playlist_changed')
   total=len(vp['segments'])+(len(ap['segments']) if ap else 0);duration=vp['duration']
  elif plan['kind']=='DASH':
   vp=plan['video'];audios=plan['audios'];ap=next((a for a in audios if a['id']==m.get('audioId')),audios[0] if audios and not m.get('audioId') else None)
   if audios and not ap:raise Failure('invalid_audio')
   total=len(vp['resources'])+(len(ap['resources']) if ap else 0)
  else:total=1
  h.job=m.get('jobId') or uuid.uuid4().hex;h.received=0;h.done=0;h.total=total;h.started=time.monotonic();h.last_emit=0;h.last_bytes=0;h.last_speed_time=h.started
  from collections import deque
  h.speed_points=deque([(h.started,0)]);output=self.directory();output.mkdir(parents=True,exist_ok=True);final=output/f'{safe_name(m.get("title","Video"))}-{h.job[:8]}.{fmt}';partial=None
  h.emit({'event':'progress','jobId':h.job,'stage':'starting','percent':0})
  try:
   with Workspace(output) as tmp:
    folder=Path(tmp)
    if plan['kind']=='HLS':video=h.local_playlist(vp,folder,'video',allowed);audio=h.local_playlist(ap,folder,'audio',allowed) if ap else None
    elif plan['kind']=='DASH':
     def track(t,name):
      dest=folder/name
      for resource in t['resources']:
       h.transfer(resource['url'],resource['range'],dest,allowed,append=True);h.done+=1;h.progress(force=True)
      return dest
     video=track(vp,'video.bin');audio=track(ap,'audio.bin') if ap else None
    else:video=folder/'source.bin';audio=None;h.transfer(plan['url'],None,video,allowed);h.done=1;h.progress(force=True)
    vi=probe(video);ai=probe(audio) if audio else vi;v=next((s for s in vi['streams'] if s.get('codec_type')=='video'),None);a=next((s for s in ai['streams'] if s.get('codec_type')=='audio'),None)
    if fmt in ('mp4','webm') and not v:raise Failure('no_video')
    if fmt in ('mp3','m4a','wav') and not a:raise Failure('no_audio')
    args,encoded=codecs(fmt,v.get('codec_name') if v else None,a.get('codec_name') if a else None)
    fd,name=tempfile.mkstemp(prefix='.hamage-',suffix='.'+fmt,dir=folder);os.close(fd);partial=Path(name)
    cmd=[find_tool('ffmpeg'),'-nostdin','-v','error','-y','-protocol_whitelist','file']
    if plan['kind']=='HLS':cmd+=['-allowed_extensions','ALL']
    cmd+=['-i',str(video)]
    if audio:
     cmd+=['-protocol_whitelist','file']
     if plan['kind']=='HLS':cmd+=['-allowed_extensions','ALL']
     cmd+=['-i',str(audio)]
    if fmt in ('mp4','webm'):cmd+=['-map','0:v:0','-map','1:a:0' if audio else '0:a:0?']
    else:cmd+=['-map','1:a:0' if audio else '0:a:0']
    cmd+=args+[str(partial)];h.emit({'event':'progress','jobId':h.job,'stage':'encoding' if encoded else 'merging','percent':95,'speed':None,'eta':None})
    h.process=OwnedProcess(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=FLAGS);deadline=time.monotonic()+1800
    try:
     while h.process.poll() is None:
      h.check()
      if time.monotonic()>deadline:raise Failure('merge_timeout')
      h.cancel.wait(.1)
     if h.process.returncode:raise Failure('merge_failed')
    finally:
     if h.process.poll() is None:h.process.kill()
     h.process.wait()
     h.process=None
    h.check();info=probe(partial);streams=info['streams'];actual=float(info['format'].get('duration','0'))
    if not math.isfinite(actual) or actual<=0 or duration and abs(actual-duration)>max(1,duration*.03):raise Failure('verification_failed')
    if fmt in ('mp4','webm') and not any(s.get('codec_type')=='video' for s in streams):raise Failure('verification_failed')
    if a and not any(s.get('codec_type')=='audio' for s in streams):raise Failure('verification_failed')
    h.check()
    try:publish_no_replace(partial,final)
    except FileExistsError:raise Failure('output_exists')
    partial=None
   file_id=uuid.uuid4().hex
   with self.lock:
    files=self.settings.setdefault('files',{});files[file_id]=str(final)
    while len(files)>100:files.pop(next(iter(files)))
    self.save(file_record=(file_id,str(final)))
   return {'jobId':h.job,'stage':'complete','percent':100,'fileId':file_id,'fileName':final.name,'directory':str(output),'duration':actual,'size':final.stat().st_size,'encoded':encoded,'format':fmt}
  finally:
   if partial:partial.unlink(missing_ok=True)
 def execute(self,m,h=None):
  try:
   op=m['op']
   if op=='analyze':
    with self.analysis_lock:value=self.analyze(m)
   elif op=='download':value=self.download(m,h)
   elif op=='status':
    def tool(name):
     try:find_tool(name);return True
     except Failure:return False
    value={'version':HELPER_VERSION,'ffmpeg':tool('ffmpeg'),'ffprobe':tool('ffprobe'),'directory':str(self.directory())}
   elif op=='chooseFolder':
    with self.dialog_lock:
     import tkinter as tk
     from tkinter import filedialog
     root=tk.Tk();root.title('Hamage — Klasör seçimi / Folder selection');root.geometry('520x90');root.attributes('-topmost',True)
     tk.Label(root,text='İndirme klasörünü seçin. / Choose a download folder.',padx=16,pady=20).pack();root.update()
     try:folder=filedialog.askdirectory(title='Hamage — İndirme klasörü / Download folder',initialdir=str(self.directory()),parent=root)
     finally:root.destroy()
     if not folder:raise Failure('cancelled')
     with self.lock:self.save(directory=str(Path(folder).resolve()))
     value={'directory':folder}
   elif op=='openFolder':
    with self.lock:
     try:self.settings=json.loads(self.settings_path.read_text(encoding='utf-8'))
     except Exception:pass
     path=self.settings.get('files',{}).get(m.get('fileId'))
    if not path or not Path(path).is_file():raise Failure('file_missing')
    os.startfile(str(Path(path).parent));value={}
   else:raise Failure('invalid_command')
   self.emit({'requestId':m['requestId'],'ok':True,**value})
  except Exception as e:
   self.emit({'requestId':m.get('requestId'),'ok':False,'error':'cancelled' if h and h.cancel.is_set() else str(e) if isinstance(e,(Failure,DashError)) else 'native_failed',**({'requiredOrigin':e.requiredOrigin} if hasattr(e,'requiredOrigin') else {})})
  finally:
   self.requests.release()
   if h:
    with self.lock:self.jobs.pop(m.get('jobId'),None)
 def receive(self,m):
  if not valid_message(m):
   rid=m.get('requestId') if isinstance(m,dict) else None
   self.emit({'requestId':rid if re_job(rid) else None,'ok':False,'error':'invalid_message'});return
  if m.get('op')=='cancel':
   with self.lock:h=self.jobs.get(m.get('jobId'))
   if h:h.cancel.set()
   self.emit({'requestId':m['requestId'],'ok':True});return
  if not self.requests.acquire(blocking=False):self.emit({'requestId':m['requestId'],'ok':False,'error':'busy'});return
  h=None
  if m.get('op')=='download':
   with self.lock:
    if len(self.jobs)>=3 or not re_job(m.get('jobId')) or m['jobId'] in self.jobs:self.requests.release();self.emit({'requestId':m['requestId'],'ok':False,'error':'busy'});return
    h=Host(self.config,self.emit);self.jobs[m['jobId']]=h
  threading.Thread(target=self.execute,args=(m,h),daemon=False).start()
 def shutdown(self):
  with self.lock:
   for job in self.jobs.values():job.cancel.set()
def re_job(value):
 import re
 return isinstance(value,str) and bool(re.fullmatch(r'[a-zA-Z0-9-]{1,64}',value))
