#!/usr/bin/env python3
"""Fixed-width patch for the existing 20 endurance circuit photo backgrounds.
Compatible with the 4.7.2 native and local theme JSON and the taskbar-icon patch.
Does not add a new theme or alter current F1/team/logo catalogs."""
import argparse,base64,hashlib,json,pathlib,re,struct,xml.etree.ElementTree as ET
P=pathlib.Path
IDS=['le-mans','daytona','nurburgring','spa','dubai','barcelona','portimao','fuji','zolder','mount-panorama','silverstone','cota','sebring','paul-ricard','brno','slovakia','mexico','magny-cours','hockenheim','tokachi']
def get_theme(blob,id):
 # Every existing catalog entry is a unique UTF-16 null-terminated JSON string
 key=('{"id":"'+id+'",').encode('utf-16le')
 assert blob.count(key)==1,(id,blob.count(key))
 o=blob.index(key);e=o
 while e+1<len(blob) and blob[e:e+2]!=b'\0\0':e+=2
 s=blob[o:e].decode('utf-16le');t=json.loads(s)
 assert t['id']==id and t['endurance'] is True and t['circuit']==id and 'photo' not in t
 assert blob.count(s.encode())==1,(id,'local JSON mismatch')
 return s,t
def strip_labels(t):
 prefix,raw=t['logo'].split(',',1);assert prefix=='data:image/svg+xml;base64'
 s=base64.b64decode(raw).decode()
 orig=ET.fromstring(s)
 original_routes={i.attrib['id']:i.attrib['d'] for i in orig.iter() if i.tag.endswith('path') and i.attrib.get('id') in ('route','route-rounded')}
 # Retain offline route, pit lane path geometry and attribution, remove only
 # visible title/legend text and colored entry/exit markers.
 s=re.sub(r'<text\b[^>]*>.*?</text>','',s,flags=re.S)
 s=re.sub(r'<g data-pit-ends="1"[^>]*>.*?</g>','',s,flags=re.S)
 # The prior Brno and Tokachi geometry was mirrored relative to OSM. Reflect
 # its global screen transform rather than re-drawing/damaging the curves.
 if t['id'] in ('endurance-brno','endurance-tokachi'):
  def mirror(m):
   a,b,c,d,e,f=map(float,m.group(1).split())
   return 'transform="matrix('+' '.join(f'{x:.10f}' for x in (-a,b,-c,d,1600-e,f))+')"'
  s,n=re.subn(r'transform="matrix\(([^"]+)\)"',mirror,s,count=1)
  assert n==1
 # Remove stale descriptive claim about colored marker UI while retaining
 # the original source and license. No textual credit is lost from <desc>.
 z=ET.fromstring(s)
 assert not any(i.tag.endswith('text') or i.attrib.get('data-pit-ends')=='1' for i in z.iter())
 assert {i.attrib['id']:i.attrib['d'] for i in z.iter() if i.tag.endswith('path') and i.attrib.get('id') in ('route','route-rounded')}==original_routes
 return prefix+','+base64.b64encode(s.encode()).decode()
def checksum(b):
 pe=struct.unpack_from('<I',b,0x3c)[0];ck=pe+24+64
 c=bytearray(b);c[ck:ck+4]=bytes(4)
 if len(c)%2:c.append(0)
 total=sum(v[0] for v in struct.iter_unpack('<H',c))
 total=(total&0xffff)+(total>>16);total=(total&0xffff)+(total>>16)
 return (total+len(b))&0xffffffff,ck
def run(src,dst,catalog):
 b=bytearray(P(src).read_bytes());original=bytes(b)
 assert b[:2]==b'MZ'
 # Generic sanitized circuit ID keeps remote paths constrained to one file
 # name and one repository directory. photo is only set on circuit entries.
 before='!/^f1-[a-z0-9-]+$/.test(t.id)'
 after='!/^[a-z0-9-]+$/.test(t.id)'.ljust(len(before))
 rec=[]
 for enc in ['utf-8','utf-16le']:
  x,y=before.encode(enc),after.encode(enc);assert len(x)==len(y) and b.count(x)==1
  at=b.index(x);b[at:at+len(x)]=y;rec.append((at,len(x)))
 for short in IDS:
  id='endurance-'+short
  s,t=get_theme(original,id)
  c=catalog[id]
  t['logo']=strip_labels(t)
  t['photo']=1;t['photoNote']=c['photoNote'];t['photoCredit']=c['photoCredit']
  raw=json.dumps(t,ensure_ascii=True,separators=(',',':'))
  assert len(raw)<=len(s),(id,len(raw),len(s))
  raw=raw.ljust(len(s))
  # Native loader's JSON string permits trailing JSON whitespace; local JS
  # array permits whitespace before the comma. Both encoded byte counts exact.
  assert json.loads(raw)==t
  for enc in ['utf-8','utf-16le']:
   x,y=s.encode(enc),raw.encode(enc);assert len(x)==len(y) and b.count(x)==1
   at=b.index(x);b[at:at+len(x)]=y;rec.append((at,len(x)))
   assert b.count(y)==1
 # Nothing in any other catalog, native methods, settings, artwork, updater,
 # app theme storage or resources changed; only 42 fixed-size spans + checksum.
 assert len(b)==len(original)
 expected=set()
 for at,n in rec:expected.update(range(at,at+n))
 crc,ck=checksum(b);struct.pack_into('<I',b,ck,crc);expected.update(range(ck,ck+4))
 assert all(i in expected for i,(a,z) in enumerate(zip(original,b)) if a!=z)
 assert checksum(b)[0]==struct.unpack_from('<I',b,ck)[0]
 assert len(rec)==42
 P(dst).write_bytes(b)
 print('Verified all 20 native and 20 local catalog entries, 2 URL filters, unchanged length',len(b),'SHA256',hashlib.sha256(b).hexdigest())
 # Export complete modified catalog JS & helper snippets for syntax/runtime fixture
 for enc in ['utf-8','utf-16le']:
  at=b.index('function adPhoto'.encode(enc));end=b.index('function circuitVector'.encode(enc),at)
  P(str(dst)+'.'+enc+'.photo.js').write_text(b[at:end].decode(enc))
 return b
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');p.add_argument('catalog')
 a=p.parse_args();run(a.input,a.output,json.loads(P(a.catalog).read_text()))
