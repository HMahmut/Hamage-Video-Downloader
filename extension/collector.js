// Isolated-world DOM reads only: no page API interception or protected media access.
export function collectMetadata(){
 const clean=s=>typeof s==='string'?s.replace(/\s+/g,' ').trim().slice(0,180):'';
 const finite=n=>Number.isFinite(n)&&n>0?n:null;
 const meta=key=>document.querySelector(`meta[property="${key}"],meta[name="${key}"]`)?.content||'';
 const title=clean(meta('og:title')||document.title);
 const isX=/(^|\.)(x\.com|twitter\.com)$/.test(location.hostname),postId=location.pathname.match(/\/status\/(\d+)/)?.[1];
 const videos=Array.from(document.querySelectorAll('video')).slice(0,24).map((v,index)=>{
  const rect=v.getBoundingClientRect(),visible=rect.width>0&&rect.height>0&&rect.bottom>0&&rect.top<innerHeight&&rect.right>0&&rect.left<innerWidth;
  const article=v.closest('article'),post=postId&&article?.querySelector(`a[href*="/status/${postId}"]`);
  const localTitle=clean(v.getAttribute('title')||article?.querySelector('[data-testid="tweetText"]')?.textContent||navigator.mediaSession?.metadata?.title||v.getAttribute('aria-label')||title);
  const current=v.currentSrc||v.src||'';let preview=null;
  if(v.readyState>=2&&!v.mediaKeys){try{const canvas=document.createElement('canvas');canvas.width=192;canvas.height=Math.max(1,Math.round(192*v.videoHeight/v.videoWidth));if(canvas.height<=384){canvas.getContext('2d').drawImage(v,0,0,canvas.width,canvas.height);preview=canvas.toDataURL('image/jpeg',.55);}}catch{}}
  return {id:`video-${index}`,sources:[...new Set([current,v.src,...Array.from(v.querySelectorAll('source')).map(s=>s.src)].filter(Boolean))],current,title:localTitle,poster:/^https?:/.test(v.poster)?v.poster:null,preview,width:finite(v.videoWidth),height:finite(v.videoHeight),duration:finite(v.duration),active:visible&&!v.paused&&!v.ended,protectedMedia:!!v.mediaKeys,visible,mainPost:!!post};
 });
 const selected=isX&&videos.some(v=>v.mainPost)?videos.filter(v=>v.mainPost):videos;
 const resources=performance.getEntriesByType('resource').filter(r=>['video','audio'].includes(r.initiatorType)||/\.(mp4|webm|m3u8|mpd|m4s|ts)(?:\?|$)/i.test(r.name)||/^video\//.test(r.contentType||'')).slice(-100).map(r=>({url:r.name,mime:r.contentType||''}));
 return {title,videos:selected,resources};
}
