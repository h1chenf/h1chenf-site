// 碎石摊：上头掉下来一块，砸在地上碎成一摊。大的留在左边，越往右越碎，滚到最右头只剩拳头大的。最大那块还带着老皮和冲出来的几道沟，别的都是断茬。
// 每块停在哪儿是 settle.py 真滚出来的。矮、平、散，跟成块的石头不一样：轮廓是一串大小不等的棱角，往右矮下去。
#include "core.hpp"
static const box BOX = {{-1.18f, -0.10f, -0.90f}, {1.24f, 0.50f, 0.78f}};
#include "erode.hpp"
#include "loose.hpp"
#include "settled/rock_spill.inc"

#ifndef TOSS
#define TOSS 705
#endif
static void toss() {
	struct lot { int n; float lo, hi, x0, x1, push; };                                    // 几块、多大、从哪儿掉、往右推多快
	static const lot LOT[] = {{3, 0.150f, 0.215f, -0.72f, -0.36f, 0.05f}, {9, 0.080f, 0.125f, -0.60f, -0.02f, 0.20f}, {22, 0.042f, 0.072f, -0.50f, 0.34f, 0.35f}, {48, 0.017f, 0.036f, -0.44f, 0.62f, 0.40f}};
	int s = 0;
	for (const lot& q : LOT) for (int i = 0; i < q.n; i++, s++) {
		auto k = [&](int j) { return rnd1(j, s * 31 + TOSS); };
		float big = mix(q.lo, q.hi, i == 0 ? 1.0f : k(1));
		loose b = rubble(V(big, big * (q.lo > 0.1f ? 0.40f + 0.18f * k(2) : 0.44f + 0.32f * k(2)), big * (0.62f + 0.32f * k(3))), s + 11);
		const float tip = q.lo > 0.1f ? 0.35f : 1.4f;                                         // 大的平着落，不许立着（立着像碑）
		turn(b, 6.28f * k(4), tip * (k(5) - 0.5f), tip * (k(6) - 0.5f) + (i == 0 ? 0.25f : 0.0f));
		b.at = V(mix(q.x0, q.x1, k(7)), 0.0f, 0.50f * (k(8) - 0.5f));
		b.push = V(q.push * (0.6f + 0.8f * k(9)), 0, 0.3f * (k(10) - 0.5f));
		for (b.at.y = b.rad + 0.02f;; b.at.y += 0.03f) {                                    // 往上找一个跟谁都不挨着的高度
			bool ok = true;
			for (const loose& o : PILE) if (len(o.at - b.at) < o.rad + b.rad) { ok = false; break; }
			if (ok) break;
		}
		PILE.push_back(b);
	}
}
static float stone_of(const loose& s, int i, v3 q, float d) {                                // 光光的多面体上加断口：大的带岩层，小的只有几个碴
	if (d > 0.10f) return d;
	float k = s.r.x;
	d += 0.055f * k * facets(q + V(i * 1.7f, 0, 0), k * 0.85f, 41) + 0.030f * k * facets(q + V(0, i * 1.3f, 0), k * 0.32f, 42);
	if (k > 0.07f) d -= 0.045f * k * strata(q.y + i, q, 0.045f + 0.10f * k, 43 + i, 0.5f);
	if (i == 0) d += rill_d(q.x, s.r.z - q.z, {-0.20f, 0.20f, 6, 0.040f, 0.42f, 27}) * step01(0.0f, 0.05f, q.y);      // 头一块带着老皮：顶上几道沟
	return d;
}
static float base(v3 p) {
	float d = 9;
	for (int i = 0; i < (int)PILE.size(); i++) {
		const loose& s = PILE[i];
		float far = len(p - s.at) - s.rad;
		if (far > d || far > 0.4f) { d = std::fmin(d, far + 0.02f); continue; }
		v3 q = inside(s, p);
		d = std::fmin(d, stone_of(s, i, q, hull_of(s, q)));
	}
	// 底下一层碎渣和泥：石头陷在里头，边上薄成一片
	float ring = len(V((p.x + 0.10f) * 0.88f, 0, p.z * 1.62f)) - 0.86f + 0.16f * gn(p * V(2.6f, 0, 2.6f), 66);
	float soil = p.y - 0.016f - 0.022f * gn(p * V(4.0f, 0, 4.0f), 67) - 0.010f * gn(p * V(13.0f, 0, 13.0f), 68) - 0.007f * facets(V(p.x, 0, p.z), 0.045f, 69) + 0.060f * step01(-0.30f, 0.06f, ring);
	return smin(d, soil, 0.014f);
}
static float lie(v3 p) { const owner& o = whose(p); return o.d < 0.05f && o.i >= 0 ? o.q.y + 0.37f * o.i : p.y; }       // 每块各有各的层，跟着自己躺
// 一多半的面是刚砸开的：平、棱利，不磨；剩下的是老面。全磨过一遍就成了一堆揉圆的泥团
static float torn(v3 p) { const owner& o = whose(p); return o.i < 0 || o.d > 0.03f || rnd1(o.face, o.i * 7 + 91) < 0.30f ? 0.0f : 0.75f; }
static float gutter(v3 p) { const owner& o = whose(p); return o.i == 0 && o.q.y > 0 ? 0.8f : 0.0f; }
// 滚得太远的两块，拿回来一点：49 滚到镜头跟前去了，44 孤零零一块在最右头，挪近、改小
static void fetch() {
	PILE[49].at.x -= 0.10f; PILE[49].at.z = 0.62f;
	loose& s = PILE[44]; s.at = V(0.960f, 0.008f, -0.190f); s.r = s.r * 0.62f; s.rad *= 0.62f;
	for (int i = 0; i < s.n; i++) s.h[i].d *= 0.62f;
}
extern "C" void ready() { PILE.clear(); toss(); settled_at(SETTLED, SETTLED_N); fetch(); }
extern "C" void prepare() {
	if (form_only(base)) return;
	wear w;
	w.seed = 4;
	w.cell = 0.0045f; w.fine = 0.0035f;
	w.fin = 0.0045f; w.soft = 1;
	w.old = 260; w.old_lo = 0.007f; w.old_hi = 0.030f;
	w.gut = 0.00012f; w.gut_wide = 0.012f;
	w.leaf = 0.0026f; w.leaf_thick = 0.026f; w.crumb = 0.0022f;
	w.drizzle = 0.00003f;
	w.chips = 520; w.chip_lo = 0.006f; w.chip_hi = 0.028f; w.chip_any = 0.7f;
	w.foot = 0.0f; w.share = 0; w.least = 160;
	weather(base, lie, torn, gutter, w);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
// 断茬新不新：头一块的顶、每块随便挑一两个面是老皮，别的是砸开的，浅一点
static float fresh(v3 p) {
	const owner& o = whose(p);
	if (o.i < 0 || o.d > 0.03f) return 0.0f;
	return o.i == 0 && o.q.y > 0 ? 0.0f : (rnd1(o.face, o.i * 7 + 91) < 0.30f ? 0.0f : 0.14f);
}
static const crack CRACK[] = {{norm(V(0.9f, 0.2f, 0.3f)), -0.55f, 0.020f, 0.9f, 141}};
static const seam SEAM[] = {{0.020f, 0.012f, 0.012f, 171}, {0.790f, 0.010f, 0.010f, 172}};
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float crown(v3) { return 0.0f; }
static float sore(v3 p) { return fresh(p) < 0.1f ? 0.25f : 0.02f; }
static const float FILM = 0.4f;
static const float PITS = 0.45f;
#define SOGGY 0.26f
#include "limestone.hpp"
#include "kernels.hpp"
