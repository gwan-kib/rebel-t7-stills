from pathlib import Path
import subprocess,sys
zig=Path(sys.argv[1])
lib=zig.parent/'lib'
base=zig.parent.parent
out=base/'objects'
out.mkdir(exist_ok=True)
(out/'features.h').write_text('/* glibc only */\n')
(out/'start.c').write_text('#include <stdlib.h>\nint main(void); void __main(void){} int _fltused=1; void t7_start(void){exit(main());}\n')
libs={p.name:p for p in (base/'cache/o').glob('*/*.lib') if p.name.startswith(('api-ms-win-crt','kernel32'))}
def cc(p,*flags):
    obj=out/(p.stem+'.obj')
    subprocess.run([zig,'-cc1','-triple','x86_64-unknown-windows-gnu','-emit-obj','-fms-extensions','-fgnuc-version=4.2.1','-D__MSVCRT_VERSION__=0xE00','-D_WIN32_WINNT=0x0a00','-D__USE_MINGW_ANSI_STDIO=0','-std=gnu11','-O2','-ferror-limit','5','-isystem',lib/'include','-isystem',lib/'libc/include/any-windows-any','-I',out,'-Icore','-Iplatform/2000D.110','-Ivendor/ml/src','-Itests','-o',obj,*flags,p],check=True)
    return obj
def link(name,*objs):
    print(name,flush=True)
    subprocess.run([zig,'lld-link','/subsystem:console','/entry:t7_start',('/stack:16777216,16777216' if name=='contracts' else '/stack:16777216'),'/out:build/'+name+'.exe',start,*stdio,*objs,*libs.values()],check=True)
stdio=[cc(lib/'libc/mingw/stdio'/('ucrt_'+n+'.c')) for n in ['printf','fprintf','snprintf','sscanf']]
start=cc(out/'start.c')
core=[cc(p,'-DT7_LAB') for p in Path('core').glob('*.c')]
link('render',cc(Path('build/render-win.c')),*core)
plat=[cc(p,'-DT7_LAB') for p in Path('platform/2000D.110').glob('*.c')]
link('stilllab',cc(Path('build/stilllab-win.c'),'-DT7_LAB'),*core,*plat)
link('contracts',cc(Path('tests/contracts.c'),'-DT7_LAB','-mstack-probe-size=16777216'),*core,*plat)
link('cr2hdr',cc(Path('build/cr2hdr-win.c'),'-DCR2HDR_HOST64','-relaxed-aliasing'),cc(Path('vendor/ml/modules/dual_iso/dither.c'),'-DCR2HDR_HOST64'))

