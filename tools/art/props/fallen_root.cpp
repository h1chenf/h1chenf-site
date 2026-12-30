// 连根倒下的树：一场大风把它从泥里整个掀起来，根盘立着像一面墙，断根四面支棱着，中间还抱着一坨泥和石头；
// 树干往左躺下去，越远越低，几根大枝砸断了，一根撑在地上。皮还厚，朝上的一面长了苔。
#include "quick.hpp"
static const box BOX = {{-3.75f, -0.22f, -1.75f}, {3.18f, 2.75f, 1.52f}};
#include "grow.hpp"
static const v3 CN = norm(V(0.80f, 0.38f, 0.46f)), CC = V(1.98f, 1.00f, 0.20f);      // 根盘朝哪边（朝右、朝镜头、往后仰一点，逆光才扫得到）、正中在哪
static const v3 CU = norm(cross(CN, V(0, 1, 0))), CW = cross(CU, CN);                // 盘面上的横和竖
static v3 disc(float u, float w, float n) { return CC + CU * u + CW * w + CN * n; }
static float rim(float az) {                                                         // 这坨泥往那个方向有多大（az 度，90 朝上）：上头让雨冲掉了，底下最厚，边是缺的
	float a = az * 0.01745329f, c = std::cos(a), s = std::sin(a);
	return 0.80f - 0.22f * s + 0.17f * gn(V(c * 1.3f, s * 1.3f, 4.1f), 801) + 0.13f * gn(V(c * 3.4f, s * 3.4f, 7.3f), 802);
}
static float bulge(float l) { return 0.06f + 0.20f * std::sqrt(sat(1.0f - l * l)); }                          // 泥坨鼓出来多少，l = 离正中几成
static int plant(int sd) {
	int a = thread({{2.10f, 1.04f, 0.26f, 0.330f}, {1.78f, 1.00f, 0.10f, 0.285f}, {1.20f, 0.98f, -0.10f, 0.262f}, {0.40f, 0.84f, -0.26f, 0.246f}, {-0.45f, 0.78f, -0.46f, 0.228f}, {-1.30f, 0.60f, -0.60f, 0.205f}, {-2.10f, 0.52f, -0.80f, 0.180f}, {-2.75f, 0.36f, -0.90f, 0.160f}, {-3.30f, 0.33f, -1.02f, 0.140f}}, 31, {0.030f, 0.35f, true, 0.030f, 0.35f});
	// 大枝
	int b = thread({{-0.20f, 0.80f, -0.42f, 0.115f}, {-0.36f, 1.12f, -0.40f, 0.104f}, {-0.70f, 1.42f, -0.34f, 0.088f}, {-0.78f, 1.80f, -0.38f, 0.074f}, {-1.10f, 2.08f, -0.44f, 0.060f}}, 32, {0.022f, 0.45f, true});
	int c = thread({{-1.36f, 0.58f, -0.62f, 0.100f}, {-1.70f, 0.86f, -0.52f, 0.086f}, {-2.16f, 1.00f, -0.40f, 0.066f}, {-2.52f, 1.30f, -0.38f, 0.050f}, {-2.96f, 1.38f, -0.30f, 0.034f}, {-3.22f, 1.56f, -0.30f, 0.022f}}, 33, {0.022f, 0.50f});
	int e = thread({{-0.78f, 0.70f, -0.50f, 0.096f}, {-1.00f, 0.44f, -0.16f, 0.084f}, {-1.06f, 0.26f, 0.16f, 0.070f}, {-1.34f, 0.10f, 0.42f, 0.054f}, {-1.62f, 0.05f, 0.56f, 0.040f}, {-1.92f, -0.06f, 0.70f, 0.026f}}, 34, {0.020f, 0.50f});
	int f = thread({{-2.40f, 0.44f, -0.86f, 0.074f}, {-2.62f, 0.66f, -1.02f, 0.062f}, {-2.98f, 0.80f, -1.16f, 0.048f}, {-3.20f, 1.04f, -1.20f, 0.034f}}, 35, {0.018f, 0.50f, true});
	peg(a, 0.30f, 96, 0.55f, 0.20f, 0.070f, 0.056f, 36);
	fray(a, 11, 1.9f, 37); fray(b, 7, 2.2f, 38); fray(f, 4, 2.0f, 39);
	// 主根：从根颈翻出来往四面摊开，走着走着就断了
	struct rt { float az, len, r, out, wag; int seed; };
	static const rt R[] = {{104, 1.50f, 0.128f, -0.10f, 0.22f, 1}, {74, 1.26f, 0.094f, 0.14f, -0.18f, 2}, {133, 1.36f, 0.112f, -0.22f, 0.20f, 3}, {42, 1.18f, 0.104f, 0.10f, 0.18f, 4}, {163, 1.16f, 0.092f, 0.10f, -0.14f, 5}, {12, 1.02f, 0.100f, 0.06f, -0.12f, 6}, {192, 1.22f, 0.104f, 0.04f, 0.16f, 7},
		{-22, 1.06f, 0.090f, 0.14f, 0.10f, 9}, {222, 1.12f, 0.098f, 0.06f, -0.12f, 11}, {-58, 1.04f, 0.096f, 0.08f, 0.10f, 12}, {252, 1.10f, 0.108f, 0.02f, 0.08f, 13}};
	std::vector<int> roots;
	for (const rt& q : R) {
		float g = q.az * 0.01745329f; v3 d = CU * std::cos(g) + CW * std::sin(g), w = CU * -std::sin(g) + CW * std::cos(g);
		auto at = [&](float along_n, float o, float side) { v3 p = CC + CN * along_n + d * o + w * side; p.y -= 0.10f * o * o; return p; };
		v3 p[7] = {at(-0.34f, 0.10f, 0), at(-0.10f, 0.24f, 0.01f), at(0.05f, 0.46f, q.wag * 0.35f), at(0.07f + q.out * 0.5f, q.len * 0.58f, q.wag * 1.1f), at(q.out * 1.2f - 0.02f, q.len * 0.74f, q.wag * 0.6f), at(q.out * 1.9f - 0.02f, q.len * 0.88f, q.wag * 1.3f), at(q.out * 2.2f - 0.10f, q.len, q.wag * 0.9f)};
		float k[7] = {1.30f, 1.15f, 0.88f, 0.64f, 0.48f, 0.36f, 0.27f}; std::vector<pin> c2;
		for (int i = 0; i < 7; i++) c2.push_back({p[i].x, p[i].y, p[i].z, q.r * k[i]});
		roots.push_back(thread(c2, 40 + q.seed, {0.032f, 0.30f, true, 0.030f, 0.5f, 1}));
	}
	// 趴在泥面上的二等根：从正中往外爬，一会儿露出来一会儿钻进去，到边上伸出去一截
	static const float C[][5] = {{88, 0.20f, 26, 0.050f, 1}, {118, 0.16f, -30, 0.044f, 2}, {58, 0.24f, -34, 0.040f, 3}, {150, 0.20f, 28, 0.046f, 4}, {28, 0.18f, 30, 0.042f, 5}, {180, 0.24f, -26, 0.038f, 6}, {-6, 0.22f, -30, 0.046f, 7}, {208, 0.18f, 34, 0.042f, 8}, {-40, 0.20f, 24, 0.040f, 9}, {238, 0.22f, -28, 0.044f, 10}, {-74, 0.18f, 26, 0.042f, 11}, {-98, 0.30f, -22, 0.036f, 12}};
	for (auto& q : C) {
		std::vector<pin> c2; int id = (int)q[4]; float L = rim(q[0] + q[2]) + 0.10f + 0.24f * rnd1(id, 811);
		for (int i = 0; i <= 6; i++) {
			float t = i / 6.0f, l = mix(q[1], L, t), az = (q[0] + q[2] * t + 13.0f * std::sin(t * 7.0f + id * 2.0f)) * 0.01745329f;
			float up = bulge(l / rim(az * 57.29578f)) + 0.034f * std::sin(t * 9.0f + id * 1.3f) + 0.012f + 0.10f * sat((t - 0.80f) * 5.0f) * (rnd1(id, 812) - 0.35f);
			v3 p = disc(std::cos(az) * l, std::sin(az) * l, up); c2.push_back({p.x, p.y, p.z, q[3] * mix(1.0f, 0.46f, t)});
		}
		roots.push_back(thread(c2, 70 + id, {0.018f, 0.25f, true, 0.030f, 0.5f, 1, 0.8f}));
	}
	// 往底下扎的几根，断得只剩一截，朝右支着
	static const float S[][5] = {{0.12f, 0.22f, 0.26f, 0.062f, 61}, {-0.30f, 0.30f, 0.20f, 0.046f, 62}, {0.34f, -0.14f, 0.24f, 0.054f, 63}, {-0.10f, -0.30f, 0.30f, 0.066f, 64}, {0.02f, 0.56f, 0.18f, 0.040f, 65}, {-0.46f, -0.12f, 0.22f, 0.044f, 67}};
	for (auto& q : S) { v3 b0 = disc(q[0], q[1], 0.02f), b1 = disc(q[0] * 1.10f, q[1] * 1.05f, 0.18f + q[2] * 0.45f), b2 = disc(q[0] * 1.35f, q[1] * 1.30f, 0.20f + q[2]) - V(0, 0.05f, 0); roots.push_back(thread({{b0.x, b0.y, b0.z, q[3] * 1.35f}, {b1.x, b1.y, b1.z, q[3]}, {b2.x, b2.y, b2.z, q[3] * 0.66f}}, (int)q[4], {0.016f, 0.35f, true, 0.030f, 0.5f, 1})); }
	habit r; r.seed = sd; r.role = 1; r.pull = V(0.05f, -0.9f, 0); r.drag = 0.46f; r.longy = 0.62f; r.ang0 = 26; r.ang1 = 62; r.side = 0.36f; r.snap = 0.42f; r.lost = 0.05f; r.stub = 0.28f; r.kink = 0.56f; r.flat = 1.0f; r.room = 0.055f; r.wig = 0.20f; r.gap = 0.105f;
	r.in = [](v3 p) { return p.y > 0.03f && p.x < 3.05f && p.y < 2.66f && p.z < 1.25f && p.z > -1.05f ? 1.0f : 0.0f; };
	grower g(r);
	for (int t : roots) { bool right = T[t].p.back().x > 2.20f; g.dress(t, right ? 0.60f : 0.50f, 0.98f, right ? 0.55f : 0.34f, 0.26f, 0.52f, 0.0f); if (!right) g.lead(t); }      // 朝右那圈细须只留一半，省得像一团毛线
	g.run();
	habit h; h.seed = sd + 100; h.pull = V(-0.35f, 0.25f, 0); h.drag = 0.20f; h.longy = 0.95f; h.ang0 = 28; h.ang1 = 60; h.side = 0.60f; h.snap = 0.42f; h.lost = 0.20f; h.room = 0.10f;
	h.in = [](v3 p) { return p.y > 0.05f && p.y < 2.60f && p.x > -3.65f && p.z > -1.65f && p.z < 0.85f ? 1.0f : 0.0f; };
	grower q(h);
	q.dress(b, 0.35f, 0.92f, 0.36f, 0.34f, 0.58f, 0.6f); q.dress(c, 0.30f, 0.98f, 0.30f, 0.34f, 0.60f, 0.6f); q.dress(e, 0.40f, 0.95f, 0.36f, 0.34f, 0.60f, 0.7f); q.dress(f, 0.35f, 0.95f, 0.30f, 0.36f, 0.60f, 0.6f);
	q.lead(c); q.lead(e); q.run();
	return (int)T.size();
}
static const int PLANTED = plant(4);
#define EXTRA
#define MOSS(p, up) (0.95f * (up) - 0.42f - 0.5f * step01(1.2f, 1.9f, (p).x))      // 苔长在树干朝上那面，根盘上没有
#define TEXEL 0.0040f
#include "deadwood.hpp"
const hide HIDE = {0.052f, 0.25f, 0.024f, 0.016f, 0.30f, 0.7f};
static rock lodged(float az, float l, float n, float r, float sy, int seed) { float a = az * 0.01745329f; return {disc(std::cos(a) * l, std::sin(a) * l, n), r, 1.0f, sy, 1.0f, seed}; }
static const rock ROCK[] = {lodged(62, 0.50f, 0.25f, 0.105f, 1.25f, 1), lodged(-30, 0.52f, 0.22f, 0.140f, 1.30f, 2), lodged(140, 0.46f, 0.24f, 0.085f, 1.20f, 3), lodged(-78, 0.66f, 0.22f, 0.120f, 1.25f, 4), lodged(196, 0.56f, 0.22f, 0.110f, 1.15f, 6), lodged(5, 0.30f, 0.27f, 0.060f, 1.10f, 7), lodged(228, 0.30f, 0.27f, 0.070f, 1.20f, 11), lodged(-122, 0.86f, 0.12f, 0.090f, 1.30f, 12),
	{V(2.80f, 0.02f, 0.86f), 0.165f, 0.85f, 1.4f, 1.0f, 5}, {V(3.00f, 0.00f, 0.36f), 0.110f, 0.9f, 1.3f, 1.0f, 8}, {V(1.62f, 0.02f, 0.98f), 0.130f, 0.8f, 1.5f, 1.0f, 9}, {V(2.36f, 0.03f, 1.06f), 0.075f, 0.8f, 1.3f, 1.0f, 10}};
static float stones(v3 p) { float d = 9; for (const rock& q : ROCK) d = std::fmin(d, boulder(p, q)); return d; }
static float clod(v3 p) {                                          // 根中间抱着的那坨泥：一块一块的硬土，靠边让雨冲薄了，正一块块往下掉
	v3 e = p - CC; float n = dot(e, CN), u = dot(e, CU), w = dot(e, CW), l = std::sqrt(u * u + w * w);
	if (l > 1.5f || std::fabs(n) > 0.7f) return 0.3f;
	float R = rim(std::atan2(w, u) * 57.29578f), d = smax(l - R, smax(n - bulge(l / R), -n - 0.16f, 0.05f), 0.08f);
	return (crumb(p, d, 0.040f, 5.2f) + 0.040f * gn(p * 3.6f, 804)) * 0.72f;
}
static float extra(v3 p, float d, spot* h, bool) {
	if (p.x < 1.1f) return d;
	float m = clod(p); if (m < d) h->mat = 1;
	d = smin(d, m, 0.030f);
	float s = stones(p); if (s < d) h->mat = 2;
	return smin(d, s, 0.010f);
}
// 皮差不多都在，只有砸在地上蹭过的、折断的地方露着木头；根上只有薄薄一层
static float cover(v3 q, const spot& h) {
	if (h.t < 0 || T[h.t].role == 3) return -1.0f;
	if (T[h.t].role == 1) return 0.30f + 0.8f * gn(q * V(4.0f, 4.0f, 4.0f), 721);
	float bald = 0.95f * bell(q.x - 0.25f, 0.62f) * step01(-0.25f, 0.2f, q.z + 0.30f) + 0.9f * bell(q.x + 1.95f, 0.45f);
	return 0.62f - bald + 0.75f * gn(q * V(2.2f, 3.0f, 3.0f), 721) + 0.25f * gn(q * 8.0f, 722) - (h.r < 0.05f ? 0.75f : 0.0f) - 1.2f * step01(0.35f, 0.05f, h.end);
}
static const bool HASHED = (SOIL = {{2.05f, 0.30f, 0.85f, 0.70f, 0.30f}, {2.70f, 0.55f, 0.50f, 0.55f, 0.16f}, {1.35f, 0.10f, 0.60f, 0.50f, 0.12f}, {-2.6f, -0.85f, 1.1f, 0.42f, 0.10f}}, hash_all(BOX), true);
