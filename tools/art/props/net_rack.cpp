// 搭着的渔网：两根带杈的树枝，一高一矮，插在地里拿石头挤住，中间没有横梁；一根粗绳从高杈搭到矮杈，网绑在绳上垂下来，堆了一地。
// 右半边破了个大洞，断掉的线头耷拉着，没人补。上沿几只刀削的木浮子，下沿一溜拿绳勒着的石坠子。
// 网真的落过一遍（drape.hpp），落定以后顺着布上的斜线把网绳一根一根拎出来。绳比真网粗：远看还得看得见。
#include "core.hpp"
static const box BOX{V(-1.06f, -0.03f, -0.44f), V(1.12f, 1.44f, 0.80f)};
static const float CELL = 0.0060f, LOW = 0.20f;
#include "goods.hpp"
#include "rods.hpp"
#include "tangle.hpp"
#include "thin.hpp"

static const limb PA[] = {grow({V(-0.80f, -0.10f, 0.01f), V(-0.806f, 0.30f, 0.0f), V(-0.788f, 0.70f, -0.01f), V(-0.812f, 1.04f, 0.0f), V(-0.872f, 1.19f, -0.01f), V(-0.868f, 1.29f, -0.02f), V(-0.906f, 1.39f, -0.03f)}, {0.034f, 0.031f, 0.028f, 0.027f, 0.020f, 0.017f, 0.012f}, 1, 0.85f), grow({V(-0.812f, 1.03f, 0.0f), V(-0.768f, 1.13f, 0.014f), V(-0.748f, 1.195f, 0.022f)}, {0.024f, 0.021f, 0.018f}, 2, 0.85f)};
static const limb PB[] = {grow({V(0.815f, -0.10f, -0.06f), V(0.778f, 0.25f, -0.05f), V(0.790f, 0.55f, -0.05f), V(0.766f, 0.79f, -0.045f), V(0.838f, 0.92f, -0.05f), V(0.862f, 1.05f, -0.055f)}, {0.031f, 0.028f, 0.025f, 0.024f, 0.017f, 0.011f}, 3, 0.80f), grow({V(0.766f, 0.78f, -0.045f), V(0.716f, 0.89f, -0.036f), V(0.694f, 0.975f, -0.030f)}, {0.020f, 0.016f, 0.011f}, 4, 0.80f)};
static v3 span(float t) { return mix(V(-0.806f, 1.118f, 0.002f), V(0.768f, 0.866f, -0.045f), t) + V(0, -0.185f * 4.0f * t * (1.0f - t) + 0.02f * std::sin(6.28f * t), 0.030f * std::sin(3.14f * t)); }      // 粗绳在两个杈当中怎么坠
static const strand HEAD = lay({V(-0.846f, 0.985f, 0.030f), V(-0.850f, 1.070f, 0.030f), span(0.0f), span(0.09f), span(0.18f), span(0.30f), span(0.42f), span(0.54f), span(0.66f), span(0.78f), span(0.90f), span(1.0f), V(0.826f, 0.822f, -0.012f), V(0.848f, 0.66f, 0.004f), V(0.842f, 0.45f, 0.012f), V(0.852f, 0.22f, 0.020f), V(0.872f, 0.060f, 0.052f), V(0.918f, 0.017f, 0.104f), V(0.985f, 0.014f, 0.130f), V(1.035f, 0.014f, 0.085f)}, 0.0098f, 11, 0.95f, 0.9f);
static strand wound(v3 c, float R, float y0, float y1, float turns, float from, float r, int id) { std::vector<v3> k; int n = (int)(turns * 10); for (int i = 0; i <= n; i++) { float u = i / (float)n, a = from + u * turns * 6.2831853f; k.push_back(c + V(std::cos(a) * R, mix(y0, y1, u) + 0.003f * std::sin(a * 2.3f), std::sin(a) * R)); } return lay(k, r, id, 0.95f, 0.0f, false, 2); }
static const strand TIE = wound(V(-0.809f, 0, 0.0f), 0.0375f, 0.930f, 0.986f, 3.1f, 0.6f, 0.0094f, 12);

// ---- 网 ----
static const float S_ = 0.0125f; static const int NX = 193, NY = 109, GAP = 8;          // 2.4 × 1.35 米；每八格一道网绳，菱形一边七厘米
// 网的上沿一扣一扣绑在粗绳上，扣得不匀：左头挤成一堆，当中松，右头掉了两个扣，网就塌下去一块
static const int KNOTS[] = {0, 8, 16, 32, 40, 48, 64, 72, 88, 104, 112, 128, 160, 168, 184, 192}; static const float KT[] = {0.035f, 0.062f, 0.095f, 0.150f, 0.185f, 0.235f, 0.330f, 0.365f, 0.455f, 0.545f, 0.580f, 0.665f, 0.845f, 0.880f, 0.945f, 0.968f};
static const int NK = sizeof KNOTS / sizeof KNOTS[0];
static float along_(float i) { int k = 0; while (k + 2 < NK && KNOTS[k + 1] < i) k++; return mix(KT[k], KT[k + 1], sat((i - KNOTS[k]) / (float)(KNOTS[k + 1] - KNOTS[k]))); }
static bool torn(int i, int j) { float a = (i - 126) * S_, b = (j - 46) * S_, n = 0.55f * gn(V(i * 0.10f, j * 0.10f, 0.5f), 731); return std::sqrt(sqr(a / 0.27f) + sqr(b / 0.27f)) < 1.0f + n; }
static void hang() {
	sheet s; s.nx = NX; s.ny = NY; s.s = S_; int n = NX * NY; s.x.resize(n); s.w.assign(n, 1.0f); s.hole.assign(n, 0); s.fat.assign(n, 1.0f); s.stiff = 0.9f; s.thick = 0.0105f; s.rub = 0.6f; s.damp = 0.992f; s.floor_y = 0.006f;
	for (int j = 0; j < NY; j++) for (int i = 0; i < NX; i++) {
		float t = along_((float)i), v = j * S_; v3 a = span(t) + V(0, -0.030f, 0); int k = 0; while (k + 2 < NK && KNOTS[k + 1] <= i) k++;
		float n0 = (float)KNOTS[k], n1 = (float)KNOTS[k + 1], cloth_ = (n1 - n0) * S_, run = len(span(KT[k + 1]) - span(KT[k])), ratio = std::fmax(cloth_ / run, 1.02f), f = 0.45f * run * 0.6366f * std::sqrt(ratio - 1.0f) * std::sin(3.14159265f * (i - n0) / (n1 - n0)) * (k & 1 ? -1.0f : 1.0f) * 1.35f, y = a.y - v, more = std::fmax(0.014f - y, 0.0f);      // 多出来的布先鼓成一前一后的褶
		s.x[s.id(i, j)] = V(a.x + 0.02f * gn(V(i * 0.05f, j * 0.05f, 0.5f), 733), std::fmax(y, 0.014f + 0.05f * more), a.z + f + 0.90f * more); bool tied = false; for (int m : KNOTS) tied |= m == i; if (j == 0 && tied) s.w[s.id(i, j)] = 0; if (torn(i, j)) s.hole[s.id(i, j)] = 1;
	}
	s.q = s.x;
	s.fall(1900, [](v3 p) { float d = 9.0f; for (const limb& b : PA) d = std::fmin(d, branch(p, b, 0).d); for (const limb& b : PB) d = std::fmin(d, branch(p, b, 0).d); return d; }, [&](int) {});
	CLOTH_ = woven(); for (int j = 0; j < NY; j++) for (int i = 0; i < NX; i++) { int m = s.id(i, j); if (!s.hole[m]) CLOTH_.T.push_back({s.x[m], s.x[m], s.x[m], (float)i, (float)j, 0, 0, 0, 0}); }      // 只存每个点落在哪儿
}
struct netting { tangle t, tie; std::vector<v3> x; std::vector<uint8_t> ok; v3 at(int i, int j) const { return x[j * NX + i]; } };
static netting lace() {
	netting N; N.x.assign(NX * NY, V(0, 0, 0)); N.ok.assign(NX * NY, 0); for (const auto& t : CLOTH_.T) { int m = (int)t.va * NX + (int)t.ua; N.x[m] = t.a; N.ok[m] = 1; }
	int id = 100;
	auto line = [&](int i, int j, int di, int dj, float r, int from) {                    // 从 (i,j) 起一步一步走到头，碰到破洞就断，断头耷拉一截。from：1 = 这一家带着结，2 = 光绳，0 = 边
		std::vector<v3> k; std::vector<uint8_t> kn; auto stop = [&](bool cutoff) {
			if (k.size() > 2) {
				std::vector<v3> s = k; for (size_t a = 1; a + 1 < k.size(); a++) s[a] = k[a] * 0.5f + (k[a - 1] + k[a + 1]) * 0.25f;
				if (cutoff) { v3 e = s.back(), d = norm(s.back() - s[s.size() - 2]); int m = 1 + (int)(4.9f * rnd1(id, 735)); for (int a = 0; a < m; a++) { d = norm(d * 0.55f + V(0.35f * (rnd1(id * 5 + a, 736) - 0.5f), -0.75f, 0.35f * (rnd1(id * 5 + a, 737) - 0.4f))); e = e + d * 0.017f; e.y = std::fmax(e.y, 0.008f); s.push_back(e); } }
				strand w; w.r = r; w.id = id; w.q = s; w.finish(); N.t.add(w);
				// 出网格用的管子：带结的那家在结上鼓一下，当中收细，结就不用另建
				wisp g; g.sides = from == 0 ? 4 : 3; std::vector<uint8_t> must(s.size(), 0); if (from == 1) for (size_t a = 0; a < kn.size(); a++) must[a] = kn[a] != 0; for (int a : few(s, from == 1 ? 0.0045f : 0.0030f, from == 1 ? &must : nullptr)) { g.p.push_back(s[a]); bool knot = a < (int)kn.size() && kn[a] == 2; g.r.push_back(from == 1 ? (knot ? 0.0078f : 0.0046f) : r * 1.04f); } THIN.push_back(g);
			}
			id++; k.clear(); kn.clear();
		};
		for (; i >= 0 && j >= 0 && i < NX && j < NY; i += di, j += dj) { if (N.ok[j * NX + i]) { k.push_back(N.at(i, j)); int m = i % (GAP / 2); kn.push_back(m == 0 ? 2 : m == GAP / 4 ? 1 : 0); } else if (!k.empty()) stop(true); }
		stop(false);
	};
	const float r = 0.0045f;
	for (int c = -((NY - 1) / GAP) * GAP; c < NX; c += GAP) { if (c >= 0) line(c, 0, 1, 1, r, 1); else line(0, -c, 1, 1, r, 1); }                                                        // 往右下的一家
	for (int c = 0; c < NX + NY; c += GAP) { if (c < NX) line(c, 0, -1, 1, r, 2); else line(NX - 1, c - NX + 1, -1, 1, r, 2); }                    // 往左下的一家
	line(0, NY - 1, 1, 0, 0.0062f, 0); line(0, 0, 1, 0, 0.0054f, 0); line(0, 0, 0, 1, 0.0052f, 0); line(NX - 1, 0, 0, 1, 0.0052f, 0);                               // 四边
	for (int j = 0; j < NY; j += GAP / 2) for (int i = 0; i < NX; i += GAP / 2) if (((i + j) / (GAP / 2)) % 2 == 0 && N.ok[j * NX + i]) { v3 p = N.at(i, j); N.t.b.push_back({p + V(0.0016f, 0.0010f, 0), p - V(0.0016f, 0.0010f, 0), 0.0072f, 0.3f, id++}); }      // 结
	for (int k = 0; k < NK; k++) { int i = KNOTS[k]; float t0 = KT[k]; v3 p = N.at(i, 0), q = span(t0); strand w; w.r = 0.0048f; w.id = id++; v3 a = norm(span(t0 + 0.01f) - span(t0 - 0.01f)), up = norm(V(0, 1, 0) - a * a.y), z = cross(a, up); for (int m = 0; m <= 18; m++) { float g = m / 18.0f * 6.2831853f * 1.5f; w.q.push_back(q + up * (std::cos(g) * 0.0142f) + z * (std::sin(g) * 0.0142f) + a * (0.008f * (m / 18.0f - 0.5f))); } w.q.push_back(mix(w.q.back(), p, 0.6f)); w.q.push_back(p); w.finish(); N.tie.add(w); }      // 绑在粗绳上的小扣
	N.t.index(); N.tie.index(); return N;
}
static const netting& NET() { static const netting N = lace(); return N; }

// 木浮子：拿刀削的两头尖的木块，绳从当中穿过去。一只裂掉了半边
struct buoy { float t, L, R, spin; int id; };
static const buoy BU[] = {{0.135f, 0.060f, 0.0310f, 0.3f, 31}, {0.315f, 0.066f, 0.0285f, 1.2f, 32}, {0.470f, 0.055f, 0.0330f, 2.0f, 33}, {0.690f, 0.064f, 0.0300f, 0.9f, 34}, {0.880f, 0.057f, 0.0315f, 2.7f, 35}};
static hit floater(v3 p, const buoy& b) {
	hit h; h.id = b.id; h.tone = 1.05f; h.W = 0.5f; h.L = b.L; h.deep = 0.7f; v3 c = span(b.t), a = norm(span(b.t + 0.01f) - span(b.t - 0.01f)), e = p - c; float far = len(e); if (far > 0.12f) { h.d = far - 0.075f; return h; }
	v3 u = norm(V(0, 1, 0) - a * a.y), w = cross(a, u); float cs = std::cos(b.spin), sn = std::sin(b.spin), x = dot(e, a), y = dot(e, u) * cs + dot(e, w) * sn, z = -dot(e, u) * sn + dot(e, w) * cs; h.t = x; h.a = y; h.b = z;
	float R = b.R * (1.0f - 0.50f * std::pow(std::fabs(x) / b.L, 2.2f)), d = -9.0f; for (int i = 0; i < 7; i++) { float g = i * 0.8976f + 0.5f * (rnd1(b.id * 9 + i, 741) - 0.5f); d = std::fmax(d, y * std::cos(g) + z * std::sin(g) * 1.25f - R * (0.93f + 0.12f * rnd1(b.id * 9 + i, 742)) - 0.05f * (rnd1(b.id * 9 + i, 743) - 0.5f) * x); }
	d = smax(d, std::fabs(x) - b.L + 0.004f * gn(V(y * 60.0f, z * 60.0f, b.id), 744), 0.003f); if (b.id == 34) d = smax(d, y - 0.004f - 0.006f * gn(V(x * 50.0f, z * 70.0f, 0.5f), 745), 0.0015f);      // 裂掉的那只
	h.d = smax(d, 0.0105f - std::sqrt(y * y + z * z), 0.002f) * 0.88f; return h;
}
static hit cobble(v3 p, v3 c, v3 r, float yaw, float roll, int id, float tone = 0.8f) {      // 一块圆石头，磕平了几面
	hit h; h.mat = STONE; h.id = id; h.tone = tone; v3 e = p - c; float far = len(e) - std::fmax(r.x, std::fmax(r.y, r.z)); if (far > 0.05f) { h.d = far - 0.015f; return h; }
	v3 q = into(e, yaw, 0.0f, roll); float m = std::fmin(r.x, std::fmin(r.y, r.z)); h.d = (len(V(q.x / r.x, q.y / r.y, q.z / r.z)) - 1.0f) * m * 0.9f; for (int i = 0; i < 5; i++) { v3 n = norm(V(rnd1(id * 7 + i, 751) - 0.5f, rnd1(id * 7 + i, 752) - 0.35f, rnd1(id * 7 + i, 753) - 0.5f)); h.d = smax(h.d, dot(q, n) - 0.86f * len(V(n.x * r.x, n.y * r.y, n.z * r.z)), 0.10f * m); }
	h.t = q.x; h.a = q.y; h.b = q.z; h.d += 0.05f * m * gn(q * (2.2f / m), 754); return h;
}
struct rock { v3 c, r; float yaw, roll; int id; };
static const rock FEET[] = {{V(-0.735f, 0.026f, 0.050f), V(0.070f, 0.052f, 0.056f), 0.4f, 0.2f, 61}, {V(-0.862f, 0.022f, 0.040f), V(0.056f, 0.046f, 0.062f), 1.2f, -0.2f, 62}, {V(-0.795f, 0.018f, -0.075f), V(0.074f, 0.044f, 0.050f), 0.2f, 0.1f, 63}, {V(0.752f, 0.024f, -0.015f), V(0.058f, 0.050f, 0.052f), 0.9f, -0.1f, 64}, {V(0.880f, 0.022f, -0.075f), V(0.062f, 0.044f, 0.054f), 0.1f, 0.25f, 65}, {V(0.800f, 0.018f, -0.140f), V(0.066f, 0.040f, 0.046f), 0.7f, 0.0f, 66}};
static const int SINK[] = {5, 31, 58, 84, 108, 139, 163, 188};
static void build(v3 p, hit& h) {
	for (const limb& b : PA) put(h, branch(p, b)); for (const limb& b : PB) put(h, branch(p, b));
	put(h, rope(p, HEAD)); put(h, rope(p, TIE)); for (const buoy& b : BU) put(h, floater(p, b));
	const netting& N = NET(); put(h, N.tie.at(p)); if (!NO_THIN) put(h, N.t.at(p));
	for (int k = 0; k < 8; k++) if (N.ok[(NY - 1) * NX + SINK[k]]) {
		v3 c = N.at(SINK[k], NY - 1) + V(0.004f, 0.0f, 0.022f); c.y = std::fmax(c.y - 0.006f, 0.013f); v3 r = V(0.034f + 0.010f * rnd1(k, 761), 0.021f, 0.023f + 0.006f * rnd1(k, 762)); hit s = cobble(p, c, r, 1.4f * (rnd1(k, 763) - 0.5f), 0.2f * (rnd1(k, 764) - 0.5f), 70 + k, 0.62f);
		v3 q = into(p - c, 1.4f * (rnd1(k, 763) - 0.5f), 0.0f, 0.0f); if (s.d < 0.03f) { s.d = smax(s.d, 0.0042f - std::fabs(q.x) + 0.0f, 0.004f) * 1.0f; float ring = std::sqrt(sqr(q.x) + sqr(std::sqrt(sqr(q.y / r.y) + sqr(q.z / r.z)) * r.y - r.y + 0.0015f)) - 0.0050f; hit t; t.mat = ROPE; t.id = 90 + k; t.W = 0.005f; t.t = std::atan2(q.z, q.y) * 0.025f; t.a = std::atan2(q.x, 0.004f); t.d = ring * 0.8f; put(h, t); }
		put(h, s);
	}
	if (p.y < 0.16f) {
		for (const rock& r : FEET) put(h, cobble(p, r.c, r.r, r.yaw, r.roll, r.id));
		for (v3 c : {V(-0.80f, 0, 0.0f), V(0.808f, 0, -0.062f)}) { float o = std::sqrt(sqr(p.x - c.x) + sqr(p.z - c.z)) - 0.095f; if (o < 0.13f) put(h, silt(p, std::fmax(o, -0.03f), 0.026f, 0.080f, 95)); }
	}
}
extern "C" void prepare() { hang(); cast(1.6f, false); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return step01(0.14f, 0.02f, p.y + 0.04f * gn(p * V(6, 3, 6), 818)); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat == ROPE && q.id >= 100) { float dirt = step01(-0.1f, 0.4f, gn(p * 7.0f, 821)); c.alb = c.alb * mix(1.05f, 0.62f, dirt) * mix(1.0f, 0.62f, step01(0.30f, 0.03f, p.y)); return; }      // 下半截泡过水，黑
	if (q.mat == WOOD && q.id <= 4) { float bark = step01(-0.10f, 0.12f, gn(V(p.x * 11.0f, p.y * 5.0f, p.z * 11.0f), 822) + 0.25f * gn(p * 40.0f, 823)); c.alb = c.alb * mix(1.0f, 0.42f, bark); c.rough = mix(c.rough, 0.92f, bark); }      // 树皮掉了一半
}
#include "goods_end.hpp"
