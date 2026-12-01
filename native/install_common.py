import os,sys,json,shutil,hashlib
from pathlib import Path
from identity import EXTENSION_ID
from artifacts import Workspace,_safe_tree
NAME='com.hamage.video_downloader'
def target():return Path(os.environ['LOCALAPPDATA'])/'HamageVideoDownloader-v0.4'

def bundle_digest(source):
 source=Path(source);internal=source.parent/'_internal'
 if not internal.is_dir() or internal.is_symlink() or getattr(internal,'is_junction',lambda:False)() or not _safe_tree(internal):raise RuntimeError('Complete safe native runtime required')
 digest=hashlib.sha256()
 for file in [source,*sorted(p for p in internal.rglob('*') if p.is_file())]:
  if file.is_symlink() or getattr(file,'is_junction',lambda:False)():raise RuntimeError('Unsafe runtime file')
  digest.update(file.relative_to(source.parent).as_posix().encode());digest.update(hashlib.sha256(file.read_bytes()).digest())
 return digest.hexdigest()
def install(source,loopback=False,test_directory=None):
 import winreg
 folder=target();folder.mkdir(parents=True,exist_ok=True);source=Path(source)
 full_digest=hashlib.sha256(source.read_bytes()).hexdigest();digest=full_digest[:12];binary=folder/f'HamageNative-{digest}.exe'
 if binary.exists() and hashlib.sha256(binary.read_bytes()).hexdigest()!=full_digest:raise RuntimeError('Installed helper integrity check failed')
 expected=bundle_digest(source);runtime=folder/('runtime-'+expected[:12]);binary=runtime/'HamageNative.exe'
 if not runtime.exists():
  with Workspace(folder) as stage:
   bundle=stage/'bundle';bundle.mkdir();shutil.copy2(source,bundle/'HamageNative.exe');shutil.copytree(source.parent/'_internal',bundle/'_internal')
   if bundle_digest(bundle/'HamageNative.exe')!=expected:raise RuntimeError('Copied runtime integrity check failed')
   try:bundle.rename(runtime)
   except FileExistsError:pass
 if bundle_digest(binary)!=expected:raise RuntimeError('Installed runtime integrity check failed')
 config={'allowedOrigins':[f'chrome-extension://{EXTENSION_ID}/'],'allowLoopback':bool(loopback)}
 if test_directory and loopback:config['testDirectory']=str(Path(test_directory).resolve())
 (folder/'config.json').write_text(json.dumps(config),encoding='utf-8')
 manifest=folder/(NAME+'.json');manifest.write_text(json.dumps({'name':NAME,'description':'Hamage Video Downloader media helper','path':str(binary),'type':'stdio','allowed_origins':config['allowedOrigins']}),encoding='utf-8')
 backup_path=folder/'registration-backup.json'
 try:backup=json.loads(backup_path.read_text(encoding='utf-8'))
 except Exception:backup={}
 for browser in ['Google\\Chrome','Microsoft\\Edge']:
  try:
   with winreg.OpenKey(winreg.HKEY_CURRENT_USER,f'Software\\{browser}\\NativeMessagingHosts\\{NAME}') as old:
    previous=winreg.QueryValueEx(old,'')[0]
    if previous!=str(manifest) and Path(previous).is_file():backup[browser]=previous
  except FileNotFoundError:pass
  with winreg.CreateKey(winreg.HKEY_CURRENT_USER,f'Software\\{browser}\\NativeMessagingHosts\\{NAME}') as key:winreg.SetValueEx(key,'',0,winreg.REG_SZ,str(manifest))
 backup_path.write_text(json.dumps(backup),encoding='utf-8')
 return str(folder)
def uninstall():
 import winreg
 try:backup=json.loads((target()/'registration-backup.json').read_text(encoding='utf-8'))
 except Exception:backup={}
 for browser in ['Google\\Chrome','Microsoft\\Edge']:
  path=f'Software\\{browser}\\NativeMessagingHosts\\{NAME}'
  try:
   with winreg.OpenKey(winreg.HKEY_CURRENT_USER,path) as key:current=winreg.QueryValueEx(key,'')[0]
   if current!=str(target()/(NAME+'.json')):continue
   if backup.get(browser) and Path(backup[browser]).is_file():
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,path) as key:winreg.SetValueEx(key,'',0,winreg.REG_SZ,backup[browser])
   else:winreg.DeleteKey(winreg.HKEY_CURRENT_USER,path)
  except FileNotFoundError:pass
