// 洞壁·流石盖了一半的：水从左上角淌下来，结成一层套一层的石头瀑布，越往下越宽，左边一直淌到地上，摊开一只脚；
// 往右沿儿一路抬高，悬在半空，底下原先垫着的泥早冲走了，掏空了，露出缩在后头的老岩层。右边断掉了一大片，断口看得见一层一层的带，断下来的那块扣在脚边。
// 不是蜡：身上是往里凹的竖沟，沟和沟之间一道利脊；沿儿是断的，薄的，后头是空的。五米宽、五米高：上头窄，半腰最宽，底下又收进去。
#include "core.hpp"
static const box BOX = {{-2.96f, -0.34f, -1.40f}, {2.70f, 5.44f, 1.44f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_wall.hpp"
#include "cave_mite.hpp"
#include "cave_tier.hpp"
#define OWN_TURN
#define SQUASH 0.25f
#include "cave_scan.hpp"

static const float DIP = 0.070f;
static float bed(v3 p) { return p.y + DIP * p.x - 0.04f * p.z + 0.07f * gn(p * 0.5f, 71) + 0.018f * gn(p * 1.9f, 72); }
static const layer LAY[] = {{0.62f, false}, {0.65f, true}, {1.38f, false}, {1.76f, true}, {2.90f, false}, {40.0f, false}};
static const float OUT[] = {0.06f, -0.08f, -0.03f, -0.34f, -0.16f, -0.02f};
static const span EDGE[] = {{-0.30f, -1.62f, 2.36f}, {0.45f, -1.50f, 2.10f}, {1.00f, -1.62f, 2.20f}, {1.55f, -1.36f, 1.92f}, {2.30f, -1.52f, 2.06f}, {2.80f, -1.50f, 1.90f}, {3.35f, -1.40f, 2.10f}, {3.90f, -1.28f, 1.70f}, {4.70f, -1.02f, 1.30f}, {5.40f, -0.80f, 1.00f}};
// 顶上：左边高，水就是从那儿淌出来的；往右斜着矮下去，跟另外两面不是一个样
static inline float top_y(float x) { const float u = x + 0.10f * gn(V(x * 2.0f, 0.4f, 0.9f), 75); return 5.24f - 0.46f * std::fmax(u + 0.75f, 0.0f) - 0.20f * step01(0.62f, 0.70f, u) - 0.45f * std::fmax(-0.98f - u, 0.0f); }
// 石头瀑布：从左上角那道缝里淌出来，一层压一层，越往下伸出来越多，正中一层往左一层往右地错。最底下那层张开成一顶帐子
struct bell_ { float top, rim, rx, rz, x; int flutes; float tilt; };                // 顶、下沿多高，左右、前后各伸多少，正中在哪，几道沟，下沿往哪边沉
static const float BACK = -0.95f;
static const bell_ BELL[] = {{6.30f, 4.18f, 0.74f, 1.20f, -0.96f, 10, 0.12f}, {5.35f, 3.52f, 1.02f, 1.44f, -0.46f, 13, -0.22f}, {4.75f, 3.02f, 1.14f, 1.58f, -0.80f, 14, 0.10f}, {4.42f, 2.12f, 2.06f, 2.02f, -0.26f, 23, 0.0f}};
static const int BELLS = 4;
// 最底下那层的沿：左边落到地底下（一直淌到地），往右一路抬上去，悬着
static inline float lip3(float ex) {                                               // 一幅一幅地短上去，不是一刀斜切
	const float u = (ex + 0.05f) / 0.40f, c = std::floor(u), f = u - c, q = (c + 0.5f + 0.5f * (rnd1((int)c, 968) - 0.5f) + 0.30f * (f - 0.5f)) * 0.40f;
	const float e = mix(ex, q, 0.85f * (1.0f - step01(0.88f, 1.0f, f) * 0.5f));
	return e > 0.45f ? 0.10f + 0.36f * (e - 0.45f) : 0.10f + 1.45f * (e - 0.45f) - 1.2f * std::fmax(-0.75f - e, 0.0f);
}
static const v3 CUT_N = norm(V(0.80f, 0.26f, 0.42f)), CUT_AT = V(0.80f, 2.6f, 0.45f);         // 帐子右边断在这儿：断面朝右、稍稍朝上，接得到光
static float cut(v3 p) { return smax(dot(p - CUT_AT, CUT_N), dot(p - V(0.98f, 2.6f, 0.0f), norm(V(0.95f, 0.30f, -0.10f))), 0.05f) + 0.12f * facets(p, 0.46f, 51) + 0.035f * facets(p, 0.15f, 52) + 0.10f * gn(p * 1.5f, 53); }
static float bells(v3 p, on_mite* at = nullptr) {
	float d = 9.0f;
	for (int i = 0; i < BELLS; i++) {
		const bell_& b = BELL[i];
		const float big = 0.5f * (b.rx + b.rz), ex = p.x - b.x, ez = p.z - BACK, ux = ex / b.rx, uz = ez / b.rz, r = std::sqrt(ux * ux + uz * uz) * big;
		const float far = std::fmax(r - 1.32f * big, (i == BELLS - 1 ? -0.70f : b.rim - 0.80f) - p.y);
		if (far > 0.10f) { d = std::fmin(d, far * 0.70f); continue; }
		const float a = std::atan2(uz, ux), ca = std::cos(a), sa = std::sin(a);
		const int M = b.flutes, s = 940 + i;
		// 沟有宽有窄，往下淌的时候慢慢歪，不是一条条直的帘子褶
		const float w = a * M / 6.2831853f + 1.30f * gn(V(ca * 2.4f, p.y * 0.75f + i * 3.0f, sa * 2.4f), 951) + 0.30f * gn(V(ca * 5.0f, p.y * 2.6f + i * 3.0f, sa * 5.0f), 952) + rnd1(i, 950);
		float bowl; int near_; const float groove = flute(w, M, s, &bowl, &near_) * 0.66f * 6.2831853f * big / M;      // 沟按沟自己的宽算深
		const float luck = rnd1(near_, s + 10);
		// 垂下来的尖：多数只冒个头，几根长的，长短差得多；有的断了，露个平茬
		const bool last = i == BELLS - 1, snapped_ = last && rnd1(near_, s + 11) < 0.34f;
		const float tooth = !last ? 0.20f * sqr(luck) : snapped_ ? 0.16f : luck < 0.50f ? 0.03f : luck < 0.72f ? 0.13f : luck < 0.88f ? 0.34f : 0.66f, thin_ = std::pow(std::fmax(1.0f - bowl, 0.0f), !last ? 2.1f : 4.6f), rib = snapped_ ? std::fmin(1.0f, 2.6f * thin_) : thin_;
		const float end = b.rim + (last ? lip3(ex) : b.tilt * ex) + 0.24f * gn(V(ca * 2.2f, i * 2.1f, sa * 2.2f), 953) + 0.13f * gn(V(ca * 6.0f, i * 2.1f, sa * 6.0f), 954) - tooth * rib + 0.018f * bowl;
		const float up = p.y - end, v = sat((b.top - p.y) / (b.top - b.rim));
		// 肩膀：水先摊平了再往下掉，一层一个肩；身上还有淌出来的一道道横的小坎
		const float bank = 0.030f * strata(p.y + 0.10f * gn(V(ca * 2.0f, 0.2f, sa * 2.0f + i), 960), V(ca * 2.0f, 0, sa * 2.0f), 0.26f, 961 + i, 0.8f);
		const float R = big * (0.24f + 0.76f * std::pow(sat(v * 1.12f), 0.52f)) * (1.0f + 0.060f * gn(V(ca * 2.0f, p.y * 1.3f, sa * 2.0f + i), 955) + 0.024f * gn(V(ca * 4.6f, p.y * 4.4f, sa * 4.6f + i), 956)) + bank - groove * (last ? mix(0.60f, 1.0f, step01(0.2f, 1.2f, p.y)) : 1.0f) - (last ? 0.11f : i > 0 ? 0.26f : 0.05f) * step01(i > 0 ? 0.55f : 0.30f, -0.02f, up) + (last ? 0.20f * step01(0.95f, 0.05f, p.y) + 0.05f * strata(p.y + 0.05f * gn(V(ca * 3.0f, 0.4f, sa * 3.0f), 963), V(ca * 2.0f, 0, sa * 2.0f), 0.19f, 964, 0.8f) * step01(1.2f, 0.8f, p.y) : 0.0f);
		float e = smax((r - R) * 0.70f * std::fmin(b.rx, b.rz) / big, -up * 0.72f, 0.018f);
		if (i == BELLS - 1) {                                                       // 帐子是空的：皮只有一拃来厚
			const float skin_ = 0.13f + 0.05f * gn(V(ca * 3.0f, p.y * 2.0f, sa * 3.0f), 957) + 0.70f * step01(-0.60f, -0.05f, cut(p)) + 2.5f * step01(-0.35f, -0.95f, ex), in = std::fmax((r - R + skin_) * 0.70f, (p.y - end - 0.66f - 0.25f * gn(V(p.x * 1.1f, 0.3f, p.z * 1.1f), 958)) * 0.8f);
			e = smax(e, -in, 0.02f);
			e = smax(e, cut(p), 0.010f);
		} else if (i == BELLS - 2) e = smax(e, cut(p + V(-0.10f, 0, 0)), 0.010f);
		for (int c = 0; c < 4; c++) {                                                // 沿儿上崩过几个口
			if (rnd1(c, s + 20) < 0.30f) continue;
			const float h = 0.25f + 2.65f * rnd1(c, s + 21), ny = -mix(0.6f, 1.4f, rnd1(c, s + 23)), l = 1.0f / std::sqrt(1.0f + ny * ny);
			e = smax(e, (ux * big * std::cos(h) + uz * big * std::sin(h) + ny * (p.y - b.rim - b.tilt * ex - 0.30f) - big * mix(0.84f, 1.02f, rnd1(c, s + 22)) + 0.06f * facets(p, 0.30f, 959)) * l * 0.80f - (last ? 0.6f * step01(0.2f, -0.3f, ex) : 0.0f), 0.006f);
		}
		if (at && e < d) *at = {60 + i, sat(up), r, R, a, b.x, BACK};
		d = i ? smin(d, e, i == 2 ? 0.090f : 0.035f) : e;
	}
	return d;
}
static float grown(v3 p, on_mite* at = nullptr) { return bells(p, at); }
static float rock(v3 p) {
	const v3 w = p + V(gn(p * 0.9f, 1), 0.3f * gn(p * 0.9f + V(31, 0, 0), 2), 0) * 0.08f;
	const float b = bed(w);
	const shard s = shards(w.x, b, -3.0f, -0.6f, 3.0f, 6.0f, 6, 67, 0.35f, -DIP, [](float, float, float a, float h) { return step01(2.2f, 1.0f, std::fmin(a, h)) * 0.95f + 0.05f; });
	const float r = shard_out(s, w.x, b, 0.22f, 0.25f, 0.16f, 0.018f), th = thin_beds(b, w.x, 1.38f, 1.76f, 0.24f, 58);          // 帐子底下那道槽最宽，里头夹着一摞薄片
	return pile(b, LAY, [&](int i) {
		const float wide = 1.4f + 1.2f * rnd1(i, 81), q = (w.x + (rnd1(i, 86) < 0.5f ? 0.55f : -0.65f) * (b - 1.5f) + 0.10f * gn(V(w.x * 2.0f, b * 2.0f, 0.4f), 82)) / wide + 3.3f * i;
		auto edge = [&](int k) { return k + 0.62f * (rnd1(k, 83 + i * 7) - 0.5f); };
		int k = (int)std::floor(q); if (q < edge(k)) k--; else if (q >= edge(k + 1)) k++;
		const float out = 0.26f * (rnd1(k, 84 + i * 7) - 0.5f) + 0.26f * (rnd1(k, 85 + i * 7) - 0.5f) * (q - k - 0.5f);
		return (p.z - (OUT[i] + (i <= 2 ? (0.46f - 0.10f * i) * step01(-0.70f, 0.55f, w.x) : 0.0f) + (LAY[i].soft ? 0.3f : 1.0f) * out + 0.7f * r + 0.05f * gn(V(w.x * 0.7f, b * 0.9f, i * 2.0f), 92) + (LAY[i].soft && i == 3 ? 0.24f - th : 0.0f))) * 0.92f;
	});
}
static const fallen F[] = {
	{{ 1.46f, 0.27f, 0.98f}, {0.54f, 0.150f, 0.36f}, -0.30f,  0.46f,  0.26f, 31, 0.014f},          // 断下来的那一片
	{{ 0.66f, 0.10f, 1.02f}, {0.26f, 0.115f, 0.19f},  0.50f,  0.12f, -0.18f, 32, 0.012f},
	{{-0.30f, 0.12f, 0.80f}, {0.34f, 0.17f, 0.25f},   0.28f,  0.12f,  0.12f, 33, 0.016f},
	{{ 0.14f, 0.05f, 1.10f}, {0.16f, 0.09f, 0.12f},  -0.60f,  0.10f, -0.14f, 34, 0.012f},
	{{ 2.12f, 0.06f, 0.46f}, {0.18f, 0.10f, 0.14f},   0.90f,  0.16f,  0.20f, 35, 0.012f},
};
static inline float mud(float x, float z) { return 0.07f - 0.46f * step01(0.35f, 0.95f, z + 0.16f * gn(V(x * 1.1f, 0.3f, 0.6f), 65)) + 0.05f * gn(V(x * 1.7f, 0.2f, z * 1.7f), 63); }
static float shape(v3 p) {
	const float b = bed(p);
	float d = rock(p);
	d = trim(d, p, from_side(p, EDGE, b, 0.110f, 61), 0.30f, 1.50f);
	d = smin(d, bells(p), 0.020f);
	d = smax(d, (p.y - top_y(p.x) + 0.15f * facets(p * V(1, 0.4f, 1), 0.7f, 72)) * 0.9f, 0.03f);
	d = std::fmax(d, -1.28f - p.z);
	const float ends = std::fmax(-1.96f - p.x, p.x - 2.34f);
	d = smin(d, std::fmax((p.y - mud(p.x, p.z) - 0.02f * gn(p * 5.1f, 64)) * 0.9f, ends), 0.07f);
	for (const fallen& k : F) d = smin(d, fallen_d(p, k), 0.012f);
	if (p.y < 0.5f) d = std::fmin(d, scree(p, 0.062f, 321, [](float x, float z) { return step01(-1.9f, -1.7f, x) * step01(2.1f, 1.9f, x) * step01(1.0f, 0.75f, z) * (0.30f + 0.6f * step01(-0.1f, 0.25f, gn(V(x * 1.6f, 0.2f, z * 1.6f), 67)) + 0.3f * bell(x - 1.3f, 0.7f)); }, mud));
	return d;
}
static v3 turned(v3 p, v3& n) { return follow(F, p, n); }
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.90f, 0.62f, 3.0f, 12.4f, 6.1f); return c; }          // 跟洞口、崖壁同一张，取另一处
static const coat& FINE() { static const coat c("rock_2", 0.30f, 1.15f, 14.0f, 0.8f, 0.3f, 1.0f, 0.55f); return c; }
static float hush(v3 p) { return step01(-0.7f, -0.1f, p.x) * step01(2.0f, 1.3f, p.x) * step01(0.7f, 1.1f, p.y) * step01(3.4f, 2.7f, p.y); }          // 缺口里侧，正好在影子边上：太糙了动起来会闪
static float grit(v3 p) { return mix(0.10f, 1.0f, step01(0.012f, 0.05f, bells(p))) * (1.0f - 0.5f * hush(p)); }
extern "C" void prepare() {
	const float c = DRY ? 0.026f : QUICK ? 0.018f : 0.012f;
	fill(G, BOX.lo, BOX.hi, c, [](v3 p) { return shape(p) + 0.003f * gn(p * 11.0f, 81); }, 2.8f);
	redistance(G, 6);
	if (DRY) { keep_big(G); return; }
	auto stone = [](v3 p) { return step01(0.03f, 0.08f, bells(p)) * step01(0.05f, 0.25f, p.y); };
	knock(G, QUICK ? 260 : 420, 0.030f, 0.13f, 5, [&](v3 p, v3 n) { return stone(p); });
	knock(G, QUICK ? 260 : 420, 0.018f, 0.08f, 7, [&](v3 p, v3 n) { return stone(p) * 0.6f; }, true);
	redistance(G, 6);
	field big = G;
	const float f = QUICK ? 0.0130f : 0.0080f;
	LOD_G = MAIN().lod(f);
	fill(G, BOX.lo, BOX.hi, f, [&](v3 p) { return crust(big, p, big.at(p)); }, 1.8f);
	keep_big(G, 0.002f, 1500);
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float snapped(v3 p) { return p.y > 1.5f && p.y < 3.7f && p.x > 0.4f ? step01(0.040f, 0.012f, std::fabs(cut(p))) : 0.0f; }
#define SNAPPED
static float fresh(v3 p) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.90f, 0.20f, 0.3f)), -1.30f, 0.05f, 0.9f, 141}, {norm(V(0.86f, -0.40f, 0.1f)), 1.70f, 0.06f, 0.7f, 145}};
static const seam SEAM[] = {{1.10f, 0.024f, 0.022f, 171}};
static const float LOW = 0.20f;
static const inkline INK[] = {{1, -1.36f, 0.09f, 1.44f, 0.5f, 1}, {1, 1.62f, 0.08f, 4.05f, 2.6f, 2}, {1, 1.80f, 0.03f, 4.00f, 3.0f, 3}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) {
	const float hang = gn(V(p.x * 6.0f, p.y * 0.8f, p.z * 6.0f), 222) + 0.5f * gn(V(p.x * 17.0f, p.y * 1.9f, p.z * 17.0f), 227), f = step01(0.05f, 0.01f, bells(p));
	return sat(mix(0.30f, 0.55f, f) + 0.45f * hang + 0.35f * sat(flow - 0.4f));
}
static float polish(v3 p) { return 0.45f * step01(0.05f, 0.01f, bells(p)); }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.55f * step01(2.3f, 1.9f, p.y) * step01(0.05f, -0.25f, p.z) * step01(0.9f, 1.4f, p.y); }          // 帐子底下照不进光
static const float FILM = 0.8f;
static const float PITS = 0.2f;
#define FOOT(p) std::fmax(p.y - 0.05f, 0.0f)
#define UNDER
#define OWN_COAT
#include "cave_rock.hpp"
#define paint paint_grown
#define skin skin_grown
#include "cave_grown.hpp"
#undef paint
#undef skin
// 流石的皮：跟旧岩层是两样东西。没有裂缝，没有崩口；水一层一层漫下来，结出一棱一棱横着的浅波（两三厘米一棱，一片有一片没有），竖沟里头湿、发黑，坎沿上发白
static float on_flow(v3 p, on_mite* a) { *a = {0, 0, 9, 1, 0, 0, 0}; const float e = bells(p, a); return a->i ? step01(0.040f, 0.014f, e) * (1.0f - snapped(p)) : 0.0f; }
static inline float steps_(v3 p, const on_mite& a) {
	const float ca = std::cos(a.ang), sa = std::sin(a.ang), y = p.y + 0.030f * gn(V(ca * 5.0f + a.i, p.y * 1.6f, sa * 5.0f), 971) + 0.008f * gn(V(ca * 16.0f + a.i, p.y * 6.0f, sa * 16.0f), 972);
	return (0.80f * gn(V(ca * 2.2f, y * 21.0f, sa * 2.2f + a.i), 973) + 0.50f * gn(V(ca * 3.6f, y * 54.0f, sa * 3.6f + a.i), 975)) * step01(-0.22f, 0.22f, gn(V(ca * 3.0f, p.y * 1.7f, sa * 3.0f + a.i), 974));
}
static float skin(v3 p) {
	const float d0 = body(p);
	if (d0 > 0.05f || d0 < -0.05f) return d0;
	on_mite a; const float k = on_flow(p, &a);
	if (k < 0.01f) { const float h = 0.55f * hush(p); return h > 0.0f ? mix(skin_grown(p), d0, h) : skin_grown(p); }
	v3 m = G.up(p, 0.045f), q = turned(p, m);
	const float ca = std::cos(a.ang), sa = std::sin(a.ang), d = d0 - 0.45f * FINE().high(q, m, 0) - 0.0055f * steps_(p, a) - 0.0085f * gn(V(ca * 13.0f, p.y * 0.9f, sa * 13.0f + a.i), 976) - 0.0035f * gn(V(ca * 33.0f, p.y * 2.4f, sa * 33.0f + a.i), 970);
	return k > 0.99f ? d : mix(skin_grown(p), d, k);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = paint_grown(p, n, flow, ao, cave, edge);
	on_mite a; const float k = on_flow(p, &a);
	c.alb = c.alb * mix(0.80f, 1.0f, k);                                               // 旧岩层压一档，两样石头才分得开
	if (k < 0.01f) return c;
	v3 m = G.up(p, 0.045f), q = turned(p, m);
	const float ca = std::cos(a.ang), sa = std::sin(a.ang);
	const float run = gn(V(ca * 7.0f + a.i, p.y * 0.55f, sa * 7.0f), 977) + 0.6f * gn(V(ca * 19.0f + a.i, p.y * 1.1f, sa * 19.0f), 978), big = gn(V(ca * 1.7f, p.y * 0.9f, sa * 1.7f + a.i), 979);
	const float wet = step01(0.05f, 0.75f, run + 0.7f * big + 0.35f * (0.6f - ao));                       // 还淌着水的那几绺：黑，亮
	float t = 0.37f * std::pow(FINE().tone(q, m, 0), 0.75f) * (1.0f + 0.35f * big + 0.40f * steps_(p, a)) * mix(0.42f, 1.0f, step01(0.10f, 0.75f, ao)) * (1.0f + 0.55f * edge);
	t *= mix(1.0f, 0.36f, wet) * mix(1.0f, 1.22f, step01(0.25f, 0.75f, n.y)) * mix(1.0f, 0.50f, step01(-0.15f, -0.65f, n.y));
	t *= mix(0.62f, 1.0f, step01(0.0f, 0.30f, a.t * 1.8f));                                              // 沿儿底下常年滴着水，脏
	c.alb = mix(c.alb, V(1.02f, 1.0f, 0.95f) * clampf(t, 0.02f, 0.75f), k);
	c.rough = mix(c.rough, clampf(mix(0.78f, 0.34f, wet) + 0.3f * FINE().rough(q, m, 0), 0.24f, 1.0f), k);
	c.damp = mix(c.damp, sat(0.25f + 0.75f * wet), k);
	return c;
}
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
