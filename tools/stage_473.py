"""Stage a validated candidate for the existing Afterdark Cloud Windows release workflow. No publishing."""
from pathlib import Path
import gzip,struct,hashlib,sys
src=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
old=src.read_bytes();b=bytearray(old)
for enc,expected in [('utf-8',5),('utf-16le',9)]:
 x='4.7.2'.encode(enc);y='4.7.3'.encode(enc)
 n=b.count(x)
 assert n==expected,(enc,n)
 b=b.replace(x,y)
assert len(b)==len(old)
pe=struct.unpack_from('<I',b,0x3c)[0]
assert b[pe:pe+4]==b'PE\0\0' and struct.unpack_from('<H',b,pe+4)[0]==0x8664
ck=pe+24+64
def csum(d):
 d=bytearray(d);d[ck:ck+4]=bytes(4)
 if len(d)&1:d.append(0)
 s=sum(v[0] for v in struct.iter_unpack('<H',d))
 s=(s&65535)+(s>>16);s=(s&65535)+(s>>16)
 return (s+len(b))&0xffffffff
struct.pack_into('<I',b,ck,csum(b))
assert csum(b)==struct.unpack_from('<I',b,ck)[0]
assert len(b)<=32*1024*1024,(len(b),'32 MiB limit')
assert b'AfterdarkCloudUpdatePackage:4.7.3\0' in b
assert '--icon-picker-selftest'.encode('utf-16le') in b
digest=hashlib.sha256(b).hexdigest()
exe=out/'Afterdark-Cloud-4.7.3-Setup.exe';exe.write_bytes(b)
packed=gzip.compress(b,compresslevel=9,mtime=0)
assert len(packed)<=32*1024*1024
size=7*1024*1024
for i,offset in enumerate(range(0,len(packed),size)):
 Path(str(exe)+f'.gz.part-{i:02d}').write_bytes(packed[offset:offset+size])
Path(str(exe)+'.sha256').write_text(digest+'\n')
(out/'version.txt').write_text('4.7.3\n')
assert gzip.decompress(b''.join(p.read_bytes() for p in sorted(out.glob(exe.name+'.gz.part-*'))))==b
print('Staged',exe,len(b),digest,'compressed',len(packed))
