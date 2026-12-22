"""Local stills only. Export a fixed set of numeric fields, never EXIF blobs."""
import time, math, struct, re, numbers
from pathlib import Path
from datetime import datetime
from PIL import Image
from camera import utc, alias, firmware, lens, Problem, measure
TESTS={
'ISO progression':'Use a tripod and fixed light. Shoot the same subject at ISO 100, 400, 1600 and 6400. Keep shutter and aperture fixed.',
'Exposure bracketing':'With fixed ISO and aperture, take three stills at -2, 0 and +2 EV. Keep framing fixed.',
'Highlight clipping':'Include a white textured patch. Increase exposure in steps until texture disappears.',
'Shadow clipping':'Include dark fabric. Reduce exposure in steps and compare black-level counts.',
'Dynamic range':'Photograph a shaded target beside a bright window. Bracket in 1 EV steps. This is a comparison, not a calibrated rating.',
'Colour reproduction':'Use a grey card and colour patches under constant light. Repeat under daylight and tungsten white balance.',
'Focus changes':'Use a near and far target. Focus near, then far. Keep aperture and framing fixed.',
'Sharpness and peaking':'Use a detailed flat target. Take soft, near-focus and sharp frames for comparing edge scores.',
'Motion detection':'Keep the camera still. Capture a static scene twice, then move an object through the frame.',
'Low light':'Shoot a dark textured surface at two ISO settings. Keep a reference at normal illumination.',
'Continuous stills':'Use the physical shutter for a short burst. Allow writing to finish. Same-second timestamps may be ambiguous.',
'RAW and JPEG':'Select RAW + JPEG yourself and take one photograph. Select both originals for analysis.',
'Long exposure':'Use a tripod for 1 s, 5 s and 15 s exposures. Wait for processing to finish after each shot.'}
TAGS={274:'Orientation',33434:'ExposureTime',33437:'FNumber',34850:'ExposureProgram',34855:'ISO',34864:'SensitivityType',
34867:'ISOSpeed',37377:'ShutterSpeedValue',37378:'ApertureValue',37379:'BrightnessValue',37380:'ExposureBiasValue',
37381:'MaxApertureValue',37382:'SubjectDistance',37383:'MeteringMode',37384:'LightSource',37385:'Flash',37386:'FocalLength',
40961:'ColorSpace',40962:'PixelXDimension',40963:'PixelYDimension',41486:'FocalPlaneXResolution',41487:'FocalPlaneYResolution',
41488:'FocalPlaneResolutionUnit',41495:'SensingMethod',41985:'CustomRendered',41986:'ExposureMode',41987:'WhiteBalance',
41988:'DigitalZoomRatio',41989:'FocalLength35mm',41990:'SceneCaptureType',41991:'GainControl',41992:'Contrast',
41993:'Saturation',41994:'Sharpness',42034:'LensSpecification'}
def numeric(x):
    if isinstance(x,(tuple,list)) and len(x)<=12:return [numeric(y) for y in x]
    if isinstance(x,numbers.Real):
        try:return (int(x) if isinstance(x,int) else float(x)) if math.isfinite(x) else None
        except (OverflowError,ZeroDivisionError):pass
def maker(b):
    if not isinstance(b,bytes) or len(b)<14 or len(b)>2**20:return {}
    n=int.from_bytes(b[:2],'little')
    if not 1<=n<=512 or 2+12*n+4>len(b):return {}
    fields=[struct.unpack_from('<HHII',b,2+12*i) for i in range(n)]
    # Canon pointers are relative to the TIFF header. Resolve using the actual
    # MakerNote start passed by the TIFF reader, never by guessing offsets.
    return fields
def canon(data):
    if data[:4]!=b'II*\x00':return {}
    def entry(pos,tag):
        n=struct.unpack_from('<H',data,pos)[0]
        for i in range(min(n,512)):
            ident,typ,num,ptr=struct.unpack_from('<HHII',data,pos+2+12*i)
            if ident==tag:return ptr,num
        raise ValueError()
    out={}
    try:
        first=struct.unpack_from('<I',data,4)[0]
        exif=entry(first,34665)[0];start,length=entry(exif,37500)
        if start+length>len(data):return {}
        for tag,t,n,off in maker(data[start:start+length]):
            if not start<=off<start+length or n>8192:continue
            if tag in (7,0x95) and t==2 and off+n<=start+length:
                s=data[off:off+n].split(b'\0')[0].decode('ascii','replace')
                if tag==7:out['Firmware']=firmware(s)
                else:out['Lens']=lens(s)
            if t not in (3,8) or off+n*2>start+length:continue
            mapping={1:{3:'Quality',4:'FlashMode',5:'Drive',7:'FocusMode',9:'RecordMode',10:'ImageSize',13:'Contrast',14:'Saturation',
                     15:'Sharpness',17:'MeteringMode',19:'AFPoint',20:'ExposureMode',22:'LensType',23:'MaxFocal',24:'MinFocal',25:'FocalUnits',34:'Stabilization'},
                     4:{7:'WhiteBalance',9:'Sequence',12:'TemperatureCode',14:'AFPointsCode',16:'AEB',17:'BracketCode',19:'FocusUpper',20:'FocusLower',24:'BulbCode'},
                     0xe0:{1:'SensorWidth',2:'SensorHeight',5:'Left',6:'Top',7:'Right',8:'Bottom'}}.get(tag,{})
            for index,name in mapping.items():
                if index<n:out[name]=struct.unpack_from('<H',data,off+2*index)[0]
        if 60<out.get('TemperatureCode',0)<230:out['TemperatureC_estimate']=out['TemperatureCode']-128
    except (ValueError,struct.error):pass
    return out
def precision(path):
    # CR2 raw IFD -> first strip -> lossless JPEG start-of-frame precision.
    try:
        with path.open('rb') as f:
            h=f.read(16)
            if h[:4]!=b'II*\0' or h[8:10]!=b'CR':return None
            f.seek(int.from_bytes(h[12:16],'little'))
            for _ in range(min(256,int.from_bytes(f.read(2),'little'))):
                tag,t,n,off=struct.unpack('<HHII',f.read(12))
                if tag==273 and t==4 and n==1:
                    f.seek(off);s=f.read(65536)
                    if s[:2]!=b'\xff\xd8':return None
                    pos=2
                    while pos+5<=len(s) and s[pos]==255:
                        length=int.from_bytes(s[pos+2:pos+4],'big')
                        if length<2 or pos+2+length>len(s):break
                        if s[pos+1]==195:return s[pos+4] if 2<=s[pos+4]<=16 else None
                        pos+=length+2
                    break
    except (OSError,struct.error):pass
def raw(path):
    try:import rawpy, numpy as np
    except ImportError:raise Problem('LibRaw unavailable. Repair the bundled runtime.')
    with rawpy.imread(str(path)) as a:
        s=a.sizes;img=a.raw_image_visible
        pattern=a.raw_pattern;desc=a.color_desc.decode('ascii','replace')
        # raw_image_visible may start on an odd row or column. Bind each
        # site's thresholds to the visible crop instead of the file origin.
        if pattern is not None and img.ndim==2:
            pattern=a.raw_colors_visible[:pattern.shape[0],:pattern.shape[1]].copy()
        if not re.fullmatch('[RGBGCMYW]+',desc):desc=None
        counts=[]
        if pattern is not None and img.ndim==2:
            for (y,x),i in np.ndenumerate(pattern):
                plane=img[y::pattern.shape[0],x::pattern.shape[1]]
                black=a.black_level_per_channel[i]
                white=(a.camera_white_level_per_channel or [a.white_level]*4)[i] or a.white_level
                counts.append(dict(site=[y,x],channel=int(i),pixels=int(plane.size),at_black=int((plane<=black).sum()),at_white=int((plane>=white).sum())))
        def matrix(a):return a.tolist() if np.isfinite(a).all() and a.any() else None
        return dict(raw_size=[s.raw_width,s.raw_height],active_xywh=[s.left_margin,s.top_margin,s.width,s.height],
            rendered_size=[s.iwidth,s.iheight],pattern=pattern.tolist() if pattern is not None else None,channels=desc,
            black=a.black_level_per_channel,white=a.white_level,channel_white=a.camera_white_level_per_channel,
            encoded_precision_bits=precision(path),colour_matrix=matrix(a.color_matrix),rgb_xyz=matrix(a.rgb_xyz_matrix),
            camera_wb=numeric(a.camera_whitebalance),daylight_wb=numeric(a.daylight_whitebalance),counts=counts)
def analyze(path,test):
    start=time.perf_counter();path=Path(path)
    if test not in TESTS or path.suffix.lower() not in ('.cr2','.jpg','.jpeg','.dng') or not 0<path.stat().st_size<=134217728:raise Problem('Choose an original CR2, DNG or JPEG up to 128 MiB.')
    ext=path.suffix.lower();r=dict(test=test,utc=utc(),format='JPEG' if ext in ('.jpg','.jpeg') else ext[1:].upper(),bytes=path.stat().st_size,origin='local file')
    import numpy as np
    with path.open('rb') as f:data=f.read(2097152)
    if ext in ('.jpg','.jpeg'):
        with Image.open(path) as im:
            if im.format!='JPEG' or im.width*im.height>60000000:raise Problem('Expected a camera JPEG.')
            ex=im.getexif();data=im.info.get('exif',b'')[6:]
            r['dimensions']=list(im.size)
            rgb=np.asarray(im.convert('RGB'))
            r['mean_rgb']=rgb.mean(axis=(0,1)).tolist()
            im.thumbnail((800,800))
            g=np.asarray(im.convert('L'),dtype='float32')
            r['edge_score']=float(np.mean(abs(np.diff(g,axis=1)))) if g.shape[1]>1 else None
            r['preview_black_white']=[int((g==0).sum()),int((g==255).sum())]
            if test=='Motion detection':
                # The comparison grid stays in memory and never enters the archive.
                r['_grid']=np.asarray(im.convert('L').resize((64,48),Image.Resampling.BOX),dtype='int16')
            if test=='Low light' and min(g.shape)>=3:
                residual=g[1:-1,1:-1]-(g[1:-1,:-2]+g[1:-1,2:]+g[:-2,1:-1]+g[2:,1:-1])/4
                r['luma_residual_mad']=float(np.median(np.abs(residual-np.median(residual))))
    else:
        ex=Image.Exif()
        try:ex.load(data)
        except Exception:ex=Image.Exif()
        if ext=='.cr2' and data[8:10]!=b'CR':raise Problem('Missing CR2 header.')
        if ext=='.dng' and (data[8:10]==b'CR' or not ex.get(50706)):raise Problem('Missing DNG version tag.')
        r['raw']=raw(path)
    try:sub=ex.get_ifd(34665)
    except Exception:sub={}
    r['exif']={name:numeric(sub.get(i,ex.get(i))) for i,name in TAGS.items() if i in sub or i in ex}
    r['model']=alias(ex.get(272))
    if ex.get(272) and not r['model'] and ext!='.dng':raise Problem('Image model is not a T7 alias. Choose a target sample.')
    r['lens']=lens(sub.get(42036))
    r['canon']=canon(data) if r['model'] else {}
    if r['model']:
        software=ex.get(305)
        if isinstance(software,str) and re.match(r'^\s*firmware\b',software,re.I):
            version=firmware(software)
            if version:r['canon']['SoftwareFirmware']=version
    date=sub.get(36867);fraction=str(sub.get(37521,''))
    if date:
        try:
            value=datetime.strptime(date,'%Y:%m:%d %H:%M:%S')
            valid=re.fullmatch('[0-9]{1,9}',fraction)
            r['_time']=(value.toordinal()*86400+value.hour*3600+value.minute*60+value.second)*10**9+(int(fraction.ljust(9,'0')) if valid else 0)
            r['timestamp_precision']='subsecond' if valid else 'second'
        except (TypeError,ValueError):pass
    r['analysis_ms']=(time.perf_counter()-start)*1000
    return r
def append(r,s):
    prev=next((v for v in reversed(r['samples']) if v['test']==s['test'] and v['format']==s['format'] and v.get('origin')==s.get('origin') and v.get('model')==s.get('model') and v.get('_batch')==s.get('_batch')),None)
    if prev and '_time' in prev and '_time' in s:
        dt=s['_time']-prev['_time']
        if dt>0 and s.get('timestamp_precision')==prev.get('timestamp_precision'):
            s['interval_ms']=round(dt/1e6,6);measure(r,'EXIF interval in selection order',s['interval_ms'])
    if prev and '_grid' in prev and '_grid' in s:
        import numpy as np
        grid=prev.pop('_grid')
        if s['dimensions']==prev['dimensions'] and s['exif'].get('Orientation')==prev['exif'].get('Orientation'):
            delta=s['_grid']-grid
            drift=float(np.median(delta))
            s['change']=dict(previous_sample=prev['sample'],median_shift=drift,
                             mean_absolute_residual=float(np.mean(np.abs(delta-drift))))
    measure(r,'Still analysis',s.get('analysis_ms'))
    s['sample']=len(r['samples'])+1;r['samples'].append(s)
