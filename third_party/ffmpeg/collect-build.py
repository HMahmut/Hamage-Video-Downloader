"""Collect evidence from the actual build, not just requested configure flags."""
from pathlib import Path
import subprocess,json,hashlib,re,shutil
OUT=Path(__file__).resolve().parent;ROOT=Path('C:/HamageFFBuild');OBJ=ROOT/'build/obj/ffmpeg';TOOLS=ROOT/'opt/hamage/bin'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(args):
 p=subprocess.run([str(x) for x in args],capture_output=True,text=True,encoding='utf-8',errors='replace');assert p.returncode==0,(args,p.stderr);return p.stdout+p.stderr
evidence=OUT/'build-evidence';evidence.mkdir(exist_ok=True)
files={};imports={};network_rejection={}
for name in ['ffmpeg','ffprobe']:
 exe=TOOLS/(name+'.exe');files[exe.name]={'sha256':sha(exe),'bytes':exe.stat().st_size}
 for flag in ['-version','-buildconf','-L','-protocols','-formats','-encoders','-decoders','-hwaccels']:
  if name=='ffprobe' and flag=='-hwaccels':continue
  (evidence/(name+flag+'.txt')).write_text(run([exe,'-hide_banner',flag]),encoding='utf-8')
 pe=run([ROOT/'ucrt64/bin/objdump.exe','-p',exe]);(evidence/(name+'-pe.txt')).write_text(pe,encoding='utf-8')
 imports[name]=re.findall(r'DLL Name:\s*(\S+)',pe)
 assert not any(re.search(r'msys-|libgcc|libstdc|libwinpthread|libssl|libcrypto|libxml|gnutls',x,re.I) for x in imports[name]),imports
 for ext in ['map']:
  shutil.copy2(OBJ/(name+'.'+ext),evidence/(name+'.'+ext))
 command=[exe,'-v','error','-i','http://127.0.0.1:18769/original.mp4']
 if name=='ffmpeg':command+=['-f','null','-']
 negative=subprocess.run([str(x) for x in command],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=10)
 assert negative.returncode!=0 and 'Protocol not found' in negative.stderr,negative.stderr
 network_rejection[name]={'exitCode':negative.returncode,'protocolNotFound':True}
for f in ['config.h','config_components.h','ffbuild/config.mak','ffbuild/config.log']:
 shutil.copy2(OBJ/f,evidence/Path(f).name)
config=(OBJ/'config.h').read_text(errors='replace')+'\n'+(OBJ/'config_components.h').read_text(errors='replace')
enabled=[m.group(1) for m in re.finditer(r'^#define (CONFIG_\w+) 1$',config,re.M)]
for bad in ['CONFIG_NETWORK','CONFIG_LIBXML2','CONFIG_GNUTLS','CONFIG_OPENSSL','CONFIG_LIBFONTCONFIG','CONFIG_ICONV','CONFIG_LIBFREETYPE','CONFIG_LIBASS','CONFIG_LZMA','CONFIG_FFPLAY','CONFIG_AVDEVICE']:
 assert bad not in enabled,bad
protocols=[x for x in enabled if x.endswith('_PROTOCOL')];assert protocols==['CONFIG_FILE_PROTOCOL'],protocols
for required in ['LIBX264_ENCODER','LIBVPX_VP9_ENCODER','LIBOPUS_ENCODER','LIBMP3LAME_ENCODER','AAC_ENCODER','PCM_S16LE_ENCODER','HLS_DEMUXER','MOV_DEMUXER','MATROSKA_DEMUXER']:
 assert 'CONFIG_'+required in enabled,required
linked=[]
maps='\n'.join((OBJ/(n+'.map')).read_text(errors='replace') for n in ['ffmpeg','ffprobe'])
paths=set(re.findall(r'^LOAD (.+?\.(?:a|o))\s*$',maps,re.M))
for raw in sorted(paths):
 if raw.startswith('C:') or raw.startswith('c:'):p=Path(raw)
 elif raw.startswith('/opt/'):p=ROOT/raw.lstrip('/')
 elif raw.startswith('/ucrt64/'):p=ROOT/raw.lstrip('/')
 elif raw.startswith('/build/'):p=ROOT/raw.lstrip('/')
 else:p=OBJ/raw
 if p.is_file():linked.append({'file':raw.replace('C:/HamageFFBuild','${BUILD_ROOT}'),'sha256':sha(p),'bytes':p.stat().st_size})
 else:raise RuntimeError('Unresolved linked input: '+raw)
license_dir=OUT/'licenses';license_dir.mkdir(exist_ok=True)
patterns={'ffmpeg':['LICENSE.md','COPYING*'],'x264':['COPYING'],'libvpx':['LICENSE','PATENTS'],'opus':['COPYING'],'lame':['COPYING'],'dav1d':['COPYING'],'zlib':['LICENSE','README'],'bzip2':['LICENSE']}
for component,globs in patterns.items():
 dest=license_dir/component;dest.mkdir(exist_ok=True)
 for pattern in globs:
  for p in (ROOT/'build/src'/component).glob(pattern):shutil.copy2(p,dest/p.name)
 assert list(dest.iterdir()),component
record={'build':'hamage-minimal-b19b76de5528','files':files,'dllImports':imports,'enabledConfig':sorted(set(enabled)),'protocols':protocols,'networkProtocolNegativeTests':network_rejection,'linkedInputs':linked,'linkedInputsScope':'LOAD inputs from linker maps, including import libraries; an archive listed here is not necessarily fully pulled into the executable.','sourceLockSHA256':sha(OUT/'source-lock.json'),'toolchainLockSHA256':sha(OUT/'toolchain-lock.json'),'recipeSHA256':sha(OUT/'build-minimal.sh'),'buildRoot':'C:/HamageFFBuild','sourceDateEpoch':1795818379,'reproducibility':'Pinned recipe and inputs; independent clean full rebuild has not yet been compared.'}
(OUT/'tools-manifest.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
shutil.copytree(ROOT/'build/logs',OUT/'build-logs',dirs_exist_ok=True)
print(json.dumps({'files':files,'imports':imports,'linkedInputs':len(linked),'protocols':protocols},indent=2))
