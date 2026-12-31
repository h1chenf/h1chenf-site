// 大石头脚下挤起来的一圈泥：石头砸下来，前头和右边的地皮掀起来，裂成八大块，一块块往外翻着，断面是平的；缝里黑，外坡溜下来，掉下来的碴子埋在里头。
// 弯弯的半圈，里头空着，大石头（一米二到一米六宽）摆在当中；泥棱里沿自己落到地底下去，石头大些小些都接得上。左头收没，右前头最高。
#include "core.hpp"
static const box BOX = {{-1.10f, -0.09f, -0.62f}, {1.12f, 0.36f, 0.66f}};
#define NOWALL
#define CLODS
#include "skirt.hpp"
#include "settled/rock_skirt_stone.inc"
static float round_(v3 p, float* a) {                                                       // 离泥棱当中多远（往外是正），a = 绕到哪儿了（0 正前，往右是正）
	v3 q = V(p.x * 0.92f, 0, p.z + 0.42f); *a = std::atan2(q.x, q.z);
	return len(q) - (0.690f + 0.060f * gn(V(*a * 1.6f, 0.5f, 0.5f), 60) + 0.035f * gn(V(*a * 4.5f, 1.5f, 0.5f), 65) - 0.050f * std::cos(*a));
}
// 掀起来的地皮：一块挨一块，缝是对得上的（同一张皮裂开的），外沿还连着地，里沿翘起来。从 a0 到 a1（弧度，0 正前、往右是正）、离正中多远、半厚、半深（朝里朝外）、往外翻多少、左右歪多少
// 别做成一块块单独的泥疙瘩：单独的一圈立在那儿像围着火塘摆的石头
struct clod { float a0, a1, r, t, d, tip, roll; int seed; };
static const clod CLOD[] = {
	{ 1.30f,  1.66f, 0.745f, 0.040f, 0.115f, 0.36f,  0.10f, 1}, { 0.86f,  1.27f, 0.760f, 0.052f, 0.165f, 0.66f, -0.12f, 2}, { 0.31f,  0.84f, 0.750f, 0.060f, 0.185f, 0.52f,  0.09f, 3},
	{-0.06f,  0.27f, 0.715f, 0.050f, 0.130f, 0.58f, -0.20f, 15}, {-0.50f, -0.08f, 0.700f, 0.046f, 0.155f, 0.40f,  0.05f, 5}, {-0.84f, -0.53f, 0.690f, 0.042f, 0.110f, 0.62f,  0.13f, 6},
	{-1.22f, -0.86f, 0.720f, 0.032f, 0.095f, 0.30f, -0.06f, 7}, { 0.62f,  0.80f, 0.985f, 0.040f, 0.075f, 0.16f,  0.32f, 8},
};
static float clods(v3 p) {
	float r = 9;
	v3 w0 = p + V(gn(p * 7.0f, 911), 0.4f * gn(p * 7.0f, 912), gn(p * 7.0f, 913)) * 0.012f;
	for (const clod& c : CLOD) {
		float am = 0.5f * (c.a0 + c.a1), half = 0.5f * (c.a1 - c.a0), ct = std::cos(c.tip), st = std::sin(c.tip), wide = c.r * std::sin(half);
		v3 at = V(c.r * std::sin(am) / 0.92f, c.d * st - c.t * ct + 0.006f, c.r * std::cos(am) - 0.42f), e = w0 - at;       // 外沿刚好跟地一般平
		float reach = len(V(wide, c.t, c.d)) * 1.25f;
		if (len(e) > reach + 0.05f) { r = std::fmin(r, len(e) - reach); continue; }
		float cs = std::cos(am), sn = std::sin(am);
		v3 q = V(e.x * cs - e.z * sn, e.y, e.x * sn + e.z * cs);
		q = V(q.x, q.y * ct + q.z * st, -q.y * st + q.z * ct);
		float cr = std::cos(c.roll), sr = std::sin(c.roll); q = V(q.x * cr + q.y * sr, -q.x * sr + q.y * cr, q.z);
		auto k = [&](int i) { return rnd1(i, c.seed * 17 + 903) - 0.5f; };
		float d = q.y - c.t + 0.007f * gn(q * 6.0f, 920 + c.seed) - 0.10f * sqr(sat(q.z / c.d)) * c.t;                     // 上头是原来的地皮
		float cut = -9;
		for (int s = -1; s <= 1; s += 2) {                                                                        // 两边是裂缝：外头宽里头窄，各歪一点，一折一折的
			float g = half + 0.22f * k(3 + s);
			v3 n = norm(V(s * std::cos(g), 0.22f * k(6 + s), -std::sin(g)));
			cut = std::fmax(cut, dot(n, q) - wide + 0.010f + 0.026f * facets(V(q.z, 0.5f * q.y, s * 3.1f + c.seed), 0.095f, 930 + c.seed));
		}
		cut = std::fmax(cut, dot(norm(V(0.5f * k(11), -0.30f, -1.0f)), q) - c.d * (0.96f + 0.3f * k(12)) + 0.045f * sqr(q.x / wide) + 0.050f * facets(V(q.x, 0.4f * q.y, c.seed * 2.3f), 0.120f, 950 + c.seed) + 0.020f * facets(V(q.x, 0.4f * q.y, c.seed * 2.3f), 0.045f, 970 + c.seed));     // 里沿：断得参差
		cut = std::fmax(cut, q.z - c.d * 1.25f);
		d = smax(smax(d, cut, 0.006f), -q.y - c.t * 1.5f, 0.010f);
		r = std::fmin(r, d);
	}
	return r;
}
static float silt(v3 p) {
	float a, r = round_(p, &a), on = step01(-1.45f, -0.75f, a) * step01(1.75f, 1.25f, a);          // 左头长长地收没，右头陡
	float h = (0.022f + 0.030f * bell(a - 0.62f, 0.48f) + 0.010f * bell(a + 0.42f, 0.30f) + 0.010f * gn(V(a * 6.0f, 2.5f, 0.5f), 66)) * on;
	float in = r < 0 ? -r / 0.120f : r / (0.19f + 0.09f * bell(a - 0.6f, 0.7f));                          // 里头陡，外头缓
	float y = h * (1.0f - sqr(in) * (r < 0 ? 1.15f : 0.95f)) - 0.030f * (1.0f - on);
	if (r > 0) y = std::fmax(y, h * 0.42f * (1.0f - r / 0.36f));                                             // 外坡溜下去的一片
	return std::fmax(y, -0.075f) + 0.009f * gn(p * V(5.0f, 0, 5.0f), 63) + 0.0020f * gn(p * V(21.0f, 0, 21.0f), 64) - 0.004f;
}
static void toss() {
	// 掉下来的碴子：多数在右前头。沿着半圈撒，大的两块自己摆
	struct one { float a, r; v3 half; float yaw, pitch, roll; int seed; };
	static const one B[] = {{0.92f, 0.10f, {0.150f, 0.062f, 0.105f}, 0.60f, 0.34f, -0.30f, 11}, {0.30f, 0.19f, {0.092f, 0.050f, 0.070f}, -0.40f, -0.20f, 0.35f, 12}, {-0.55f, 0.14f, {0.074f, 0.034f, 0.056f}, 0.90f, 0.20f, 0.12f, 13}};
	for (const one& o : B) {
		loose b = rubble(o.half, o.seed); turn(b, o.yaw, o.pitch, o.roll); float R = 0.64f + o.r;
		b.at = V(R * std::sin(o.a) / 0.92f, b.rad + 0.10f, R * std::cos(o.a) - 0.42f); PILE.push_back(b);
	}
	for (int i = 0; i < 46; i++) {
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
extern "C" float bump(float x, float z) { float y = 0.30f; for (; y > 0; y -= 0.004f) if (mud_d(V(x, y, z)) < 0) break; return std::fmax(y, 0.0f); }        // settle.py --ground 用：石头落在泥棱上，不是落在平地上
extern "C" void ready() { PILE.clear(); toss(); settled_at(SETTLED, SETTLED_N); keep_in(1.08f, 0.62f); }
extern "C" void prepare() {
	if (form_only(base)) return;
	WHICH_ROCK = part_of;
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
#define MUD_SLICK 0.70f
#include "mud.hpp"
// 只留三处湿亮的：两处在缝底下汪着的水，一处在右边那块皮上往下淌的一道。别处都是糙的：到处都亮，拍出来是一片反光的小疙瘩，像黑葡萄
static float glint(v3 p, v3 n) {
	static const v3 AT[] = {{0.205f, 0.0f, 0.330f}, {-0.075f, 0.0f, 0.300f}, {0.560f, 0.0f, 0.150f}};
	static const float R[] = {0.075f, 0.055f, 0.050f};
	float g = 0;
	for (int i = 0; i < 3; i++) g = std::fmax(g, step01(R[i], R[i] * 0.6f, len(V(p.x - AT[i].x, 0, (p.z - AT[i].z) * 0.7f)) + 0.020f * gn(p * 14.0f, 990)));
	return g * step01(0.55f, 0.85f, n.y);
}
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.03f || d < -0.03f) return d;
	return is_mud(p) ? mix(d, mud_skin(p, d), 0.75f) : rock_skin(p);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	if (!is_mud(p)) return rock_paint(p, n, flow, ao, cave, edge);
	Paint c = mud_paint(p, n, flow, cave, edge); float g = glint(p, n);
	c.rough = mix(c.rough, 0.22f, g); c.damp = mix(c.damp, 1.0f, g);
	return c;
}
#include "kernels.hpp"
