import unittest as u
import sys, os, zipfile, tempfile, json, struct, threading, time, hashlib
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'tests')]
import camera as c, sdk, app, reports, photos, fixture, audit, findings
from PIL import Image
def silent(*args):pass
def token(i):return c.base64.b64encode(bytes([i])*32).decode()
def inventory(*files,session=1):return dict(count=1,session=token(session),files=list(files))
class Tests(u.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.tmp=Path(tmp.name)
        self.stop=threading.Event();self.r=c.collect(True,self.stop,silent)
    @u.skipUnless(sys.platform == "win32", "requires Windows WPD and compiled COM reader")
    def test_windows_com(self):
        self.assertTrue(c.run([ROOT/'bin'/'Reader.exe','selftest'],self.stop)['ok'])
    def test_identity(self):
        for s in ('Canon EOS 2000D','EOS 1500D','Rebel T7','Canon EOS Kiss X90'):self.assertTrue(c.alias(s))
        for s in ('Canon EOS Rebel T7i','EOS 4000D','Unknown',None,'Rebel T7 SERIAL'):self.assertFalse(c.alias(s))
        for n in [0,2]:
            with self.assertRaises(c.Problem):c.wpd(self.r,{'count':n})
        with self.assertRaises(c.Problem):c.wpd(self.r,{'count':1,'8':'Canon EOS T6'})
    def test_firmware(self):
        for x,expected in [('1.3.0','different'),(None,'unknown'),('ver. 1.1.0','match'),('1.1.0-test','unknown')]:
            r=c.initial(False);d=c.mock();d['3']=x;c.wpd(r,d);c.identify(r)
            self.assertEqual(r['device']['compatibility'],expected)
            if expected!='match':
                with self.assertRaises(c.Problem):sdk.live(r,1,self.stop,silent)
        c.wia(self.r,{'rows':[{'id':1026,'raw':'1.2.1'}]});c.identify(self.r)
        self.assertEqual(self.r['device']['compatibility'],'conflicting')
    def test_missing_sdk(self):
        with patch.object(sdk,'DLL',self.tmp/'absent.dll'):
            r=c.initial(False);sdk.snapshot(r,False,self.stop)
            self.assertTrue(all(x['raw'] is None for x in r['properties']))
            self.assertIn('absent',r['warnings'][0])
    def test_busy_recovery(self):
        with patch.object(c,'run',side_effect=[{'error':'0x2019'},{'count':1}]) as fn:
            self.assertEqual(c.read('collect',self.stop)['count'],1);self.assertEqual(fn.call_count,2)
        with patch.object(c,'run',return_value={'error':'0x80070005'}):
            with self.assertRaisesRegex(c.Problem,'Access denied'):c.read('collect',self.stop)
    def test_disconnect(self):
        self.r.update(mode='USB',_session=token(1))
        with patch.object(c,'run',side_effect=[inventory(),{'count':0}]),patch.object(self.stop,'wait'):
            with self.assertRaises(c.Problem):app.watch(self.r,'ISO progression',self.stop,silent,lambda x:True)
    def test_cancel(self):
        self.stop.set()
        with self.assertRaises(c.Problem):reports.export(self.r,self.stop,self.tmp)
        with self.assertRaises(c.Problem):c.collect(True,self.stop,silent)
        self.assertFalse(list(self.tmp.iterdir()))
    def test_timeout_and_invalid(self):
        for script in ['import time;time.sleep(10)','print("notJSON")','print("[]")']:
            with self.assertRaises(c.Problem):c.run([sys.executable,'-c',script],self.stop,.4)
        self.assertEqual(c.run([sys.executable,'-c','print("{}")'],self.stop),{})
        with self.assertRaises(c.Problem):c.run([self.tmp/'absent.exe'],self.stop)
    def test_restore(self):
        for old in (0,1,2,3):
            with patch.object(sdk,'get',side_effect=lambda a,b,i:{'raw':{2:'Canon EOS Rebel T7',7:'1.1.0'}.get(i,old)}),patch.object(sdk,'route') as route:
                with self.assertRaises(ValueError):
                    with sdk.output(None,None):raise ValueError()
                self.assertEqual([a.args[2] for a in route.call_args_list],[] if old&2 else [old|2,old])
        with patch.object(sdk,'get',side_effect=lambda a,b,i:{'raw':'Canon EOS Rebel T7' if i==2 else '1.1.1'}),patch.object(sdk,'route') as route:
            with self.assertRaises(c.Problem):
                with sdk.output(None,None):pass
            route.assert_not_called()
    def test_types(self):
        for t,fmt in sdk.FORMATS.items():
            b=bytes(struct.calcsize('<'+fmt));self.assertIsNotNone(sdk.decode(8,t,b));self.assertIsNone(sdk.decode(8,t,b[:-1]))
        for t,fmt in sdk.ARRAY.items():
            b=bytes(struct.calcsize('<'+fmt)*2);self.assertEqual(len(sdk.decode(8,t,b)),2)
        self.assertEqual(sdk.decode(7,2,b'Firmware Version 1.1.0\0'),'1.1.0')
        self.assertEqual(sdk.decode(0x40d,2,b'EF-S18-55mm f/3.5-5.6\0'),'EF-S18-55mm f/3.5-5.6')
        self.assertEqual(sdk.decode(0x104,101,bytes(20))['points'],[])
        self.assertIsNone(sdk.decode(0x104,101,bytes(16)+b'\xff'*4))
        self.assertEqual(sdk.decode(0x115,102,bytes(12)),[0,0,0])
        for i in sdk.IDS:
            self.assertIsNone(sdk.decode(i,0,b'bad'));sdk.label(i,42)
        self.assertIsNone(sdk.decode(1,12,struct.pack('f',float('nan'))))
    def test_wpd_wia(self):
        d=c.mock();d['still']={str(i):{'raw':100} for i in range(2,28)}
        d['still']['2']['raw']='6000x4000';d['still']['3']['raw']='38010000-ae6c-4804-98ba-c57b46965fe7'
        r=c.initial(False);c.wpd(r,d);self.assertEqual(len(r['properties']),32)
        self.assertEqual(r['properties'][1]['interpretation'],'EXIF JPEG')
        c.wia(r,{'rows':[{'id':i,'type':5,'raw':5,'supported':{'min':0,'max':10,'step':1}} for i in range(2050,2090)]})
        self.assertEqual(len(r['properties']),74)
        self.assertTrue(all(x['utc'] and 'supported' in x for x in r['properties']))
    def test_stats(self):
        self.assertEqual(c.stats([1,2,3,4])['median'],2.5)
        self.assertEqual(c.stats([4,4])['sd'],0)
        self.assertEqual(c.stats([]),{})
    def test_raw(self):
        f=self.tmp/'sample.dng';fixture.dng(f);before=f.read_bytes()
        s=photos.analyze(f,'Highlight clipping');a=s['raw'];self.assertEqual(a['raw_size'],[128,96])
        self.assertEqual(a['active_xywh'],[4,2,120,92]);self.assertEqual(a['black'],[128]*4)
        self.assertEqual(a['white'],4095);self.assertEqual(a['pattern'],[[0,1],[3,2]])
        self.assertEqual(sum(p['pixels'] for p in a['counts']),120*92)
        self.assertEqual(f.read_bytes(),before);photos.append(self.r,s)
        self.assertTrue(reports.export(self.r,self.stop,self.tmp).exists())
    def test_cr2_precision(self):
        f=self.tmp/'sample.cr2';f.write_bytes(b'II*\0'+bytes(4)+b'CR\2\0'+struct.pack('<IHHHII',16,1,273,4,1,30)+b'\xff\xd8\xff\xc3\x00\x08\x0e'+bytes(8))
        self.assertEqual(photos.precision(f),14)
        f.write_bytes(b'bad');self.assertIsNone(photos.precision(f))
        with self.assertRaises(Exception):photos.analyze(f,'Highlight clipping')
    def test_maker(self):
        pack=struct.pack
        data=b'II*\0'+pack('<I',8)+pack('<HHHII',1,34665,4,1,22)+pack('<HHHII',1,37500,7,44,36)
        data+=pack('<HHHII',1,4,3,13,54)+bytes(4)+bytes(24)+pack('<H',150)
        self.assertEqual(photos.canon(data)['TemperatureC_estimate'],22)
        self.assertEqual(photos.canon(data[:50]),{})
    def test_guide(self):
        self.assertEqual(len(photos.TESTS),13)
        for test in photos.TESTS:app.demo(self.r,test,self.stop)
        self.assertEqual(len(self.r['samples']),39)
        self.assertEqual(self.r['samples'][0]['exif']['ISO'],100)
    def test_watch(self):
        self.r.update(mode='USB',_session=token(1))
        old=dict(ext='.jpg',token=token(2),bytes=200);new=dict(ext='.cr2',token=token(3),bytes=200)
        with patch.object(c,'read',side_effect=[inventory(old),inventory(old,new),inventory(old,new)]),patch.object(self.stop,'wait'),patch.object(c,'download') as fn:
            app.watch(self.r,'ISO progression',self.stop,silent,lambda x:False);fn.assert_not_called()
        self.assertEqual(c.new_files({token(2)},[old,new]),[new])
    def test_sparse_usb(self):
        # Synthetic readings with the field availability of the first Windows report.
        r=c.initial(False)
        d={'count':1,'8':'Canon EOS Rebel T7','4':75,'5':0,'6':'MTP','15':1,
           'storage':[{'capacity':10000000,'free':8000000}],'warnings':['Storage 6 0x80070490']}
        c.wpd(r,d)
        c.wia(r,{'rows':[{'id':2050,'raw':3},{'id':2065,'raw':75}]})
        c.identify(r)
        self.assertEqual(sum(p['raw'] is not None for p in r['properties']),7)
        self.assertFalse(c.settings(r))
        self.assertEqual(r['device']['compatibility'],'unknown')
        self.assertIn('Choose existing USB stills',reports.next_step(r))
        self.assertNotIn('Storage 6 0x80070490',r['warnings'])
        self.assertEqual(r['storage'],[{'capacity':10000000,'free':8000000}])
    def test_windows_prefix_never_becomes_live_proof(self):
        response=c.initial(False)
        c.wpd(response,dict(c.mock(),**{'3':'3-1.1.0'}))
        c.wia(response,{'rows':[{'id':1026,'raw':'3-1.1.0'}]})
        c.identify(response)
        for source in ('WPD','WIA'):
            self.assertEqual(response['device']['firmware_notes'][source],
                             'Prefixed version 3-1.1.0 (unconfirmed).')
        for n,(tv,av,h) in enumerate([(1/160,8,2656),(1/125,7.1,2240),
                                      (1/125,7.1,2240),(1/160,8,2240)]):
            photos.append(response,dict(test='ISO progression',origin='selected USB still',
                format='JPEG',dimensions=[3984,h],model='Canon EOS Rebel T7',
                canon=dict(Firmware='1.1.0',SensorWidth=6096,SensorHeight=4051,
                           Left=88,Top=47,Right=6087,Bottom=4046),
                exif=dict(ISO=100,FNumber=av,ExposureTime=tv),transfer_ms=120+n,bytes=2400000))
        self.assertIsNone(response['device']['firmware'])
        self.assertFalse(c.settings(response))
        with patch.object(sdk,'session') as session:
            with self.assertRaises(c.Problem):sdk.live(response,1,self.stop,silent)
            session.assert_not_called()
        folder=reports.export(response,self.stop,self.tmp)
        self.assertIn('ISO never changed',(folder/'summary.html').read_text(encoding='utf8'))
        obs=audit.summarize([folder.with_suffix('.zip')])
        self.assertFalse(obs['controls_authorized'])
        row=obs['sessions'][0]
        self.assertEqual(row['usb_file_versions'],{'1.1.0':4})
        self.assertEqual(row['usb_bounds'][0]['maker_xywh'],[88,47,6000,4000])
        self.assertEqual(row['usb_bounds'][0]['comparison'],'unpaired')
        self.assertIn('shutter changed',row['usb_iso_metadata'][0]['reasons'])
        self.assertFalse(row['usb_iso_metadata'][0]['metadata_complete'])

    def test_iso_series_and_bounds(self):
        samples=[dict(test='ISO progression',format='JPEG',origin='local file',sample=i,
                      exif=dict(ISO=v,FNumber=8,ExposureTime=1/160))
                 for i,v in enumerate((100,400,1600,6400),1)]
        self.assertTrue(findings.iso_series(samples)[0]['metadata_complete'])
        samples[-1]['_batch']=2
        self.assertFalse(any(row['metadata_complete'] for row in findings.iso_series(samples)))
        tags=dict(SensorWidth=6096,SensorHeight=4051,Left=88,Top=47,Right=6087,Bottom=4046)
        f=dict(format='CR2',sample=1,canon=tags,raw=dict(active_xywh=[76,36,6020,4014]))
        self.assertEqual(findings.geometry([f])[0]['decoder_minus_maker'],[-12,-11,20,14])
        f['raw']['active_xywh']=[88,47,6000,4000]
        self.assertEqual(findings.geometry([f])[0]['comparison'],'same')
        for value in [True,6096,-1,1,None]:
            self.assertEqual(findings.rectangle(dict(tags,Right=value)),'invalid')

    def test_snapshot_integrity(self):
        def bundle():
            return reports.export(self.r,self.stop,self.tmp).with_suffix('.zip')
        first=bundle()
        app.demo(self.r,'ISO progression',self.stop)
        second=bundle()
        combined=audit.summarize([second,first,second])
        self.assertEqual(len(combined['sessions']),1)
        self.assertEqual(combined['sessions'][0]['samples'],3)
        self.assertEqual(combined['sessions'][0]['usb_stills'],0)
        self.r['samples'][0]['exif']['ISO']=200
        with self.assertRaises(ValueError):audit.summarize([second,bundle()])
        with zipfile.ZipFile(second) as z:
            files={k:z.read(k) for k in z.namelist()}
        for change in ('extra','duplicate','mismatch','incomplete','bad-count','bad-mode'):
            damaged=self.tmp/(change+'.zip')
            edit=dict(files)
            if change=='extra':edit['../photo.jpg']=b'x'
            if change=='mismatch':edit['summary.json']+=b' '
            if change=='incomplete':edit.pop('summary.html')
            if change in ('bad-count','bad-mode'):
                meta=json.loads(edit['summary.json'])
                if change=='bad-mode':meta['mode']='USB'
                else:meta['samples']=1
                edit['summary.json']=json.dumps(meta).encode()
                edit.pop(audit.SUMS)
                edit[audit.SUMS]=reports.sums(edit).encode()
            with zipfile.ZipFile(damaged,'x') as z:
                for name,data in edit.items():z.writestr(name,data)
                if change=='duplicate':
                    with self.assertWarns(UserWarning):z.writestr('summary.html',b'')
            with self.assertRaises(ValueError):audit.summarize([damaged])
        self.assertFalse((self.tmp/'photo.jpg').exists())

    def test_lens_filter(self):
        for name in ('EF-S18-55mm f/3.5-5.6 IS II','Canon EF 50mm f/1.8 STM','EF70-200mm f/2.8L IS III USM'):
            self.assertEqual(c.lens(name),name)
        for name in ('EF-S18-55mm Private Name','EF50mm 123456789','EF100mm f/2.8/Owner'):
            self.assertIsNone(c.lens(name))
    @u.skipUnless(sys.platform == "win32" or os.getenv("DISPLAY"), "requires a display")
    def test_picker_gui(self):
        w=app.tk.Tk();w.withdraw();self.addCleanup(w.destroy);ui=app.App(w,True)
        files=[{'frame':'0031','ext':'.cr2','bytes':22000000},{'ext':'.jpg','bytes':4000000}]
        def widgets(root):
            for widget in root.winfo_children():
                yield widget
                yield from widgets(widget)
        for accept in (False,True):
            response=app.queue.Queue()
            ui.pick_stills(files,response)
            children=list(widgets(w))
            box=next(x for x in children if isinstance(x,app.tk.Listbox))
            self.assertIn('0031',box.get(0))
            self.assertIn('----',box.get(1))
            box.selection_set(1)
            title='Read selected stills' if accept else 'Cancel without reading'
            next(x for x in children if isinstance(x,app.ttk.Button) and x['text']==title).invoke()
            self.assertEqual(response.get_nowait(),(1,) if accept else ())
    def test_wpd_units(self):
        r=c.initial(False)
        data={'6':'2:1:3','8':3500,'9':65535,'13':100,'15':65535,'16':-1000,'24':50}
        c.wpd(r,dict(c.mock(),still={i:{'raw':v} for i,v in data.items()}))
        self.assertEqual([p['interpretation'] for p in c.settings(r)],
                         [None,'35 mm','Infinity','0.01 s','Auto','-1 EV','50 ms'])
    def test_card_choice(self):
        r=c.initial(False)
        c.wpd(r,dict(c.mock(),session=token(1),**{'3':None}));c.identify(r)
        ex=Image.Exif();ex[272]='Canon EOS Rebel T7';ex[305]='Firmware Version 1.1.0';ex[34855]=800
        path=self.tmp/'test.jpg';Image.new('RGB',(32,32)).save(path,exif=ex)
        data=path.read_bytes()
        old=dict(ext='.jpg',token=token(3),bytes=100)
        chosen=dict(ext='.jpg',token=token(2),bytes=len(data),frame='8765')
        def read(mode,stop,args=None,cwd=None):
            if mode=='pick':return inventory(old,chosen)
            self.assertEqual(mode,'get')
            self.assertEqual(args,[token(2),str(len(data)),token(1)])
            self.tmp_copy=Path(cwd)/'sample.tmp';self.tmp_copy.write_bytes(data)
            return {'transfer_ms':8}
        with patch.object(c,'read',side_effect=read) as fn:
            app.import_card(r,'RAW and JPEG',self.stop,silent,lambda files:[1])
            self.assertEqual(fn.call_count,2)
        self.assertFalse(self.tmp_copy.parent.exists())
        self.assertEqual(r['samples'][0]['exif']['ISO'],800)
        self.assertEqual(reports.file_versions(r['samples'][0]),['1.1.0'])
        self.assertEqual(r['device']['compatibility'],'unknown')
        self.assertIsNone(r['device']['firmware'])
        folder=reports.export(r,self.stop,self.tmp)
        with zipfile.ZipFile(folder.with_suffix('.zip')) as z:
            for name in z.namelist():
                b=z.read(name)
                for secret in [token(1).encode(),token(2).encode(),b'"frame": "8765"',data]:
                    self.assertNotIn(secret,b)
    def test_card_denied_or_changed(self):
        self.r.update(mode='USB',_session=token(1))
        f=dict(ext='.cr2',token=token(2),bytes=500)
        with patch.object(c,'download') as fn:
            for inv,selection in [(inventory(f),[]),(inventory(f),[0,0]),(inventory(f),[-1]),
                                  (inventory(f,session=3),[0]),(inventory(f,f),[0])]:
                with patch.object(c,'read',return_value=inv),self.assertRaises(c.Problem):
                    app.import_card(self.r,'RAW and JPEG',self.stop,silent,lambda files:selection)
            fn.assert_not_called()
        with patch.object(c,'read') as read:
            for state in ('different','conflicting'):
                self.r['device']['compatibility']=state
                with self.assertRaises(c.Problem):app.import_card(self.r,'RAW and JPEG',self.stop,silent,silent)
            read.assert_not_called()
    def test_card_size_changed(self):
        def incomplete(mode,stop,args,cwd):
            (Path(cwd)/'sample.tmp').write_bytes(b'abc')
            return {'transfer_ms':1}
        f=dict(ext='.cr2',token=token(2),bytes=500,session=token(1))
        with patch.object(c,'read',side_effect=incomplete),self.assertRaisesRegex(c.Problem,'Incomplete transfer'):
            c.download(self.r,f,'RAW and JPEG',self.stop)
    def test_preview_metrics(self):
        f=self.tmp/'scene.jpg'
        for i in range(3):
            im=Image.new('RGB',(128,96),(i*10,)*3)
            if i==2:im.paste('white',(16,16,80,48))
            im.save(f)
            photos.append(self.r,photos.analyze(f,'Motion detection'))
        self.assertEqual(self.r['samples'][1]['change']['mean_absolute_residual'],0)
        self.assertGreater(self.r['samples'][2]['change']['mean_absolute_residual'],0)
        self.assertIn('luma_residual_mad',photos.analyze(f,'Low light'))
        folder=reports.export(self.r,self.stop,self.tmp)
        self.assertNotIn('_grid',(folder/'photography/image_metadata.json').read_text())
    def test_version_conflict(self):
        self.r['_model_conflict']=True
        c.identify(self.r)
        self.assertEqual(self.r['device']['compatibility'],'conflicting')
        with self.assertRaises(c.Problem):sdk.live(self.r,1,self.stop,silent)
    def test_live(self):
        f=self.tmp/'first.jpg';sdk.live(self.r,1,self.stop,silent,f)
        self.assertTrue(f.exists());self.assertGreater(len(self.r['frames']),1)
        self.assertIsNone(self.r['live']['dropped_frames'])
        sdk.observe(self.r,self.stop,silent);self.assertGreater(len(self.r['observations']),2)
    def test_export(self):
        secret='PRIVATE-K9-ZQ';f=self.tmp/(secret+'.jpg')
        ex=Image.Exif();ex[315]=secret;ex[42033]=secret;ex[270]=secret;ex[272]='Canon EOS 2000D'
        ex[34853]={1:'N',2:(23,42,55),3:'E',4:(8,7,6)}
        Image.new('RGB',(10,10)).save(f,exif=ex)
        s=photos.analyze(f,'RAW and JPEG');s['_time']=987654321;photos.append(self.r,s)
        c.wia(self.r,{'rows':[{'id':2091,'raw':secret},{'id':2083,'raw':secret}]})
        z=reports.export(self.r,self.stop,self.tmp);self.assertIn('SIMULATION',str(z))
        self.assertNotEqual(z,reports.export(self.r,self.stop,self.tmp))
        with zipfile.ZipFile(z.with_suffix('.zip')) as a:
            files={k:a.read(k) for k in a.namelist()}
            self.assertEqual(set(files),set(('summary.json summary.html SHA256SUMS.txt device/identification.json '
                'device/usb_properties.json device/capabilities.json settings/camera_properties.json settings/supported_values.json '
                'liveview/frame_metadata.json liveview/performance.csv photography/exposure_tests.csv photography/raw_analysis.json '
                'photography/image_metadata.json performance/timing_results.csv performance/observations.json '
                'evidence/hardware_evidence.json evidence/remaining_blockers.md evidence/public_research.md logs/application.log').split()))
            self.assertEqual(files.pop('SHA256SUMS.txt').decode(),reports.sums(files))
            for name,b in files.items():
                self.assertNotIn(secret.encode(),b);self.assertNotIn(b'987654321',b);self.assertNotIn(b'GPSLatitude',b)
                self.assertEqual((z/name).read_bytes(),b)
                if name.endswith('.json'):json.loads(b)
                self.assertFalse(name.endswith(('.cr2','.jpg')))
        private=reports.private([f],self.tmp)
        with zipfile.ZipFile(private) as p:self.assertEqual(p.read('original-001.jpg'),f.read_bytes())
    def test_policy(self):
        source=(ROOT/'src'/'Reader.cs').read_text()
        self.assertIn('0x80000000',source);self.assertIn('ref key,0,ref optimal',source)
        for x in ['.Delete(','.SetValues(','.SendCommand(','.CreateObject']:self.assertNotIn(x,source)
        sdk_src=(ROOT/'src'/'sdk.py').read_text()
        self.assertEqual(sdk_src.count('EdsSetPropertyData'),1)
        self.assertNotIn('EdsSendCommand',sdk_src)
        with patch.object(sdk,'route') as fn,patch.object(c,'read') as reader:
            c.collect(True,self.stop,silent);fn.assert_not_called();reader.assert_not_called()
    @u.skipUnless(sys.platform == "win32", "requires a Windows desktop for DPI and Tk")
    def test_gui(self):
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()
        w=app.tk.Tk();w.attributes('-alpha',0);self.addCleanup(w.destroy);ui=app.App(w,True)
        w.update()
        for b in ui.controls+[ui.cancel]:
            self.assertGreaterEqual(b.winfo_height(),b.winfo_reqheight(),b['text'])
            self.assertGreaterEqual(b.winfo_width(),b.winfo_reqwidth(),b['text'])
        w.withdraw()
        with patch.object(reports,'destination',return_value=self.tmp):
            for a,arg in [('collect',None),('photos',('ISO progression',None)),('live',(1,None)),('export',None)]:
                ui.start(a,arg);until=time.monotonic()+8
                while ui.busy and time.monotonic()<until:w.update();ui.pump() if not w.tk.call('after','info') else None;time.sleep(.02)
                self.assertFalse(ui.busy);self.assertTrue(ui.out and ui.out.exists(),ui.note['text'])
            self.assertEqual(len(ui.r['samples']),3);self.assertTrue(ui.r['frames'])
            ui.sim.set(False);ui.change();self.assertIsNone(ui.r)
if __name__=='__main__':u.main(verbosity=2)
