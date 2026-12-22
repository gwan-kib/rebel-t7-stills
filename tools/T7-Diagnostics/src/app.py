import sys, os, queue, threading, time, copy, tempfile, ctypes
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image
import camera as cam, photos, sdk, reports
NAVY='#122f46';TEAL='#006e67';BG='#edf3f6';TEXT='#183447';SOFT='#526c80'
TINT={'green':'#087350','yellow':'#975900','red':'#b23339'}
def demo(r,test,stop):
    with tempfile.TemporaryDirectory() as tmp:
        for i,iso in enumerate((100,400,1600)):
            cam.check(stop);f=Path(tmp)/('%d.jpg'%i)
            im=Image.new('RGB',(240,180),(30+60*i,55,80))
            ex=Image.Exif();ex[272]='Canon EOS Rebel T7';ex[34855]=iso;ex[33437]=4;ex[33434]=0.01
            im.save(f,exif=ex)
            photos.append(r,dict(photos.analyze(f,test),origin='synthetic'))
class SelectionCancelled(cam.Problem):pass
def require_usb(r):
    if r['mode']!='USB' or not cam.valid_digest(r.get('_session')) or not cam.alias(r['device'].get('model')):
        raise cam.Problem('Collect again to identify the USB camera, or choose local stills.')
    if r['device'].get('compatibility') in ('different','conflicting'):
        raise cam.Problem('Camera identity or version mismatch. Use local stills only.')

def import_card(r,test,stop,say,choose):
    require_usb(r)
    say('Listing stills. No photo contents are read until you choose them.',10)
    _,items=cam.inventory(stop,r['_session'],picker=True)
    files=cam.new_files(set(),items)
    if not files:raise cam.Problem('No eligible USB stills. Choose local CR2 or JPEG copies.')
    cam.check(stop)
    selected=choose(files)
    cam.check(stop)
    if not selected:raise SelectionCancelled('No stills selected. No photos read.')
    if len(selected)>12 or any(type(i)!=int or not 0<=i<len(files) for i in selected) or len(set(selected))!=len(selected):
        raise cam.Problem('Select up to 12 different stills.')
    batch=len(r['samples'])+1
    for n,index in enumerate(selected,1):
        cam.check(stop)
        say('Reading approved still %d of %d'%(n,len(selected)),20+70*(n-1)/len(selected))
        try:
            sample=cam.download(r,files[index],test,stop)
        except cam.Problem:
            raise
        except Exception:
            r['warnings'].append('Selected still %d could not be decoded. Try a local copy.'%n)
            continue
        photos.append(r,dict(sample,_batch=batch,origin='selected USB still'))
    if len(r['samples'])<batch:raise cam.Problem('No selected stills decoded. Try local copies.')

def watch(r,test,stop,say,ask):
    require_usb(r)
    say('Indexing existing files without downloading them',8)
    session,initial=cam.inventory(stop,r['_session'])
    before={x['token'] for x in initial}
    pending={}
    say('Ready · Now use the physical shutter. Waiting up to 90 seconds…',20)
    start=time.monotonic()
    while time.monotonic()-start<90:
        stop.wait(1.5);cam.check(stop)
        _,current=cam.inventory(stop,session)
        if not before.issubset({x['token'] for x in current}):
            raise cam.Problem('The card inventory changed. Restart the watch to avoid reading old photos.')
        batch=cam.new_files(before,current)
        files=[x for x in batch if pending.get(x['token'])==x['bytes']]
        pending={x['token']:x['bytes'] for x in batch}
        if not files:continue
        if len(files)<len(batch):continue
        if len(files)>12:r['warnings'].append('Only 12 new samples offered. Choose existing USB stills for the rest.')
        added=0
        batch_id=len(r['samples'])+1
        for item in files[:12]:
            cam.check(stop)
            if not ask('New '+item['ext'][1:].upper()+' · %.1f MB'%(item['bytes']/1e6)+'\nRead this still into temporary storage, extract settings and remove the temporary copy?'):continue
            say('Reading the approved sample',60)
            try:
                photos.append(r,dict(cam.download(r,item,test,stop),_batch=batch_id));added+=1
            except cam.Problem:
                raise
            except Exception as exc:
                cam.check(stop)
                r['warnings'].append(str(exc) if isinstance(exc,cam.Problem) else 'A still could not be decoded. Try a local copy.')
        if not added:r['warnings'].append('No new stills imported.')
        return
    raise cam.Problem('No new USB file appeared. If the shutter is blocked, disconnect, shoot, then use Choose local stills.')
class App:
    def __init__(self,w,checking=False):
        self.w=w;self.busy=False;self.polling=False;self.r=None;self.out=None;self.events=queue.Queue();self.stop=threading.Event()
        self.sim=tk.BooleanVar(value=checking);self.mode='SIMULATION' if checking else 'USB'
        w.title('T7 Diagnostics '+cam.VERSION+'   /   Still photography');w.configure(bg=BG)
        # Bound Tk point scaling so the cancel action stays reachable at high DPI.
        scale=min(float(w.tk.call('tk','scaling')),1.6 if w.winfo_screenheight()>=900 else 1.32)
        w.tk.call('tk','scaling',scale)
        w.geometry('%dx%d'%(min(1190,w.winfo_screenwidth()-36),min(835,w.winfo_screenheight()-92)))
        w.minsize(930,755 if scale>1.4 else 650)
        w.protocol('WM_DELETE_WINDOW',self.close)
        w.option_add('*Font','{Segoe UI} 10')
        style=ttk.Style();style.theme_use('clam')
        style.configure('Treeview',font=('Segoe UI',10),rowheight=29,background='white',fieldbackground='white',borderwidth=0,foreground=TEXT)
        style.map('Treeview',background=[('selected','#cce9eb')],foreground=[('selected',NAVY)])
        style.configure('Treeview.Heading',font=('Segoe UI',9,'bold'),background='#e3edf1',foreground=TEXT,padding=6)
        style.configure('Horizontal.TProgressbar',background=TEAL,troughcolor='#dbe6eb',borderwidth=0)
        self.controls=[]
        def label(parent,s,fg=TEXT,bg='white',size=10,bold=False,**opts):
            return tk.Label(parent,text=s,anchor='w',font=('Segoe UI',size,'bold' if bold else 'normal'),bg=bg,fg=fg,**opts)
        def button(parent,s,command,primary=False):
            b=tk.Button(parent,text=s,command=command,relief='flat',bd=0,cursor='hand2',padx=10,pady=5,anchor='w',
                font=('Segoe UI',10,'bold'),bg=TEAL if primary else '#e7f0f4',fg='white' if primary else NAVY,activebackground='#c6e5e6')
            b.pack(fill='x',pady=3);self.controls.append(b);return b
        top=tk.Frame(w,bg=NAVY,padx=22,pady=13);top.pack(fill='x')
        label(top,'T7   /   USB diagnostics','white',NAVY,18,True).pack(side='left')
        self.toggle=tk.Checkbutton(top,text='Simulation',variable=self.sim,command=self.change,bg=NAVY,fg='white',selectcolor=TEAL,activebackground=NAVY,activeforeground='white',cursor='hand2')
        self.toggle.pack(side='right')
        self.badge=label(top,'READ ONLY  •  STILLS','#92ded9',NAVY,10,True);self.badge.pack(side='right',padx=22)
        row=tk.Frame(w,bg='white',padx=21,pady=10);row.pack(fill='x')
        self.conn=label(row,'Looking for your T7…',TEAL,size=11,bold=True);self.conn.pack(side='left')
        self.ident=label(row,'Firmware pending',SOFT);self.ident.pack(side='right')
        bottom=tk.Frame(w,bg=BG,padx=20,pady=12);bottom.pack(side='bottom',fill='x')
        self.note=label(bottom,'',TEXT,BG,10,wraplength=870,justify='left',height=2);self.note.pack(fill='x')
        self.progress=ttk.Progressbar(bottom,maximum=100);self.progress.pack(fill='x',pady=(8,0))
        main=tk.Frame(w,bg=BG);main.pack(fill='both',expand=True,padx=18,pady=(16,0))
        left=tk.Frame(main,bg='white',padx=14,pady=10,width=275);left.pack(side='left',fill='y');left.pack_propagate(False)
        label(left,'01    COLLECT',SOFT,size=9,bold=True).pack(fill='x',pady=(0,5))
        button(left,'Collect All Available Data',lambda:self.start('collect'),True)
        button(left,'Guided Photography Tests',self.guide)
        button(left,'Live View Diagnostics',self.preview)
        button(left,'Observe settings',self.observe)
        label(left,'02    REVIEW',SOFT,size=9,bold=True).pack(fill='x',pady=(15,4))
        button(left,'Export Results',lambda:self.start('export'))
        button(left,'Open latest report',self.open_report)
        button(left,'Open results folder',self.open_folder)
        button(left,'Private photo ZIP…',self.private)
        self.cancel=button(left,'Cancel',self.stop.set);self.controls.pop();self.cancel.configure(fg=TINT['red'],state='disabled')
        self.cancel.pack_configure(side='bottom')
        self.hint=label(left,'',SOFT,wraplength=225,justify='left',size=9);self.hint.pack(fill='x',pady=9)
        right=tk.Frame(main,bg='white',padx=13,pady=12);right.pack(side='left',fill='both',expand=True,padx=(14,0))
        self.title=label(right,'Evidence checklist',NAVY,size=14,bold=True);self.title.pack(fill='x',pady=(0,8))
        tabs=ttk.Notebook(right);tabs.pack(fill='both',expand=True)
        self.tables=[];self.tabs=tabs;self.search=tk.StringVar();self.only=tk.BooleanVar()
        for title,headers in [('Hardware evidence',('Evidence','Status','Interpretation')),('Properties',('Property','Source','Value / status')),('Samples',('Test','Format','Exposure')),('Timing',('Measurement','Count','Median'))]:
            panel=tk.Frame(tabs);tabs.add(panel,text='  '+title+'  ')
            if title=='Properties':
                tools=tk.Frame(panel,bg='white',pady=5);tools.pack(fill='x')
                label(tools,'Find',SOFT).pack(side='left',padx=6)
                ttk.Entry(tools,textvariable=self.search,width=25).pack(side='left')
                tk.Checkbutton(tools,text='Available only',variable=self.only,bg='white',command=self.filter_props).pack(side='left',padx=10)
                self.search.trace_add('write',lambda *args:self.filter_props())
            tree=ttk.Treeview(panel,columns=('a','b','c'),show='headings',selectmode='browse')
            for k,h,width in zip('abc',headers,[207,96,350]):tree.heading(k,text=h,anchor='w');tree.column(k,width=width,minwidth=65)
            for tag,colour in TINT.items():tree.tag_configure(tag,foreground=colour)
            y=ttk.Scrollbar(panel,command=tree.yview);y.pack(side='right',fill='y');tree.configure(yscrollcommand=y.set)
            x=ttk.Scrollbar(panel,orient='horizontal',command=tree.xview);x.pack(side='bottom',fill='x');tree.configure(xscrollcommand=x.set)
            tree.pack(fill='both',expand=True);self.tables.append(tree)
            tree.bind('<<TreeviewSelect>>',self.detail)
        self.change()
        if not checking:w.after(200,self.poll);w.after(80,self.pump)
    def detail(self,event):
        t=event.widget
        if t.selection():self.note.config(text='  ·  '.join(map(str,t.item(t.selection()[0])['values']))[:260])
    def change(self):
        self.mode='SIMULATION' if self.sim.get() else 'USB'
        self.r=self.out=None;self.progress['value']=0;self.ident.config(text='Firmware pending')
        self.badge.config(text='SIMULATION  •  SYNTHETIC DATA' if self.sim.get() else 'READ ONLY  •  STILLS',fg='#ffd376' if self.sim.get() else '#92ded9')
        self.conn.config(text='Simulated Rebel T7' if self.sim.get() else 'Checking USB…')
        self.hint.config(text='No camera calls. Synthetic reports are kept in SIMULATION.' if self.sim.get() else 'Close EOS Utility. Connect one T7 with a data cable. No photos are read during collection.')
        self.note.config(text='Start with Collect All Available Data. A ZIP and an HTML report are created automatically.')
        self.render()
    def filter_props(self):
        t=self.tables[1]
        t.delete(*t.get_children())
        if not self.r:return
        q=self.search.get().strip().casefold()
        for p in sorted(self.r['properties'],key=lambda x:x['raw'] is None):
            ok=p['raw'] is not None
            if self.only.get() and not ok:continue
            if q not in ('%s %s %s'%(p['name'],p['source'],p['id'])).casefold():continue
            value=str(p['raw']) if ok else (p['detail'] or 'Unavailable')
            if p['interpretation']:value=p['interpretation']+'  ('+str(p['raw'])+')'
            t.insert('','end',values=(p['name'],p['source'],value),tags=('green' if ok else 'yellow',))
    def render(self):
        r=self.r or cam.initial(self.sim.get())
        for t in self.tables:t.delete(*t.get_children())
        def row(i,cells,tag):self.tables[i].insert('','end',values=cells,tags=(tag,))
        title={'SIMULATION':'Simulation','LOCAL':'Local files','USB':'USB results'}[r['mode']]
        self.title.config(text=(title+'   /   %d readings   /   %d shooting settings'%(sum(p['raw'] is not None for p in r['properties']),len(cam.settings(r)))) if self.r else 'Ready for simulation' if self.sim.get() else 'Ready to collect')
        for item,tag,why in reports.evidence(r):
            if not self.r and item in ('Photography settings','Card storage','Host timing','Camera identification','Firmware'):
                row(0,(item,'Pending','Run collection to check this field.'),'yellow');continue
            row(0,(item,{'green':'Available','yellow':'Partial','red':'Unavailable'}[tag],why),tag)
        self.filter_props()
        for s in r['samples']:row(2,(s['test'],s['format'],str(s['exif'])),'green')
        for metric in sorted({x['metric'] for x in r['timing']}):
            m=cam.stats([x['ms'] for x in r['timing'] if x['metric']==metric]);row(3,(metric,m['n'],'%.3f ms'%m['median']),'green')
        if self.r:
            self.hint.config(text=reports.next_step(r))
            if r['mode']=='LOCAL':self.badge.config(text='LOCAL FILES ONLY')
            elif r['mode']=='USB':self.badge.config(text='READ ONLY  /  STILLS')
            if r['frames']:row(3,('USB preview delivery',len(r['frames']),'%.2f fps'%r['live']['delivered_fps']),'green')
            d=r['device'];self.ident.config(text='Last run · '+(d.get('model') or 'Model unknown')+'   /   '+(d.get('firmware') or 'Firmware unknown')+' · '+d.get('compatibility','unconfirmed'))
    def poll(self):
        if not self.busy and not self.polling and not self.sim.get():
            self.polling=True
            def task():
                try:s=cam.status(cam.read('scan',threading.Event()))
                except Exception:s='Windows device detection unavailable'
                self.events.put(('scan',s))
            threading.Thread(target=task,daemon=True).start()
        self.w.after(3500,self.poll)
    def pump(self):
        while not self.events.empty():
            kind,*msg=self.events.get()
            if kind=='scan':
                self.polling=False
                if not self.sim.get():self.conn.config(text=msg[0])
            elif kind=='progress':self.note.config(text=msg[0]);self.progress['value']=msg[1]
            elif kind=='ask':
                q,answer=msg;answer.put(not self.stop.is_set() and messagebox.askyesno('Read this new photograph?',q,parent=self.w))
            elif kind=='choose':
                files,answer=msg
                if self.stop.is_set():answer.put(())
                else:self.pick_stills(files,answer)
            else:
                self.busy=False;self.toggle.config(state='normal');self.cancel.config(state='disabled')
                for b in self.controls:b.config(state='normal')
                if kind=='done':
                    self.r,self.out=msg;self.render();self.progress['value']=100
                    self.note.config(text='Saved '+self.out.name+'.zip   •   '+('  '.join(self.r['warnings'][:2])[:135] or 'Open the report to review results.'))
                elif kind=='private':self.note.config(text='Private ZIP saved locally in PRIVATE. It includes original metadata.');os.startfile(str(msg[0].parent))
                else:
                    self.note.config(text=msg[0]+(' Showing previous results.' if self.out else ''));self.progress['value']=0
                    if self.r and self.r.get('mode')=='USB' and kind!='declined':
                        self.r['_refresh_required']=True
        self.w.after(80,self.pump)
    def start(self,action,arg=None):
        if self.busy:return
        if action not in ('collect','private') and not self.r and not (action=='photos' and arg[1]):
            self.note.config(text='Collect first, or use Guided Photography Tests to select local stills.');return
        if self.r and self.r.get('_refresh_required') and (action in ('observe','live','card') or action=='photos' and not arg[1]):
            self.note.config(text='Collect again before running another connected test.');return
        self.busy=True;self.stop.clear();self.toggle.config(state='disabled')
        for b in self.controls:b.config(state='disabled')
        self.cancel.config(state='normal' if action!='private' else 'disabled')
        self.note.config(text='Working…');self.progress['value']=0
        sim=self.sim.get();r0=copy.deepcopy(self.r)
        def say(s,p):self.events.put(('progress',s,p))
        def ask(s):
            answer=queue.Queue();self.events.put(('ask',s,answer));return answer.get()
        def choose(files):
            answer=queue.Queue();self.events.put(('choose',files,answer));return answer.get()
        def task():
            try:
                r=r0
                if action=='collect':r=cam.collect(sim,self.stop,say)
                elif action=='card':import_card(r,arg,self.stop,say,choose)
                elif action=='photos':
                    test,paths=arg
                    if sim:demo(r,test,self.stop)
                    elif paths:
                        if not r:
                            r=cam.initial(False);r['mode']='LOCAL'
                            r['warnings'].append('File-only analysis. No connected device verified.')
                        batch=len(r['samples'])+1
                        failures=0
                        for i,p in enumerate(paths):
                            cam.check(self.stop);say('Analysing sample %d of %d'%(i+1,len(paths)),10+75*i/len(paths))
                            try:photos.append(r,dict(photos.analyze(p,test),_batch=batch))
                            except Exception as exc:
                                failures+=1
                                reason=str(exc) if isinstance(exc,cam.Problem) else 'Unreadable or unsupported still.'
                                r['warnings'].insert(0,'Selection %d. '%(i+1)+reason)
                        if failures==len(paths):raise cam.Problem('No samples imported. '+r['warnings'][0])
                    else:watch(r,test,self.stop,say,ask)
                elif action=='live':sdk.live(r,arg[0],self.stop,say,arg[1])
                elif action=='observe':sdk.observe(r,self.stop,say)
                elif action=='private':
                    self.events.put(('private',reports.private(arg)));return
                say('Verifying the diagnostic archive',93)
                out=reports.export(r,self.stop);self.events.put(('done',r,out))
            except SelectionCancelled as e:self.events.put(('declined',str(e)))
            except cam.Problem as e:self.events.put(('error',str(e)))
            except Exception as e:self.events.put(('error','Could not complete this step ('+type(e).__name__+'). Check the connection, dependencies and output space.'))
        threading.Thread(target=task,daemon=True).start()
    def dialog(self,title):
        d=tk.Toplevel(self.w);d.title(title);d.transient(self.w);d.grab_set();d.configure(bg=BG,padx=20,pady=18);d.resizable(False,False)
        tk.Label(d,text=title,bg=BG,fg=NAVY,font=('Segoe UI',15,'bold')).pack(anchor='w',pady=8)
        return d
    def pick_stills(self,files,answer):
        d=self.dialog('Choose stills on the camera')
        tk.Label(d,bg=BG,fg=TEXT,wraplength=470,justify='left',text=(
            'Select up to 12 files. Hold Ctrl to choose a pair. Frame numbers are shown here only. '
            'The app reads temporary copies of your selection and keeps only analysis results.')).pack(pady=6)
        panel=tk.Frame(d);panel.pack(fill='both')
        bar=ttk.Scrollbar(panel);bar.pack(side='right',fill='y')
        box=tk.Listbox(panel,width=51,height=12,selectmode='extended',exportselection=False,
                       yscrollcommand=bar.set,font=('Consolas',10))
        box.pack(fill='both');bar.config(command=box.yview)
        labels=['%5d   Frame %s    %-4s   %7.2f MB'%(i,f.get('frame','----'),f['ext'][1:].upper(),f['bytes']/1e6)
                for i,f in enumerate(files,1)]
        box.insert('end',*labels)
        def finish(indices=()):
            if len(indices)>12:
                messagebox.showinfo('Selection','Choose up to 12 stills.',parent=d);return
            d.destroy();answer.put(tuple(indices))
        d.protocol('WM_DELETE_WINDOW',finish)
        ttk.Button(d,text='Read selected stills',command=lambda:finish(box.curselection())).pack(fill='x',pady=6)
        ttk.Button(d,text='Cancel without reading',command=finish).pack(fill='x')
    def guide(self):
        d=self.dialog('Guided Photography Tests')
        box=ttk.Combobox(d,values=list(photos.TESTS),state='readonly',width=53);box.pack(fill='x');box.current(0)
        info=tk.Label(d,bg=BG,fg=TEXT,justify='left',wraplength=460,height=4);info.pack(anchor='w')
        def update(*a):info.config(text=photos.TESTS[box.get()])
        box.bind('<<ComboboxSelected>>',update);update()
        def go(local):
            test=box.get();paths=None
            if local:
                paths=self.select(d)
                if not paths:return
            elif not self.r or self.r['mode']=='LOCAL':
                messagebox.showinfo('Collect first','Run Collect All Available Data first.',parent=d);return
            d.destroy();self.start('photos',(test,paths))
        if self.sim.get():ttk.Button(d,text='Add three synthetic JPEG samples',command=lambda:go(False)).pack(fill='x')
        else:
            tk.Label(d,text='Choose existing files, or start watching before pressing the shutter yourself. For either USB option, collect first. Only approved files are read.',wraplength=450,bg=BG,fg=SOFT,justify='left').pack(pady=10)
            def card():
                test=box.get();d.destroy();self.start('card',test)
            ttk.Button(d,text='Choose existing USB stills',command=card).pack(fill='x',pady=4)
            ttk.Button(d,text='Watch USB for new stills',command=lambda:go(False)).pack(fill='x',pady=4)
            ttk.Button(d,text='Choose local stills…',command=lambda:go(True)).pack(fill='x')
    def observe(self):
        if not self.sim.get() and not sdk.DLL.is_file():
            messagebox.showinfo('Canon SDK required','Repeated Canon focus and exposure reads need the optional licensed SDK.');return
        if messagebox.askokcancel('Observe settings','Read ISO, aperture, shutter, focus and remaining shots for 15 seconds (1 second in simulation). You can adjust exposure or half-press manually. No automatic changes.'):
            self.start('observe')
    def preview(self):
        if not self.r or self.r['device'].get('compatibility')!='match':self.note.config(text='Collect and verify model and firmware 1.1.0 first.');return
        if not self.sim.get() and not sdk.DLL.is_file():messagebox.showinfo('Canon SDK required','Live View requires a licensed Canon x64 SDK. See README.md. Simulation can test this workflow.');return
        d=self.dialog('Live View Diagnostics')
        tk.Label(d,text='Temporarily route still previews to this PC. Keep the camera connected while the original route is restored. No shutter operation. Duration in seconds (1–60)',wraplength=450,bg=BG,fg=TEXT,justify='left').pack(pady=10)
        secs=tk.Spinbox(d,from_=1,to=60);secs.delete(0,'end');secs.insert(0,'5');secs.pack(anchor='w')
        save=tk.BooleanVar();tk.Checkbutton(d,text='Save one private JPEG preview locally',variable=save,bg=BG).pack(anchor='w',pady=10)
        def go():
            value=secs.get().strip()
            if not value.isascii() or not value.isdigit() or len(value)>2 or not 1<=int(value)<=60:
                messagebox.showwarning('Preview duration','Enter a whole number from 1 to 60.',parent=d);return
            path=None
            if save.get():
                p=reports.destination()/('SIMULATION-private' if self.sim.get() else 'PRIVATE');p.mkdir(parents=True,exist_ok=True)
                path=p/('preview-'+str(time.time_ns())+'.jpg')
            n=int(secs.get());d.destroy();self.start('live',(n,path))
        ttk.Button(d,text='Start preview test',command=go).pack(fill='x')
    def select(self,parent):
        return filedialog.askopenfilenames(parent=parent,title='Select original stills',filetypes=[('Still photographs','*.cr2 *.jpg *.jpeg *.dng')])
    def private(self):
        if self.sim.get():self.note.config(text='Private originals are disabled during simulation.');return
        paths=self.select(self.w)
        if paths and messagebox.askyesno('Private originals','Include these %d unmodified photos with all personal metadata in a separate, unencrypted local ZIP?'%len(paths)):self.start('private',paths)
    def open_folder(self):
        p=self.out.parent if self.out else reports.destination();p.mkdir(exist_ok=True,parents=True);os.startfile(str(p))
    def open_report(self):
        if self.out and (self.out/'summary.html').exists():os.startfile(str(self.out/'summary.html'))
        else:self.note.config(text='Complete a collection first.')
    def close(self):
        if self.busy:self.stop.set();self.note.config(text='Stopping safely… Wait for completion, then close.');return
        self.w.destroy()
if __name__=='__main__':
    ctypes.windll.user32.SetProcessDPIAware()
    w=tk.Tk()
    if '--check' in sys.argv:
        w.withdraw();a=App(w,True);a.r=cam.collect(True,a.stop,lambda *x:None);a.render();w.update();w.destroy()
    else:App(w);w.mainloop()
