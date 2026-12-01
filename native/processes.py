"""Own only children launched here. Windows closes their job on parent death."""
import os,subprocess,threading
if os.name=='nt':
 import ctypes
 from ctypes import wintypes as W
 k=ctypes.WinDLL('kernel32',use_last_error=True)
 class Basic(ctypes.Structure):
  _fields_=[('perProcess',ctypes.c_int64),('perJob',ctypes.c_int64),('flags',W.DWORD),('minWorking',ctypes.c_size_t),('maxWorking',ctypes.c_size_t),('active',W.DWORD),('affinity',ctypes.c_size_t),('priority',W.DWORD),('scheduling',W.DWORD)]
 class IO(ctypes.Structure):_fields_=[(n,ctypes.c_uint64) for n in ['readOps','writeOps','otherOps','readBytes','writeBytes','otherBytes']]
 class Limits(ctypes.Structure):_fields_=[('basic',Basic),('io',IO),('processMemory',ctypes.c_size_t),('jobMemory',ctypes.c_size_t),('peakProcess',ctypes.c_size_t),('peakJob',ctypes.c_size_t)]
 class Thread(ctypes.Structure):_fields_=[(n,W.DWORD) for n in ['size','usage','id','owner']]+[('priority',W.LONG),('delta',W.LONG),('flags',W.DWORD)]
 k.CreateJobObjectW.argtypes=[ctypes.c_void_p,W.LPCWSTR];k.CreateJobObjectW.restype=W.HANDLE
 k.SetInformationJobObject.argtypes=[W.HANDLE,ctypes.c_int,ctypes.c_void_p,W.DWORD];k.SetInformationJobObject.restype=W.BOOL
 k.AssignProcessToJobObject.argtypes=[W.HANDLE,W.HANDLE];k.AssignProcessToJobObject.restype=W.BOOL
 k.CloseHandle.argtypes=[W.HANDLE];k.CloseHandle.restype=W.BOOL
 k.CreateToolhelp32Snapshot.argtypes=[W.DWORD,W.DWORD];k.CreateToolhelp32Snapshot.restype=W.HANDLE
 k.Thread32First.argtypes=[W.HANDLE,ctypes.POINTER(Thread)];k.Thread32First.restype=W.BOOL
 k.Thread32Next.argtypes=k.Thread32First.argtypes;k.Thread32Next.restype=W.BOOL
 k.OpenThread.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenThread.restype=W.HANDLE
 k.ResumeThread.argtypes=[W.HANDLE];k.ResumeThread.restype=W.DWORD
 k.WaitForSingleObject.argtypes=[W.HANDLE,W.DWORD];k.WaitForSingleObject.restype=W.DWORD
 def resume(pid):
  snapshot=k.CreateToolhelp32Snapshot(4,0)
  if snapshot==ctypes.c_void_p(-1).value:raise ctypes.WinError(ctypes.get_last_error())
  found=False;entry=Thread();entry.size=ctypes.sizeof(entry)
  try:
   more=k.Thread32First(snapshot,ctypes.byref(entry))
   while more:
    if entry.owner==pid:
     handle=k.OpenThread(2,False,entry.id)
     if not handle:raise ctypes.WinError(ctypes.get_last_error())
     try:
      if k.ResumeThread(handle)==0xffffffff:raise ctypes.WinError(ctypes.get_last_error())
      found=True
     finally:k.CloseHandle(handle)
    more=k.Thread32Next(snapshot,ctypes.byref(entry))
   if not found:raise OSError('Child primary thread unavailable')
  finally:k.CloseHandle(snapshot)

class OwnedProcess(subprocess.Popen):
 def __init__(self,*args,**kwargs):
  self._hamage_job=None;self._child_created=False;self._job_lock=threading.Lock()
  if os.name!='nt':super().__init__(*args,**kwargs);return
  job=k.CreateJobObjectW(None,None)
  if not job:raise ctypes.WinError(ctypes.get_last_error())
  self._hamage_job=job
  try:
   limits=Limits();limits.basic.flags=0x2000 # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
   if not k.SetInformationJobObject(job,9,ctypes.byref(limits),ctypes.sizeof(limits)):raise ctypes.WinError(ctypes.get_last_error())
   kwargs['creationflags']=kwargs.get('creationflags',0)|4 # CREATE_SUSPENDED: no unowned execution window.
   super().__init__(*args,**kwargs)
   if not k.AssignProcessToJobObject(job,int(self._handle)):raise ctypes.WinError(ctypes.get_last_error())
   resume(self.pid)
   threading.Thread(target=self._watch_exit,daemon=True).start()
  except BaseException:
   if getattr(self,'_handle',None):
    self.kill();super().wait(timeout=10)
   self.close_job();raise
 def close_job(self):
  with self._job_lock:
   job=self._hamage_job;self._hamage_job=None
  if job is not None:k.CloseHandle(job)
 def _watch_exit(self):
  # Close even when a descendant inherited a stdio pipe and communicate awaits EOF.
  k.WaitForSingleObject(int(self._handle),0xffffffff);self.close_job()
 def wait(self,*args,**kwargs):
  try:return super().wait(*args,**kwargs)
  finally:
   if self.returncode is not None:self.close_job()
 def __del__(self):
  try:self.close_job()
  except Exception:pass
  super().__del__()

def run(args,*,capture_output=False,timeout=None,check=False,**kwargs):
 if capture_output:kwargs.update(stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 with OwnedProcess(args,**kwargs) as process:
  try:stdout,stderr=process.communicate(timeout=timeout)
  except subprocess.TimeoutExpired:
   process.kill();process.communicate();raise
  result=subprocess.CompletedProcess(args,process.returncode,stdout,stderr)
  if check:result.check_returncode()
  return result
