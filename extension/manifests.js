// Bounded playlist metadata parser. No segment, key or license downloads.
export function parseHls(text,base){
 const lines=text.split(/\r?\n/),variants=[],segments=[];let duration=0,known=false;
 const protectedMedia=/#EXT-X-(?:SESSION-)?KEY:.*METHOD=(?!NONE\b)/i.test(text);
 for(let n=0;n<lines.length;n++){
  const line=lines[n].trim();
  if(line.startsWith('#EXT-X-STREAM-INF:')){const r=line.match(/RESOLUTION=(\d+)x(\d+)/i);let j=n+1;while(j<lines.length&&!lines[j].trim())j++;if(lines[j]&&!lines[j].startsWith('#'))try{variants.push({url:new URL(lines[j].trim(),base).href,width:r?+r[1]:null,height:r?+r[2]:null});}catch{}}
  if(line.startsWith('#EXTINF:')){const d=Number(line.slice(8).split(',')[0]);if(Number.isFinite(d)){duration+=d;known=true;}const next=lines.slice(n+1).find(l=>l.trim()&&!l.startsWith('#'));if(next)try{segments.push(new URL(next.trim(),base).href);}catch{}}
  if(line.startsWith('#EXT-X-MAP:')){const m=line.match(/URI="([^"]+)"/);if(m)try{segments.push(new URL(m[1],base).href);}catch{}}
 }
 return {variants,segments,protectedMedia,duration:known&&/#EXT-X-ENDLIST/.test(text)?duration:null};
}
export function parseDash(text,base){
 if(/<!DOCTYPE|<!ENTITY/i.test(text))return null;
 const attrs=s=>Object.fromEntries([...s.matchAll(/([\w:]+)\s*=\s*["']([^"']*)["']/g)].map(m=>[m[1],m[2]]));
 const representations=[],segments=[],patterns=[];let index=0;
 for(const m of text.matchAll(/<Representation\b([^>]*)(?:\/>|>([\s\S]*?)<\/Representation>)/gi)){
  const a=attrs(m[1]);if(a.mimeType?.startsWith('audio/')||a.contentType==='audio')continue;
  const width=Number(a.width)||null,height=Number(a.height)||null;
  if(width||height)representations.push({id:a.id||String(index++),width,height});
  for(const b of (m[2]||'').matchAll(/<(?:BaseURL|Initialization)[^>]*(?:sourceURL=["']([^"']+)["'])?[^>]*>([^<]*)/gi))try{const raw=b[1]||b[2];if(raw)segments.push(new URL(raw.replace(/&amp;/g,'&'),base).href);}catch{}
 }
 for(const m of text.matchAll(/<(?:Initialization|SegmentURL)\b([^>]*)\/?\s*>/gi)){const a=attrs(m[1]);const raw=a.sourceURL||a.media;if(raw)try{segments.push(new URL(raw.replace(/&amp;/g,'&'),base).href);}catch{}}
 for(const m of text.matchAll(/<SegmentTemplate\b([^>]*)>/gi)){
  const a=attrs(m[1]);for(const raw of [a.media,a.initialization])if(raw&&raw.length<2048)try{
   const absolute=new URL(raw.replace(/&amp;/g,'&'),base);let pattern='';
   for(const part of absolute.pathname.split(/(\$(?:RepresentationID|Number|Time|Bandwidth)(?:%0\d+d)?\$)/g))pattern+=part.startsWith('$')?'[^/]+':part.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
   patterns.push({host:absolute.host,pathname:`^${pattern}$`});
  }catch{}
 }
 return {representations,segments,patterns,protectedMedia:/<ContentProtection\b/i.test(text)};
}
