// 靠墙的碎石溜：墙头塌下来的，左头一块大的斜靠着墙，往右越滚越小，底下垫着一溜泥。背是平的，贴着墙摆。
// 影子：左边一个歪的大角，往右一路矮下去，中间冒出一两块；别堆成匀匀一条，匀了像花坛的沿。
#include "core.hpp"
static const box BOX = {{-1.02f, -0.08f, -0.012f}, {1.04f, 0.56f, 0.66f}};
#define ON_WALL
#include "skirt.hpp"
#include "settled/rock_skirt_wall.inc"
static void toss() {
	// 头一块：大的，斜靠着墙，脚踩在外头
	loose b = rubble(V(0.300f, 0.078f, 0.215f), 7);
	lean(b, V(0.30f, 0.62f, 0.80f), V(0.80f, -0.56f, 0.0f), -0.520f, 0.050f, -0.012f); PILE.push_back(b);
	static const lot L[] = {
		{3, 0.105f, 0.150f, -0.30f, 0.16f, 0.00f, 0.06f, 0.05f, 0.62f}, {8, 0.056f, 0.090f, -0.80f, 0.40f, 0.00f, 0.12f, 0.10f, 0.62f},
		{30, 0.028f, 0.050f, -0.84f, 0.66f, 0.00f, 0.18f, 0.12f, 0.66f}, {90, 0.013f, 0.025f, -0.88f, 0.84f, 0.00f, 0.26f, 0.12f, 0.70f}};
	sprinkle(L, 4, 1207);
}
// 斜靠着的石板：朝外一整片平的层面，右上角起掉了两层，两道参差的坎朝着右上，正好接得住光；四边是敲断的
static float leaning(v3 q, float d) {
	v3 w = q + V(gn(q * 5.0f, 71), 0, gn(q * 5.0f, 72)) * 0.018f;
	float e = -0.92f * w.z + 0.30f * w.x, j = 0.046f * facets(V(w.x, 0.3f, w.z), 0.150f, 73) + 0.012f * facets(V(w.x, 0.6f, w.z), 0.045f, 74);
	d += 0.010f * chips(q, 0.090f, 75) * step01(0.050f, 0.074f, 0.150f - std::fabs(q.y)) + 0.006f * gn(q * V(4.0f, 2.0f, 4.0f), 76);
	d = smax(d, std::fmin(q.y - 0.050f + 0.004f * gn(q * 9.0f, 77), e + 0.020f + j), 0.003f);
	d = smax(d, std::fmin(q.y - 0.026f + 0.004f * gn(q * 9.0f, 78), e - 0.075f + j * 1.1f + 0.10f * w.x), 0.003f);
	return d + 0.0045f * strata(q.y, q, 0.022f, 79, 0.4f) * step01(0.062f, 0.050f, std::fabs(q.y));
}
static float silt(v3 p) {
	float x = p.x + 0.05f * gn(V(p.x * 2.0f, 0.5f, p.z * 2.0f), 61), out = step01(0.98f, 0.62f, std::fabs(x + 0.02f));
	float h = (0.060f * bell(x + 0.10f, 0.40f) + 0.026f) * out, z = (0.24f * bell(x + 0.15f, 0.60f) + 0.16f) * (0.35f + 0.65f * out) * (1.0f + 0.60f * gn(V(p.x * 3.4f, 1.5f, 0.5f), 62));
	float y = h * (1.0f - std::pow(std::fmax(p.z, 0.0f) / z, 1.25f)) - 0.035f * (1.0f - out);
	return std::fmax(y, -0.06f) + 0.008f * gn(p * V(9.0f, 0, 9.0f), 63) + 0.0035f * gn(p * V(27.0f, 0, 27.0f), 64) - 0.006f;
}
extern "C" void ready() { PILE.clear(); toss(); settled_at(SETTLED, SETTLED_N); keep_in(1.00f, 0.60f, 0.22f); }
extern "C" void prepare() {
	if (form_only(base)) return;
	WHICH_ROCK = part_of;
	wear w;
	w.seed = 21; w.cell = 0.0042f; w.fine = 0.0034f; w.fin = 0.0040f; w.soft = 1;
	w.old = 90; w.old_lo = 0.005f; w.old_hi = 0.014f; w.leaf = 0.0012f; w.leaf_thick = 0.024f; w.crumb = 0.0008f; w.drizzle = 0.00001f;      // 小石头经不起狠淋，淋狠了全成圆疙瘩
	w.chips = 520; w.chip_lo = 0.004f; w.chip_hi = 0.016f; w.chip_any = 0.35f; w.foot = 0.0f; w.share = 0; w.least = 60;
	weather(base, lie, torn, gutter, w);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
static const crack CRACK[] = {{norm(V(0.62f, 0.60f, 0.50f)), -0.120f, 0.018f, 0.9f, 141}};
static const seam SEAM[] = {{9.0f, 0.010f, 0.010f, 171}};
static const float LOW = 0.07f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float crown(v3 p) { const owner& o = whose(p); return o.i == 0 ? 0.45f * step01(0.16f, 0.36f, p.y + 0.05f * gn(p * 6.0f, 96)) : 0.0f; }
static float sore(v3 p) { return fresh(p) < 0.1f ? 0.25f : 0.02f; }
static const float FILM = 0.4f;
static const float PITS = 0.12f;                                                       // 两个坑挨着就是一双眼，小石头上少挖
#define SOGGY 0.18f
#define DENT 0.4f
#define FINE 1.4f
#define DRYCUT 0.6f
#define OWN_SKIN
#include "limestone.hpp"
#include "mud.hpp"
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.03f || d < -0.03f) return d;
	if (p.z < 0.003f) return d;
	return is_mud(p) ? mud_skin(p, d) : rock_skin(p);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { return is_mud(p) ? mud_paint(p, n, flow, cave, edge) : rock_paint(p, n, flow, ao, cave, edge); }
#include "kernels.hpp"
