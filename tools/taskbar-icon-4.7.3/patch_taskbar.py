#!/usr/bin/env python3
"""Apply native taskbar pin refresh extension to Afterdark Cloud 4.7.2-based PE.
Usage: python patch_taskbar.py input.exe output.exe
Requires GNU binutils (as, ld, objcopy, nm).  Does not mutate the input, write GitHub
or change release/version.  Supports already-added independent PE sections.
"""
import hashlib, pathlib, struct, subprocess, tempfile, sys

def align(v,a): return (v+a-1)//a*a
def check(b, pe):
    tmp=bytearray(b); struct.pack_into('<I',tmp,pe+24+64,0)
    if len(tmp)%2:tmp.append(0)
    n=sum(x[0] for x in struct.iter_unpack('<H',tmp))
    while n>>16:n=(n&0xffff)+(n>>16)
    return (n+len(b))&0xffffffff

class PE:
    def __init__(self,data):
        self.data=bytearray(data); b=self.data
        assert b[:2]==b'MZ'
        self.pe=struct.unpack_from('<I',b,60)[0]; p=self.pe
        assert b[p:p+4]==b'PE\0\0'
        machine,self.count=struct.unpack_from('<HH',b,p+4)
        assert machine==0x8664 and struct.unpack_from('<H',b,p+24)[0]==0x20b
        self.opt=p+24
        self.tab=self.opt+struct.unpack_from('<H',b,p+20)[0]
        self.imagebase=struct.unpack_from('<Q',b,self.opt+24)[0]
        self.sa,self.fa=struct.unpack_from('<II',b,self.opt+32)
        self.secs=[]
        for i in range(self.count):
            off=self.tab+i*40
            name,vsize,rva,rsize,raw,*_=struct.unpack_from('<8sIIIIIIHHI',b,off)
            self.secs.append((name.rstrip(b'\0'),vsize,rva,rsize,raw))
        assert self.imagebase==0x140000000
    def offset(self,va):
        rva=va-self.imagebase
        for name,vsize,start,rsize,raw in self.secs:
            if start<=rva<start+rsize and raw:return raw+rva-start
        raise ValueError(f'Not mapped in input PE: {va:#x}')
    def next_rva(self):
        return align(max(rva+max(vs,rs) for _,vs,rva,rs,_ in self.secs),self.sa)
    def add_code(self,code,rva):
        b=self.data; p=self.pe
        assert b'.tbicon' not in [x[0] for x in self.secs]
        assert rva==self.next_rva()
        off=self.tab+self.count*40
        first=min(x[4] for x in self.secs if x[4])
        assert off+40<=first and not any(b[off:off+40]),'No free PE section header'
        raw=align(len(b),self.fa); size=align(len(code),self.fa)
        b.extend(bytes(raw-len(b)));b.extend(code);b.extend(bytes(size-len(code)))
        struct.pack_into('<8sIIIIIIHHI',b,off,b'.tbicon',len(code),rva,size,raw,0,0,0,0,0x60000020)
        struct.pack_into('<H',b,p+6,self.count+1)
        struct.pack_into('<I',b,self.opt+4,struct.unpack_from('<I',b,self.opt+4)[0]+size)
        struct.pack_into('<I',b,self.opt+56,align(rva+max(len(code),size),self.sa))
        self.secs.append((b'.tbicon',len(code),rva,size,raw))
        self.count+=1
    def patch_calls(self,start,end,callee,new_targets):
        off=self.offset(start); maxoff=self.offset(end)
        # Match full rel32 call encoding within the known caller only. Assert exact
        # count; no global search for coincidental byte patterns.
        sites=[i for i in range(off,maxoff-4)
               if self.data[i]==0xe8 and start+(i-off)+5+struct.unpack_from('<i',self.data,i+1)[0]==callee]
        assert len(sites)==len(new_targets),(hex(start),sites,new_targets)
        changes=[]
        for i,new in zip(sites,new_targets):
            at=start+i-off
            if new is not None:
                struct.pack_into('<i',self.data,i+1,new-(at+5));changes.append((at,new))
        return changes

def symbols(path):
    entries=subprocess.check_output(['nm','-n',str(path)],text=True).splitlines()
    return {a[2]:int(a[0],16) for l in entries if len(a:=l.split(maxsplit=2))==3 and a[0]!='U' and a[0].isalnum()}

def main(src,out):
    original=src.read_bytes(); pe=PE(original); b=pe.data
    assert check(original,pe.pe)==struct.unpack_from('<I',original,pe.opt+64)[0],'Invalid source PE checksum'
    sym=symbols(src)
    required={
      'linkPath':'linkPath','cp':'cp','refreshIconShortcut':'refreshIconShortcut','addTray':'addTray',
      'customIcons':'customIcons','iconFile':'iconFile','CoInitializeEx':'CoInitializeEx','CoUninitialize':'CoUninitialize',
      'GetModuleHandleW':'GetModuleHandleW','GetProcAddress':'GetProcAddress',
      'SHGetKnownFolderPath':'SHGetKnownFolderPath','CoTaskMemFree':'CoTaskMemFree',
      'combine':'combine.constprop.0','len':'len'}
    # Known ABI and caller instruction patterns from the exact 4.7.2 assembly.
    # Displacements inferred from symbol names, not file offsets. If a later build
    # changes code ordering or the function contract, abort rather than guessing.
    expected={
       'linkPath':'5731c04531c04889d7', 'refreshIconShortcut':'415531c041544989d4',
       'iconChanged':'4154554889d55756534883ec40',
       'run':'554c8d05',
       'setWindowIcons':'564883ec304c8b0a'}
    for name,start in expected.items():
        o=pe.offset(sym[name]); val=bytes.fromhex(start)
        assert b[o:o+len(val)]==val, f'{name} differs from 4.7.2 ABI'
    rva=pe.next_rva(); va=pe.imagebase+rva
    with tempfile.TemporaryDirectory() as d:
        d=pathlib.Path(d); obj=d/'tb.o'; elf=d/'tb.elf'; blob=d/'tb.bin'
        assembly=pathlib.Path(__file__).with_name('taskbar.S')
        subprocess.run(['as','--64','-o',str(obj),str(assembly)],check=True)
        defs=[f'--defsym=orig_{k}={sym[v]:#x}' for k,v in required.items()]
        subprocess.run(['ld','-Ttext',f'{va:#x}','-e','refreshProgramsAndPins',*defs,'-o',str(elf),str(obj)],check=True)
        subprocess.run(['objcopy','-O','binary','--only-section=.text',str(elf),str(blob)],check=True)
        ext=symbols(elf); code=blob.read_bytes()
    # Retain old functions and all existing updater/selector handlers.
    changes=[]
    changes+=pe.patch_calls(sym['refreshIconShortcut'],sym['iconChanged'],sym['linkPath'],[ext['resolvePinnedPath']])
    changes+=pe.patch_calls(sym['iconChanged'],sym['chooseCustomAppIcon'],sym['refreshIconShortcut'],[None,ext['refreshProgramsAndPins']])
    changes+=pe.patch_calls(sym['run'],sym['linkPath'],sym['addTray'],[ext['trayAndRestorePins']])
    # Only two SHCNE_UPDATEITEM notifications in the actual icon refresh functions:
    # explicitly request delivery, asynchronously, for the changed item. Keep all
    # unrelated shell state untouched. No global icon cache flush.
    for name,end in [('refreshIconShortcut','iconChanged'),('iconChanged','chooseCustomAppIcon')]:
        st=pe.offset(sym[name]); en=pe.offset(sym[end])
        pat=bytes.fromhex('ba05000000')
        sites=[x for x in range(st,en) if b[x:x+5]==pat and any(
            b[y]==0xe8 and sym[name]+(y-st)+5+struct.unpack_from('<i',b,y+1)[0]==sym['SHChangeNotify']
            for y in range(x+5,min(x+20,en-4)))]
        assert len(sites)==1,(name,sites)
        struct.pack_into('<I',b,sites[0]+1,0x2005)
    pe.add_code(code,rva)
    struct.pack_into('<I',b,pe.opt+64,check(b,pe.pe))
    assert len(b)<=32*1024*1024,'32 MiB auto-update cap exceeded'
    assert check(b,pe.pe)==struct.unpack_from('<I',b,pe.opt+64)[0]
    out.write_bytes(b)
    print(f'Taskbar extension {len(code)} bytes, RVA {rva:#x}; {len(changes)} redirected calls: {changes}')
    print('New native code symbols:',{k:hex(ext[k]) for k in ['resolvePinnedPath','refreshProgramsAndPins','trayAndRestorePins','refreshPins']})
    print(f'Input SHA256 {hashlib.sha256(original).hexdigest()}, output {len(b)} bytes SHA256 {hashlib.sha256(b).hexdigest()}')

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit(__doc__)
    src,out=map(pathlib.Path,sys.argv[1:]);assert src.resolve()!=out.resolve()
    main(src,out)
