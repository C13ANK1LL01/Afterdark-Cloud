from pathlib import Path
import hashlib,struct,gzip
original=Path('setup.exe').read_bytes()
test=Path('Afterdark-Cloud-4.6.9-Full-Background-TEST-Setup.exe').read_bytes()
assert hashlib.sha256(original).hexdigest()=='b0511290006e8777a6da066b1bb8f7a1ddaab5f0b18f7d5eba33219122a1f8c2'
assert hashlib.sha256(test).hexdigest()=='62ee2314317d94bf34bc17477afd217dceb9d67a5bfe2a81ae740283682d6c5a'
b=bytearray(test)
# All locations inspected in the original: current version, update package marker,
# local HTML labels, PE manifest, native UI/updater user-agent, installer registry.
changes=[]
for enc,expected in [('utf-8',5),('utf-16le',9)]:
 old,new='4.6.9'.encode(enc),'4.7.0'.encode(enc)
 assert b.count(old)==expected
 index=0
 while (index:=b.find(old,index)) != -1:
  changes.extend(range(index,index+len(old)))
  b[index:index+len(old)]=new
  index+=len(old)
pe=struct.unpack_from('<I',b,0x3c)[0]
ck=pe+24+64
def checksum(data):
 data=bytearray(data);data[ck:ck+4]=bytes(4)
 if len(data)%2:data.append(0)
 s=sum(v[0] for v in struct.iter_unpack('<H',data))
 s=(s&65535)+(s>>16);s=(s&65535)+(s>>16)
 return (s+len(b))&0xffffffff
struct.pack_into('<I',b,ck,checksum(b))
assert len(b)==len(test)
assert b'AfterdarkCloudUpdatePackage:4.7.0\0' in b
assert b'4.6.9' not in b and '4.6.9'.encode('utf-16le') not in b
assert all(i in set(changes)|set(range(ck,ck+4)) for i,(x,y) in enumerate(zip(test,b)) if x!=y)
# Updater version-parser pointer verified via disassembly: current 4.7.0 string at original address.
assert b[0x73a331:0x73a337]==b'4.7.0\0'
assert checksum(b)==struct.unpack_from('<I',b,ck)[0]
p=Path('Afterdark-Cloud-4.7.0-Setup.exe')
p.write_bytes(b)
digest=hashlib.sha256(b).hexdigest()
p.with_suffix('.exe.sha256').write_text(digest+'\n')
p.with_suffix('.exe.gz').write_bytes(gzip.compress(b,compresslevel=9,mtime=0))
assert gzip.decompress(p.with_suffix('.exe.gz').read_bytes())==b
print('Candidate sha256:',digest,'Size:',len(b),'Gzip size:',p.with_suffix('.exe.gz').stat().st_size)
print('Release workflow markers and PE checksum verified; Windows runtime not tested.')
