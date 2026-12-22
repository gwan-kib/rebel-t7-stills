"""Build a private portable archive. Never walk diagnostic or SDK directories."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
root=Path(__file__).resolve().parent
members=['README.md','AGENTS.md','T7-Diagnostics.exe','Create-Desktop-Shortcut.cmd','build.ps1','runtime.py','package.py',
         'bin/Reader.exe','bin/Wia.exe','bin/Devices.dll','bin/Types.dll']
for directory in ('src','docs','tests','runtime'):
    for p in sorted((root/directory).rglob('*')):
        if not p.is_file() or '__pycache__' in p.parts or p.suffix.lower() in {'.pyc','.pyo'}:continue
        if p.is_symlink() or not p.resolve().is_relative_to(root):raise ValueError(p)
        if p.suffix.lower() in ('.cr2','.jpg','.dng','.jpeg','.zip','.fir','.bin','.log') or 'edsdk' in p.name.lower():raise ValueError(p)
        members.append(p.relative_to(root).as_posix())
target=root.parent/'T7-Diagnostics-2.0-Windows-x64.zip'
with ZipFile(target,'x',compression=ZIP_DEFLATED) as z:
    manifest=[]
    for path in members:
        b=(root/path).read_bytes()
        z.writestr('T7-Diagnostics/'+path,b)
        manifest.append(hashlib.sha256(b).hexdigest()+'  '+path)
    z.writestr('T7-Diagnostics/SHA256SUMS.txt','\n'.join(manifest)+'\n')
with ZipFile(target) as z:
    assert z.testzip() is None
    assert all(hashlib.sha256(z.read('T7-Diagnostics/'+line[66:])).hexdigest()==line[:64] for line in manifest)
print(target,target.stat().st_size,len(members))
