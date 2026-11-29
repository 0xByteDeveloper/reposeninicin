// v365 kapalı döngü testi: MovePlayer benzeri — şifrelenip çözülecek hedef
#include <windows.h>
#include <stdio.h>

__declspec(dllexport) void __stdcall MovePlayer(int x, int y)
{
    volatile int px = x * 3 + 7;
    volatile int py = y * 5 - 11;
    printf("MovePlayer: px=%d py=%d\n", px, py);
}

__declspec(dllexport) int AddValues(int a, int b)
{
    return a + b;
}

int main(void)
{
    printf("V365 kapali dongu testi basladi\n");
    MovePlayer(10, 20);
    printf("AddValues(3,4)=%d\n", AddValues(3, 4));
    printf("V365 testi bitti\n");
    return 0;
}
