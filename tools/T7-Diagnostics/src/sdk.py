"""Optional Canon EDSDK 13.x x64. No shutter or file commands."""
import ctypes as c, struct, time, io, contextlib, math
from PIL import Image
from camera import ROOT, Problem, alias, firmware, lens, prop, measure, utc, check, stats
DLL=ROOT/'CanonSDK'/'EDSDK.dll'
IDS={2:'Model',7:'Firmware',8:'Battery',11:'Save destination',16:'Battery quality'}
for start,words in [
    (0x100,'Image_quality JPEG_quality Orientation - Focus_info Digital_exposure White_balance Colour_temperature WB_shift Contrast Saturation Colour_tone Sharpness Colour_space - Photo_effect Filter_effect Toning_effect Parameter_set Colour_matrix Picture_style Style_description'),
    (0x400,'Exposure_mode Drive_mode ISO Metering_mode AF_mode Aperture Shutter_speed Exposure_compensation Flash_compensation Focal_length Available_shots Bracketing WB_bracket Lens AE_bracket FE_bracket ISO_bracket Noise_reduction Flash_on Red_eye Flash_mode - Lens_status'),
    (0x500,'Live_View_output Live_View_mode Preview_WB Preview_temperature DOF_preview - - Zoom Zoom_position Focus_aid - Image_position Histogram_status - Preview_AF')]:
    IDS.update({start+i:x.replace('_',' ') for i,x in enumerate(words.split()) if x!='-'})
IDS[0x540]='Preview coordinates'
IDS[0x436]='Selected exposure mode'
IDS[0x302]='WB coefficients'
FORMATS={1:'I',3:'b',4:'h',6:'B',7:'H',8:'i',9:'I',10:'q',11:'Q',12:'f',13:'d',20:'iI',21:'ii',22:'iiii'}
ARRAY={30:'I',31:'b',32:'h',33:'i',34:'B',35:'H',36:'I',37:'iI'}
def decode(i,t,b):
    if not b or len(b)>65536:return None
    if t==2:
        clean={2:alias,7:firmware,0x40d:lens}.get(i)
        return clean(b.split(b'\0')[0].decode('ascii','replace')) if clean else None
    if i in (2,7,0x40d):return None
    if t in FORMATS:
        fmt='<'+FORMATS[t]
        if len(b)!=struct.calcsize(fmt):return None
        x=struct.unpack(fmt,b)
        if not all(math.isfinite(v) for v in x):return None
        return x[0] if len(x)==1 else list(x)
    if t in ARRAY:
        fmt='<'+ARRAY[t]
        if len(b)%struct.calcsize(fmt) or len(b)>4096:return None
        return [a[0] if len(a)==1 else list(a) for a in struct.iter_unpack(fmt,b)]
    if t==101 and i==0x104 and len(b)>=20:
        *rect,count=struct.unpack_from('<4iI',b)
        if count>128 or len(b)<20+count*32:return None
        points=[]
        for j in range(count):
            v,s,f,*a=struct.unpack_from('<III4i',b,20+j*32)
            if v:points.append(dict(selected=s,focus=f,rect=a))
        return dict(image=rect,points=points)
    if t==102 and i==0x115 and len(b)%4==0 and len(b)<=64:return list(struct.unpack('<'+'i'*(len(b)//4),b))
    return None
def label(i,x):
    if type(x)!=int:return None
    if i==0x402 and x==0:return 'Auto'
    if i==0x402 and 0x28<=x<=0x98:return 'ISO ~'+str(round(100*2**((x-72)/8)))
    if i==0x405 and 8<=x<=112:return 'f/%.1f (approx.)'%2**((x-8)/16)
    if i==0x406 and x==12:return 'Bulb'
    if i==0x406 and 16<=x<=168:return '%.6g s (approx.)'%2**((56-x)/8)
    if i==0x407:return '%.2f EV (approx.)'%(c.c_int8(x).value/8)
    return {0x400:{0:'Program',1:'Tv',2:'Av',3:'Manual',4:'Bulb'},0x401:{0:'Single',1:'Continuous'},
        0x404:{0:'One Shot',1:'AI Servo',2:'AI Focus',3:'Manual'},0x403:{1:'Spot',3:'Evaluative',4:'Partial',5:'Centre weighted'},
        0x106:{0:'Auto',1:'Daylight',2:'Cloudy',3:'Tungsten',4:'Fluorescent',5:'Flash',8:'Shade'},
        0x501:{0:'Off',1:'On'},0x500:{0:'Off',1:'Camera',2:'PC',3:'Camera and PC'}}.get(i,{}).get(x)
P,U,ref=c.c_void_p,c.c_uint32,c.byref
def ok(rc):
    if rc:raise Problem('Canon SDK error 0x%08X'% (rc&0xffffffff))
@contextlib.contextmanager
def session():
    if not DLL.is_file():raise Problem('Licensed Canon x64 SDK absent. See README for Live View setup.')
    status=c.windll.ole32.CoInitializeEx(None,2)
    if status<0:raise Problem('The SDK requires an STA thread.')
    try:
        with _session() as pair:yield pair
    finally:c.windll.ole32.CoUninitialize()
@contextlib.contextmanager
def _session():
    try:d=c.WinDLL(str(DLL))
    except OSError:raise Problem('Canon runtime unavailable. Check x64 SDK dependencies.')
    cameras=P();cam=P();opened=False
    ok(d.EdsInitializeSDK())
    try:
        ok(d.EdsGetCameraList(ref(cameras)))
        n=U();ok(d.EdsGetChildCount(cameras,ref(n)))
        if n.value!=1:raise Problem('Canon SDK needs exactly one camera.')
        ok(d.EdsGetChildAtIndex(cameras,0,ref(cam)))
        ok(d.EdsOpenSession(cam));opened=True
        if not get(d,cam,2)['raw']:raise Problem('Canon SDK model mismatch.')
        yield d,cam
    finally:
        if opened:d.EdsCloseSession(cam)
        if cam:d.EdsRelease(cam)
        if cameras:d.EdsRelease(cameras)
        d.EdsTerminateSDK()
def get(d,cam,i,desc=False):
    row=prop('EDSDK',IDS[i],hex(i))
    t=U();size=U()
    try:
        ok(d.EdsGetPropertySize(cam,i,0,ref(t),ref(size)))
        if not 0<size.value<=65536:raise Problem('Invalid size')
        b=c.create_string_buffer(size.value)
        ok(d.EdsGetPropertyData(cam,i,0,size,b))
        x=decode(i,t.value,b.raw)
        row=prop('EDSDK',IDS[i],hex(i),x,t.value,size.value,label=label(i,x))
        if desc:
            fields=(c.c_int32*131)()
            if not d.EdsGetPropertyDesc(cam,i,ref(fields)) and 0<=fields[2]<=128:
                row['supported']=dict(form=fields[0],access_code=fields[1],values=fields[3:3+fields[2]])
    except Problem as e:row['detail']=str(e)
    return row
def snapshot(r,sim,stop):
    rows={}
    if sim:
        for i,x in [(0x402,88),(0x405,48),(0x406,112),(0x40d,'EF-S18-55mm'),(0x501,0)]:
            rows[i]=prop('EDSDK',IDS[i],hex(i),x,9 if type(x)==int else 2,4 if type(x)==int else len(x)+1,label=label(i,x))
    else:
        try:
            with session() as (d,cam):
                for i in IDS:
                    check(stop);start=time.perf_counter()
                    rows[i]=get(d,cam,i,True)
                    if rows[i]['raw'] is not None:measure(r,'SDK '+IDS[i],(time.perf_counter()-start)*1000)
                for _ in range(4):
                    check(stop);start=time.perf_counter();row=get(d,cam,0x402,True)
                    if row['raw'] is not None:measure(r,'SDK ISO',(time.perf_counter()-start)*1000)
        except (Problem,AttributeError,OSError) as e:
            if str(e)=='Canon SDK model mismatch.':r['_model_conflict']=True
            r['warnings'].append(str(e) if isinstance(e,Problem) else 'SDK interface unavailable.')
    for i,name in IDS.items():r['properties'].append(rows.get(i,prop('EDSDK',name,hex(i))))
    if rows.get(2,{}).get('raw'):r['device']['model']=rows[2]['raw']
    r['properties'].append(prop('USB','Body temperature',None,detail='Check sample MakerNotes separately.'))
def frame(d,cam):
    stream=P();evf=P()
    try:
        ok(d.EdsCreateMemoryStream(c.c_uint64(0),ref(stream)))
        ok(d.EdsCreateEvfImageRef(stream,ref(evf)))
        start=time.perf_counter()
        rc=d.EdsDownloadEvfImage(cam,evf)
        elapsed=(time.perf_counter()-start)*1000
        if rc in (0xa102,0x81):return None,elapsed,{},rc
        ok(rc)
        n=c.c_uint64();ptr=P()
        ok(d.EdsGetLength(stream,ref(n)));ok(d.EdsGetPointer(stream,ref(ptr)))
        if not ptr or not 0<n.value<32*1024**2:raise Problem('Invalid preview size.')
        tags={IDS[i]:get(d,evf,i)['raw'] for i in (0x540,0x50b,0x507,0x508,0x104,0x502)}
        return c.string_at(ptr,n.value),elapsed,tags,0
    finally:
        if evf:d.EdsRelease(evf)
        if stream:d.EdsRelease(stream)
def route(d,cam,value):
    data=U(value)
    ok(d.EdsSetPropertyData(cam,0x500,0,4,ref(data)))
@contextlib.contextmanager
def output(d,cam):
    if not alias(get(d,cam,2)['raw']):raise Problem('Live View requires a fresh camera model match.')
    if get(d,cam,7)['raw']!='1.1.0':raise Problem('Live View requires verified 1.1.0.')
    old=get(d,cam,0x500)['raw']
    if type(old)!=int or old not in (0,1,2,3):raise Problem('Cannot confirm preview routing. No change made.')
    try:
        if not old&2:route(d,cam,old|2)
        yield
    finally:
        if not old&2:
            try:
                route(d,cam,old)
                if get(d,cam,0x500)['raw']!=old:raise Problem('Mismatch')
            except Exception:raise Problem('Preview restoration unconfirmed. Check Live View and turn camera off before reconnecting.')
def observe(r,stop,say):
    """Poll only. A transition is bounded by two reads, never by shutter timing."""
    sim=r['mode']=='SIMULATION'
    if r['device'].get('compatibility')!='match' or not alias(r['device'].get('model')):raise Problem('Verify model and firmware first.')
    check(stop)
    with contextlib.ExitStack() as stack:
        if not sim:
            d,cam=stack.enter_context(session())
            if get(d,cam,7)['raw']!='1.1.0':raise Problem('Firmware mismatch.')
        start=time.perf_counter();prev={};last={};busy=None;rows=[]
        duration=1 if sim else 15
        while time.perf_counter()-start<duration:
            check(stop);elapsed=time.perf_counter()-start
            if not sim and hasattr(d,'EdsGetEvent'):d.EdsGetEvent()
            vals={};states=[]
            for i in (0x402,0x405,0x406,0x104,0x40a):
                if sim:
                    x={0x402:72 if elapsed<.5 else 80,0x405:48,0x406:112,0x104:elapsed>.6,0x40a:10}[i]
                    states.append(.2<elapsed<.45)
                else:
                    p=get(d,cam,i);x=p['raw']
                    if x is not None:states.append(False)
                    elif p['detail']=='Canon SDK error 0x00000081':states.append(True)
                    if i==0x104 and isinstance(x,dict):x=any(pt['focus'] for pt in x['points']) if x['points'] else None
                key=IDS[i] if i!=0x104 else 'Any AF point confirmed'
                vals[key]=x
                if x is not None:
                    if i in prev and prev[i]!=x:measure(r,key+' change observation window',1000*(elapsed-last[i]))
                    prev[i]=x;last[i]=elapsed
            if any(states) and busy is None:busy=elapsed
            if states and not any(states) and busy is not None:
                measure(r,'SDK busy to next successful poll',1000*(elapsed-busy));busy=None
            rows.append(dict(utc=utc(),elapsed_s=elapsed,busy=any(states) if states else None,values=vals))
            say('Observing settings · adjust exposure or half-press manually',int(elapsed/duration*90))
            stop.wait(.15)
        r['observations']=rows
def live(r,seconds,stop,say,save=None):
    sim=r['mode']=='SIMULATION'
    if r['device'].get('compatibility')!='match' or not r['device'].get('model'):raise Problem('Verified T7 firmware 1.1.0 required.')
    check(stop)
    if not 1<=seconds<=60:raise Problem('Choose 1 to 60 seconds.')
    buf=io.BytesIO()
    if sim:Image.new('RGB',(640,426),'#356293').save(buf,'JPEG')
    rows=[];miss=busy=0
    with contextlib.ExitStack() as stack:
        settings={}
        if not sim:
            d,cam=stack.enter_context(session());check(stop);stack.enter_context(output(d,cam))
            settings={IDS[i]:get(d,cam,i)['raw'] for i in (0x402,0x405,0x406,0x407)}
        start=time.perf_counter()
        while time.perf_counter()-start<seconds:
            check(stop)
            if sim:
                stop.wait(.1);data,ms,tags,rc=buf.getvalue(),9.5,{},0
            else:
                if hasattr(d,'EdsGetEvent'):d.EdsGetEvent()
                data,ms,tags,rc=frame(d,cam)
            if data is None:
                miss+=int(rc==0xa102);busy+=int(rc==0x81);stop.wait(.04);continue
            dt=time.perf_counter()-start
            check(stop)
            with Image.open(io.BytesIO(data)) as im:
                if im.format!='JPEG' or im.width*im.height>30000000:raise Problem('Unexpected preview format.')
                im.load()
                rows.append(dict(utc=utc(),elapsed_s=dt,latency_ms=ms,width=im.width,height=im.height,bytes=len(data),
                                 format=im.format,decoder_mode=im.mode,stride=None,metadata=tags))
            if save:
                with open(save,'xb') as f:f.write(data)
                save=None
            say('USB preview · %d frames'%len(rows),min(99,int(dt*100/seconds)))
        duration=time.perf_counter()-start
    r['frames']=rows
    r['live']=dict(seconds=duration,frames=len(rows),delivered_fps=len(rows)/duration,not_ready=miss,busy=busy,
                   dropped_frames=None,latency_ms=stats([x['latency_ms'] for x in rows]),settings_at_start=settings)
    if not rows:r['warnings'].append('No previews delivered. Verify Live View is enabled on the camera.')
