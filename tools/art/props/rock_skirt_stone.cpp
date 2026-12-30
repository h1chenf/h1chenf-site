// 大石头脚下挤起来的一圈泥：石头砸下来，前头和右边拱起一道泥棱，棱上裂成一块一块，外坡溜下来，掉下来的碴子埋在里头。
// 弯弯的半圈，里头空着，大石头（一米二到一米六宽）摆在当中；泥棱里沿自己落到地底下去，石头大些小些都接得上。左头收没，右前头最高。
#include "core.hpp"
static const box BOX = {{-1.10f, -0.09f, -0.62f}, {1.12f, 0.36f, 0.66f}};
#define NOWALL
#include "skirt.hpp"
#include "settled/rock_skirt_stone.inc"
static float round_(v3 p, float* a) {                                                       // 离泥棱当中多远（往外是正），a = 绕到哪儿了（0 正前，往右是正）
	v3 q = V(p.x * 0.92f, 0, p.z + 0.42f); *a = std::atan2(q.x, q.z);
	return len(q) - (0.690f + 0.060f * gn(V(*a * 1.6f, 0.5f, 0.5f), 60) + 0.035f * gn(V(*a * 4.5f, 1.5f, 0.5f), 65) - 0.050f * std::cos(*a));
}
static float silt(v3 p) {
	float a, r = round_(p, &a), on = step01(-1.45f, -0.75f, a) * step01(1.75f, 1.25f, a);          // 左头长长地收没，右头陡
	float h = (0.052f + 0.085f * bell(a - 0.62f, 0.48f) + 0.028f * bell(a + 0.42f, 0.30f) + 0.020f * gn(V(a * 6.0f, 2.5f, 0.5f), 66)) * on;
	float in = r < 0 ? -r / 0.105f : r / (0.17f + 0.09f * bell(a - 0.6f, 0.7f));                          // 里头陡，外头缓
	float y = h * (1.0f - sqr(in) * (r < 0 ? 1.15f : 0.95f)) - 0.030f * (1.0f - on);
	if (r > 0) y = std::fmax(y, h * 0.42f * (1.0f - r / 0.36f));                                             // 外坡溜下去的一片
	float crust = step01(0.35f, 0.75f, y / (h + 0.001f)) * on;                                             // 棱上干裂的壳：一块一块翘着，高低差一两厘米
	y += crust * (0.020f * facets(V(p.x, 0.2f, p.z), 0.150f, 67) + 0.008f * facets(V(p.x, 0.7f, p.z), 0.055f, 68));
	return std::fmax(y, -0.075f) + 0.006f * gn(p * V(11.0f, 0, 11.0f), 63) + 0.0025f * gn(p * V(33.0f, 0, 33.0f), 64) - 0.004f;
}
static void toss() {
	// 掉下来的碴子：多数在右前头。沿着半圈撒，大的两块自己摆
	struct one { float a, r; v3 half; float yaw, pitch, roll; int seed; };
	static const one B[] = {{0.92f, 0.10f, {0.150f, 0.062f, 0.105f}, 0.60f, 0.34f, -0.30f, 11}, {0.30f, 0.19f, {0.092f, 0.050f, 0.070f}, -0.40f, -0.20f, 0.35f, 12}, {-0.55f, 0.14f, {0.074f, 0.034f, 0.056f}, 0.90f, 0.20f, 0.12f, 13}};
	for (const one& o : B) {
		loose b = rubble(o.half, o.seed); turn(b, o.yaw, o.pitch, o.roll); float R = 0.64f + o.r;
		b.at = V(R * std::sin(o.a) / 0.92f, b.rad + 0.10f, R * std::cos(o.a) - 0.42f); PILE.push_back(b);
	}
	for (int i = 0; i < 70; i++) {
		auto k = [&](int j) { return rnd1(j, i * 31 + 3301); };
		float big = i < 6 ? mix(0.034f, 0.055f, k(1)) : i < 24 ? mix(0.018f, 0.030f, k(1)) : mix(0.0115f, 0.017f, k(1));
		loose b = rubble(V(big, big * (0.50f + 0.35f * k(2)), big * (0.62f + 0.32f * k(3))), i + 40);
		turn(b, 6.28f * k(4), 1.3f * (k(5) - 0.5f), 1.3f * (k(6) - 0.5f));
		float a = 0.55f + 0.85f * (k(7) + k(8) - 1.0f) * (k(9) < 0.75f ? 1.0f : 2.1f), R = 0.66f + 0.30f * sqr(k(10)) + 0.05f;
		b.at = V(R * std::sin(a) / 0.92f, 0, R * std::cos(a) - 0.42f);
		for (b.at.y = b.rad + 0.03f;; b.at.y += 0.02f) {
			bool ok = true;
			for (const loose& o : PILE) if (len(o.at - b.at) < o.rad + b.rad) { ok = false; break; }
			if (ok) break;
		}
		PILE.push_back(b);
	}
}
extern "C" float bump(float x, float z) { return std::fmax(silt(V(x, 0, z)), 0.0f); }        // settle.py --ground 用：石头落在泥棱上，不是落在平地上
extern "C" void ready() { PILE.clear(); toss(); settled_at(SETTLED, SETTLED_N); keep_in(1.08f, 0.62f); }
extern "C" void prepare() {
	if (form_only(base)) return;
	PART = part_of;
	wear w;
	w.seed = 23; w.cell = 0.0042f; w.fine = 0.0032f; w.fin = 0.0040f; w.soft = 1;
	w.old = 60; w.old_lo = 0.005f; w.old_hi = 0.012f; w.leaf = 0.0010f; w.leaf_thick = 0.020f; w.crumb = 0.0010f; w.drizzle = 0.00001f;
	w.chips = 320; w.chip_lo = 0.004f; w.chip_hi = 0.014f; w.chip_any = 0.35f; w.foot = 0.0f; w.share = 0; w.least = 60;
	weather(base, lie, torn, gutter, w);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
static const crack CRACK[] = {{norm(V(0.62f, 0.60f, 0.50f)), 9.0f, 0.018f, 0.9f, 141}};
static const seam SEAM[] = {{9.0f, 0.010f, 0.010f, 171}};
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float crown(v3) { return 0.0f; }
static float sore(v3) { return 0.05f; }
static const float FILM = 0.3f;
static const float PITS = 0.08f;
#define SOGGY 0.18f
#define DENT 0.3f
#define FINE 1.4f
#define DRYCUT 0.6f
#define OWN_SKIN
#include "limestone.hpp"
#include "mud.hpp"
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.03f || d < -0.03f) return d;
	return is_mud(p) ? mud_skin(p, d) : rock_skin(p);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { return is_mud(p) ? mud_paint(p, n, flow, cave, edge) : rock_paint(p, n, flow, ao, cave, edge); }
#include "kernels.hpp"
