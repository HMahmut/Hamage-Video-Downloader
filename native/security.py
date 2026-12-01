"""Protocol boundaries and exclusive output publication; Windows x64 release."""
import os,re
from pathlib import Path
def valid_message(m):
 if not isinstance(m,dict) or not isinstance(m.get('requestId'),str) or not re.fullmatch(r'[A-Za-z0-9-]{1,64}',m['requestId']):return False
 op=m.get('op');fields={'analyze':{'url','kind','allowed'},'download':{'planId','jobId','title','format','allowed','audioId'},'cancel':{'jobId'},'status':set(),'chooseFolder':set(),'openFolder':{'fileId'}}
 if not isinstance(op,str) or op not in fields or set(m)-fields[op]-{'op','requestId'}:return False
 if op in ('analyze','download'):
  allowed=m.get('allowed')
  if not isinstance(allowed,list) or len(allowed)>64 or any(not isinstance(s,str) or len(s)>300 or not re.fullmatch(r'https?://[a-zA-Z0-9.-]+/\*',s) for s in allowed):return False
 if op=='analyze':
  if not isinstance(m.get('url'),str) or not 0<len(m['url'])<=8192 or any(ord(c)<33 for c in m['url']):return False
  if m.get('kind','HLS') not in ('HLS','DASH','MP4','WEBM','DIRECT'):return False
 if op in ('download','cancel') and not re.fullmatch(r'[A-Za-z0-9-]{1,64}',m.get('jobId','') if isinstance(m.get('jobId',''),str) else ''):return False
 if op=='download':
  if not isinstance(m.get('planId'),str) or not re.fullmatch(r'[a-f0-9]{32}',m['planId']):return False
  if not isinstance(m.get('title','Video'),str) or len(m.get('title','Video'))>180:return False
  if m.get('format','mp4') not in ('mp4','webm','mp3','m4a','wav'):return False
  if m.get('audioId') is not None and (not isinstance(m['audioId'],str) or len(m['audioId'])>128):return False
 if op=='openFolder' and (not isinstance(m.get('fileId'),str) or not re.fullmatch(r'[a-f0-9]{32}',m['fileId'])):return False
 return True
def publish_no_replace(partial,final):
 partial=Path(partial);final=Path(final)
 if os.name=='nt':os.rename(partial,final) # Windows fails atomically if destination exists.
 else:os.link(partial,final);partial.unlink()
