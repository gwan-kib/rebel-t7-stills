#include <stdio.h>
__declspec(dllimport) int __stdcall MoveFileExA(const char *, const char *, unsigned long);
#define rename(oldpath,newpath) (MoveFileExA(oldpath,newpath,1) ? 0 : -1)
#include "../tools/stilllab.c"
