import {blocked, addItem, publicState, origin, candidateOrigins, mediaKey, canonical, isRelevantMedia} from './core.js';
import {collectMetadata} from './collector.js';
import {parseHls, parseDash} from './manifests.js';
import {nativeCall,releaseIdleNative} from './native.js';
import {enqueue,cancelNative,cancelOnPermissionChange,forgetNative,managerList,retryJob,cancelJob,openJob,initializeJobs,pump} from './jobs.js';
const TTL = 30*60*1000;
// Only register while an actual optional host grant exists; activeTab alone is insufficient at startup.
async function syncListener() {
  const {origins=[]}=await chrome.permissions.getAll();
  const enabled=origins.length>0;
  if(enabled && !chrome.webRequest.onHeadersReceived.hasListener(onHeaders)) chrome.webRequest.onHeadersReceived.addListener(onHeaders,{urls:['http://*/*','https://*/*']},['responseHeaders']);
  if(!enabled && chrome.webRequest.onHeadersReceived.hasListener(onHeaders)) chrome.webRequest.onHeadersReceived.removeListener(onHeaders);
}
async function reconcile() {
  const data=await chrome.storage.session.get(null); const needed=new Set();
  for(const [k,s] of Object.entries(data)) if(k.startsWith('tab:')) {
    if(Date.now()-s.started>=TTL) {const id=Number(k.slice(4));await forgetNative(id);await chrome.storage.session.remove([k,`job:${id}`]);}
    else for(const o of s.origins || []) needed.add(o);
  }
  const {origins=[]}=await chrome.permissions.getAll(); const unused=origins.filter(o=>!needed.has(o));
  if(unused.length) await chrome.permissions.remove({origins:unused});
  await syncListener();
}
async function drop(id) { await forgetNative(id); await chrome.storage.session.remove([key(id),`job:${id}`]); await reconcile(); }
chrome.permissions.onAdded.addListener(()=>{queue(syncListener).catch(()=>{});});
chrome.permissions.onRemoved.addListener(()=>{void cancelOnPermissionChange();queue(syncListener).catch(()=>{});});
chrome.alarms.onAlarm.addListener(a=>{if(a.name==='cleanup'){releaseIdleNative();queue(reconcile).catch(()=>{});}});
chrome.runtime.onStartup.addListener(()=>{queue(reconcile).catch(()=>{});});
// Session storage survives worker suspension, but is never synchronized or persisted to disk by this extension.
chrome.storage.session.setAccessLevel({accessLevel: 'TRUSTED_CONTEXTS'}).catch(() => {});
let serial = Promise.resolve();
async function queue(fn) {const previous=serial;let release;serial=new Promise(resolve=>{release=resolve;});try{await previous;return await fn();}finally{release();}}
const key = id => `tab:${id}`;
async function read(id) { return (await chrome.storage.session.get(key(id)))[key(id)]; }
async function write(id, state) { await chrome.storage.session.set({[key(id)]: state}); }
async function current(id) {
  const tab = await chrome.tabs.get(id);
  if (!tab.active || !/^https?:/.test(tab.url || '') || blocked(tab.url)) throw Error('unavailable');
  return tab;
}
// No request headers are requested. Response metadata is inspected transiently, never logged.
function onHeaders(details) {
  queue(async () => {
    const state = await read(details.tabId);
    if (!state || Date.now() - state.started >= TTL || details.statusCode < 200 || details.statusCode >= 300 || !(state.origins || []).includes(origin(details.url))) return;
    const mime = details.responseHeaders?.find(h => h.name.toLowerCase() === 'content-type')?.value || '';
    const header=name=>details.responseHeaders?.find(h=>h.name.toLowerCase()===name)?.value;
    const range=header('content-range')?.match(/\/(\d+)$/),length=Number(header('content-length'));
    const size=range?Number(range[1]):details.statusCode===200&&!header('content-encoding')&&length>0?length:null;
    if(isRelevantMedia(state,details.url))addItem(state, details.url, mime, 'network',false,{size,segment:/^(video|audio)\/iso.segment/i.test(mime)});
    await write(details.tabId, state);
  }).catch(() => {});
}
queue(async()=>{
  await initializeJobs();
  await reconcile();await chrome.alarms.create('cleanup',{periodInMinutes:1});
}).catch(()=>{});
chrome.tabs.onUpdated.addListener((id, change) => { if (change.status === 'loading' || change.url) queue(() => drop(id)).catch(()=>{}); });
chrome.tabs.onRemoved.addListener(id => { queue(() => drop(id)).catch(()=>{}); });
chrome.runtime.onMessage.addListener((msg, sender, respond) => {
  if (sender.id !== chrome.runtime.id || ![chrome.runtime.getURL('popup.html'),chrome.runtime.getURL('manager.html')].includes(sender.url)) return;
  void (async()=>{let step='access';try {const result=await queue(async () => {
    if(msg.type==='managerList')return managerList();
    if(msg.type==='helperStatus'||msg.type==='chooseFolder')return nativeCall(msg.type==='helperStatus'?'status':'chooseFolder');
    if(msg.type==='retryJob')return retryJob(msg.id);
    if(msg.type==='cancelJob')return cancelJob(msg.id);
    if(msg.type==='openJob')return openJob(msg.id);
    if(msg.type==='setConcurrency'){const n=Math.min(3,Math.max(1,Number(msg.value)||2));await chrome.storage.local.set({concurrency:n});void pump();return {ok:true};}
    if (msg.type === 'clear') { await drop(msg.tabId); return {ok:true}; }
    if (msg.type === 'permissionChanged') { await reconcile(); return {ok:true}; }
    const tab = await current(msg.tabId);
    let state = await read(tab.id);
    if (state && (state.page !== tab.url || Date.now()-state.started >= TTL)) { await drop(tab.id); state = null; }
    if(msg.type==='nativeAnalyze'){
      const item=state?.items.find(i=>i.id===msg.id?.split(':')[0]);
      if(!item||!['HLS','DASH','MP4','WEBM'].includes(item.kind)||state.protected)throw Error('unsupported');
      const allowed=[...new Set([origin(tab.url),...((await chrome.permissions.getAll()).origins||[])])].filter(Boolean);
      const r=await nativeCall('analyze',{url:item.url,kind:item.kind,allowed},tab.id);
      if(r.ok)item.nativeVariants=r.variants;
      if(r.requiredOrigin){state.nativeOrigins=[...new Set([...(state.nativeOrigins||[]),r.requiredOrigin])].slice(0,16);state.origins=candidateOrigins(state);}
      await write(tab.id,state);
      return r;
    }
    if(msg.type==='nativeCancel'){
      const job=(await chrome.storage.session.get(`job:${tab.id}`))[`job:${tab.id}`];
      if(job?.kind==='direct'&&job.stage==='downloading'){await chrome.downloads.cancel(job.downloadId);return {ok:true};}
      return cancelNative(tab.id);
    }
    if(msg.type==='nativeDownload'||msg.type==='download'){
      const variant=publicState(state).items.find(i=>i.id===msg.id);
      const item=state?.items.find(i=>i.id===msg.id.split(':')[0]);
      if(!variant||!item||state.protected||item.protected||blocked(item.url))throw Error('unsupported');
      if(msg.type==='nativeDownload'&&!variant.nativePlan)throw Error('unsupported');
      const allowed=[...new Set([origin(tab.url),...((await chrome.permissions.getAll()).origins||[])])].filter(Boolean);
      const settings=await chrome.storage.local.get(['outputFormat','customFolder']);
      const output=msg.format||settings.outputFormat||'original';
      const direct=['MP4','WEBM'].includes(item.kind)&&output==='original'&&!settings.customFolder;
      return enqueue({tabId:tab.id,page:tab.url,pageOrigin:origin(tab.url),url:item.url,sourceKind:item.kind,kind:direct?'direct':'native',title:variant.label,allowed,format:output==='original'?(item.kind==='WEBM'?'webm':'mp4'):output,selection:variant.nativePlan?{width:variant.width,height:variant.height,codec:variant.codec}:{},audioId:msg.audioId||null});
    }
    if (msg.type === 'scan') {
      state ||= {page: tab.url, started: Date.now(), items: [], origins:[origin(tab.url)].filter(Boolean)};
      await write(tab.id, state);
      step='metadata';await updateMetadata(tab,state);
      step='manifest';await analyzeManifests(state);
      state.origins=candidateOrigins(state);
      await reconcileWith(tab.id,state);
      await write(tab.id, state);
    } else if (msg.type === 'list' && state) {
      await updateMetadata(tab,state);await write(tab.id,state);await reconcile();
    } else if (msg.type !== 'list') throw Error('unknown');
    step='presentation';const grants=(await chrome.permissions.getAll()).origins || [];
    return {ok:true, ...publicState(state), job:(await chrome.storage.session.get(`job:${tab.id}`))[`job:${tab.id}`]||null, origins:state?.origins || [], network:!!state && (state.origins || []).some(o=>grants.includes(o))};
  });respond(result);}catch(e){respond({ok:false,error:'unavailable',step,reason:e.name});}})();
  return true;
});

function safeName(value){return (value||'video').replace(/[<>:"/\\|?*\x00-\x1F]/g,' ').replace(/[. ]+$/,'').trim().slice(0,100)||'video';}
async function reconcileWith(id,state){await write(id,state);await reconcile();}
async function updateMetadata(tab,state){
 const results=await chrome.scripting.executeScript({target:{tabId:tab.id},func:collectMetadata});
 const again=await chrome.tabs.get(tab.id);if(again.url!==tab.url){await drop(tab.id);throw Error('changed');}
 const data=results[0]?.result;if(!data)return;
 state.title=data.title;state.videos=data.videos;state.protected||=data.videos.some(v=>v.protectedMedia);
 for(const v of data.videos)for(const url of v.sources)addItem(state,url,'','HTML5',v.protectedMedia);
 state.items=state.items.filter(i=>i.source==='HTML5'||isRelevantMedia(state,i.url));
 for(const r of data.resources)if(isRelevantMedia(state,r.url))addItem(state,r.url,r.mime,'performance');
 state.origins=candidateOrigins(state);
}
async function analyzeManifests(state){
 // Only explicit user scans analyze already-observed, permitted HLS metadata.
 let count=0;
 for(const item of state.items){
  if(!['HLS','DASH'].includes(item.kind)||item.analyzed||count++>=8)continue;
  if(!await chrome.permissions.contains({origins:[origin(item.url)]}))continue;
  try{
   const response=await fetch(item.url,{credentials:'omit',referrerPolicy:'no-referrer',redirect:'error',signal:AbortSignal.timeout(3000)});
   if(!response.ok||!response.body)continue;
   const reader=response.body.getReader();let bytes=0,chunks=[];
   try{while(true){const {done,value}=await reader.read();if(done)break;bytes+=value.byteLength;if(bytes>131072)throw Error('limit');chunks.push(value);}}finally{await reader.cancel();}
   const all=new Uint8Array(bytes);let offset=0;for(const c of chunks){all.set(c,offset);offset+=c.length;}
   const text=new TextDecoder().decode(all);if(item.kind==='HLS'&&!text.trimStart().startsWith('#EXTM3U')||item.kind==='DASH'&&!/<MPD\b/i.test(text))continue;
   const parsed=item.kind==='HLS'?parseHls(text,item.url):parseDash(text,item.url);if(!parsed)continue;
   const group=item.group||mediaKey(item.url)||item.identity;item.group=group;item.analyzed=true;
   if(parsed.protectedMedia){state.protected=true;item.protected=true;}
   if(parsed.duration!=null)item.duration=parsed.duration;
   if(parsed.representations)item.representations=parsed.representations;
   if(parsed.patterns?.length){state.segmentPatterns=[...(state.segmentPatterns||[]),...parsed.patterns.map(p=>({...p,group}))].slice(0,32);for(const candidate of state.items){const u=new URL(candidate.url);if(parsed.patterns.some(p=>u.host===p.host&&new RegExp(p.pathname).test(u.pathname))){candidate.kind='SEGMENT';candidate.group=group;}}}
   for(const v of parsed.variants||[])addItem(state,v.url,'application/vnd.apple.mpegurl','manifest',parsed.protectedMedia,{...v,group,resolutionSource:'HLS'});
   state.segmentURLs||={};for(const url of parsed.segments.slice(0,500))if(Object.keys(state.segmentURLs).length<500)state.segmentURLs[canonical(url)]=group;
   for(const url of parsed.segments.slice(0,50))addItem(state,url,'','manifest',parsed.protectedMedia,{segment:true,group});
  }catch{/* Metadata unavailable: keep values unknown. No sensitive logging. */}
 }
}
