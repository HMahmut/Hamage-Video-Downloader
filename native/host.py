from processes import OwnedProcess,run as run_owned
"""Hamage native host. No cookies, credentials, headers, URLs or titles are logged."""
import os, sys, json, struct, threading, tempfile, shutil, subprocess, time, uuid
import socket, ssl, http.client, ipaddress, re, math
from collections import deque
from pathlib import Path
from urllib.parse import urlsplit, urljoin

HOME = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).parent
if getattr(sys,'frozen',False) and re.fullmatch(r'runtime-[a-f0-9]{12}',HOME.name) and HOME.parent.name=='HamageVideoDownloader-v0.4':HOME=HOME.parent
MAX_PLAYLIST = 2 * 1024 * 1024
MAX_SEGMENTS = 5000
MAX_BYTES = 20 * 1024**3
FLAGS = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
class Failure(Exception): pass

def refresh_windows_certificate_chain(der):
    # Require a trusted Windows chain as well as OpenSSL TLS/hostname checks.
    # The chain engine may retrieve issuers; no certificate is added as trusted.
    if os.name!='nt' or not der:return False
    import ctypes as ct
    from ctypes import wintypes as wt
    class Usage(ct.Structure):_fields_=[('count',wt.DWORD),('identifiers',ct.c_void_p)]
    class Match(ct.Structure):_fields_=[('kind',wt.DWORD),('usage',Usage)]
    class Parameters(ct.Structure):
        _fields_=[('size',wt.DWORD),('requested',Match),('issuance',Match),('timeout',wt.DWORD),('fresh',wt.BOOL),('freshness',wt.DWORD),('resync',ct.c_void_p),('strong',ct.c_void_p),('strongFlags',wt.DWORD)]
    api=ct.WinDLL('crypt32.dll',winmode=0x800,use_last_error=True)
    api.CertCreateCertificateContext.argtypes=[wt.DWORD,ct.c_void_p,wt.DWORD];api.CertCreateCertificateContext.restype=ct.c_void_p
    api.CertGetCertificateChain.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_void_p,ct.c_void_p,ct.POINTER(Parameters),wt.DWORD,ct.c_void_p,ct.POINTER(ct.c_void_p)];api.CertGetCertificateChain.restype=wt.BOOL
    api.CertFreeCertificateChain.argtypes=[ct.c_void_p];api.CertFreeCertificateChain.restype=None
    api.CertFreeCertificateContext.argtypes=[ct.c_void_p];api.CertFreeCertificateContext.restype=wt.BOOL
    encoded=ct.create_string_buffer(der);certificate=api.CertCreateCertificateContext(0x10001,encoded,len(der))
    if not certificate:return False
    chain=ct.c_void_p();parameters=Parameters();parameters.size=ct.sizeof(parameters);parameters.timeout=5000
    try:
        built=api.CertGetCertificateChain(None,certificate,None,None,ct.byref(parameters),0,None,ct.byref(chain))
        # CERT_CHAIN_CONTEXT begins with cbSize and CERT_TRUST_STATUS.
        return bool(built and chain and (ct.c_uint32*3).from_address(chain.value)[1]==0)
    finally:
        if chain:api.CertFreeCertificateChain(chain)
        api.CertFreeCertificateContext(certificate)

def attrs(line):
    return {k: (a or b) for k,a,b in re.findall(r'([A-Z0-9-]+)=(?:"([^"]*)"|([^,]*))',line)}

def parse(text, base):
    lines=[s.strip() for s in text.lstrip('\ufeff').splitlines() if s.strip()]
    if not lines or lines[0]!='#EXTM3U': raise Failure('invalid_playlist')
    variants=[]; audio=[]; segments=[]; pending=None; duration=None; byte_range=None; init=None; previous=None; disc=False
    for line in lines[1:]:
        if line.startswith(('#EXT-X-KEY:', '#EXT-X-SESSION-KEY:')):
            a=attrs(line.split(':',1)[1])
            if a.get('METHOD')!='NONE' or a.get('KEYFORMAT','identity')!='identity': raise Failure('protected')
        elif line.startswith('#EXT-X-STREAM-INF:'): pending=attrs(line.split(':',1)[1])
        elif line.startswith('#EXT-X-MEDIA:'):
            a=attrs(line.split(':',1)[1])
            if a.get('TYPE')=='AUDIO' and a.get('URI'): audio.append({**a,'url':urljoin(base,a['URI'])})
        elif line.startswith('#EXT-X-MAP:'):
            a=attrs(line.split(':',1)[1]); init={'url':urljoin(base,a.get('URI','')),'range':a.get('BYTERANGE')}
            if not a.get('URI'): raise Failure('invalid_playlist')
            if init['range'] and '@' not in init['range']: raise Failure('unsupported_range')
        elif line.startswith('#EXTINF:'):
            try: duration=float(line[8:].split(',')[0])
            except ValueError: raise Failure('invalid_playlist')
            if not math.isfinite(duration) or duration<0: raise Failure('invalid_playlist')
        elif line.startswith('#EXT-X-BYTERANGE:'): byte_range=line.split(':',1)[1]
        elif line=='#EXT-X-DISCONTINUITY': disc=True
        elif line.startswith(('#EXT-X-GAP','#EXT-X-PART:','#EXT-X-I-FRAMES-ONLY')): raise Failure('unsupported_playlist')
        elif not line.startswith('#'):
            url=urljoin(base,line)
            if pending is not None:
                res=re.fullmatch(r'(\d+)x(\d+)',pending.get('RESOLUTION',''))
                variants.append({'url':url,'width':int(res[1]) if res else None,'height':int(res[2]) if res else None,'audioGroup':pending.get('AUDIO')}); pending=None
            elif duration is not None:
                span=None
                if byte_range:
                    match=re.fullmatch(r'(\d+)(?:@(\d+))?',byte_range)
                    if not match or int(match[1])<=0: raise Failure('unsupported_range')
                    start=int(match[2]) if match[2] else previous[1] if previous and previous[0]==url else None
                    if start is None: raise Failure('unsupported_range')
                    span=(start,int(match[1])); previous=(url,start+int(match[1]))
                else: previous=None
                segments.append({'url':url,'range':span,'duration':duration,'init':init,'disc':disc}); duration=None; byte_range=None; disc=False
    if len(variants)>16 or len(segments)>MAX_SEGMENTS: raise Failure('limit')
    if variants: return {'variants':variants,'audio':audio}
    if '#EXT-X-ENDLIST' not in lines: raise Failure('live_unsupported')
    if not segments: raise Failure('invalid_playlist')
    return {'segments':segments,'duration':sum(s['duration'] for s in segments)}

def safe_name(value):
    name=re.sub(r'[<>:"/\\|?*\x00-\x1f]', ' ', str(value))[:100].strip(' .') or 'Video'
    if name.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*[f'{s}{n}' for s in ('COM','LPT') for n in range(1,10)]}: name='Video '+name
    return name

def find_tool(name):
    # Frozen releases use their versioned, installer-hashed minimal tool bundle.
    bundle=Path(getattr(sys,'_MEIPASS',Path(__file__).parent/'_internal'))/'tools'/f'{name}.exe'
    if getattr(sys,'frozen',False):
        if not bundle.is_file():raise Failure('ffmpeg_missing' if name=='ffmpeg' else 'ffprobe_missing')
        return str(bundle)
    if bundle.is_file():return str(bundle)
    private=HOME/'tools'/f'{name}.exe'
    found=str(private) if private.is_file() else shutil.which(name)
    if not found:
        candidates=[Path(os.environ.get('LOCALAPPDATA',''))/'Microsoft/WinGet/Links'/f'{name}.exe']
        if name=='ffprobe' and shutil.which('ffmpeg'): candidates.insert(0,Path(shutil.which('ffmpeg')).with_name('ffprobe.exe'))
        found=next((str(p) for p in candidates if p.is_file()),None)
    if not found: raise Failure('ffmpeg_missing' if name=='ffmpeg' else 'ffprobe_missing')
    return found

class Host:
    def __init__(self, config, emit):
        self.config=config; self.emit=emit; self.cancel=threading.Event(); self.plans={}; self.busy=False; self.lock=threading.Lock(); self.connection=None; self.process=None
    def check(self):
        if self.cancel.is_set():
            if self.process and self.process.poll() is None: self.process.kill(); self.process.wait()
            raise Failure('cancelled')
    def validate(self,url,allowed):
        if not isinstance(url,str) or any(ord(c)<33 for c in url):raise Failure('unsafe_url')
        u=urlsplit(url)
        if len(url)>8192 or u.scheme not in ('http','https') or not u.hostname or u.username or u.password or u.fragment: raise Failure('unsafe_url')
        host=u.hostname.lower()
        if any(host==d or host.endswith('.'+d) for d in ('youtube.com','youtu.be','youtube-nocookie.com','googlevideo.com')): raise Failure('excluded')
        if f'{u.scheme}://{host}/*' not in allowed:
            error=Failure('permission_required'); error.requiredOrigin=f'{u.scheme}://{host}/*'; raise error
        addresses=socket.getaddrinfo(host,u.port or (443 if u.scheme=='https' else 80),type=socket.SOCK_STREAM)
        ips=[x[4][0] for x in addresses]
        if not ips: raise Failure('network')
        for address in ips:
            ip=ipaddress.ip_address(address)
            if not ip.is_global and not (self.config.get('allowLoopback') and ip.is_loopback): raise Failure('private_address')
        return u,ips[0]
    def response(self,url,allowed,span=None):
        for _ in range(4):
            self.check(); u,ip=self.validate(url,allowed); port=u.port or (443 if u.scheme=='https' else 80)
            # Pin the checked address. TLS still validates the actual hostname.
            conn=http.client.HTTPConnection(ip,port,timeout=10)
            if u.scheme=='https':
                conn.connect();conn.sock=ssl.create_default_context().wrap_socket(conn.sock,server_hostname=u.hostname,do_handshake_on_connect=False)
                try:conn.sock.do_handshake()
                except ssl.SSLCertVerificationError as error:
                    try:chain=conn.sock.get_unverified_chain()
                    except (ValueError,ssl.SSLError):chain=[]
                    conn.close()
                    if error.verify_code not in (20,21) or not chain or not refresh_windows_certificate_chain(chain[0]):raise Failure('network') from None
                    self.check();conn=http.client.HTTPConnection(ip,port,timeout=10);conn.connect()
                    try:conn.sock=ssl.create_default_context().wrap_socket(conn.sock,server_hostname=u.hostname)
                    except ssl.SSLCertVerificationError:
                        conn.close();raise Failure('network') from None
                if os.name=='nt' and not refresh_windows_certificate_chain(conn.sock.getpeercert(binary_form=True)):
                    conn.close();raise Failure('network')
            self.connection=conn
            headers={'Host':u.netloc,'User-Agent':'Hamage/0.4','Accept-Encoding':'identity'}
            if span: headers['Range']=f'bytes={span[0]}-{span[0]+span[1]-1}'
            conn.request('GET',(u.path or '/')+('?' + u.query if u.query else ''),headers=headers)
            r=conn.getresponse()
            if r.status in (301,302,303,307,308):
                location=r.getheader('Location'); conn.close()
                if not location: raise Failure('network')
                url=urljoin(url,location); continue
            if r.status not in (200,206) or span and r.status!=206: conn.close(); raise Failure('access_denied' if r.status in (401,403) else 'network')
            if span:
                expected=f'bytes {span[0]}-{span[0]+span[1]-1}/'
                if not r.getheader('Content-Range','').startswith(expected): conn.close(); raise Failure('unsupported_range')
            if r.getheader('Content-Encoding','identity') not in ('','identity'): conn.close(); raise Failure('network')
            return r,conn,url
        raise Failure('redirect_limit')
    def playlist(self,url,allowed):
        r,c,final=self.response(url,allowed)
        try:
            data=r.read(MAX_PLAYLIST+1)
            if len(data)>MAX_PLAYLIST: raise Failure('limit')
            return parse(data.decode('utf-8-sig'),final)
        finally: c.close(); self.connection=None
    def analyze(self,url,allowed,depth=0):
        if depth>3: raise Failure('playlist_depth')
        p=self.playlist(url,allowed)
        if 'segments' in p: return [{'url':url,'width':None,'height':None,'audioUrl':None,'duration':p['duration']}]
        result=[]
        for variant in p['variants']:
            audios=[a for a in p['audio'] if a.get('GROUP-ID')==variant['audioGroup']]
            audio=next((a for a in audios if a.get('DEFAULT')=='YES'),audios[0] if audios else None)
            for child in self.analyze(variant['url'],allowed,depth+1):
                child.update(width=variant['width'] or child['width'],height=variant['height'] or child['height'])
                if audio:
                    ap=self.playlist(audio['url'],allowed)
                    if 'segments' not in ap: raise Failure('unsupported_audio')
                    child['audioUrl']=audio['url']
                result.append(child)
                if len(result)>16: raise Failure('limit')
        return result
    def progress(self,**extra):
        now=time.monotonic()
        if now-self.last_emit<0.25 and not extra.get('force'): return
        elapsed=max(now-self.started,0.01)
        self.speed_points.append((now,self.received))
        while len(self.speed_points)>2 and self.speed_points[1][0]<now-1: self.speed_points.popleft()
        speed=(self.received-self.speed_points[0][1])/max(now-self.speed_points[0][0],0.01)
        fraction=self.done/max(self.total,1)
        self.emit({'event':'progress','jobId':self.job,'stage':'downloading','percent':round(fraction*95,2),'bytes':self.received,'speed':round(speed),'eta':round(elapsed*(self.total-self.done)/self.done) if self.done else None,'progressBasis':'segments',**{k:v for k,v in extra.items() if k!='force'}}); self.last_emit=now; self.last_bytes=self.received; self.last_speed_time=now
    def transfer(self,url,span,path,allowed,append=False):
        r,c,_=self.response(url,allowed,span); n=0
        try:
            with open(path,'ab' if append else 'wb') as f:
                while True:
                    self.check(); chunk=r.read(65536)
                    if not chunk: break
                    n+=len(chunk); self.received+=len(chunk)
                    if self.received>MAX_BYTES: raise Failure('limit')
                    f.write(chunk); self.progress()
            expected=span[1] if span else int(r.getheader('Content-Length')) if r.getheader('Content-Length','').isdigit() else None
            if expected is not None and expected!=n: raise Failure('truncated')
        finally: c.close(); self.connection=None
    def local_playlist(self,p,folder,prefix,allowed):
        lines=['#EXTM3U','#EXT-X-VERSION:7','#EXT-X-TARGETDURATION:'+str(max(1,math.ceil(max(s['duration'] for s in p['segments']))))]; last_init=None
        for index,s in enumerate(p['segments']):
            self.check()
            if s['disc']: lines.append('#EXT-X-DISCONTINUITY')
            if s['init'] and s['init']!=last_init:
                init=s['init']; span=None
                if init['range']:
                    m=re.fullmatch(r'(\d+)@(\d+)',init['range'])
                    if not m: raise Failure('unsupported_range')
                    span=(int(m[2]),int(m[1]))
                name=f'{prefix}-init-{index}.mp4'; self.transfer(init['url'],span,folder/name,allowed); lines.append(f'#EXT-X-MAP:URI="{name}"'); last_init=init
            name=f'{prefix}-{index}.m4s' if s['init'] else f'{prefix}-{index}.ts'
            self.transfer(s['url'],s['range'],folder/name,allowed); lines.extend([f"#EXTINF:{s['duration']},",name]); self.done+=1; self.progress(force=True)
        lines.append('#EXT-X-ENDLIST'); target=folder/f'{prefix}.m3u8'; target.write_text('\n'.join(lines),encoding='utf-8'); return target
    def download(self,plan,title):
        ffmpeg=find_tool('ffmpeg'); ffprobe=find_tool('ffprobe'); allowed=plan['allowed']
        vp=self.playlist(plan['url'],allowed); ap=self.playlist(plan['audioUrl'],allowed) if plan.get('audioUrl') else None
        if 'segments' not in vp or ap and 'segments' not in ap: raise Failure('playlist_changed')
        self.job=uuid.uuid4().hex; self.received=0; self.done=0; self.total=len(vp['segments'])+(len(ap['segments']) if ap else 0); self.started=time.monotonic(); self.last_emit=0; self.last_bytes=0; self.last_speed_time=self.started; self.speed_points=deque([(self.started,0)])
        self.emit({'event':'progress','jobId':self.job,'stage':'starting','percent':0})
        output=Path.home()/'Downloads'/'Hamage'; output.mkdir(parents=True,exist_ok=True)
        final=output/f'{safe_name(title)}-{self.job[:8]}.mp4'; partial=None
        try:
            with tempfile.TemporaryDirectory(prefix='hamage-hls-') as tmp:
                folder=Path(tmp); video=self.local_playlist(vp,folder,'video',allowed); audio=self.local_playlist(ap,folder,'audio',allowed) if ap else None
                fd,part=tempfile.mkstemp(prefix='.hamage-',suffix='.mp4',dir=output); os.close(fd); partial=Path(part)
                command=[ffmpeg,'-nostdin','-v','error','-y','-protocol_whitelist','file','-allowed_extensions','ALL','-i',str(video)]
                if audio: command+=['-protocol_whitelist','file','-allowed_extensions','ALL','-i',str(audio)]
                command+=['-map','0:v:0','-map','1:a:0' if audio else '0:a:0?','-c','copy','-movflags','+faststart',str(partial)]
                self.emit({'event':'progress','jobId':self.job,'stage':'merging','percent':95,'speed':None,'eta':None})
                self.process=OwnedProcess(command,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=FLAGS)
                deadline=time.monotonic()+1800
                while self.process.poll() is None:
                    self.check()
                    if time.monotonic()>deadline:
                        self.process.kill(); self.process.wait(); raise Failure('merge_timeout')
                    self.cancel.wait(0.15)
                if self.process.returncode: raise Failure('merge_failed')
                self.process=None; self.check()
                probe=run_owned([ffprobe,'-v','error','-show_streams','-show_format','-of','json',str(partial)],capture_output=True,timeout=30,creationflags=FLAGS)
                if probe.returncode: raise Failure('verification_failed')
                info=json.loads(probe.stdout); streams=info.get('streams',[])
                if not any(s.get('codec_type')=='video' for s in streams) or ap and not any(s.get('codec_type')=='audio' for s in streams): raise Failure('verification_failed')
                duration=float(info['format']['duration'])
                if not math.isfinite(duration) or abs(duration-vp['duration'])>max(1,vp['duration']*0.03): raise Failure('verification_failed')
                from security import publish_no_replace
                self.check(); publish_no_replace(partial,final); partial=None
            return {'jobId':self.job,'stage':'complete','percent':100,'fileName':final.name,'directory':str(output),'duration':duration,'size':final.stat().st_size}
        finally:
            if self.process and self.process.poll() is None: self.process.kill(); self.process.wait()
            self.process=None
            if partial: partial.unlink(missing_ok=True)
    def task(self,m):
        try:
            if m['op']=='analyze':
                find_tool('ffmpeg'); find_tool('ffprobe'); plans=self.analyze(m['url'],m['allowed']); result=[]
                self.plans.clear()
                seen=set()
                for plan in plans:
                    identity=(plan['url'],plan['audioUrl'])
                    if identity in seen: continue
                    seen.add(identity)
                    token=uuid.uuid4().hex; self.plans[token]={**plan,'allowed':m['allowed'],'created':time.monotonic()}; result.append({k:plan[k] for k in ('width','height','duration')}|{'planId':token,'separateAudio':bool(plan['audioUrl'])})
                value={'variants':result,'ffmpeg':True}
            elif m['op']=='download':
                plan=self.plans.get(m.get('planId'))
                if not plan or time.monotonic()-plan['created']>1800: raise Failure('analyze_again')
                plan={**plan,'allowed':[o for o in plan['allowed'] if o in m.get('allowed',[])]}
                value=self.download(plan,m.get('title','Video'))
            else: raise Failure('invalid_command')
            self.emit({'requestId':m['requestId'],'ok':True,**value})
        except Exception as e:
            self.emit({'requestId':m.get('requestId'),'ok':False,'error':'cancelled' if self.cancel.is_set() else str(e) if isinstance(e,Failure) else 'native_failed',**({'requiredOrigin':e.requiredOrigin} if hasattr(e,'requiredOrigin') else {})})
        finally:
            with self.lock: self.busy=False
    def receive(self,m):
        if not isinstance(m,dict) or not isinstance(m.get('requestId'),str): return
        if m.get('op')=='cancel':
            self.cancel.set()
            if self.connection:
                try: self.connection.close()
                except Exception: pass
            self.emit({'requestId':m['requestId'],'ok':True}); return
        with self.lock:
            if self.busy: self.emit({'requestId':m['requestId'],'ok':False,'error':'busy'}); return
            self.busy=True; self.cancel.clear()
        threading.Thread(target=self.task,args=(m,),daemon=False).start()

def main():
    if len(sys.argv)>1 and sys.argv[1].startswith('--'):
        from install_common import install,uninstall
        source=Path(sys.executable) if getattr(sys,'frozen',False) else HOME/'HamageNative.exe'
        if sys.argv[1]=='--install':install(source)
        elif sys.argv[1]=='--install-test':install(source,True,sys.argv[2] if len(sys.argv)>2 else None)
        elif sys.argv[1]=='--uninstall':uninstall()
        return
    if os.name=='nt':
        import msvcrt
        msvcrt.setmode(sys.stdin.fileno(),os.O_BINARY); msvcrt.setmode(sys.stdout.fileno(),os.O_BINARY)
    try:
        config=json.loads((HOME/'config.json').read_text())
        if len(sys.argv)<2 or sys.argv[1] not in config['allowedOrigins']: return
    except Exception: return
    from artifacts import recover
    from install_common import target
    recover(target())
    lock=threading.Lock()
    def emit(message):
        data=json.dumps(message,ensure_ascii=False,allow_nan=False).encode('utf-8')
        with lock:
            try: sys.stdout.buffer.write(struct.pack('<I',len(data))+data); sys.stdout.buffer.flush()
            except (BrokenPipeError,OSError): pass
    from engine import Coordinator
    host=Coordinator(config,emit)
    try:
        while True:
            header=sys.stdin.buffer.read(4)
            if len(header)!=4: break
            length=struct.unpack('<I',header)[0]
            if not 0<length<=65536: break
            data=sys.stdin.buffer.read(length)
            if len(data)!=length: break
            try: host.receive(json.loads(data))
            except Exception: break
    finally: host.shutdown()

if __name__=='__main__': main()
