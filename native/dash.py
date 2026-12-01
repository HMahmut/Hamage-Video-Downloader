"""Bounded static DASH addressing. No external XML, DRM or network operations."""
import re, math, xml.etree.ElementTree as ET
from urllib.parse import urljoin

class DashError(Exception): pass
def seconds(value):
    m=re.fullmatch(r'P(?:(\d+(?:\.\d+)?)D)?(?:T(?:(\d+(?:\.\d+)?)H)?(?:(\d+(?:\.\d+)?)M)?(?:(\d+(?:\.\d+)?)S)?)?',value or '')
    return sum(float(x or 0)*k for x,k in zip(m.groups(),[86400,3600,60,1])) if m else None
def children(node,name): return [x for x in node if x.tag.rsplit('}',1)[-1]==name]
def child(node,name): return next(iter(children(node,name)),None)
def expand(template,rep,number=1,time=0):
    values={'RepresentationID':rep.get('id',''),'Bandwidth':rep.get('bandwidth','0'),'Number':number,'Time':time}
    marker='\x00';template=template.replace('$$',marker)
    def sub(m):
        value=values[m[1]]
        return str(value).zfill(int(m[2])) if m[2] else str(value)
    result=re.sub(r'\$(RepresentationID|Bandwidth|Number|Time)(?:%0(\d{1,2})d)?\$',sub,template)
    if '$' in result: raise DashError('unsupported_template')
    return result.replace(marker,'$')
def byte_range(value):
    if not value:return None
    m=re.fullmatch(r'(\d+)-(\d+)',value)
    if not m or int(m[2])<int(m[1]):raise DashError('unsupported_range')
    return [int(m[1]),int(m[2])-int(m[1])+1]
def parse_mpd(text,base,limit=5000):
    if len(text)>2*1024*1024 or re.search(r'<!DOCTYPE|<!ENTITY',text,re.I):raise DashError('invalid_mpd')
    try:root=ET.fromstring(text)
    except ET.ParseError:raise DashError('invalid_mpd')
    if root.tag.rsplit('}',1)[-1]!='MPD':raise DashError('invalid_mpd')
    for count,element in enumerate(root.iter()):
        if count>20000:raise DashError('limit')
        if element.tag.rsplit('}',1)[-1] in ('ContentProtection','pssh','pro'):raise DashError('protected')
        if any(k.rsplit('}',1)[-1]=='href' for k in element.attrib):raise DashError('external_xml_unsupported')
    if root.get('type','static')!='static':raise DashError('live_unsupported')
    periods=children(root,'Period')
    if len(periods)!=1:raise DashError('multiple_periods_unsupported')
    period=periods[0];duration=seconds(period.get('duration')) or seconds(root.get('mediaPresentationDuration'))
    if not duration or not math.isfinite(duration) or duration<=0:raise DashError('unknown_duration')
    videos=[];audios=[];resource_count=0
    for adaptation in children(period,'AdaptationSet'):
      for rep in children(adaptation,'Representation'):
        nodes=[root,period,adaptation,rep];url=base;properties={}
        for node in nodes:
            properties.update(node.attrib);b=child(node,'BaseURL')
            if b is not None and b.text:url=urljoin(url,b.text.strip())
        kind=properties.get('contentType') or properties.get('mimeType','').split('/')[0]
        if kind not in ('video','audio'):continue
        template={};timeline=None;listing=None;segment_base=None
        for node in nodes:
            t=child(node,'SegmentTemplate')
            if t is not None:
                template.update(t.attrib);line=child(t,'SegmentTimeline')
                if line is not None:timeline=line
            sl=child(node,'SegmentList')
            if sl is not None:listing=sl
            sb=child(node,'SegmentBase')
            if sb is not None:segment_base=sb
        resources=[]
        if listing is not None:
            init=child(listing,'Initialization')
            if init is not None:resources.append({'url':urljoin(url,init.get('sourceURL','')),'range':byte_range(init.get('range'))})
            for s in children(listing,'SegmentURL'):resources.append({'url':urljoin(url,s.get('media','')),'range':byte_range(s.get('mediaRange'))})
        elif template:
            scale=int(template.get('timescale','1'));start=int(template.get('startNumber','1'));offset=int(template.get('presentationTimeOffset','0'))
            if scale<=0 or start<0:raise DashError('invalid_mpd')
            init=template.get('initialization')
            if init:resources.append({'url':urljoin(url,expand(init,properties)),'range':None})
            media=template.get('media')
            if not media:raise DashError('unsupported_template')
            points=[]
            if timeline is not None:
                entries=children(timeline,'S');current=0
                for i,s in enumerate(entries):
                    current=int(s.get('t',current));d=int(s.get('d','0'));repeat=int(s.get('r','0'))
                    if d<=0 or repeat< -1:raise DashError('invalid_mpd')
                    if repeat==-1:
                        end=int(entries[i+1].get('t')) if i+1<len(entries) and entries[i+1].get('t') else math.ceil(duration*scale)+offset
                        repeat=math.ceil((end-current)/d)-1
                    if repeat<0 or len(points)+repeat+1>limit:raise DashError('limit')
                    for _ in range(repeat+1):points.append(current);current+=d
            else:
                d=int(template.get('duration','0'))
                if d<=0:raise DashError('unsupported_template')
                count=math.ceil(duration*scale/d)
                if count>limit:raise DashError('limit')
                points=[n*d for n in range(count)]
            for index,t in enumerate(points):resources.append({'url':urljoin(url,expand(media,properties,start+index,t)),'range':None})
        else:
            # A SegmentBase resource is already a complete fragmented MP4/WebM.
            if url==base:raise DashError('unsupported_addressing')
            resources=[{'url':url,'range':None}]
        if not resources or len(resources)>limit+1:raise DashError('limit')
        resource_count+=len(resources)
        if resource_count>20000:raise DashError('limit')
        track={'id':rep.get('id',str(len(videos)+len(audios))),'resources':resources,'duration':duration,'codec':properties.get('codecs'),'bandwidth':int(properties.get('bandwidth','0')) or None,'width':int(properties.get('width','0')) or None,'height':int(properties.get('height','0')) or None,'sampleRate':properties.get('audioSamplingRate'),'language':properties.get('lang'),'kind':kind}
        (videos if kind=='video' else audios).append(track)
        if len(videos)>16 or len(audios)>16:raise DashError('limit')
    if not videos:raise DashError('no_video')
    return {'videos':videos,'audios':audios,'duration':duration}
