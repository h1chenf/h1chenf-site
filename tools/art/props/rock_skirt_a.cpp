// 阶角里的碎碴：石阶的踏面跟立面夹着的那道角，雨把泥和碴子冲到这儿停下，填成薄薄一溜。背是平的，贴着立面摆；两头收没，几件能错开着接。
// 影子几乎没有，管的是把阶角那条笔直的黑线打散：左边厚、当中断一截、右边又起来一小撮。
#include "core.hpp"
static const box BOX = {{-0.50f, -0.035f, -0.008f}, {0.50f, 0.150f, 0.215f}};
#include "skirt.hpp"
#include "settled/rock_skirt_a.inc"
static void toss() {
	static const lot L[] = {
		{2, 0.044f, 0.058f, -0.30f, -0.10f, 0.00f, 0.02f, 0.03f, 0.58f}, {5, 0.024f, 0.036f, -0.36f, 0.04f, 0.00f, 0.04f, 0.04f, 0.60f}, {2, 0.026f, 0.034f, 0.18f, 0.30f, 0.00f, 0.02f, 0.02f, 0.60f},
		{16, 0.013f, 0.021f, -0.40f, 0.08f, 0.00f, 0.06f, 0.05f, 0.64f}, {10, 0.012f, 0.019f, 0.12f, 0.38f, 0.00f, 0.05f, 0.03f, 0.64f}, {34, 0.0075f, 0.012f, -0.42f, 0.42f, 0.00f, 0.09f, 0.05f, 0.70f}};
	sprinkle(L, 6, 2203);
}
static float silt(v3 p) {
	float x = p.x + 0.025f * gn(V(p.x * 5.0f, 0.5f, p.z * 5.0f), 61), out = step01(0.48f, 0.30f, std::fabs(x));
	float h = (0.036f * bell(x + 0.18f, 0.17f) + 0.021f * bell(x - 0.24f, 0.12f) + 0.007f) * out, z = (0.090f * bell(x + 0.16f, 0.22f) + 0.050f * bell(x - 0.24f, 0.13f) + 0.045f) * (0.35f + 0.65f * out) * (1.0f + 0.55f * gn(V(p.x * 9.0f, 1.5f, 0.5f), 62));
	float y = h * (1.0f - std::pow(std::fmax(p.z, 0.0f) / z, 1.15f)) - 0.020f * (1.0f - out);
	return std::fmax(y, -0.028f) + 0.0035f * gn(p * V(20.0f, 0, 20.0f), 63) + 0.0016f * gn(p * V(55.0f, 0, 55.0f), 64) - 0.0025f;
}
extern "C" void ready() { PILE.clear(); toss(); settled_at(SETTLED, SETTLED_N); keep_in(0.49f, 0.205f, 0.11f); }
extern "C" void prepare() {
	if (form_only(base)) return;
	PART = part_of;
	wear w;
	w.seed = 22; w.cell = 0.0024f; w.fine = 0.0020f; w.fin = 0.0024f; w.soft = 1;
	w.old = 30; w.old_lo = 0.004f; w.old_hi = 0.007f; w.leaf = 0.0004f; w.leaf_thick = 0.012f; w.crumb = 0.0004f; w.drizzle = 0.0f;
	w.chips = 260; w.chip_lo = 0.0028f; w.chip_hi = 0.008f; w.chip_any = 0.35f; w.foot = 0.0f; w.share = 0; w.least = 60;
	weather(base, lie, torn, gutter, w);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
static const crack CRACK[] = {{norm(V(0.62f, 0.60f, 0.50f)), 9.0f, 0.018f, 0.9f, 141}};
static const seam SEAM[] = {{9.0f, 0.010f, 0.010f, 171}};
static const float LOW = 0.02f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float crown(v3) { return 0.0f; }
static float sore(v3) { return 0.02f; }
static const float FILM = 0.3f;
static const float PITS = 0.0f;
#define SOGGY 0.18f
#define DENT 0.2f
#define FINE 1.6f
#define DRYCUT 0.6f
#define OWN_SKIN
#include "limestone.hpp"
#include "mud.hpp"
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.02f || d < -0.02f || p.z < 0.002f) return d;
	return is_mud(p) ? mud_skin(p, d) : rock_skin(p);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { return is_mud(p) ? mud_paint(p, n, flow, cave, edge) : rock_paint(p, n, flow, ao, cave, edge); }
#include "kernels.hpp"
