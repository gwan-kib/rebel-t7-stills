"""Only explicitly listed report members enter the shareable archive."""
from pathlib import Path
import csv, io, json, hashlib, html, zipfile, os, tempfile, re
from datetime import datetime
from findings import geometry, iso_series
from camera import ROOT, stats, utc, Problem, check, settings, VERSION
def storage_text(cards):
    def size(n):return 'unknown' if n is None else '%.2f GB'%(n/1e9)
    return ' / '.join(size(c.get('free'))+' free of '+size(c.get('capacity')) for c in cards) or 'No card information'
def destination():
    return Path(os.environ.get('LOCALAPPDATA',Path.home()))/'T7-Diagnostics'
def file_versions(s):
    return sorted({s['canon'][key] for key in ('Firmware','SoftwareFirmware') if s.get('canon',{}).get(key)})
def next_step(r):
    if r['mode']=='SIMULATION':return 'Synthetic results only. Turn off Simulation to start a USB collection.'
    if r['device'].get('compatibility') in ('different','conflicting'):
        return 'Check model and firmware in the camera menu. Use local stills only and keep the firmware unchanged.'
    if not r['samples']:
        return 'Guided Photography Tests > RAW and JPEG > Choose existing USB stills. Select a matching pair or choose local copies.'
    if not any(s['format']=='CR2' and s.get('model') for s in r['samples']):
        return 'Add an original T7 CR2 for the active sensor rectangle, clipping counts and colour data.'
    if not any(s['format']=='JPEG' for s in r['samples']):
        return 'Add the matching original JPEG to compare processed and RAW exposures.'
    return 'Review exposure and clipping data. File metadata describes past captures and cannot enable Live View.'
def evidence(r):
    shooting=settings(r)
    status=r['device'].get('compatibility','unknown')
    notes=r['device'].get('firmware_notes',{})
    note=next(iter(notes.values()),'Check the camera menu. Keep firmware unchanged.')
    fw={'match':'Target 1.1.0 identified.','different':'Different firmware. Live View locked.','conflicting':'Sources disagree. Live View locked.'}.get(status,note)
    card=any('free' in c and 'capacity' in c for c in r['storage'])
    raw=any(s.get('raw') for s in r['samples'])
    versions=sorted({v for s in r['samples'] for v in file_versions(s)})
    file_note=('File tags only. '+', '.join(versions)+'. Cannot confirm current firmware.') if versions else 'No recognized Canon firmware tag in the selected stills.'
    target_raw=any(s.get('raw') and s.get('model') and s.get('format')=='CR2' for s in r['samples'])
    progress = []
    for row in iso_series(r['samples']):
        ids = ', '.join(map(str, row['samples']))
        note = ', '.join(row['reasons']) or 'Requested ISO values with fixed shutter and aperture. Lighting and framing unverified.'
        progress.append(('ISO progression · '+ids, 'yellow' if row['reasons'] else 'green', note))
    return progress + [
        ('Camera identification','green' if r['device'].get('model') else 'yellow','USB family plus model check.'),
        ('Firmware',{'match':'green','unknown':'yellow'}.get(status,'red'),fw),
        ('Photography settings','yellow' if shooting else 'red',('%d setting readings. See Properties.'%len(shooting)) if shooting else 'No shooting settings. Try an original JPEG or CR2.'),
        ('Card storage','green' if card else 'yellow' if r['storage'] else 'red',storage_text(r['storage'])),
        ('Host timing','green' if r['timing'] else 'red','Driver caching and PC scheduling affect results.'),
        ('Authorised samples','green' if r['samples'] else 'yellow','%d stills analysed.'%len(r['samples']) if r['samples'] else 'Use Guided Photography Tests to add stills.'),
        ('Firmware in photos','yellow' if len(versions)<=1 else 'red',file_note),
        ('RAW geometry and levels','green' if target_raw else 'yellow','T7 CR2 decoded.' if target_raw else 'Generic RAW only. T7 provenance unconfirmed.' if raw else 'Use an original CR2 for histogram and clipping tests.'),
        ('Preview delivery','green' if r['frames'] else 'yellow','Optional USB previews cannot establish display addresses or stride.'),
        ('Flash ID and ROM0 · KI-019','red','Needs independent chip evidence. ROM0 remains invalid.'),
        ('Controller handshake · #41','red','Requires independent T7 controller evidence.'),
        ('RAM and cache handoff · #44','red','Need verified memory ownership and loader.'),
        ('Autonomous diagnostic · #45','red','Requires #44 and a repeatable independent launch and return.'),
        ('Temperature and internal buffers','red','Sample temperature is uncalibrated. No internal buffer proof.')]
def table(headers,rows):
    enc=lambda x:html.escape(str(x if x is not None else '—'))
    return '<table><tr>'+''.join('<th>'+enc(h)+'</th>' for h in headers)+'</tr>'+''.join('<tr>'+''.join('<td>'+enc(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</table>'
def formatted(r,metrics):
    title={'LOCAL':'LOCAL · selected files only','SIMULATION':'SIMULATION · NO CAMERA MEASUREMENTS','USB':'USB · host observations'}[r['mode']]
    d=r['device']
    return '''<!doctype html><meta charset="utf-8"><title>T7 report</title><style>
body{font:16px Segoe UI,sans-serif;color:#17334b;margin:4% auto;width:91%;max-width:1150px}
h1{background:#112d44;color:white;padding:22px}h2{color:#006864;margin-top:32px}
table{border-collapse:collapse;width:100%}td,th{text-align:left;border-bottom:1px solid #ccdce4;padding:8px;overflow-wrap:anywhere}
th{background:#e2eef1}tr:nth-child(odd){background:#f6f9fa}li{margin:7px}</style>'''+'<h1>T7 diagnostics · '+title+'</h1>'+html.escape(r['started'])+(
        '<p><strong>Next step</strong> &nbsp;'+html.escape(next_step(r))+'</p>'+
        '<h2>Camera</h2>'+table(['Model','Firmware','Compatibility','Storage'],[[d.get('model'),d.get('firmware'),d.get('compatibility'),storage_text(r['storage'])]])+
        '<p>Collector '+VERSION+' · '+str(len(settings(r)))+' shooting setting readings · '+str(len(r['samples']))+' stills. Repeated fields from separate interfaces count separately.</p>'+
        '<ul>'+''.join('<li>'+html.escape(w)+'</li>' for w in r['warnings'])+'</ul><h2>Hardware evidence</h2>'+
        table(['Evidence','Status','Meaning'],evidence(r))+
        '<h2>Host and sample timing · ms</h2>'+table(['Metric','Count','Minimum','Median','Mean','Maximum','SD'],[[name]+[round(m[k],3) for k in ('n','minimum','median','mean','maximum','sd')] for name,m in metrics.items()])+
        '<h2>USB preview</h2>'+html.escape(str(r['live'] or 'No preview run'))+
        '<h2>Stills</h2>'+table(['Sample','Origin','Test','Format','File firmware','Exposure metadata','RAW active area','Processing ms'],[[s['sample'],s.get('origin'),s['test'],s['format'],', '.join(file_versions(s)) or None,s.get('exif'),s.get('raw',{}).get('active_xywh'),s.get('analysis_ms')] for s in r['samples']])+
        '<h2>Capture bounds in pixels</h2><p>Left, top, width and height. Only the same CR2 can compare both sources. Decoder margins may differ. These are file coordinates.</p>'+
        table(['Sample','MakerNote','Decoder','Comparison','Decoder minus MakerNote'],
              [[v['sample'],v['maker_xywh'],v['decoder_xywh'],v['comparison'],v.get('decoder_minus_maker')] for v in geometry(r['samples'])])+
        '<h2>Still comparisons</h2><p>JPEG scores use resized luminance. Scene detail, compression and camera movement can affect every score.</p>'+
        table(['Sample','JPEG black / white pixels','Edge score','Change from prior still','Low-light residual MAD','Interval ms'],[[s['sample'],s.get('preview_black_white'),s.get('edge_score'),s.get('change'),s.get('luma_residual_mad'),s.get('interval_ms')] for s in r['samples']])+
        '<h2>RAW clipping by Bayer site</h2>'+table(['Sample','Site (row, column)','Channel index','Pixels','At black','At white'],[[s['sample'],p['site'],p['channel'],p['pixels'],p['at_black'],p['at_white']] for s in r['samples'] for p in s.get('raw',{}).get('counts',[])])+
        '<h2>Property inventory</h2>'+table(['Interface','Property','Status','Number or value','Meaning or reason','Limits / choices'],[[p['source'],p['name'],p['status'],p['raw'],p['interpretation'] or p['detail'],p['supported']] for p in sorted(r['properties'],key=lambda p:p['raw'] is None)])+
        '<p>Unavailable fields are unknown. Review evidence/remaining_blockers.md before using this report. No installation or hardware safety decision follows from it.</p>')
def csvtext(keys,rows):
    buf=io.StringIO(newline='');w=csv.writer(buf);w.writerow(keys)
    for row in rows:w.writerow([row.get(k) for k in keys])
    return buf.getvalue()
def sums(data):return ''.join(hashlib.sha256(data[k]).hexdigest()+'  '+k+'\n' for k in sorted(data))
def export(r,stop,base=None):
    check(stop)
    tag='T7-Diagnostics-'+datetime.now().strftime('%Y-%m-%d-%H%M%S')
    parent=(base or destination())/r['mode']
    parent.mkdir(parents=True,exist_ok=True)
    folder=parent/tag
    i=1
    while folder.exists() or folder.with_suffix('.zip').exists():
        folder=parent/(tag+'-'+str(i));i+=1
    metrics={name:stats([x['ms'] for x in r['timing'] if x['metric']==name]) for name in sorted({x['metric'] for x in r['timing']})}
    fields={'sample','test','utc','format','bytes','dimensions','mean_rgb','edge_score','preview_black_white','exif','model','lens','canon','timestamp_precision','analysis_ms','interval_ms','transfer_ms','MB_s','origin'}
    fields.update(('change','luma_residual_mad'))
    samples=[{k:v for k,v in s.items() if k in fields} for s in r['samples']]
    # Session-local ordinal only. Do not export the internal batch value.
    selections={}
    for source, item in zip(r['samples'],samples):
        item['selection']=selections.setdefault(source.get('_batch'),len(selections)+1)
    ev=evidence(r)
    summary=dict(schema=r['schema'],collector_version=VERSION,mode=r['mode'],started=r['started'],exported=utc(),device=r['device'],warnings=r['warnings'],
        iso_series=iso_series(r['samples']),geometry=geometry(r['samples']),
        shooting_setting_readings=len(settings(r)),storage=r['storage'],next_step=next_step(r),
        available=sum(x['raw'] is not None for x in r['properties']),properties=len(r['properties']),samples=len(samples),timings_ms=metrics,live=r['live'],evidence=ev)
    parts={'summary.json':summary,'summary.html':formatted(r,metrics),'device/identification.json':r['device'],
        'device/usb_properties.json':dict(storage=r['storage'],fields=[p for p in r['properties'] if p['source']=='WPD']),
        'device/capabilities.json':r['capabilities'],'settings/camera_properties.json':r['properties'],
        'settings/supported_values.json':[{k:p[k] for k in ('source','id','name','supported','writable')} for p in r['properties']],
        'liveview/frame_metadata.json':r['frames'],'liveview/performance.csv':csvtext(('utc','elapsed_s','latency_ms','width','height','bytes','format','decoder_mode'),r['frames']),
        'photography/image_metadata.json':samples,'photography/raw_analysis.json':[dict(sample=s['sample'],**s['raw']) for s in r['samples'] if 'raw' in s],
        'photography/exposure_tests.csv':csvtext(('sample','origin','test','utc','format','bytes','ISO','FNumber','ExposureTime','ExposureBiasValue','FocalLength','interval_ms','analysis_ms','transfer_ms','MB_s'),[dict(s,**s.get('exif',{})) for s in samples]),
        'performance/timing_results.csv':csvtext(('metric','ms','utc'),r['timing']),'evidence/hardware_evidence.json':dict(mode=r['mode'],items=ev),
        'performance/observations.json':r.get('observations',[]),
        'logs/application.log':'\n'.join([r['mode'],r['started']]+r['warnings']+['Export generated '+utc()])}
    for doc in ['remaining_blockers','public_research']:parts['evidence/'+doc+'.md']=(ROOT/'docs'/(doc+'.md')).read_text(encoding='utf8')
    data={k:(s if isinstance(s,str) else json.dumps(s,indent=2,allow_nan=False)).encode('utf8') for k,s in parts.items()}
    data['SHA256SUMS.txt']=sums(data).encode()
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        tmp=Path(tmp);bundle=tmp/'out.zip';tree=tmp/'report';tree.mkdir()
        with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED) as z:
            for name,b in data.items():
                check(stop);f=tree/name;f.parent.mkdir(exist_ok=True);f.write_bytes(b);z.writestr(name,b)
        with zipfile.ZipFile(bundle) as z:
            if any(z.read(k)!=v for k,v in data.items()):raise Problem('ZIP verification failed.')
        check(stop);tree.rename(folder)
        try:bundle.rename(folder.with_suffix('.zip'))
        except OSError:
            folder.rename(tree)
            raise
    return folder
def private(paths,base=None):
    parent=(base or destination())/'PRIVATE';parent.mkdir(parents=True,exist_ok=True)
    out=parent/datetime.now().strftime('PRIVATE-ORIGINALS-%Y%m%d-%H%M%S-%f.zip')
    if not paths:raise Problem('No original files selected.')
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        pending=Path(tmp)/'private.part'
        _private_bundle(paths,pending)
        with zipfile.ZipFile(pending) as z:
            if z.testzip() is not None:raise Problem('Private archive verification failed.')
        pending.rename(out)
    return out
def _private_bundle(paths,pending):
    with zipfile.ZipFile(pending,'x') as z:
        hashes=[]
        for i,p in enumerate(paths):
            p=Path(p)
            if p.suffix.lower() not in ('.cr2','.jpg','.jpeg','.dng') or p.stat().st_size>134217728:raise Problem('Select still photographs only.')
            name='original-%03d'%(i+1)+p.suffix.lower()
            b=p.read_bytes()
            if not (b.startswith(b'\xff\xd8\xff') if p.suffix.lower() in ('.jpg','.jpeg') else b[:4] in (b'II*\0',b'MM\0*')):
                raise Problem('A selected file does not match its image format.')
            z.writestr(name,b);hashes.append(hashlib.sha256(b).hexdigest()+'  '+name)
        z.writestr('SHA256SUMS.txt','\n'.join(hashes)+'\n')
