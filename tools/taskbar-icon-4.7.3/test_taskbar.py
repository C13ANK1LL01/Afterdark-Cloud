#!/usr/bin/env python3
"""Emulate exact patched x64 native paths (real PE code, fake Win32/COM shell).
Requires unicorn; does not need or modify a Windows desktop or the user's pins.
Validates icon application/reset, existing own pins only incl renamed, no unrelated
links, no pin files / enumeration, startup persistence and graceful API failures.
"""
import sys, pathlib, struct
from unicorn import Uc,UC_ARCH_X86,UC_MODE_64,UC_HOOK_CODE
from unicorn.x86_const import *
from patch_taskbar import PE,symbols,check

MASK=(1<<64)-1
dirpath=r'C:\Users\Stéfan 音楽\AppData\Roaming\Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar'
roam=r'C:\Users\Stéfan 音楽\AppData\Roaming'
programs=roam+r'\Microsoft\Windows\Start Menu\Programs'
desktop=r'C:\Users\Stéfan 音楽\Desktop'
exe=r'C:\Users\Stéfan 音楽\AppData\Local\AfterdarkCloud\Afterdark Cloud.exe'
icon=r'C:\Users\Stéfan 音楽\AppData\Local\AfterdarkCloud\CustomAppIcon.ico'

def utf(s): return s.encode('utf-16le')+b'\0\0'
class Fixture:
    def __init__(self, binary, delta=0):
        p=PE(pathlib.Path(binary).read_bytes()); self.p=p
        self.sym={k:v+delta for k,v in symbols(binary).items()}; self.base=p.imagebase+delta
        self.tbnext=self.base+next(rva for name,_,rva,_,_ in p.secs if name==b'.tbicon')
        # Resolve new entrypoints from actual call targets, then the refreshPins
        # direct relative call within wrapper, independent of PE section location.
        self.mem=Uc(UC_ARCH_X86, UC_MODE_64)
        size=struct.unpack_from('<I',p.data,p.opt+56)[0]
        self.mem.mem_map(self.base,size)
        headers=struct.unpack_from('<I',p.data,p.opt+60)[0]
        self.mem.mem_write(self.base,bytes(p.data[:headers]))
        for name,vs,rva,rs,raw in p.secs:
            if raw and rs:self.mem.mem_write(self.base+rva,bytes(p.data[raw:raw+rs]))
        # Rebase normal DIR64 references exactly like the PE loader when needed.
        if delta:
            rva,sz=struct.unpack_from('<II',p.data,p.opt+112+5*8)
            pos=self.base+rva; end=pos+sz
            while pos<end:
                page,n=struct.unpack('<II',self.mem.mem_read(pos,8)); assert n>=8
                for off in range(pos+8,pos+n,2):
                    entry=struct.unpack('<H',self.mem.mem_read(off,2))[0]
                    if entry>>12==10:
                        dst=self.base+page+(entry&0xfff); self.qwrite(dst,self.qread(dst)+delta)
                    else:assert entry>>12==0
                pos+=n
        self.mem.mem_map(0x80000000,0x100000)
        self.mem.mem_map(0x90000000,0x100000)
        self.heap=0x90000000;self.stop=0x900ff000
        self.hooks={}; self.stubnext=0x900e0000
        self.folder_roam=self.write_str(roam);self.folder_prog=self.write_str(programs);self.folder_desktop=self.write_str(desktop)
        self.mem.mem_write(self.sym['exe'],utf(exe)); self.mem.mem_write(self.sym['iconFile'],utf(icon))
        self.custom=(0x111,0x222);self.default=(0x333,0x444)
        self.mem.mem_write(self.sym['customIcons'],struct.pack('<QQ',*self.custom))
        self.mem.mem_write(self.sym['defaultIcons'],struct.pack('<QQ',*self.default))
        for name,h in [('host',0x101),('frame',0x202),('ip',0x303)]:self.qwrite(self.sym[name],h)
        self.folders={bytes.fromhex('db85b63ef965f64ca03ae3ef65729f3d'):self.folder_roam,
                      bytes(self.mem.mem_read(self.sym['folderPrograms'],16)):self.folder_prog,
                      bytes(self.mem.mem_read(self.sym['folderDesktop'],16)):self.folder_desktop}
        self.folder_files={programs+r'\Afterdark Cloud.lnk':exe,desktop+r'\Afterdark Cloud.lnk':exe}
        self.pins=[('Afterdark Cloud.lnk',exe),('renamed favourite.lnk',exe.upper()),
                   ('お気に入り ✨.LNK',exe),
                   ('DOS alias.lnkfoo',exe),('reparse.lnk',exe),
                   ('unrelated.lnk',r'C:\Some Other\Another.exe'),
                   ('Afterdark Cloud backup.lnk',r'C:\OtherInstall\Afterdark Cloud.exe')]
        self.notify=[];self.saved={};self.wm=[];self.tray=[];self.com=[];self.closed=0
        self.missing_api=None;self.com_fail=False;self.folder_fail=False;self.no_pins=False
        self.path=None;self.selected=None;self.list_index=0
        self.current_icon={}
        self.tray_called=0;self.getproc=[];self.find_calls=[]
        self.objects=self.make_com()
        for n,fn in [('GetModuleHandleW',lambda self:123),('GetProcAddress',Fixture.get_proc),
                     ('SHGetKnownFolderPath',Fixture.known_folder),('CoTaskMemFree',lambda self:0),
                     ('GetFileAttributesW',Fixture.attrs),('CoCreateInstance',Fixture.create_instance),
                     ('lstrcmpiW',Fixture.compare),('SHChangeNotify',Fixture.notify_item),
                     ('CoInitializeEx',Fixture.com_init),('CoUninitialize',Fixture.com_uninit),
                     ('SendMessageW',Fixture.send_message),('Shell_NotifyIconW',Fixture.notify_tray),
                     ('addTray',Fixture.add_tray),('DestroyIcon',lambda self:1),
                     ('info',lambda self:0)]:
            self.hooks[self.sym[n]]=fn
        self.api={n:self.newstub(fn) for n,fn in [('FindFirstFileW',Fixture.find_first),('FindNextFileW',Fixture.find_next),('FindClose',Fixture.find_close)]}
        self.mem.hook_add(UC_HOOK_CODE,self.hook)
        self.wrapper=self.call_target(self.sym['iconChanged']+0x10e)
        self.startup=self.call_target(self.sym['run']+0x3cd)
    def reg(self,r):return self.mem.reg_read(r)
    def qread(self,a):return struct.unpack('<Q',self.mem.mem_read(a,8))[0]
    def qwrite(self,a,v):self.mem.mem_write(a,struct.pack('<Q',v&MASK))
    def alloc(self,n):
        a=self.heap; self.heap+=(n+15)&~15;return a
    def write_str(self,s):
        b=utf(s);p=self.alloc(len(b));self.mem.mem_write(p,b);return p
    def read_str(self,p,wide=True):
        b=bytearray(); step=2 if wide else 1
        for i in range(8192):
            c=bytes(self.mem.mem_read(p+i*step,step))
            if c==bytes(step):return b.decode('utf-16le' if wide else 'ascii')
            b.extend(c)
        raise AssertionError('Unterminated string')
    def call_target(self,addr):
        z=bytes(self.mem.mem_read(addr,5));assert z[0]==0xe8
        return addr+5+struct.unpack_from('<i',z,1)[0]
    def newstub(self,fn):
        p=self.stubnext;self.stubnext+=16;self.hooks[p]=fn;return p
    def make_com(self):
        self.link=self.alloc(8);self.persist=self.alloc(8)
        linktable=self.alloc(0xa0);pers_table=self.alloc(0x40)
        self.qwrite(self.link,linktable);self.qwrite(self.persist,pers_table)
        for p,f in [(linktable,Fixture.query),(linktable+0x10,lambda self:1),
                    (linktable+0x18,Fixture.get_path),(linktable+0x88,Fixture.set_icon),
                    (pers_table+0x10,lambda self:1),(pers_table+0x28,Fixture.load_link),
                    (pers_table+0x30,Fixture.save_link)]:
            self.qwrite(p,self.newstub(f))
    def hook(self,uc,addr,size,unused):
        if addr==self.stop:uc.emu_stop();return
        fn=self.hooks.get(addr)
        if fn:
            # Ensure Win64 ABI stack alignment at every API/stub entry.
            rsp=self.reg(UC_X86_REG_RSP); assert rsp%16==8,(hex(addr),hex(rsp))
            ret=fn(self)
            self.mem.reg_write(UC_X86_REG_RAX,ret&MASK)
            self.mem.reg_write(UC_X86_REG_RSP,rsp+8)
            self.mem.reg_write(UC_X86_REG_RIP,self.qread(rsp))
    def get_proc(self):
        s=self.read_str(self.reg(UC_X86_REG_RDX),False);self.getproc.append(s)
        return 0 if s==self.missing_api else self.api.get(s,0)
    def known_folder(self):
        guid=bytes(self.mem.mem_read(self.reg(UC_X86_REG_RCX),16))
        p=self.folders[guid]
        if self.folder_fail and p==self.folder_roam:return 0x80004005
        self.qwrite(self.reg(UC_X86_REG_R9),p);return 0
    def attrs(self):
        p=self.read_str(self.reg(UC_X86_REG_RCX))
        return 0x20 if p in self.all_links() else 0xffffffff
    def all_links(self):
        return {**self.folder_files,**{dirpath+'\\'+n:t for n,t in self.pins if t is not None}}
    def create_instance(self):
        assert self.reg(UC_X86_REG_R8)==1
        self.qwrite(self.qread(self.reg(UC_X86_REG_RSP)+0x28),self.link);self.path=None;self.selected=None;return 0
    def compare(self):
        return int(self.read_str(self.reg(UC_X86_REG_RCX)).casefold()!=self.read_str(self.reg(UC_X86_REG_RDX)).casefold())
    def notify_item(self):
        self.notify.append((self.reg(UC_X86_REG_RCX),self.reg(UC_X86_REG_RDX),self.read_str(self.reg(UC_X86_REG_R8))));return 0
    def query(self):
        self.qwrite(self.reg(UC_X86_REG_R8),self.persist);return 0
    def load_link(self):
        self.path=self.read_str(self.reg(UC_X86_REG_RDX));return 0 if self.path in self.all_links() else 0x80004005
    def get_path(self):
        self.mem.mem_write(self.reg(UC_X86_REG_RDX),utf(self.all_links()[self.path]));return 0
    def set_icon(self):
        self.selected=self.read_str(self.reg(UC_X86_REG_RDX));assert self.reg(UC_X86_REG_R8)==0;return 0
    def save_link(self):
        assert self.path==self.read_str(self.reg(UC_X86_REG_RDX))
        assert self.all_links()[self.path].casefold()==exe.casefold(),'Unrelated link mutation'
        self.saved[self.path]=self.selected;return 0
    def com_init(self):
        self.com.append('init');return 0x80010106 if self.com_fail else 0
    def com_uninit(self):self.com.append('uninit');return 0
    def send_message(self):
        self.wm.append(tuple(self.reg(r) for r in (UC_X86_REG_RCX,UC_X86_REG_RDX,UC_X86_REG_R8,UC_X86_REG_R9)));return 0
    def notify_tray(self):
        self.tray.append(self.qread(self.reg(UC_X86_REG_RDX)+0x20));return 1
    def add_tray(self):self.tray_called+=1;return 0x123456
    def fill_find(self,p):
        name, target=self.pins[self.list_index]
        z=bytearray(592);struct.pack_into('<I',z,0,0x10 if target is None else (0x400 if name=='reparse.lnk' else 0x20))
        raw=utf(name);z[44:44+len(raw)]=raw
        self.mem.mem_write(p,bytes(z))
    def find_first(self):
        path=self.read_str(self.reg(UC_X86_REG_RCX));self.find_calls.append(path)
        assert path==dirpath+r'\*.lnk',repr(path)
        if self.no_pins:return -1
        self.list_index=0;self.fill_find(self.reg(UC_X86_REG_RDX));return 0xFEED
    def find_next(self):
        assert self.reg(UC_X86_REG_RCX)==0xFEED
        self.list_index+=1
        if self.list_index>=len(self.pins):return 0
        self.fill_find(self.reg(UC_X86_REG_RDX));return 1
    def find_close(self):
        assert self.reg(UC_X86_REG_RCX)==0xFEED;self.closed+=1;return 1
    def run(self,pc,rcx=0,rdx=0):
        stack=0x800ff008;self.qwrite(stack,self.stop);self.mem.reg_write(UC_X86_REG_RSP,stack)
        self.mem.reg_write(UC_X86_REG_RCX,rcx);self.mem.reg_write(UC_X86_REG_RDX,rdx)
        self.mem.emu_start(pc,self.stop+1,count=3000000)
        assert self.mem.reg_read(UC_X86_REG_RIP)==self.stop
        assert self.mem.reg_read(UC_X86_REG_RSP)==stack+8
        return self.reg(UC_X86_REG_RAX)
    def apply(self,reset=False):
        if reset:self.mem.mem_write(self.sym['customIcons'],bytes(16))
        self.run(self.sym['iconChanged'],self.alloc(16),self.sym['exe' if reset else 'iconFile'])
        selected=self.default if reset else self.custom
        assert self.wm==[(h,0x80,i,val) for h in (0x101,0x202,0x303) for i,val in enumerate(selected)],self.wm
        assert self.tray==[selected[0]],self.tray

def main(binary):
    for delta in (0,0x50000000):
        x=Fixture(binary,delta);x.pins.append(('folder.lnk',None));x.apply()
        assert len(x.saved)==5,x.saved
        assert set(x.saved)=={programs+r'\Afterdark Cloud.lnk',desktop+r'\Afterdark Cloud.lnk',
                              dirpath+r'\Afterdark Cloud.lnk',dirpath+r'\renamed favourite.lnk',dirpath+r'\お気に入り ✨.LNK'}
        assert all(t==icon for t in x.saved.values())
        assert x.closed==1 and x.com==['init','uninit']
        before=dict(x.saved);x.wm.clear();x.tray.clear();x.apply();assert x.saved==before and x.closed==2 and x.com==['init','uninit','init','uninit']
        assert all(event==0x2000 and flags==0x2005 for event,flags,path in x.notify),x.notify
        y=Fixture(binary,delta);y.apply(reset=True)
        assert all(t==exe for t in y.saved.values()) and len(y.saved)==5
        assert y.closed==1
        z=Fixture(binary,delta);ret=z.run(z.startup)
        assert ret==0x123456 and z.tray_called==1 and len(z.saved)==3 and z.com==['init','uninit']
        z=Fixture(binary,delta);z.mem.mem_write(z.sym['customIcons'],bytes(16))
        z.run(z.startup);assert not z.saved and not z.com and z.tray_called==1
        z=Fixture(binary,delta);z.no_pins=True;z.apply();assert len(z.saved)==2 and not z.closed
        z=Fixture(binary,delta);z.folder_fail=True;z.apply();assert len(z.saved)==2 and not z.closed
        z=Fixture(binary,delta);z.missing_api='FindNextFileW';z.apply();assert len(z.saved)==2 and not z.closed
        z=Fixture(binary,delta);z.com_fail=True;z.run(z.startup);assert not z.saved and z.com==['init'] and z.tray_called==1
        print(f'PASS base+{delta:#x}: real WM_SETICON and tray paths; exact own .lnk pins (incl renamed, Unicode/uppercase; no reparse/alias) only; same selection; reset; startup restore; no-pin and failed API/COM/folder')
    print('All native emulation fixtures passed. Windows Explorer UI not emulated.')

if __name__=='__main__':main(sys.argv[1])
