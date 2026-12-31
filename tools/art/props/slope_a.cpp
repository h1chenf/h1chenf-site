// 露骨坡（人身后的一面坡，十六米宽、七米高、十米深）：一面秃坡从左上一直斜到右下，面上是薄土，底下的石头一层一层立着，斜着戳出来三道脊。
// 坡是斜对着光的，淡淡亮着一大片；脊朝镜头这面全黑。人走在前头，身后正好是淡的；三道黑一道比一道矮，把眼睛往左上领。
// 三道脊不一样：头一道整块的、最高，左头一刀断下去；第二道当中塌了一截，塌下来的大块滚在坡上；第三道快给土埋平了，只剩几颗茬。
// 雨水把土冲出两道大沟，沟边上是一道一道的小沟，都顺着坡往右前头走。
// 原点在底边正中，埋 30 厘米；前脸从 z 0 起往后往上爬，到 z -9 是坡顶。左头是一道土底下露石头的陡坎，右头慢慢落到平地。
#include "core.hpp"
#define FLOOR_Y -0.30f
static const box BOX = {{-8.45f, -0.34f, -10.60f}, {8.45f, 7.90f, 1.05f}};
#include "cliff.hpp"
#include "pile.hpp"
#include "scan.hpp"

// ---------------- 坡面 ----------------
static float plain(float x, float t) {                         // 没有沟的坡面。t 是往里几米
	const float u = sat((t + 0.9f) / 9.7f), crest = 3.70f - 0.345f * x + 0.38f * gn(V(x * 0.26f, 0, 3.0f), 31) + 0.13f * gn(V(x * 0.85f, 0, 5.0f), 32);
	float y = mix(-0.16f - 0.012f * x, crest, 0.66f * u + 0.34f * u * u) + 0.16f * gn(V(x * 0.34f, 0, t * 0.40f), 33) + 0.05f * gn(V(x * 1.1f, 0, t * 1.2f), 34);
	return y - 0.42f * sqr(std::fmax(t - 8.7f, 0.0f)) - 0.55f * std::fmax(-0.25f - t, 0.0f);
}
struct trench { float x0, t0, x1, t1, deep, wide, bow; int seed; };                 // 从坡上哪儿、到坡下哪儿、多深、多宽、弯多少
static const trench W_[] = { {-2.15f, 7.4f, 1.55f, 0.3f, 0.66f, 1.05f, 0.45f, 1}, {2.70f, 6.6f, 4.75f, 0.2f, 0.42f, 0.80f, -0.35f, 2}, {-6.55f, 6.0f, -4.35f, 0.4f, 0.36f, 0.70f, 0.25f, 3} };
static float gully(float x, float t) {
	float y = 0;
	for (const trench& g : W_) {
		const float dx = g.x1 - g.x0, dt = g.t1 - g.t0, L2 = dx * dx + dt * dt, L = std::sqrt(L2), q = ((x - g.x0) * dx + (t - g.t0) * dt) / L2; if (q < -0.1f || q > 1.15f) continue;
		const float side_ = ((x - g.x0) * dt - (t - g.t0) * dx) / L + g.bow * std::sin(3.14159f * q) + 0.30f * gn(V(q * L * 0.55f, g.seed * 9.0f, 0), 35) + 0.10f * gn(V(q * L * 1.7f, g.seed * 9.0f, 1), 36);
		const float open = g.wide * mix(0.35f, 1.0f, sat(q)) * (1.0f + 0.35f * gn(V(q * L * 0.8f, g.seed * 9.0f, 2), 37)), e = std::fabs(side_) / open;
		if (e < 1) y -= g.deep * step01(-0.05f, 0.30f, q) * mix(1.0f, 0.30f, step01(0.72f, 1.08f, q)) * std::pow(1 - e, 1.25f);
	}
	return y;
}
// ---------------- 石脊 ----------------
// 底下的石层是歪着的，朝后头、朝右插进坡里；露在外头的是一层一层的断头。每道脊朝镜头、朝左的这面是断口（黑），背后顺着石层斜进土里（亮，镜头看不见）。
// 都很矮、很长，一道一道斜着顺坡往右前头下来，像瘦出来的肋条。粗细、长短、断在哪儿没有两道一样。s 顺着脊从右前头往左后头量，h 从坡面往上量，w 朝镜头是正的
struct pt { float s, h; };
struct rib { float x0, t0, x1, t1, bow, reach; int seed, n; pt p[14]; };
static const rib R_[] = {
	{0.95f, 1.15f, -4.70f, 8.50f, 0.42f, 1.0f, 1, 13, {{0.0f, -0.25f}, {0.7f, 0.34f}, {1.9f, 0.55f}, {1.95f, 0.88f}, {3.4f, 1.18f}, {3.46f, 0.52f}, {4.15f, 0.40f}, {4.2f, 1.02f}, {5.6f, 1.62f}, {7.0f, 1.46f}, {7.06f, 1.05f}, {8.2f, 0.86f}, {9.5f, 0.10f}}},
	{4.45f, 0.95f, 0.35f, 6.60f, -0.30f, 0.8f, 2, 10, {{0.1f, -0.2f}, {0.9f, 0.30f}, {2.1f, 0.44f}, {2.3f, -0.15f}, {3.3f, -0.20f}, {3.45f, 0.62f}, {4.7f, 0.98f}, {4.76f, 0.64f}, {6.1f, 0.56f}, {6.9f, -0.2f}}},
	{6.55f, 1.90f, 4.20f, 5.75f, 0.12f, 0.6f, 3, 7, {{0.0f, -0.4f}, {1.5f, -0.35f}, {1.75f, 0.24f}, {2.8f, 0.36f}, {2.86f, 0.22f}, {3.7f, 0.40f}, {4.4f, -0.2f}}},
	{-3.85f, 0.75f, -7.05f, 5.30f, 0.20f, 0.7f, 4, 9, {{0.2f, -0.2f}, {1.0f, 0.36f}, {1.9f, 0.42f}, {1.96f, 0.70f}, {3.0f, 0.86f}, {3.05f, 0.30f}, {3.7f, 0.22f}, {4.4f, 0.40f}, {5.4f, -0.1f}}},
	{1.75f, 5.95f, -0.55f, 9.10f, -0.10f, 0.7f, 5, 7, {{0.0f, -0.34f}, {0.8f, -0.06f}, {1.5f, 0.15f}, {2.1f, 0.25f}, {2.5f, 0.12f}, {3.0f, -0.02f}, {3.4f, -0.2f}}},      // 这道正好在山脊线上：两头都慢慢收进土里，露头不到一拃半。高了、断得直了，影子上像山脊立着一座小碉楼
	{5.35f, 6.70f, 4.05f, 8.60f, 0.05f, 0.5f, 6, 4, {{0.0f, -0.2f}, {0.5f, 0.24f}, {1.5f, 0.38f}, {2.2f, -0.1f}}},
};
static float rail(const rib& r, float x, float t, float& s) {                    // 离脊的正中线多远（朝镜头是正的）
	const float dx = r.x1 - r.x0, dt = r.t1 - r.t0, L = std::sqrt(dx * dx + dt * dt); s = ((x - r.x0) * dx + (t - r.t0) * dt) / L;
	return ((x - r.x0) * dt - (t - r.t0) * dx) / L * (dx < 0 ? -1.0f : 1.0f) + r.bow * (std::sin(3.14159f * sat(s / L)) - 0.5f) + 0.10f * gn(V(s * 0.55f, r.seed * 11.0f, 0), 41);
}
static const float DIP = 0.90f;                                   // 石层往后插得多陡：每往后一米低多少
static float ridge(v3 p) {
	float d = 9;
	for (const rib& r : R_) {
		float s; const float w0 = rail(r, p.x, -p.z, s), L = std::hypot(r.x1 - r.x0, r.t1 - r.t0); if (s < -1.2f || s > L + 1.2f || w0 > 1.8f || w0 < -3.4f) continue;
		const float q = s / L, h = p.y - plain(mix(r.x0, r.x1, q), mix(r.t0, r.t1, q));
		float H = s < r.p[0].s ? r.p[0].h : r.p[r.n - 1].h, tilt = 0;
		for (int k = 0; k + 1 < r.n; k++) if (s >= r.p[k].s && s < r.p[k + 1].s) { const float f = (s - r.p[k].s) / (r.p[k + 1].s - r.p[k].s); H = mix(r.p[k].h, r.p[k + 1].h, f); tilt = std::fmin(std::fabs(r.p[k + 1].h - r.p[k].h) / (r.p[k + 1].s - r.p[k].s), 1.0f); }
		H += 0.13f * r.reach * (notches(s + 20.0f + 0.35f * w0, 0.74f, 530 + r.seed * 7) - 0.5f) * step01(0.05f, 0.4f, H);
		const float bed = (h - DIP * w0) * 0.743f, w = w0 - r.reach * (0.20f * (notches(s + 40.0f + 0.30f * h, 1.25f, 540 + r.seed * 7) - 0.5f) + 0.17f * (notches(bed + 9.0f, 0.34f, 550 + r.seed * 7) - 0.45f));      // 断口一块进一块出，一层进一层出
		d = std::fmin(d, smax((h - H - DIP * std::fmin(w, 0.0f)) * 0.743f / std::sqrt(1 + 0.4f * tilt * tilt), (w + 0.16f * h) * 0.96f, 0.035f) * 0.92f);
	}
	return d;
}
static float drift(float x, float t) {                          // 雨水顺着断口的脚根淌，掏下去一道；背后土堆起来一点
	float y = 0;
	for (const rib& r : R_) { float s; const float w = rail(r, x, t, s), L = std::hypot(r.x1 - r.x0, r.t1 - r.t0), in = step01(-0.4f, 0.7f, s) * step01(L + 0.4f, L - 0.8f, s) * r.reach; y += in * (0.14f * bell(w + 1.15f, 0.70f) - 0.20f * bell(w - 0.34f, 0.32f)); }
	return y;
}
static float land(float x, float t) { return mix(-0.30f, plain(x, t) + gully(x, t) + drift(x, t), step01(8.30f, 6.70f, x + 0.35f * gn(V(x * 0.6f, 2, t * 0.6f), 49))); }        // 右头收到地上，不留一刀切的断口
static const plane LEFT = thru(V(-0.85f, 0.42f, 0.32f), V(-6.95f, 2.6f, -3.0f));         // 左头的陡坎往后仰着，一级一级塌，不是一刀切齐的
static float ends(v3 p) { return std::fmax(std::fmax(out(p, LEFT) + 0.55f * (notches(p.y + 0.35f * p.z + 9.0f, 1.45f, 125) - 0.4f) + 0.22f * gn(p * V(0.5f, 0.6f, 0.5f), 126), std::fabs(p.x) - 8.12f - 0.22f * notches(p.y - 0.4f * p.z, 1.1f, 135)), -10.25f - p.z); }
// 掉下来的几块：石层本来就是一片一片的，掉下来也是扁的，顺着坡躺着，埋掉一小半。都落在断口底下、豁口跟前，别处不撒
static lumpq rest(float x, float t, v3 r, float yaw, float pitch, float roll, int seed, float up = 0.35f) { return knock({V(x, land(x, t) + r.y * up, -t), r, yaw, 0.42f + pitch, -0.28f + roll, seed}); }
static const lumpq BLOCK[] = { rest(2.62f, 3.10f, V(0.58f, 0.17f, 0.36f), 0.55f, 0.10f, -0.10f, 87), rest(3.42f, 2.05f, V(0.40f, 0.14f, 0.27f), -0.35f, -0.12f, 0.16f, 89), rest(3.05f, 1.42f, V(0.17f, 0.08f, 0.14f), 1.1f, 0.1f, 0.2f, 93), rest(2.35f, 2.20f, V(0.13f, 0.07f, 0.11f), 0.2f, 0.2f, -0.2f, 95),
	rest(-1.95f, 3.85f, V(0.42f, 0.14f, 0.27f), 0.85f, 0.18f, -0.16f, 97), rest(-1.72f, 2.75f, V(0.16f, 0.08f, 0.13f), -0.7f, 0.0f, 0.1f, 99), rest(-1.28f, 2.32f, V(0.11f, 0.06f, 0.09f), 0.3f, 0.1f, 0.2f, 101), rest(-6.05f, 2.35f, V(0.30f, 0.12f, 0.22f), 0.4f, -0.1f, 0.1f, 105), rest(5.35f, 2.05f, V(0.22f, 0.09f, 0.16f), 0.9f, 0.1f, -0.1f, 107) };
static const shards S = shatter(V(0.0f, 3.0f, -4.5f), V(8.6f, 6.6f, 8.0f), norm(V(0.525f, 0.743f, -0.415f)), -52, {V(1.9f, 0.62f, 1.5f), V(0.55f, 0.24f, 0.40f), 0.045f, 3.0f, 0.12f, 0.06f}, 677, [](v3 p) { return 0.6f * step01(0.20f, 0.44f, gn(p * V(0.5f, 0.6f, 0.5f) + V(9, 0, 7), 95)); });
static float stones(v3 p) {
	float d = cracked(p, S, [](v3 q) { return ridge(q); }) + 0.05f * chips(p * V(1.0f, 0.7f, 1.0f), 0.90f, 41);
	for (const lumpq& b : BLOCK) d = std::fmin(d, lump_d(p, b) + 0.02f * chips(p, 0.26f, 43));
	return d;
}
static const earth& SOIL() { static const earth c{coat("excavated_soil_wall", 0.30f, 1.0f, 0.0f, 0.2f, 0.5f, 1.0f, 0.5f), coat("dry_riverbed_rock", 0.34f, 1.15f, 35.0f, 0.3f, 0.1f, 1.0f, 0.5f), 0.45f, 0.80f}; return c; }
static const v3 UPSLOPE = norm(V(0.30f, 1.0f, 0.42f));
static float dirt(v3 p) { return (p.y - land(p.x, -p.z)) * 0.80f; }
static float talus(v3 p) {                                     // 左头坎底下塌下来的一堆土
	const float t = -p.z, r = std::hypot(p.x + 6.75f, (t - 2.7f) * 0.46f); return (p.y - (1.42f - 0.74f * r + 0.16f * gn(p * V(0.8f, 0, 0.8f), 141) + 0.06f * gn(p * V(2.4f, 0, 2.4f), 142))) * 0.80f;
}
static float base(v3 p) {
	const v3 w = warped(p, 1.8f, 0.07f, 1);
	static const bool plainly = std::getenv("TAPER_FORM"); float s = dirt(p); if (!plainly && std::fabs(s) < 0.3f) s -= SOIL().high(p, UPSLOPE, SOIL().lod(0.06f));
	float d = smin(s, stones(w), 0.05f);
	d = smin(smax(d, ends(p), 0.06f), smax(talus(p), std::fabs(p.x) - 8.30f, 0.05f), 0.10f); return d;
}
// 哪儿是土、哪儿是石头：正的是土。左头那道陡坎上，土只有八九十厘米厚，底下全是石头
static float which(v3 p) { if (talus(p) < 0.05f) return 1; return std::fmin(stones(warped(p, 1.8f, 0.07f, 1)) - std::fmax(dirt(p), 0.0f), p.y - land(p.x, -p.z) + 0.82f + 0.30f * gn(p * V(0.7f, 0.5f, 0.7f), 47)); }
static float stony(v3 p);
#define OWN_TURN
static inline v3 turned(v3 p, v3& n) { n = into(n, 0.898f, 0.20f, 0.0f); return into(p, 0.898f, 0.20f, 0.0f); }        // 石头的纹理顺着脊的面贴
static float fresh(v3 p) { return 0; }
#define LULL_ALL
static float firm(v3 p);                                       // 石头出土的地方起伏从零慢慢长上来：一下子推满，土边上会翘起一层皮
#define LULL(p) (V(1, 1, 1) * firm(p))
#include "crag.hpp"
static const field& WHICH() { static const field f = whose(which); return f; }
static float stony(v3 p) { return step01(0.035f, -0.015f, WHICH().at(p)); }
static float firm(v3 p) { return step01(0.03f, -0.32f, WHICH().at(p)); }
static const crag& MAIN() { static const crag c("coastal_cliff_04", 0.5f, V(55.5f, 5.2f, 0), V(54.0f, 5.0f, 0), V(57.0f, 5.0f, 0), 6.0f, 62.0f, 1.10f, 0.85f, 0.20f); return c; }
extern "C" void prepare() {
	SHUT = 0.13f; EDGE = 0.55f; SLIM = 0.18f;
	hew(BOX, {0.050f, 0.0175f, 2.6f, 420, 0.0024f, 0.150f, 1.9f}, base, [](v3 p, v3 n) {
		const float patch = mix(0.10f, 1.0f, step01(0.02f, 0.34f, gn(V(p.x * 0.42f + 1.7f, 0, p.z * 0.30f), 71)));       // 雨沟只在几片地方啃得深，别处素着；坡脚不啃，不然一排齐齐的小沟像梳子
		return (n.y > -0.25f ? 1.0f : 0.0f) * mix(patch * step01(0.35f, 1.5f, p.y - 0.10f * p.x), 0.22f, stony(p)); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.1f, 20.0f, 0.2f, 0.5f, 0.8f, 0.3f); return c; }
static const float TONE = 0.80f, EARTH = 1.0f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
#define OWN_SKIN
#include "hide.hpp"
static float skin(v3 p) {
	const v3 in = V(clampf(p.x, BOX.lo.x, BOX.hi.x), clampf(p.y, BOX.lo.y, BOX.hi.y), clampf(p.z, BOX.lo.z, BOX.hi.z)); if (in.x != p.x || in.y != p.y || in.z != p.z) return len(p - in) + 0.05f;
	const float m = stony(p); if (m > 0.99f) return hide_skin(p);
	float d = G.at(p); if (std::fabs(d) > 0.10f) return d;
	const v3 n = face_of(p); d = G.soft(p) - (SOIL().high(p, n, 0) - SOIL().high(p, n, SOIL().lod(0.06f)));
	return m < 0.01f ? d : mix(d, hide_skin(p), m);
}
static Paint earth_paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c; const v3 N = face_of(p); const earth& M = SOIL();
	const float tone = M.tone(p, N, 0), e = jut(G, p, 0.05f), wide = jut(G, p, 0.16f); edge = sat(edge * 0.5f + sat(e * 1.6f)); cave = sat(std::fmax(cave, std::fmax(-e * 1.8f, -wide * 1.2f)));
	float t = 0.30f * std::pow(tone, 0.90f) * (1.0f + 0.32f * fbm(p * 0.45f, 3, 405)) * (1.0f + 0.25f * edge) * mix(1.0f, 0.42f, cave) * mix(0.45f, 1.0f, step01(0.05f, 0.70f, ao));
	const float wet = sat(0.85f * step01(0.35f, 1.7f, flow) + 0.5f * sat(-wide * 1.5f));                               // 沟里头湿，颜色深
	t *= mix(1.0f, 0.55f, wet);
	const float blind = std::fmax(sunk(p, N), sunk(p, n)); SHY = blind;
	c.alb = V(1.05f, 1.0f, 0.91f) * clampf(t * mix(1.0f, SUNK, blind), 0.015f, 0.60f) * EARTH;
	c.rough = mix(clampf(mix(0.94f, 0.58f, wet) + 0.6f * M.rough(p, N, 0), 0.30f, 1.0f), 0.96f, blind); c.damp = sat(0.14f + 0.50f * wet + 0.22f * cave) * (1.0f - blind);
	return c;
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	const float m = stony(p); if (m < 0.01f) return earth_paint(p, n, flow, ao, cave, edge); Paint a = hide_paint(p, n, flow, ao, cave, edge); if (m > 0.99f) return a;
	const float shy = SHY; Paint b = earth_paint(p, n, flow, ao, cave, edge); SHY = std::fmax(SHY, shy);
	a.alb = mix(b.alb, a.alb, m); a.rough = mix(b.rough, a.rough, m); a.damp = mix(b.damp, a.damp, m); return a;
}
#include "kernels.hpp"
#include "peek.hpp"
