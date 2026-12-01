from pathlib import Path
import json,tarfile,hashlib,shutil,sys,platform
OUT=Path(__file__).resolve().parent;ENV=Path('C:/HamageFFBuild')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  while b:=f.read(1048576):h.update(b)
 return h.hexdigest()
def fields(path):
 rows={};key=None
 for line in path.read_text(encoding='utf-8').splitlines():
  if line.startswith('%') and line.endswith('%'):key=line.strip('%');rows[key]=[]
  elif line and key:rows[key].append(line)
 return rows
cached={}
for p in (ENV/'var/cache/pacman/pkg').glob('*.pkg.tar.zst'):
 with tarfile.open(p,mode='r:zst') as t:
  info=t.extractfile('.PKGINFO').read().decode();meta={}
  for line in info.splitlines():
   if ' = ' in line:
    k,v=line.split(' = ',1);meta.setdefault(k,[]).append(v)
  build=t.extractfile('.BUILDINFO').read().decode() if '.BUILDINFO' in t.getnames() else ''
 record={'file':p.name,'sha256':sha(p),'bytes':p.stat().st_size,'package':meta.get('pkgname',[''])[0],'version':meta.get('pkgver',[''])[0],'license':meta.get('license',[]),'upstream':meta.get('url',[]),'base':meta.get('pkgbase',[]),'source':'https://repo.msys2.org/'+('mingw/ucrt64/' if p.name.startswith('mingw-w64-ucrt-') else 'msys/x86_64/')+p.name,'signatureVerifiedDuringPacmanInstall':True}
 if (sig:=p.with_suffix(p.suffix+'.sig')).exists():record['signatureSHA256']=sha(sig)
 for line in build.splitlines():
  if line.startswith('pkgbuild_sha256sum = '):record['pkgbuildSHA256']=line.split(' = ',1)[1]
 cached[(record['package'],record['version'])]=record
base=json.loads((OUT/'msys2-bootstrap-fixed.json').read_text(encoding='utf-8'))
packages=[]
for desc in sorted((ENV/'var/lib/pacman/local').glob('*/desc')):
 f=fields(desc);name=f['NAME'][0];ver=f['VERSION'][0]
 row={'name':name,'version':ver,'licenses':f.get('LICENSE',[]),'upstream':f.get('URL',[])}
 if (name,ver) in cached:row['archive']=cached[(name,ver)]
 else:row['bootstrapBundleSHA256']=base['asset']['digest'].removeprefix('sha256:');row['bootstrapBundleURL']=base['asset']['browser_download_url']
 packages.append(row)
libs=[]
for pattern in ['ucrt64/lib/gcc/*/*/libgcc.a','ucrt64/lib/gcc/*/*/libgcc_eh.a','ucrt64/lib/gcc/*/*/libstdc++.a','ucrt64/lib/libwinpthread.a','ucrt64/*/lib/libmingw32.a','ucrt64/*/lib/libmingwex.a','ucrt64/lib/libmingw32.a','ucrt64/lib/libmingwex.a']:
 for p in ENV.glob(pattern):libs.append({'file':p.relative_to(ENV).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size,'role':'Toolchain-provided static runtime; linker use must be checked, not a codec dependency'})
licenses=OUT/'toolchain-license-notices';licenses.mkdir(exist_ok=True)
for folder in [ENV/'ucrt64/share/licenses'/n for n in ['gcc','libgcc','libstdc++','headers','crt','winpthreads','libwinpthread']]:
 if folder.is_dir():shutil.copytree(folder,licenses/folder.name,dirs_exist_ok=True)
(OUT/'toolchain-lock.json').write_text(json.dumps({'scope':'Build tools; not copied into application. Initial packages anchored by official base archive SHA; additional packages by individual signed archive SHA.','packages':packages,'staticRuntimeArchives':libs,'manifestCollectorPython':sys.version,'manifestCollectorPythonExeSHA256':sha(sys.executable)},indent=2)+'\n',encoding='utf-8')
print('Locked',len(packages),'build packages,',len(cached),'cached signed archives,',len(libs),'static-runtime archive records.')
