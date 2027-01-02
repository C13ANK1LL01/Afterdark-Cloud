from pathlib import Path
import hashlib,struct
original=Path('setup.exe').read_bytes()
assert hashlib.sha256(original).hexdigest()=='b0511290006e8777a6da066b1bb8f7a1ddaab5f0b18f7d5eba33219122a1f8c2'
p=bytearray(original)
edits=[
 ('object-fit:contain;pointer-events:none;opacity:0','object-fit:cover  ;pointer-events:none;opacity:0'),
 ('"0 0 72px","important"','"0       ","important"'),
 ('"max(1px,min(100vw,calc(177.7778vh - 128px)))","important"','"'+ '100vw'.ljust(len('max(1px,min(100vw,calc(177.7778vh - 128px)))'))+'","important"'),
 ('"max(1px,min(56.25vw,calc(100vh - 72px)))","important"','"'+ '100vh'.ljust(len('max(1px,min(56.25vw,calc(100vh - 72px)))'))+'","important"')
]
changed=[]
for enc in ['utf-8','utf-16le']:
 for before,after in edits:
  x,y=before.encode(enc),after.encode(enc)
  assert len(x)==len(y),(before,after)
  assert p.count(x)==1,(enc,before,p.count(x))
  at=p.find(x);p[at:at+len(x)]=y;changed.append((enc,at,len(x)))
# Standard Windows PE checksum, excluding the checksum field.
pe=struct.unpack_from('<I',p,0x3c)[0]; ck=pe+24+64
def checksum(b):
 copy=bytearray(b)
 copy[ck:ck+4]=bytes(4)
 if len(copy)%2:copy.append(0)
 total=sum(v[0] for v in struct.iter_unpack('<H', copy))
 total=(total&0xffff)+(total>>16)
 total=(total&0xffff)+(total>>16)
 return (total+len(b))&0xffffffff
assert checksum(original)==struct.unpack_from('<I',original,ck)[0],(hex(checksum(original)),hex(struct.unpack_from('<I',original,ck)[0]))
struct.pack_into('<I',p,ck,checksum(p))
assert checksum(p)==struct.unpack_from('<I',p,ck)[0]
assert len(p)==len(original)
allowed=set(range(ck,ck+4))
for enc,at,n in changed:allowed.update(range(at,at+n))
assert all(i in allowed for i,(x,y) in enumerate(zip(original,p)) if x!=y)
out=Path('Afterdark-Cloud-4.6.9-Full-Background-TEST-Setup.exe')
out.write_bytes(p)
print('Patched',len(changed),'verified string locations in',len(p),'bytes; SHA-256:',hashlib.sha256(p).hexdigest())
# Extract the self-contained functions from each script for syntax and layout testing.
for label,blob in [('old',original),('new',p)]:
 for enc in ['utf-8','utf-16le']:
  start=blob.index('function adPhoto'.encode(enc))
  end=blob.index(('function applyLocalGlass' if enc=='utf-8' else 'function ').encode(enc),start+len('function adPhoto'.encode(enc)))
  # For UTF16, find the start of the next function after the whole preview declaration.
  if enc=='utf-16le':
   preview=blob.index('function installCircuitPreview'.encode(enc),start)
   tail=blob.index('window.__adCircuitPreview=api;if(reopen)open();'.encode(enc),preview)
   end=tail+len('window.__adCircuitPreview=api;if(reopen)open();'.encode(enc))
   end=blob.index('}'.encode(enc),end)+len('}'.encode(enc))
  text=blob[start:end].decode(enc)
  Path(f'{label}-{enc}.js').write_text(text)
