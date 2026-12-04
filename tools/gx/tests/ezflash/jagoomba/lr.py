import ctypes as C, os, sys, time
import numpy as np
from PIL import Image
CORE=os.environ.get('GX_MGBA_CORE', os.path.expanduser('~/Applications/RetroArch.AppImage.home/.config/retroarch/cores/mgba_libretro.so'))
B,Y,SEL,START,UP,DOWN,LEFT,RIGHT,A,X,L,R=range(12)
class GI(C.Structure): _fields_=[('path',C.c_char_p),('data',C.c_void_p),('size',C.c_size_t),('meta',C.c_char_p)]
class AV(C.Structure): _fields_=[('bw',C.c_uint),('bh',C.c_uint),('mw',C.c_uint),('mh',C.c_uint),('asp',C.c_float),('fps',C.c_double),('sr',C.c_double)]
class SI(C.Structure): _fields_=[('name',C.c_char_p),('ver',C.c_char_p),('ext',C.c_char_p),('nf',C.c_bool),('bz',C.c_bool)]
class Var(C.Structure): _fields_=[('key',C.c_char_p),('value',C.c_char_p)]
ENV=C.CFUNCTYPE(C.c_bool,C.c_uint,C.c_void_p)
VID=C.CFUNCTYPE(None,C.c_void_p,C.c_uint,C.c_uint,C.c_size_t)
AS=C.CFUNCTYPE(None,C.c_int16,C.c_int16)
ASB=C.CFUNCTYPE(C.c_size_t,C.c_void_p,C.c_size_t)
IP=C.CFUNCTYPE(None)
IS=C.CFUNCTYPE(C.c_int16,C.c_uint,C.c_uint,C.c_uint,C.c_uint)
class Core:
    def __init__(s,rom,opts=None,sysdir=None,savedir=None):
        s.lib=C.CDLL(CORE); s.opts=opts or {}; s.keys=0; s.fmt=2; s.frame=None; s.audio=[]; s.nframes=0
        sysdir=sysdir or os.path.join(os.environ.get('GX_WORKDIR','/var/tmp'),'gx_mgba_sys')
        os.makedirs(sysdir,exist_ok=True); s.sysdir=sysdir.encode(); s.savedir=(savedir or sysdir).encode(); s.keep=[]
        def env(cmd,data):
            if cmd==9: C.cast(data,C.POINTER(C.c_char_p))[0]=s.sysdir; return True
            if cmd==31: C.cast(data,C.POINTER(C.c_char_p))[0]=s.savedir; return True
            if cmd==10: s.fmt=C.cast(data,C.POINTER(C.c_int))[0]; return s.fmt in (0,1,2)
            if cmd==15:
                v=C.cast(data,C.POINTER(Var))[0]; k=v.key.decode()
                if k in s.opts:
                    b=s.opts[k].encode(); s.keep.append(b); v.value=b; return True
                return False
            if cmd==17: C.cast(data,C.POINTER(C.c_bool))[0]=False; return True
            return False
        def vid(d,w,h,p):
            if d:
                raw=C.string_at(d,p*h)
                if s.fmt==2:
                    a=np.frombuffer(raw,dtype='<u2').reshape(h,p//2)[:,:w].astype(np.uint32)
                    r=(a>>11)&31; g=(a>>5)&63; b=a&31
                    s.frame=np.stack([(r*255+15)//31,(g*255+31)//63,(b*255+15)//31],-1).astype(np.uint8)
                elif s.fmt==1:
                    a=np.frombuffer(raw,dtype=np.uint8).reshape(h,p)[:,:w*4].reshape(h,w,4)
                    s.frame=a[:,:,[2,1,0]].copy()
                else:
                    a=np.frombuffer(raw,dtype='<u2').reshape(h,p//2)[:,:w].astype(np.uint32)
                    r=(a>>10)&31; g=(a>>5)&31; b=a&31
                    s.frame=np.stack([(r*255+15)//31,(g*255+15)//31,(b*255+15)//31],-1).astype(np.uint8)
        def asb(d,n):
            s.audio.append(np.frombuffer(C.string_at(d,n*4),dtype='<i2').copy()); return n
        s.cb=(ENV(env),VID(vid),AS(lambda l,r:None),ASB(asb),IP(lambda:None),IS(lambda p,d,i,idd:(s.keys>>idd)&1 if (p==0 and d==1) else 0))
        L_=s.lib
        L_.retro_set_environment(s.cb[0]); L_.retro_init()
        L_.retro_set_video_refresh(s.cb[1]); L_.retro_set_audio_sample(s.cb[2]); L_.retro_set_audio_sample_batch(s.cb[3])
        L_.retro_set_input_poll(s.cb[4]); L_.retro_set_input_state(s.cb[5])
        s.data=open(rom,'rb').read(); s.buf=C.create_string_buffer(s.data,len(s.data))
        gi=GI(rom.encode(),C.cast(s.buf,C.c_void_p),len(s.data),None)
        assert L_.retro_load_game(C.byref(gi)),'load fail'
        av=AV(); L_.retro_get_system_av_info(C.byref(av)); s.av=av
        L_.retro_get_memory_data.restype=C.c_void_p; L_.retro_get_memory_size.restype=C.c_size_t
        L_.retro_serialize_size.restype=C.c_size_t
    def run(s,n=1,keys=None):
        if keys is not None: s.keys=keys
        for _ in range(n):
            s.lib.retro_run(); s.nframes+=1
            if getattr(s,'logging',False): s.series.append(fpsv(s))
    def press(s,key,hold=6,rel=12):
        s.run(hold,1<<key); s.run(rel,0)
    def shot(s,path):
        Image.fromarray(s.frame).save(path)
    def state(s):
        n=s.lib.retro_serialize_size(); b=C.create_string_buffer(n); assert s.lib.retro_serialize(b,n); return bytes(b)
    def mem(s,i):
        p=s.lib.retro_get_memory_data(i); n=s.lib.retro_get_memory_size(i)
        return C.string_at(p,n) if p else b''
    def reset(s): s.lib.retro_reset()
    def audio_level(s,take=60):
        a=np.concatenate(s.audio[-take:]).astype(float) if s.audio else np.zeros(1); return float(np.sqrt((a**2).mean()))

def _save(s,path): open(path,'wb').write(s.state())
def _load(s,path):
    b=open(path,'rb').read(); buf=C.create_string_buffer(b,len(b)); assert s.lib.retro_unserialize(buf,len(b))
Core.save_state=_save; Core.load_state=_load
KM={'u':UP,'d':DOWN,'l':LEFT,'r':RIGHT,'A':A,'B':B,'S':START,'E':SEL,'L':L,'R':R}
import struct
FPSOFF=124444
def fpsv(c): return struct.unpack_from('<I',c.state(),FPSOFF)[0]
RATES=[]
_last={}
def drive(c,cmds,shotdir='.'):
    """cmds: space separated: wN wait N frames; tokens of key letters hold 4 frames then release 8 (e.g. 'A', 'uu'); hN:key hold; shot:name"""
    for t in cmds.split():
        if t[0]=='w' and t[1:].isdigit(): c.run(int(t[1:]))
        elif t.startswith('m:'):
            lab=t[2:]; v=fpsv(c); n=c.nframes
            if _last: 
                dn=n-_last['n']; dv=(v-_last['v'])&0xffffffff
                r=dv*59.7275/dn if dn else 0; RATES.append((lab,dn,dv,r)); print('rate %-12s gba_frames %5d gbc_frames %5d -> %.1f fps'%(lab,dn,dv,r))
            _last['n']=n; _last['v']=v
        elif t.startswith('shot:'): c.shot(f'{shotdir}/{t[5:]}.png')
        elif t.startswith('h') and ':' in t:
            n,k=t[1:].split(':'); c.run(int(n),1<<KM[k]); c.run(2,0)
        else:
            for k in t: c.run(4,1<<KM[k]); c.run(8,0)

def series_stats(ser,win=60):
    """ser: counter value per GBA frame -> list of per-window GBC fps"""
    out=[]
    for i in range(0,len(ser)-win,win):
        out.append(((ser[i+win]-ser[i])&0xffffffff)*59.7275/win)
    return out

WBASE=124840
def wram(c,addr,n=1):
    b=c.state(); o=WBASE+addr-0xc000; return b[o:o+n]
def pos(c):
    b=c.state(); g=lambda a:b[WBASE+a-0xc000]
    return dict(map=g(0xd36a),y=g(0xd36d),x=g(0xd36e))

def poke_state(c,addr,val=None,setbit=None):
    b=bytearray(c.state()); o=WBASE+addr-0xc000
    if setbit is not None: b[o]|=1<<setbit
    else: b[o]=val
    buf=C.create_string_buffer(bytes(b),len(b)); assert c.lib.retro_unserialize(buf,len(b))

def _setsram(s,data):
    p=s.lib.retro_get_memory_data(0); n=s.lib.retro_get_memory_size(0); C.memmove(p,data[:n],min(n,len(data)))
Core.set_sram=_setsram
