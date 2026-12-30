// 泥的皮：细的，里头裹着碎石子；凹处汪着水、滑，凸处糙。石头砸进泥里、木头栽在泥里，脚下那一圈用它，别拿石头的皮凑合。
// 用它的 .cpp 自己定哪儿是泥（一个 is_mud(p)），skin() 里调 mud_skin(p, 离大形多远)，paint() 里调 mud_paint(…)。
//   MUD_WET   整块多湿几成（不写 0.45）：刚下过、汪着水的写大些
#pragma once
#include "core.hpp"
//   MUD_SLICK 湿了有多滑（不写 0.36）：朝着光的泥坡挂着水，拍出来是一粒粒反光的疙瘩，像一堆黑葡萄，写到 0.6 以上就压住了
#ifndef MUD_WET
#define MUD_WET 0.45f
#endif
#ifndef MUD_SLICK
#define MUD_SLICK 0.36f
#endif
static inline float mud_grit(v3 p, cell* at) {                                       // 裹在泥里的碎石子：五颗里头一颗
	*at = worley((p + V(gn(p * 60.0f, 713), gn(p * 60.0f, 714), gn(p * 60.0f, 715)) * 0.005f) * 38.0f, 703);      // 揉一下，不然颗颗是圆珠子
	return rnd(at->id) < 0.16f ? step01(0.42f, 0.26f, at->f1) : 0.0f;
}
static float mud_skin(v3 p, float d) {
	cell g; float grit = mud_grit(p, &g);
	d += 0.0040f * fbm(p * V(16.0f, 22.0f, 16.0f), 4, 701, 0.55f);
	d += 0.0016f * gn(p * V(38.0f, 90.0f, 38.0f), 702);                                // 一道一道往下坐的皱
	float line = std::fabs(gn(p * 11.0f + V(gn(p * 25.0f, 706), 0, gn(p * 25.0f, 707)) * 0.4f, 704));
	d += 0.0050f * step01(0.045f, 0.0f, line) * step01(0.05f, 0.30f, gn(p * 4.0f, 705));      // 几条细裂
	return d - 0.0060f * grit;
}
static Paint mud_paint(v3 p, v3 n, float flow, float cave, float edge) {
	Paint c;
	cell g; float grit = mud_grit(p, &g);
	v3 a = V(0.150f, 0.128f, 0.100f) * (1.0f + 0.40f * fbm(p * 7.0f, 3, 708) + 0.25f * gn(p * 60.0f, 709) + 0.6f * edge) * mix(1.0f, 0.40f, cave);
	a = mix(a, V(0.23f, 0.22f, 0.20f) * (0.6f + 0.6f * rnd(mixh(g.id + 5))), 0.6f * grit);
	float low = step01(0.045f, -0.020f, p.y + 0.015f * gn(p * 9.0f, 710)), wet = sat(MUD_WET + 0.50f * low + 0.35f * gn(p * 5.0f, 711) + 0.25f * n.y + 0.30f * sat(flow));
	c.alb = a * mix(1.15f, 0.80f, wet);
	c.rough = mix(0.88f, MUD_SLICK, wet * (1.0f - 0.5f * sat(edge * 1.5f)));
	c.damp = sat(0.35f + 0.65f * wet);
	return c;
}
