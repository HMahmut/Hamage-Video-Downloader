import {nativeCall,setNativeProgress} from './native.js';
const active=new Set(['preparing','starting','downloading','merging','encoding']);
let serial=Promise.resolve(),pumping=false;
async function lock(fn){const old=serial;let release;serial=new Promise(r=>{release=r;});await old;try{return await fn();}finally{release();}}
const key=id=>'task:'+id;
async function tasks(){return Object.entries(await chrome.storage.session.get(null)).filter(([k])=>k.startsWith('task:')).map(([,v])=>v);}
async function update(id,patch){return lock(async()=>{const k=key(id),t=(await chrome.storage.session.get(k))[k];if(!t)return null;if(t.stage==='cancelled'&&patch.stage!=='queued')return t;const next={...t,...patch};await chrome.storage.session.set({[k]:next,[`job:${t.tabId}`]:next});return next;});}
async function finish(id,patch){const before=(await chrome.storage.session.get(key(id)))[key(id)];const t=await update(id,patch);if(t&&['complete','error','cancelled'].includes(t.stage))await lock(async()=>{const {history=[]}=await chrome.storage.local.get('history');await chrome.storage.local.set({history:[clean(t),...history.filter(x=>x.id!==id)].slice(0,100)});});if(t?.stage==='complete')await chrome.storage.session.set({[key(t.id)]:clean(t)});const completed=(await tasks()).filter(x=>x.stage==='complete').sort((a,b)=>b.created-a.created);if(completed.length>100)await chrome.storage.session.remove(completed.slice(100).map(x=>key(x.id)));if(t&&before?.stage!==t.stage&&['complete','error'].includes(t.stage)){const settings=await chrome.storage.local.get('language');const tr=(settings.language||chrome.i18n.getUILanguage()).startsWith('tr');await chrome.storage.local.set({lastNotice:{stage:t.stage,time:Date.now()}});await chrome.action.setBadgeText({text:t.stage==='complete'?'✓':'!'});await chrome.action.setBadgeBackgroundColor({color:t.stage==='complete'?'#087453':'#ab263c'});await chrome.action.setTitle({title:t.stage==='complete'?(tr?'İndirme tamamlandı':'Download completed'):(tr?'İndirme başarısız':'Download failed')});}void pump();}
function clean(t){const {id,title,stage,percent,speed,eta,format,created,fileName,fileId,downloadId,directory,error,encoded,kind,tabId,size,bytes}=t;return {id,title,stage,percent,speed,eta,format,created,fileName,fileId,downloadId,directory,error,encoded,kind,tabId,size,bytes};}
setNativeProgress(async m=>{await update(m.jobId,m);});
async function allowed(t){const tab=await chrome.tabs.get(t.tabId);if(tab.url!==t.page)throw Error('source_changed');const origins=(await chrome.permissions.getAll()).origins||[];return t.allowed.filter(o=>o===t.pageOrigin||origins.includes(o));}
async function run(t){
 try{
  const origins=await allowed(t);
  if(t.kind==='direct'){
   const id=await chrome.downloads.download({url:t.url,filename:`Hamage/${t.title.replace(/[<>:"/\\|?*\x00-\x1f]/g,' ').slice(0,100)||'Video'}-${t.id.slice(0,8)}.${t.sourceKind.toLowerCase()}`,saveAs:true,conflictAction:'uniquify'});
   const current=(await chrome.storage.session.get(key(t.id)))[key(t.id)];if(!current||current.stage==='cancelled'){try{await chrome.downloads.cancel(id);}catch{}return;}
   await update(t.id,{downloadId:id,stage:'downloading',sampleTime:Date.now(),bytes:0});void managerList();return;
  }
  const a=await nativeCall('analyze',{url:t.url,kind:t.sourceKind,allowed:origins});if(!a.ok)throw Error(a.error);
  const plan=a.variants.find(v=>(t.selection.width==null||v.width===t.selection.width)&&(t.selection.height==null||v.height===t.selection.height)&&(!t.selection.codec||v.codec===t.selection.codec))||(!t.selection.height?a.variants[0]:null);
  if(!plan)throw Error('analyze_again');
  const current=(await chrome.storage.session.get(key(t.id)))[key(t.id)];if(!current||current.stage==='cancelled')return;
  const result=await nativeCall('download',{planId:plan.planId,audioId:t.audioId||undefined,title:t.title,format:t.format,allowed:origins,jobId:t.id});
  await finish(t.id,result.ok?result:{stage:result.error==='cancelled'?'cancelled':'error',error:result.error});
 }catch(e){await finish(t.id,{stage:'error',error:e.message});}
}
export async function pump(){
 if(pumping)return;pumping=true;
 try{const {concurrency=2}=await chrome.storage.local.get('concurrency');const all=await tasks();let slots=Math.max(0,Math.min(3,Math.max(1,Number(concurrency)||2))-all.filter(t=>active.has(t.stage)).length);
  for(const t of all.filter(t=>t.stage==='queued').sort((a,b)=>a.created-b.created)){if(!slots--)break;await update(t.id,{stage:'preparing',percent:null});void run({...t,stage:'preparing'});}
 }finally{pumping=false;}
}
export async function enqueue(payload){const all=await tasks();if(all.filter(t=>t.stage==='queued'||active.has(t.stage)).length>=50)return {ok:false,error:'queue_full'};const id=crypto.randomUUID(),t={...payload,id,stage:'queued',created:Date.now(),percent:0};await chrome.storage.session.set({[key(id)]:t,[`job:${t.tabId}`]:t});void pump();return {ok:true,jobId:id};}
export async function cancelJob(id){const t=(await chrome.storage.session.get(key(id)))[key(id)];if(!t)return {ok:false,error:'missing_job'};if(t.downloadId){try{await chrome.downloads.cancel(t.downloadId);}catch{}}else await nativeCall('cancel',{jobId:id});await finish(id,{stage:'cancelled',error:'cancelled'});return {ok:true};}
export async function cancelNative(tabId){for(const t of await tasks())if(t.tabId===tabId&&(active.has(t.stage)||t.stage==='queued'))await cancelJob(t.id);return {ok:true};}
export async function forgetNative(tabId){await cancelNative(tabId);await chrome.storage.session.remove((await tasks()).filter(t=>t.tabId===tabId).map(t=>key(t.id)));return {ok:true};}
export async function cancelOnPermissionChange(){for(const t of await tasks())if(active.has(t.stage)||t.stage==='queued')await cancelJob(t.id);}
export async function managerList(){
 for(const t of await tasks())if(t.kind==='direct'&&t.downloadId&&active.has(t.stage)){
  const [d]=await chrome.downloads.search({id:t.downloadId});if(!d)continue;const now=Date.now(),speed=Math.max(0,d.bytesReceived-(t.bytes||0))/Math.max(.1,(now-(t.sampleTime||now))/1000);const patch={size:d.totalBytes>0?d.totalBytes:null,bytes:d.bytesReceived,sampleTime:now,speed,eta:d.totalBytes>0&&speed>0?(d.totalBytes-d.bytesReceived)/speed:null,percent:d.state==='complete'?100:d.totalBytes>0?Math.min(99,d.bytesReceived/d.totalBytes*100):null};
  if(d.state==='complete')await finish(t.id,{...patch,stage:'complete',fileName:d.filename.split(/[\\/]/).pop()});else if(d.state==='interrupted')await finish(t.id,{stage:d.error==='USER_CANCELED'?'cancelled':'error',error:d.error});else await update(t.id,patch);
 }
 const current=await tasks(),{history=[]}=await chrome.storage.local.get('history');return {ok:true,jobs:[...current.map(clean),...history.filter(h=>!current.some(t=>t.id===h.id))].sort((a,b)=>b.created-a.created)};
}
export async function retryJob(id){const t=(await chrome.storage.session.get(key(id)))[key(id)];if(!t||!['error','cancelled'].includes(t.stage))return {ok:false,error:'rescan_required'};try{await allowed(t);}catch{return {ok:false,error:'rescan_required'};}await update(id,{stage:'queued',error:null,percent:0,speed:null,eta:null,bytes:0,downloadId:null,fileId:null,fileName:null,encoded:null,created:Date.now()});void pump();return {ok:true};}
export async function openJob(id){const t=(await managerList()).jobs.find(t=>t.id===id&&t.stage==='complete');if(!t)return {ok:false,error:'file_missing'};if(t.downloadId){chrome.downloads.show(t.downloadId);return {ok:true};}return nativeCall('openFolder',{fileId:t.fileId});}
export async function initializeJobs(){for(const t of await tasks())if(active.has(t.stage)||t.stage==='queued')await update(t.id,{stage:'error',error:'native_unavailable'});}
chrome.downloads.onChanged.addListener(delta=>{if(delta.state)void managerList();});
