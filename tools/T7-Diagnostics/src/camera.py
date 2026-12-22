"""Read-only WPD/WIA acquisition, model checks, explicit missing values."""
import json, re, subprocess, time, threading, tempfile, statistics, math, binascii, base64
from pathlib import Path
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parents[1]
TARGET='1.1.0'
VERSION='2.1'
def utc(): return datetime.now(timezone.utc).isoformat(timespec='milliseconds')
def alias(s):
    s=' '.join(str(s).split())
    return s if re.fullmatch(r'(Canon )?(EOS )?(Rebel T7|2000D|1500D|Kiss X90)',s,re.I) else None
def firmware(s):
    if not isinstance(s,str) or len(s)>96:return None
    text=' '.join(s.strip(' \t\r\n\0').split())
    m=re.fullmatch(r'(?:(?:(?:firmware|fw)(?:\s*(?:version|ver\.?))?|version|ver\.?)\s*[:=]?\s*)?v?\s*([0-9]{1,2}\.[0-9]{1,2}\.[0-9]{1,2})',text,re.I)
    return m[1] if m else None
def version_note(value):
    if value is None:return 'Firmware field unavailable.'
    if not isinstance(value,str):return 'Unexpected version type.'
    if not value.strip(' \t\r\n\0'):return 'Device returned an empty version.'
    # Keep untrusted display strings private. Report the shape without serial-like text.
    if re.fullmatch(r'[0-9]{1,2}[-:][0-9]{1,2}\.[0-9]{1,2}\.[0-9]{1,2}',value.strip()):
        return 'Prefixed version '+value.strip()+' (unconfirmed).'
    if re.fullmatch(r'[0-9]{1,2}(?:\.[0-9]{1,2}){1,3}',value.strip()):
        return 'Unconfirmed driver version '+value.strip()
    return 'Version format unrecognized. Original text excluded for privacy.'
def lens(s):
    if not isinstance(s,str) or len(s)>96:return None
    # Lens metadata may be user-edited. Reject arbitrary names or trailing identifiers.
    s=' '.join(s.split())
    model=r'(?:Canon )?(?:EF(?:-S)?|TS-E|MP-E) ?[0-9]{1,4}(?:-[0-9]{1,4})?mm'
    aperture=r'(?: ?f/?[0-9]{1,2}(?:\.[0-9])?(?:-[0-9]{1,2}(?:\.[0-9])?)?L?)?'
    suffix=r'(?: (?:IS|I{1,3}|IV|USM|STM|Macro|DO|L|Fisheye|Nano|Compact|1-5x)){0,7}'
    return s if re.fullmatch(model+aperture+suffix,s,re.I|re.ASCII) else None
class Problem(Exception):pass
def check(stop):
    if stop.is_set():raise Problem('Cancelled. No new report published.')
def run(args, stop, timeout=15, cwd=None):
    check(stop)
    try:
        p=subprocess.Popen([str(x) for x in args],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    except OSError: raise Problem('Component missing or blocked. Check the bin and runtime folders.')
    end=time.monotonic()+timeout
    try:
        while True:
            check(stop)
            if time.monotonic()>end:raise Problem('Read timed out. Close other camera apps and retry.')
            try: out=p.communicate(timeout=.15)[0];break
            except subprocess.TimeoutExpired:pass
        if p.returncode:raise Problem('Reader stopped. Reconnect and try again.')
        try:
            if len(out)>8388608:raise ValueError()
            result=json.loads(out,parse_constant=lambda v: (_ for _ in ()).throw(ValueError()))
            if not isinstance(result,dict):raise ValueError()
            return result
        except (ValueError,TypeError): raise Problem('Incomplete response. Please retry.')
    finally:
        if p.poll() is None:p.kill()
        p.wait()
        p.stdout.close()
def error(code):
    if code=='0x80073D54':return 'Windows could not open WPD in this app context (0x80073D54). Try the desktop launcher.'
    if code=='0x80070490':return 'Windows did not expose the requested property (0x80070490).'
    if code in ('0x80131501','0x80131503','0x8007000D'):return 'Object identity or size changed. Restart the watch or use local stills.'
    if code in ('0x80070005','0x80030005'):return 'Access denied. Check Windows camera permissions and close EOS Utility.'
    if code in ('0x800700AA','0x80070020','0x80070021','0x80210006','0x2019'):return 'Camera busy. Close EOS Utility, Photos and Explorer camera windows.'
    suffix=' ('+code+')' if re.fullmatch('0x[0-9a-fA-F]{4,8}',str(code)) else ''
    return 'Device unavailable or disconnected'+suffix+'. Reconnect and retry.'
def read(mode,stop,token=None,cwd=None):
    args=[ROOT/'bin'/'Reader.exe',mode]
    if token:args.extend(token)
    for attempt in range(3):
        d=run(args,stop,60 if mode in ('list','pick','get') else 15,cwd)
        if type(d.get('count')) is not int and not d.get('error'):raise Problem('Missing Windows device count.')
        if not d.get('error'):break
        reason=error(d['error'])
        if not reason.startswith('Camera busy') or attempt==2 or token:raise Problem(reason)
        stop.wait(.35)
    if mode!='scan' and d.get('count')!=1:raise Problem(status(d))
    return d
def status(d):
    if d.get('count')==1:return 'USB 04A9:32E1 detected'
    if d.get('count',0)>1:return 'Connect only one T7.'
    if d.get('other'):return 'Other Canon device. Target tests locked.'
    return 'No T7 detected. Connect by USB and turn the camera on.'
def prop(source,name,ident,raw=None,dtype=None,size=None,supported=None,write=None,label=None,detail=None):
    return dict(source=source,name=name,id=ident,raw=raw,interpretation=label,type=dtype,bytes=size,
                supported=supported,writable=write,readable=True if raw is not None else None,utc=utc(),
                status='available' if raw is not None else 'unavailable',detail=detail)
def measure(r,label,ms):
    if isinstance(ms,(int,float)) and 0<=ms<1e12:r['timing'].append(dict(metric=label,ms=round(ms,5),utc=utc()))
def stats(xs):
    if not xs:return {}
    return dict(n=len(xs),minimum=min(xs),maximum=max(xs),mean=statistics.mean(xs),median=statistics.median(xs),sd=statistics.pstdev(xs))
def initial(sim):
    return dict(schema=2,collector_version=VERSION,started=utc(),mode='SIMULATION' if sim else 'USB',device={},properties=[],warnings=[],
                capabilities={},timing=[],samples=[],frames=[],live={},storage=[])
WIA='Pictures_taken Pictures_remaining Exposure_mode Exposure_compensation Exposure_time Aperture Flash_mode Focus_mode Manual_focus_distance Zoom Pan Tilt Timer_mode Timer_value Power_mode Battery_status Thumbnail_width Thumbnail_height Image_width Image_height Resolution Compression Focus_metering Timelapse_interval Timelapse_number Burst_interval Burst_number Effect Digital_zoom Sharpness Contrast Capture_mode Capture_delay ISO Metering_mode Focus_metering_mode Focus_distance Focal_length RGB_gain White_balance'.split()
WIAN={i+2050:n.replace('_',' ') for i,n in enumerate(WIA)}
WIAN.update({1026:'Firmware',1027:'Connection'})
def wia(r,data):
    if not isinstance(data,dict) or not isinstance(data.get('rows',[]),list):
        data={'missing':True}
    if data.get('error') or data.get('missing'):
        r['warnings'].append('WIA: '+(error(data['error']) if data.get('error') else 'No matching imaging interface.'))
    rows={p['id']:p for p in data.get('rows',[]) if isinstance(p,dict) and type(p.get('id'))==int and p['id'] in WIAN}
    for i,name in WIAN.items():
        p=rows.get(i,{})
        x=p.get('raw')
        if i==1026:x=firmware(x)
        elif not number(x) and not re.fullmatch(r'[0-9]{1,5}\s*[xX/]\s*[0-9]{1,5}',str(x)):x=None
        ty=p.get('type') if type(p.get('type'))==int else None
        sizes={1:2,2:1,3:2,4:2,5:4,6:4,7:4}
        vals=p.get('supported')
        if isinstance(vals,list):vals=[v for v in vals if number(v)]
        elif isinstance(vals,dict):vals={k:v for k,v in vals.items() if k in ('min','max','step') and number(v)}
        else:vals=None
        detail=version_note(p.get('raw')) if i==1026 and x is None else safe_code(p.get('detail'))
        size=len(x.encode('utf-16le')) if isinstance(x,str) else sizes.get(ty)
        r['properties'].append(prop('WIA',name,i,x,ty,size,vals,flag(p.get('write')),detail=detail))
        measure(r,'WIA property read',p.get('ms'))
STILL='Resolution Format Compression White_balance RGB_gain Aperture Focal_length Focus_distance Focus_mode Metering Flash Shutter_speed Exposure_program ISO Exposure_compensation Delay Capture_mode Contrast Sharpness Digital_zoom Effect Burst_count Burst_interval Timelapse_count Timelapse_interval Focus_metering'.split()
FORMATS={'3801':'EXIF JPEG','3802':'TIFF/EP','3804':'BMP','380b':'PNG','380d':'TIFF','3000':'Unspecified'}
GUID=r'[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}'
def number(x):
    return type(x) in (int,float) and -2**63<=x<2**64 and math.isfinite(x)
def flag(x):return x if type(x)==bool else None
def safe_code(x):return x if isinstance(x,str) and re.fullmatch('0x[0-9a-fA-F]{4,8}',x) else None
def mapping(x):return x if isinstance(x,dict) else {}
def sequence(x):return x if isinstance(x,list) else []
def options(a):
    out={k:v for k,v in a.items() if k in ('min','max','step') and number(v)}
    values=[v for v in sequence(a.get('choices')) if number(v) or isinstance(v,str) and re.fullmatch(GUID+r'|[0-9]{1,5}\s*[xX]\s*[0-9]{1,5}',v,re.I)]
    if values:out['choices']=values
    return out or None
def still_label(i,x):
    if x is None:return None
    if i==3:return FORMATS.get(x[:4].lower())
    if i==8:return '%g mm'%(x/100)
    if i==9:return 'Infinity' if x==65535 else '%d mm'%x
    if i==13 and 0<x<0xffffffff:return '%g s'%(x/10000)
    if i==15:return 'Auto' if x==65535 else 'ISO %d'%x
    if i==16:return '%g EV'%(x/1000)
    if i in (17,24,26):return '%d ms'%x
    if i==21:return '%gx'%(x/10)
def wpd(r,d):
    if d.get('count')!=1:raise Problem(status(d))
    model=alias(d.get('8'))
    if d.get('8') and not model:raise Problem('Model mismatch. Target tests locked.')
    r['device'].update(model=model,vid='04A9',pid='32E1')
    if valid_digest(d.get('session')):r['_session']=d['session']
    for warning in sequence(d.get('warnings')):
        if isinstance(warning,str) and re.fullmatch(r'(?:Still capture properties|Still \d+|Commands|Properties|Image formats|Attributes \d+|Storage(?: \d+)?|Card (?:capacity|free bytes|object count)|Device \d+|Interrupted read) 0x[0-9A-Fa-f]{8}',warning):
            if warning!='Storage 6 0x80070490':r['warnings'].append(warning)
    r['capabilities']={k:[v for v in sequence(d.get(k)) if isinstance(v,str) and re.fullmatch(GUID+('' if k=='formats' else '/[0-9]{1,10}'),v,re.I)] for k in ('keys','formats','commands')}
    r['capabilities']['format_names']={s:FORMATS.get(s.lower()[:4]) for s in r['capabilities']['formats']}
    for i,name in enumerate(STILL,2):
        p=mapping(mapping(d.get('still')).get(str(i)))
        a=mapping(p.get('attributes'))
        x=p.get('raw');t={2:'UTF-16',3:'GUID',4:'UI8',6:'UTF-16',16:'I4'}.get(i,'UI4')
        if i==2 and (not isinstance(x,str) or not re.fullmatch(r'[0-9]{1,5}\s*[xX]\s*[0-9]{1,5}',x)):x=None
        elif i==6 and (not isinstance(x,str) or not re.fullmatch(r'[0-9]{1,10}:[0-9]{1,10}:[0-9]{1,10}',x)):x=None
        elif i==3 and (not isinstance(x,str) or not re.fullmatch(GUID,x,re.I)):x=None
        elif i not in (2,3,6) and (type(x)!=int or not number(x)):x=None
        size={'UTF-16':len(str(x))*2,'GUID':16,'UI8':8}.get(t,4)
        label=still_label(i,x)
        r['properties'].append(prop('WPD',name.replace('_',' '),'58c571ec-1bcb-42a7-8ac5-bb291573a260/'+str(i),
            x,t,size if x is not None else None,options(a),flag(a.get('write')),label))
        measure(r,'WPD still property read',p.get('ms'))
    for raw in sequence(d.get('storage')):
        card={k:v for k,v in mapping(raw).items() if k in ('capacity','free','remaining_objects') and type(v)==int and 0<=v<2**64-1}
        if card.get('free',0)>card.get('capacity',2**64):
            card.pop('free');r['warnings'].append('Card free space exceeds capacity. Value rejected.')
        if card:r['storage'].append(card)
    for ms in sequence(d.get('read_ms')):measure(r,'WPD property batch (driver may cache)',ms)
    for i,n in [('3','Firmware'),('4','Battery'),('5','Power source'),('6','Protocol'),('8','Model'),('15','Device type')]:
        a=mapping(mapping(d.get('attributes')).get(i))
        x=d.get(i)
        if i=='3':x=firmware(x)
        elif i=='8':x=model
        elif i=='6':
            x=next((s for s in ('PTP','MTP','MSC') if re.search(r'\b'+s+r'\b',str(x),re.I)),None)
        elif type(x)!=int or not 0<=x<=0xffffffff or i=='4' and x>100:x=None
        text=isinstance(x,str)
        label=str(x)+'%' if i=='4' and x is not None and x<=100 else None
        if i=='5':label={0:'Battery',1:'External'}.get(x)
        r['properties'].append(prop('WPD',n,'26d4979a-e643-4626-9e2b-736dc0c92fdc/'+i,x,'UTF-16' if text else 'UI4' if x is not None else None,
            len(x.encode('utf-16le')) if text else 4 if x is not None else None,options(a),flag(a.get('write')),label,
            version_note(d.get(i)) if i=='3' and x is None else None))
def identify(r):
    versions={p['raw'] for p in r['properties'] if p['name']=='Firmware' and p['raw']}
    hints={p['source']:p['detail'] for p in r['properties'] if p['name']=='Firmware' and p['detail']}
    fw=next(iter(versions)) if len(versions)==1 else None
    model=alias(r['device'].get('model'))
    state='conflicting' if len(versions)>1 or r.get('_model_conflict') else 'unknown' if not fw or not model else 'match' if fw==TARGET else 'different'
    r['device'].update(firmware=fw,compatibility=state,firmware_notes=hints)
    if state!='match':
        reason={'conflicting':'Interfaces disagree on camera identity or firmware','unknown':'Model or version unconfirmed','different':'Firmware differs from 1.1.0'}[state]
        r['warnings'].append(reason+'. Live View locked. Leave firmware unchanged.')
def settings(r):
    return [p for p in r['properties'] if p['raw'] is not None and (
        p['source']=='WPD' and str(p['id']).startswith('58c571ec') or
        p['source']=='WIA' and 2052<=p['id']<=2089 and p['id'] not in (2064,2065,2066,2067) or
        p['source']=='EDSDK' and p['name'] not in ('Model','Firmware','Battery','Battery quality','Available shots','Save destination'))]
def mock():
    return {'count':1,'8':'Canon EOS Rebel T7','3':'1.1.0','4':76,'6':'PTP','5':0,'read_ms':[4,5,3,4,4],
            'storage':[{'capacity':32000000000,'free':28000000000}],'attributes':{'4':{'min':0,'max':100,'write':False}}}
def collect(sim,stop,say):
    import sdk
    r=initial(sim)
    say('Reading Windows device properties',12)
    try:data=mock() if sim else read('collect',stop)
    except Problem as e:
        check(stop)
        data=read('scan',stop)
        if data.get('count')!=1:raise
        r['warnings'].append('WPD: '+str(e))
    wpd(r,data)
    say('Checking exposed photography settings',40)
    try: data={'rows':[{'id':2083,'type':5,'raw':400,'supported':[100,200,400],'ms':3.2}]} if sim else run([ROOT/'bin'/'Wia.exe'],stop)
    except Problem as e:r['warnings'].append(str(e));data={}
    wia(r,data);check(stop)
    say('Checking optional Canon support',67)
    if sim or not sdk.DLL.is_file():sdk.snapshot(r,sim,stop)
    else:
        try:
            extra=run([ROOT/'runtime'/'python.exe','-I','-B',ROOT/'src'/'sdk_read.py'],stop,30)
            if not all(isinstance(extra[k],list) for k in ('properties','warnings','timing')):raise ValueError()
            if not all(isinstance(p,dict) and set(prop('','','')).issubset(p) for p in extra['properties']):raise ValueError()
            name=extra['device'].get('model')
            if extra.get('_model_conflict'):r['_model_conflict']=True
            if name and not alias(name):raise ValueError()
            if name:r['device']['model']=alias(name)
            for key in ('properties','warnings','timing'):r[key].extend(extra[key])
        except (Problem,KeyError,ValueError,TypeError,AttributeError):
            check(stop)
            r['warnings'].append('SDK snapshot timed out or failed. Other results preserved.')
            r['properties'].extend(prop('EDSDK',n,hex(i)) for i,n in sdk.IDS.items())
            r['properties'].append(prop('USB','Body temperature',None))
    identify(r)
    check(stop)
    return r
def valid_digest(value):
    try:return isinstance(value,str) and len(value)==44 and len(base64.b64decode(value,validate=True))==32
    except (ValueError,binascii.Error):return False
def inventory(stop,session=None,*,picker=False):
    d=read('pick' if picker else 'list',stop)
    current=d.get('session')
    if not valid_digest(current) or session is not None and session!=current:
        raise Problem('Camera identity changed or unavailable. Restart the watch.')
    files=d.get('files')
    if not isinstance(files,list):raise Problem('Incomplete file list. Restart the watch.')
    ids=set()
    for f in files:
        if not isinstance(f,dict) or not valid_digest(f.get('token')) or f['token'] in ids or type(f.get('bytes'))!=int or f['bytes']<0 or f.get('ext') not in ('.jpg','.jpeg','.cr2'):
            raise Problem('Unstable file identity. Use local stills instead.')
        if not picker or not re.fullmatch('[0-9]{4}',str(f.get('frame'))):f.pop('frame',None)
        ids.add(f['token'])
        f['session']=current
    return current,files
def new_files(before,after):
    return [f for f in after if f['token'] not in before and f['ext'] in ('.jpg','.jpeg','.cr2') and 0<f['bytes']<=134217728]
def download(r,item,test,stop):
    import photos
    with tempfile.TemporaryDirectory(prefix='T7-sample-') as tmp:
        result=read('get',stop,[item['token'],str(item['bytes']),item['session']],tmp)
        check(stop)
        src=Path(tmp)/'sample.tmp'
        if src.stat().st_size!=item['bytes']:raise Problem('Incomplete transfer.')
        f=src.with_suffix(item['ext']);src.rename(f)
        sample=photos.analyze(f,test)
        sample['origin']='approved USB still'
        check(stop)
        sample['transfer_ms']=ms=result['transfer_ms']
        sample['MB_s']=item['bytes']/1000/ms if ms>0 else None
        measure(r,'WPD still transfer',ms)
        return sample
