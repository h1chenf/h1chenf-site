// 井壁两边没凿过的山：四米宽、一截高的实心断面，只有朝镜头这一面。里头那条边钻到井壁那件的断面后头去，哪儿露头哪儿藏着全看两边石头的高低，接缝不是一条竖线；
// 石层的线跟井壁接头对得上，往外一路走进黑里，离井两米以后就看不见了（颜色往外压下去，面也往后退）。左右翻着用。
#include "core.hpp"
static const box BOX = {{-3.25f, -0.16f, -0.90f}, {2.20f, 5.80f, 2.00f}};
#define OFF 4.0f
#define SOLID_X 6.06f
#define LIFTS 0.0f, 2.0f
#define BEDS {1.52f, false, 0.0f, 0.0f, 0.0f, 0.20f, 0.0f, 0.0f}, {1.62f, true, 0.0f, 0.0f, 0.0f, -0.10f, 0.0f, 0.0f}, {2.96f, false, 0.0f, 0.0f, 0.0f, 0.34f, 0.0f, 0.0f}, {3.60f, false, 0.0f, 0.0f, 0.0f, 0.06f, 0.0f, 0.0f}, \
	{3.72f, true, 0.0f, 0.0f, 0.0f, -0.12f, 0.0f, 0.0f}, {9.0f, false, 0.0f, 0.0f, 0.0f, 0.26f, 0.0f, 0.0f}
#define BARE(s, y) 1.0f
#define CRACKS {norm(V(0.92f, 0.30f, 0.2f)), -1.10f, 0.05f, 0.8f, 151}, {norm(V(0.88f, -0.36f, 0.2f)), 0.50f, 0.04f, 0.6f, 152}
#include "well_mountain.hpp"
