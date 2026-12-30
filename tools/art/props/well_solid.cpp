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
static float mountain(v3 p);
#define SOLID mountain
#define OVER_SKIN(p, old) old
#define OVER_PAINT(c, p, n, ao, edge) into_dark(c, p)
static void into_dark(struct Paint& c, v3 p);
#include "well.hpp"
static float mountain(v3 p0) {
	const v3 p = p0 + V(SOLID_X, 0, 0);                                              // 换成从井正中量，跟井壁那几件同一把尺
	const float b = bed(p), jag = 0.16f * gn(V(1.7f, b * 0.9f, 0.4f), 401) + 0.10f * facets(V(p.x, b, p.z), 0.60f, 402);
	int i = 0; while (i < BED_N - 1 && b > bed_top(i)) i++;
	float d = section(p, nullptr);
	d += 0.80f * step01(0.34f, -0.40f, p.x + jag - 3.62f - 0.60f * (rnd1(i, 406) - 0.5f)) - 0.07f * step01(4.7f, 4.1f, p.x);          // 里头那条边斜着往后退，钻到井壁断面后头。一层搭得长、一层搭得短，看着就没有接缝
	d += 1.30f * sqr(sat((p.x - 6.10f + 1.6f * jag) / 2.0f));                          // 外头慢慢转开，背着光
	const float v = wave(p.x, p.z), y0 = p.y - v, y1 = p.y - TALL - v;
	d += 0.050f * std::fmax(bell(y0, 0.028f), y1 > 0 ? 1.0f : bell(y1, 0.028f)) * step01(0.2f, 0.5f, p.z);
	d = std::fmax(d, std::fmax(y1 - 0.055f, -y0));
	d = std::fmax(d, std::fmax(2.98f - p.x, p.x - 8.06f + 0.10f * gn(V(p.y * 1.3f, 0.2f, p.z), 361)));
	return std::fmax(d, -0.55f - p.z);
}
// 往外一路暗下去，不是一条齐的边：每一层暗得有早有晚
static void into_dark(Paint& c, v3 p0) {
	const v3 p = p0 + V(SOLID_X, 0, 0); const float b = bed(p); int i = 0; while (i < BED_N - 1 && b > bed_top(i)) i++;
	const float x = p.x + 0.55f * (rnd1(i, 403) - 0.5f) + 0.40f * gn(V(p.x * 0.6f, b * 0.5f, 0.3f), 404) + 0.10f * gn(V(p.x * 2.3f, b * 2.3f, 0.3f), 405), k = step01(3.9f, 6.3f, x);
	c.alb = c.alb * mix(0.72f, 0.05f, std::pow(k, 0.70f)); c.rough = mix(c.rough, 1.0f, sat(1.6f * k)); c.damp *= 1.0f - sat(1.6f * k);
}
