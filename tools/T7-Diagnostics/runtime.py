"""Stage an independent runtime from the verified local stills venv."""
import sys, shutil, pathlib, site
P=pathlib.Path
base=P(sys.base_prefix)
packages=next(P(x) for x in site.getsitepackages() if x.endswith('site-packages') and (P(x)/'rawpy').exists())
out=P(__file__).resolve().parent/'runtime'
out.mkdir(exist_ok=True)
def copy(src, dest, *exclude):
    shutil.copytree(src,dest,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc','tests',*exclude))
for pattern in ('python.exe','pythonw.exe','*.dll','LICENSE.txt'):
    for f in base.glob(pattern): shutil.copy2(f,out)
copy(base/'Lib',out/'Lib','site-packages','idlelib','test','ensurepip','venv','turtledemo')
for folder in ('DLLs','tcl'): copy(base/folder,out/folder)
for prefix in ('numpy','PIL','pillow','rawpy'):
    for f in packages.glob(prefix+'*'):
        if f.is_dir() and (f.name in ['PIL','rawpy','numpy','numpy.libs','pillow.libs'] or f.name.endswith('.dist-info')):
            copy(f,out/'Lib'/'site-packages'/f.name)
