"""Recover only owned, unlocked download workspaces; no source URLs are stored."""
import os,re,shutil,uuid
from itertools import islice
from pathlib import Path

MAGIC=b'HAMAGE-ARTIFACTS-1\n'

def _linked(path):
    return path.is_symlink() or getattr(path,'is_junction',lambda:False)()

def _lock(file):
    file.seek(0)
    if os.name=='nt':
        import msvcrt
        msvcrt.locking(file.fileno(),msvcrt.LK_NBLCK,1)
    else:
        import fcntl
        fcntl.flock(file.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)

def _safe_tree(folder):
    for parent,dirs,files in os.walk(folder,followlinks=False):
        if any(_linked(Path(parent)/name) for name in dirs+files):return False
    return True

def _clear(folder):
    # Keep ownership/locking metadata if an orphaned encoder still holds a file.
    for item in folder.iterdir():
        if item.name=='.lock':continue
        if item.is_dir():shutil.rmtree(item)
        else:item.unlink()

def recover(output):
    root=Path(output)/'.hamage-work'
    if not root.is_dir() or _linked(root):return
    try:folders=list(islice(root.iterdir(),128))
    except OSError:return
    for folder in folders:
        if not re.fullmatch('[a-f0-9]{32}',folder.name) or _linked(folder) or not folder.is_dir():continue
        guard=folder/'.lock'
        if _linked(guard):continue
        try:
            with guard.open('r+b') as lock:
                _lock(lock)
                if lock.read(len(MAGIC)+1)!=MAGIC or not _safe_tree(folder):continue
                _clear(folder)
            guard.unlink();folder.rmdir()
        except OSError:continue # Active workers and temporarily locked files are preserved.
    try:root.rmdir()
    except OSError:pass

class Workspace:
    def __init__(self,output):self.output=Path(output);self.guard=None;self.folder=None
    def __enter__(self):
        recover(self.output)
        root=self.output/'.hamage-work';root.mkdir(parents=True,exist_ok=True)
        if _linked(root):raise OSError('Unsafe workspace root')
        self.folder=root/uuid.uuid4().hex;self.folder.mkdir()
        self.guard=(self.folder/'.lock').open('x+b');self.guard.write(MAGIC);self.guard.flush();_lock(self.guard)
        return self.folder
    def __exit__(self,*args):
        clean=False
        try:
            if self.folder and _safe_tree(self.folder):_clear(self.folder);clean=True
        except OSError:pass
        finally:
            if self.guard:self.guard.close()
        if clean:
            try:
                (self.folder/'.lock').unlink();self.folder.rmdir();self.folder.parent.rmdir()
            except OSError:pass
