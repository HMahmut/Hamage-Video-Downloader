"""Fetch immutable upstream sources into this release's sources directory.
Run under Python 3.12+ on the build host. Does not modify system configuration.
"""
from pathlib import Path
import urllib.request,hashlib,json,tarfile,concurrent.futures,subprocess,shutil
OUT=Path(__file__).resolve().parent
ARCHIVES=OUT/'sources';ARCHIVES.mkdir(exist_ok=True)
SRC=Path('C:/HamageFFBuild/build/src');SRC.mkdir(parents=True,exist_ok=True)
LOCKED={r['name']:r for r in json.loads((OUT/'source-lock.json').read_text(encoding='utf-8')).get('sources',[])} if (OUT/'source-lock.json').exists() else {}
SOURCES=[
 {'name':'ffmpeg','version':'9.1 release branch b19b76de5528','commit':'b19b76de5528db185d0887a931957afbb16d3194','url':'https://codeload.github.com/FFmpeg/FFmpeg/tar.gz/b19b76de5528db185d0887a931957afbb16d3194','license':'GPL-2.0-or-later in this GPL-enabled build; LGPL base'},
 {'name':'libvpx','version':'1.17.0','commit':'6df3ec34557879fff673706f4a1d9fbd0f3a6f0e','url':'https://codeload.github.com/webmproject/libvpx/tar.gz/6df3ec34557879fff673706f4a1d9fbd0f3a6f0e','license':'BSD-3-Clause and patent grant'},
 {'name':'opus','version':'1.6.1','commit':'22244de5a79bd1d6d623c32e72bf1954b56235be','url':'https://downloads.xiph.org/releases/opus/opus-1.6.1.tar.gz','expectedSHA256':'6ffcb593207be92584df15b32466ed64bbec99109f007c82205f0194572411a1','license':'BSD-3-Clause and patent grants'},
 {'name':'dav1d','version':'1.5.5','commit':'6c7bee685677fd997a431302be4fea8ea4017606','url':'https://codeload.github.com/videolan/dav1d/tar.gz/6c7bee685677fd997a431302be4fea8ea4017606','license':'BSD-2-Clause'},
 {'name':'lame','version':'4.0','url':'https://downloads.sourceforge.net/project/lame/lame/4.0/lame-4.0.tar.gz','expectedSHA256':'3df5124d5ad3a98312ffd7ba6a9b36230e4f8a3e66d3ce0f425e336c32d216eb','license':'LGPL-2.0-or-later'},
 {'name':'zlib','version':'1.4','url':'https://zlib.net/zlib-1.4.tar.xz','expectedSHA256':'4f11c512053d7bab8d9e9b89bde3575add3e4c50a383b42ef6cb837035fc5a7c','license':'Zlib'},
 {'name':'bzip2','version':'1.0.8','url':'https://sourceware.org/pub/bzip2/bzip2-1.0.8.tar.gz','license':'bzip2-1.0.6 permissive license'},
]
def fetch(row):
 row=dict(row);name=row['name'];p=ARCHIVES/(name+('.tar.xz' if row['url'].endswith('.xz') else '.tar.gz'))
 if not p.exists():
  with urllib.request.urlopen(urllib.request.Request(row['url'],headers={'User-Agent':'Hamage-source-build'}),timeout=60) as response,p.open('wb') as f:
   row['downloadResolvedURL']=response.url
   while chunk:=response.read(1048576):f.write(chunk)
 row['sha256']=hashlib.sha256(p.read_bytes()).hexdigest();row['bytes']=p.stat().st_size;row['archive']='sources/'+p.name
 expected=row.get('expectedSHA256') or LOCKED.get(name,{}).get('sha256')
 if expected and row['sha256']!=expected:raise RuntimeError(name+' locked/upstream SHA mismatch')
 dest=SRC/name
 if not dest.exists():
  tmp=SRC/(name+'-unpack');tmp.mkdir(exist_ok=True)
  with tarfile.open(p) as t:t.extractall(tmp,filter='data')
  roots=list(tmp.iterdir());assert len(roots)==1 and roots[0].is_dir();roots[0].rename(dest);tmp.rmdir()
 return row
if __name__=='__main__':
 rows=[];errors=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  futures={pool.submit(fetch,s):s['name'] for s in SOURCES}
  for future in concurrent.futures.as_completed(futures):
   try:r=future.result();rows.append(r);print(r['name'],r['sha256'],flush=True)
   except Exception as e:errors.append({'name':futures[future],'error':str(e)});print(errors[-1],flush=True)
 # x264 is fetched from its canonical upstream, then archived at a fixed revision.
 try:
  git='C:/Program Files/Git/cmd/git.exe';repo=SRC/'x264-git';commit='0480cb05fa188d37ae87e8f4fd8f1aea3711f7ee';archive=ARCHIVES/'x264.tar.gz'
  if not archive.exists():
   if not repo.exists():subprocess.run([git,'clone','--depth','1','https://code.videolan.org/videolan/x264.git',str(repo)],check=True)
   subprocess.run([git,'-C',str(repo),'checkout','--detach',commit],check=True)
   actual=subprocess.check_output([git,'-C',str(repo),'rev-parse','HEAD'],text=True).strip();assert actual==commit
   subprocess.run([git,'-C',str(repo),'archive','--format=tar.gz','--prefix=x264/','-o',str(archive),commit],check=True)
  if LOCKED.get('x264'):assert hashlib.sha256(archive.read_bytes()).hexdigest()==LOCKED['x264']['sha256']
  if not (SRC/'x264').exists():
   with tarfile.open(archive) as t:t.extractall(SRC,filter='data')
  rows.append({'name':'x264','version':'upstream revision '+commit[:12],'commit':commit,'url':'https://code.videolan.org/videolan/x264.git','archive':'sources/x264.tar.gz','sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'bytes':archive.stat().st_size,'license':'GPL-2.0-or-later','archiveMethod':'git archive --format=tar.gz --prefix=x264/ COMMIT'})
 except Exception as e:errors.append({'name':'x264','error':str(e)})
 (OUT/'source-lock.json').write_text(json.dumps({'sources':sorted(rows,key=lambda r:r['name']),'errors':errors},indent=2)+'\n',encoding='utf-8')
 if errors:raise SystemExit(1)
