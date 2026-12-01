export function blocked(raw){try{const h=new URL(raw).hostname.toLowerCase();return ['youtube.com','youtu.be','youtube-nocookie.com','googlevideo.com'].some(d=>h===d||h.endsWith('.'+d));}catch{return true;}}
export function origin(raw){try{const u=new URL(raw);return !blocked(raw)&&['http:','https:'].includes(u.protocol)&&!u.username&&!u.password?`${u.protocol}//${u.hostname}/*`:null;}catch{return null;}}
export function classify(raw,mime=''){
 try{const u=new URL(raw);if(blocked(raw)||u.username||u.password)return null;if(u.protocol==='blob:')return 'BLOB';if(!origin(raw))return null;
 const p=u.pathname.toLowerCase();mime=mime.toLowerCase().split(';')[0].trim();
 if(u.hostname==='video.twimg.com'&&(/\/aud\//.test(p)||/\/pl\/mp4a\//.test(p)||/\/vid\/[^/]+\/\d+\/\d+\//.test(p)))return 'SEGMENT';
 if(/\.(m4s|ts|cmfv|cmfa|aac)$/.test(p)||/(?:^|[\/_-])(?:init|chunk|segment|frag|part)(?:[\d_.\/-]|$)/i.test(p)||['range','byterange','segment'].some(k=>u.searchParams.has(k)))return 'SEGMENT';
 if(p.endsWith('.m3u8')||['application/vnd.apple.mpegurl','application/x-mpegurl'].includes(mime))return 'HLS';if(p.endsWith('.mpd')||mime==='application/dash+xml')return 'DASH';
 if(p.endsWith('.mp4')||mime==='video/mp4')return 'MP4';if(p.endsWith('.webm')||mime==='video/webm')return 'WEBM';return null;
 }catch{return null;}
}
export function canonical(raw){const u=new URL(raw);u.hash='';for(const k of [...u.searchParams.keys()])if(u.hostname==='video.twimg.com'&&/^(token|sig|signature|expires|policy|key-pair-id|tag|x-amz-.+)$/i.test(k))u.searchParams.delete(k);u.searchParams.sort();return u.href;}
export function mediaKey(raw){try{const u=new URL(raw);if(u.hostname==='video.twimg.com'){const m=u.pathname.match(/^\/(ext_tw_video|amplify_video|tweet_video)\/([^/]+)/);if(m)return `x:${m[1]}:${m[2]}`;}return null;}catch{return null;}}
export function addItem(state,raw,mime,source,protectedMedia=false,metadata={}){
 let kind=metadata.segment?'SEGMENT':classify(raw,mime);if(!kind)return;
 const identity=canonical(raw),u0=new URL(raw);
 const declared=state.segmentURLs?.[identity]||(state.segmentPatterns||[]).find(p=>p.host===u0.host&&new RegExp(p.pathname).test(u0.pathname))?.group;
 if(declared){kind='SEGMENT';metadata={...metadata,group:declared};}
 let item=state.items.find(i=>i.identity===identity);
 if(!item){if(state.items.length>=100){const expendable=state.items.findIndex(i=>i.kind==='SEGMENT');if(kind==='SEGMENT'||expendable<0)return;state.items.splice(expendable,1);}item={id:crypto.randomUUID(),identity,url:raw,kind,source,protected:false};state.items.push(item);}
 item.url=raw;item.protected||=protectedMedia;if(source==='network')item.source='network';if(kind==='SEGMENT')item.kind='SEGMENT';
 for(const k of ['width','height','duration','group','resolutionSource'])if(metadata[k]!=null)item[k]=metadata[k];
 if(['MP4','WEBM'].includes(kind)&&metadata.size!=null)item.size=metadata.size;
 const u=new URL(raw),match=u.hostname==='video.twimg.com'&&u.pathname.match(/\/(?:vid|pl)\/(?:avc1\/)?(\d+)x(\d+)\//);
 if(match&&!item.width){item.width=+match[1];item.height=+match[2];item.resolutionSource='URL';}
 if(protectedMedia)state.protected=true;return item;
}
export function candidateOrigins(state){const out=new Set();if(origin(state.page))out.add(origin(state.page));for(const i of state.items||[])if(origin(i.url))out.add(origin(i.url));for(const o of state.nativeOrigins||[])out.add(o);return [...out].slice(0,16);}
// When every player exposes a direct URL, unrelated third-party media is not evidence
// for those players. Blob/unknown players still need observed CDN discovery.
export function isRelevantMedia(state,raw){
 const videos=state.videos||[];
 if(!videos.length||videos.some(v=>!v.sources?.length||v.sources.some(s=>s.startsWith('blob:'))))return true;
 if((state.items||[]).some(i=>i.source==='manifest'&&i.identity===canonical(raw)))return true;
 const hosts=new Set(videos.flatMap(v=>v.sources).map(origin).filter(Boolean));
 return hosts.has(origin(raw));
}
export function publicState(state){
 if(!state)return {watching:false,items:[],groups:[]};
 const items=state.items||[],videos=state.videos||[],keys=[...new Set(items.map(i=>mediaKey(i.url)).filter(Boolean))];
 const domLinks=new Map();for(const v of videos)for(const url of v.sources||[])try{const k=canonical(url),previous=domLinks.get(k);if(!previous||Number(v.active)>Number(previous.active)||!previous.active&&Number(v.visible)>Number(previous.visible))domLinks.set(k,v);}catch{}
 const groups=new Map();
 // A single blob player and exactly one observed stream family share a presentation.
 // Multiple stream families remain separate rather than guessing an association.
 const streamFamilies=[...new Set(items.filter(i=>['HLS','DASH'].includes(i.kind)).map(i=>i.group||mediaKey(i.url)||i.identity))];
 const loneStream=videos.length===1&&videos[0].sources?.some(s=>s.startsWith('blob:'))&&streamFamilies.length===1?streamFamilies[0]:null;
 const groupKey=i=>i.group||mediaKey(i.url)||(domLinks.get(i.identity)?`dom:${domLinks.get(i.identity).id}`:i.identity);
 for(const i of items){let k=groupKey(i);if(i.kind==='BLOB'&&loneStream)k=loneStream;else if(i.kind==='BLOB'&&videos.length===1&&keys.length===1)k=keys[0];
  let g=groups.get(k);if(!g){g={id:k,variants:[],segments:0,active:false,title:'',poster:null,width:null,height:null,duration:null,protected:false};groups.set(k,g);}
  if(i.kind==='SEGMENT'){g.segments++;continue;}
  const v=domLinks.get(i.identity)||(k===loneStream?videos[0]:null)||(videos.length===1&&keys.length===1&&k===keys[0]?videos[0]:null);
  if(v){g.active||=!!v.active;g.title=v.title||g.title;g.poster=v.preview||v.poster||g.poster;g.duration=v.duration??g.duration;g.width=v.width??g.width;g.height=v.height??g.height;g.protected||=!!v.protectedMedia;}
  g.protected||=i.protected;
  if(i.kind!=='BLOB'){
   if(['HLS','DASH'].includes(i.kind)&&!i.nativeVariants?.length&&items.some(other=>other.nativeVariants?.length&&groupKey(other)===k))continue;
   const variant={id:i.id,kind:i.kind,host:new URL(i.url).hostname,width:i.width??(v?.current===i.url?v.width:null),height:i.height??(v?.current===i.url?v.height:null),duration:i.duration??v?.duration??null,size:i.size??null,resolutionSource:i.resolutionSource||(v?.current===i.url?'DOM':null),downloadable:['MP4','WEBM'].includes(i.kind)&&!state.protected&&!i.protected,source:i.source};
   if(i.nativeVariants?.length)for(const r of i.nativeVariants)g.variants.push({...variant,...r,id:`${i.id}:${r.planId}`,nativePlan:r.planId,resolutionSource:i.kind,downloadable:!state.protected&&!i.protected});
   else if(i.kind==='DASH'&&i.representations?.length)for(const r of i.representations)g.variants.push({...variant,...r,id:`${i.id}:${r.id}`,resolutionSource:'DASH',downloadable:false});else g.variants.push(variant);
  }
 }
 for(const v of videos)if(![...groups.values()].some(g=>g.id===`dom:${v.id}`)&&!(v.sources||[]).length)groups.set(`dom:${v.id}`,{id:`dom:${v.id}`,title:v.title||state.title,active:v.active,poster:v.preview||v.poster,duration:v.duration,width:v.width,height:v.height,protected:v.protectedMedia,segments:0,variants:[]});
 const list=[...groups.values()].filter(g=>g.variants.length||g.poster||g.duration!=null);
 for(const g of list){if(g.protected||state.protected)for(const v of g.variants)v.downloadable=false;g.variants.sort((a,b)=>Number(b.downloadable)-Number(a.downloadable)||(b.height||0)-(a.height||0));}
 list.sort((a,b)=>Number(b.active)-Number(a.active));
 for(const g of list){let hash=2166136261;for(const c of g.id){hash^=c.charCodeAt(0);hash=Math.imul(hash,16777619);}g.id=`group-${hash>>>0}`;}
 return {watching:true,protected:!!state.protected,groups:list,items:list.flatMap(g=>g.variants.map(v=>({...v,label:g.title||'Video',groupId:g.id}))),hiddenSegments:items.filter(i=>i.kind==='SEGMENT').length};
}
