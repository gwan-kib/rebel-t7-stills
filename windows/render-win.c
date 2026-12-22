#include <fcntl.h>
#include <io.h>
#include <stdio.h>
#define main t7_main
#include "../tools/render.c"
#undef main
int main(void){_setmode(_fileno(stdin), _O_BINARY); _setmode(_fileno(stdout), _O_BINARY); return t7_main();}
