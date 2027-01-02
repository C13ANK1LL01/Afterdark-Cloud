#!/usr/bin/env python3
"""Reassemble a versioned Afterdark Cloud installer from checked-in release staging.
Supports an existing PE, gzip, or ordered gzip pieces; always validates the package."""
from pathlib import Path
import gzip,hashlib,io,re,struct,sys
dist=Path(sys.argv[1] if len(sys.argv)>1 else 'dist')
version=(dist/'version.txt').read_text().strip()
if not re.fullmatch(r'(?:0|[1-9][0-9]{0,3})(?:\.(?:0|[1-9][0-9]{0,3})){2}',version):
    raise SystemExit('Invalid version')
exe=dist/f'Afterdark-Cloud-{version}-Setup.exe'
gz=Path(str(exe)+'.gz')
checksum=Path(str(exe)+'.sha256')
max_len=32*1024*1024
if exe.is_file():
    if exe.stat().st_size>max_len: raise SystemExit('Installer too large')
    data=exe.read_bytes()
else:
    if not checksum.is_file():raise SystemExit('Compressed staging requires checksum')
    if gz.is_file():
        if gz.stat().st_size>max_len:raise SystemExit('Compressed staging too large')
        packed=gz.read_bytes()
    else:
        parts=sorted(dist.glob(gz.name+'.part-[0-9][0-9]'))
        if not parts or len(parts)>16 or any(p.name!=gz.name+f'.part-{i:02d}' for i,p in enumerate(parts)):
            raise SystemExit('Missing or inconsistent gzip parts')
        if sum(p.stat().st_size for p in parts)>max_len:raise SystemExit('Compressed staging too large')
        packed=b''.join(p.read_bytes() for p in parts)
    with gzip.GzipFile(fileobj=io.BytesIO(packed)) as stream:data=stream.read(max_len+1)
if not 102400<=len(data)<=max_len or data[:2]!=b'MZ':
    raise SystemExit('Invalid installer size or DOS signature')
pe=struct.unpack_from('<I',data,60)[0]
if pe<64 or pe+26>len(data) or data[pe:pe+4]!=b'PE\0\0' or struct.unpack_from('<H',data,pe+4)[0]!=0x8664 or struct.unpack_from('<H',data,pe+24)[0]!=0x20b:
    raise SystemExit('Invalid PE AMD64 header')
if b'AfterdarkCloudUpdatePackage:'+version.encode()+b'\0' not in data:
    raise SystemExit('Incorrect installer version marker')
if tuple(map(int,version.split('.'))) >= (4,7,1) and '--icon-picker-selftest'.encode('utf-16le') not in data:
    raise SystemExit('Missing safe icon picker selftest identifier')
digest=hashlib.sha256(data).hexdigest()
if checksum.is_file():
    expected=checksum.read_text().strip()
    if not re.fullmatch('[0-9a-f]{64}',expected) or digest!=expected:raise SystemExit('Installer SHA-256 mismatch')
if not exe.is_file():
    pending=Path(str(exe)+'.pending');pending.write_bytes(data);pending.replace(exe)
print(f'Verified {exe} ({len(data)} bytes, SHA256 {digest})')
