// 井壁两边没凿过的山，两块共用这一份：朝镜头一面，里头那条边斜着钻到井壁断面后头，往外慢慢转开、暗下去。
// .cpp 里先写 BOX、OFF、SOLID_X、LIFTS、BEDS、BARE、CRACKS，再 include。另外想改大形写 MOUNTAIN_MORE(p, d)，p 是从井正中量的；两块长短不一样的地方靠 MOUNTAIN_SEED 错开。
#pragma once
#ifndef MOUNTAIN_MORE
#define MOUNTAIN_MORE(p, d) d
#endif
#ifndef MOUNTAIN_SEED
#define MOUNTAIN_SEED 0
#endif
static float mountain(v3 p);
#define SOLID mountain
#define OVER_SKIN(p, old) old
#define OVER_PAINT(c, p, n, ao, edge) into_dark(c, p)
static void into_dark(struct Paint& c, v3 p);
#include "well.hpp"
static float mountain(v3 p0) {
	const v3 p = p0 + V(SOLID_X, 0, 0);                                              // 换成从井正中量，跟井壁那几件同一把尺
	const float b = bed(p), jag = 0.16f * gn(V(1.7f, b * 0.9f, 0.4f), 401 + MOUNTAIN_SEED) + 0.10f * facets(V(p.x, b, p.z), 0.60f, 402 + MOUNTAIN_SEED);
	int i = 0; while (i < BED_N - 1 && b > bed_top(i)) i++;
	float d = section(p, nullptr);
	d += 0.80f * step01(0.34f, -0.40f, p.x + jag - 3.62f - 0.60f * (rnd1(i, 406 + MOUNTAIN_SEED) - 0.5f)) - 0.07f * step01(4.7f, 4.1f, p.x);          // 里头那条边斜着往后退，钻到井壁断面后头。一层搭得长、一层搭得短，看着就没有接缝
	d += 1.30f * sqr(sat((p.x - 6.10f + 1.6f * jag) / 2.0f));                          // 外头慢慢转开，背着光
	d = MOUNTAIN_MORE(p, d);
	const float v = wave(p.x, p.z), y0 = p.y - v, y1 = p.y - TALL - v;
	d += 0.050f * std::fmax(bell(y0, 0.028f), y1 > 0 ? 1.0f : bell(y1, 0.028f)) * step01(0.2f, 0.5f, p.z);
	d = std::fmax(d, std::fmax(y1 - 0.055f, -y0));
	d = std::fmax(d, std::fmax(2.98f - p.x, p.x - 8.06f + 0.10f * gn(V(p.y * 1.3f, 0.2f, p.z), 361)));
	return std::fmax(d, -0.55f - p.z);
}
// 往外一路暗下去，不是一条齐的边：每一层暗得有早有晚
static void into_dark(Paint& c, v3 p0) {
	const v3 p = p0 + V(SOLID_X, 0, 0); const float b = bed(p); int i = 0; while (i < BED_N - 1 && b > bed_top(i)) i++;
	const float x = p.x + 0.55f * (rnd1(i, 403 + MOUNTAIN_SEED) - 0.5f) + 0.40f * gn(V(p.x * 0.6f, b * 0.5f, 0.3f), 404 + MOUNTAIN_SEED) + 0.10f * gn(V(p.x * 2.3f, b * 2.3f, 0.3f), 405 + MOUNTAIN_SEED), k = step01(3.9f, 6.3f, x);
	c.alb = c.alb * mix(0.72f, 0.05f, std::pow(k, 0.70f)); c.rough = mix(c.rough, 1.0f, sat(1.6f * k)); c.damp *= 1.0f - sat(1.6f * k);
}
