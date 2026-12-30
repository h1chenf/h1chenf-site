// 寨门口的老枯树。讲一件事：两股树干一人多高的地方分开，到四米高又长回一处，当中漏着一道天；两边一样粗，外头看还是一整根老干。
// 整棵往左歪九度，树冠全在左边，一根长枝低低地伸到门头上去。右边那股接着往上是一根大枝，六米高的地方折断了，茬还在，右边的天整个让出来。
// 为什么歪也看得见：右边的根连着一块土从地里拔起来了，底下是空的，黑着一道口子；有的根扯断了，有的还绷着。
// 摆法：第一章 18 号位，树脚在（0，0，0）；最高 9.4 米，右边不过 2.7 米，左边伸到 5.2 米，前头不过 1 米。口子最宽 0.45 米、从 1.95 米到 4.1 米高，后头要是亮的天或雾，别拿东西挡着。
#include "quick.hpp"
static const box BOX = {{-5.45f, -0.26f, -1.15f}, {2.75f, 9.60f, 1.10f}};
#include "grow.hpp"
static float axis(float y) { return 0.10f - 0.162f * y; }           // 往左歪九度
static int plant(int sd) {
	bend o{0.020f, 0.30f, false, 0.030f, 0.45f}, l{0.030f, 0.42f, false, 0.030f, 0.45f}, t = l; t.torn = true;
	auto put = [](std::vector<pin>& c, float y, float off, float z, float r) { c.push_back({axis(y) + off, y, z, r}); };
	// 芯子：底下一截、顶上一截，把两股填成一整根；到了口子那儿收掉，留一道沟
	{ std::vector<pin> c; put(c, -0.26f, 0.0f, 0.0f, 0.62f); put(c, 0.25f, 0.0f, 0.0f, 0.56f); put(c, 0.75f, 0.01f, 0.0f, 0.48f); put(c, 1.20f, 0.02f, 0.0f, 0.37f); put(c, 1.50f, 0.02f, 0.0f, 0.22f); thread(c, 700, o); }
	{ std::vector<pin> c; put(c, 4.36f, 0.01f, 0.0f, 0.13f); put(c, 4.62f, 0.01f, 0.0f, 0.30f); put(c, 5.00f, 0.00f, 0.0f, 0.37f); put(c, 5.30f, -0.03f, 0.0f, 0.27f); put(c, 5.46f, -0.05f, 0.0f, 0.12f); thread(c, 699, o); }
	std::vector<pin> A, B;
	put(A, 0.55f, -0.19f, 0.02f, 0.430f); put(A, 1.10f, -0.235f, 0.02f, 0.370f); put(A, 1.50f, -0.262f, 0.01f, 0.330f); put(A, 1.86f, -0.303f, 0.00f, 0.277f); put(A, 2.22f, -0.343f, -0.01f, 0.234f); put(A, 2.60f, -0.392f, -0.02f, 0.198f); put(A, 3.00f, -0.428f, -0.03f, 0.184f); put(A, 3.32f, -0.424f, -0.03f, 0.182f); put(A, 3.62f, -0.390f, -0.02f, 0.200f); put(A, 3.90f, -0.346f, -0.01f, 0.230f); put(A, 4.22f, -0.284f, 0.00f, 0.280f); put(A, 4.62f, -0.232f, 0.00f, 0.306f);
	A.push_back({-0.95f, 5.04f, 0.00f, 0.292f}); A.push_back({-1.12f, 5.44f, 0.00f, 0.258f}); A.push_back({-1.42f, 5.92f, 0.02f, 0.220f}); A.push_back({-1.84f, 6.38f, 0.04f, 0.186f}); A.push_back({-2.06f, 6.98f, 0.06f, 0.150f}); A.push_back({-2.52f, 7.46f, 0.08f, 0.114f}); A.push_back({-2.72f, 8.04f, 0.08f, 0.078f}); A.push_back({-3.10f, 8.44f, 0.08f, 0.046f}); A.push_back({-3.24f, 8.78f, 0.08f, 0.024f});
	put(B, 0.55f, 0.19f, 0.02f, 0.410f); put(B, 1.10f, 0.235f, 0.04f, 0.352f); put(B, 1.50f, 0.265f, 0.05f, 0.316f); put(B, 1.86f, 0.308f, 0.05f, 0.272f); put(B, 2.22f, 0.352f, 0.05f, 0.230f); put(B, 2.60f, 0.404f, 0.05f, 0.194f); put(B, 3.00f, 0.434f, 0.05f, 0.180f); put(B, 3.32f, 0.424f, 0.05f, 0.180f); put(B, 3.62f, 0.390f, 0.04f, 0.200f); put(B, 3.90f, 0.346f, 0.03f, 0.232f); put(B, 4.22f, 0.290f, 0.03f, 0.276f); put(B, 4.62f, 0.248f, 0.03f, 0.290f);
	B.push_back({-0.46f, 5.02f, 0.04f, 0.276f}); B.push_back({-0.28f, 5.40f, 0.05f, 0.256f}); B.push_back({0.03f, 5.74f, 0.06f, 0.236f}); B.push_back({0.30f, 6.12f, 0.06f, 0.216f});
	int a = thread(A, 701, l); int b = thread(B, 702, t); T[b].tear = 1.35f; fray(b, 9, 2.8f, 706);
	// 第二根主枝，陡一些，也往左
	int c2 = thread({{-1.18f, 5.50f, -0.02f, 0.170f}, {-1.36f, 6.08f, -0.08f, 0.140f}, {-1.34f, 6.68f, -0.12f, 0.118f}, {-1.66f, 7.26f, -0.14f, 0.092f}, {-1.70f, 7.88f, -0.14f, 0.066f}, {-2.04f, 8.38f, -0.14f, 0.044f}, {-2.10f, 8.88f, -0.14f, 0.025f}}, 703, l);
	// 左边压得低的长枝，伸到门头上去
	int d = thread({{-0.94f, 4.50f, 0.04f, 0.215f}, {-1.52f, 4.98f, 0.10f, 0.180f}, {-2.16f, 5.12f, 0.14f, 0.154f}, {-2.74f, 5.62f, 0.16f, 0.126f}, {-3.42f, 5.74f, 0.16f, 0.099f}, {-3.92f, 6.24f, 0.16f, 0.071f}, {-4.50f, 6.36f, 0.14f, 0.045f}, {-4.90f, 6.74f, 0.12f, 0.024f}}, 704, l);
	int f = thread({{-1.82f, 6.36f, 0.00f, 0.126f}, {-2.42f, 6.62f, -0.06f, 0.100f}, {-2.90f, 7.12f, -0.10f, 0.074f}, {-3.50f, 7.30f, -0.12f, 0.048f}, {-3.88f, 7.72f, -0.12f, 0.027f}}, 707, l);
	peg(d, 0.30f, -84, 0.30f, 0.17f, 0.050f, 0.040f, 711); 
	bend r{0.034f, 0.34f, false, 0.030f, 0.5f, 1, 1.15f}, x = r; x.torn = true;
	// 左边的根：树往这边压，压得又短又陡
	thread({{-0.22f, 0.66f, 0.06f, 0.250f}, {-0.60f, 0.28f, 0.14f, 0.190f}, {-0.96f, 0.10f, 0.22f, 0.140f}, {-1.30f, -0.16f, 0.26f, 0.095f}}, 721, r);
	thread({{-0.10f, 0.48f, 0.18f, 0.230f}, {-0.34f, 0.14f, 0.52f, 0.155f}, {-0.56f, -0.16f, 0.80f, 0.095f}}, 723, r); thread({{-0.10f, 0.42f, -0.14f, 0.230f}, {-0.40f, 0.14f, -0.50f, 0.160f}, {-0.64f, -0.16f, -0.86f, 0.100f}}, 725, r);
	thread({{0.18f, 0.44f, 0.22f, 0.200f}, {0.28f, 0.10f, 0.56f, 0.130f}, {0.46f, -0.16f, 0.82f, 0.085f}}, 724, r);
	// 右边的根：树一歪，从地里拔起来了。最粗的一条离了地、绷得紧紧的，老远才扎回土里，底下透着亮；前头一条细的矮一些，也绷着；后头一条扯断了，头弹起来
	int r1 = thread({{0.34f, 0.98f, 0.02f, 0.250f}, {0.80f, 0.74f, 0.04f, 0.195f}, {1.24f, 0.68f, 0.00f, 0.158f}, {1.70f, 0.56f, 0.06f, 0.132f}, {2.08f, 0.32f, 0.04f, 0.112f}, {2.34f, 0.02f, 0.08f, 0.100f}, {2.48f, -0.24f, 0.08f, 0.092f}}, 731, r);
	int r2 = thread({{0.32f, 0.62f, 0.28f, 0.200f}, {0.74f, 0.42f, 0.52f, 0.145f}, {1.10f, 0.37f, 0.62f, 0.108f}, {1.44f, 0.22f, 0.70f, 0.084f}, {1.70f, -0.02f, 0.70f, 0.070f}, {1.82f, -0.22f, 0.72f, 0.062f}}, 732, r);
	int r3 = thread({{0.32f, 0.84f, -0.18f, 0.200f}, {0.78f, 0.66f, -0.40f, 0.140f}, {1.18f, 0.72f, -0.48f, 0.108f}, {1.50f, 0.90f, -0.46f, 0.084f}, {1.70f, 1.14f, -0.48f, 0.070f}}, 733, x); T[r3].tear = 1.5f; fray(r3, 4, 2.4f, 743);
	// 口子里头的：几条扯断了吊着，一条还斜着扎在地里
	int r4 = thread({{0.60f, 0.40f, 0.30f, 0.080f}, {0.90f, 0.26f, 0.36f, 0.062f}, {1.12f, 0.10f, 0.34f, 0.050f}, {1.34f, -0.16f, 0.36f, 0.044f}}, 734, r);
	int r5 = thread({{1.02f, 0.62f, 0.12f, 0.060f}, {1.20f, 0.42f, 0.20f, 0.048f}, {1.16f, 0.22f, 0.24f, 0.038f}}, 735, x); fray(r5, 3, 2.2f, 745);
	int r6 = thread({{1.48f, 0.60f, 0.04f, 0.052f}, {1.62f, 0.40f, 0.10f, 0.042f}, {1.55f, 0.24f, 0.12f, 0.033f}}, 736, x); fray(r6, 3, 2.2f, 746);
	const float hx[][3] = {{0.78f, 0.44f, 0.14f}, {0.92f, 0.50f, 0.22f}, {1.04f, 0.40f, 0.18f}, {1.12f, 0.24f, 0.26f}, {1.20f, 0.02f, 0.30f}, {1.16f, -0.22f, 0.24f}};
	for (int i = 0; i < 6; ++i) { const float X = hx[i][0], Z = hx[i][1], L = hx[i][2], y = 0.46f, s = 0.12f * (rnd(mixh(910 + i)) - 0.3f); thread({{X, y, Z, 0.0100f}, {X + 0.5f * s, y - 0.10f - 0.4f * L, Z + 0.02f, 0.0090f}, {X + s, y - 0.10f - L, Z + 0.03f, 0.0068f}}, 950 + i, {0.016f, 0.12f, false, 0.0f, 0.5f, 1, 1.0f}); }
	habit h; h.seed = sd; h.pull = V(-0.42f, 0.46f, 0); h.drag = 0.32f; h.longy = 1.10f; h.ang0 = 24; h.ang1 = 52; h.side = 0.56f; h.snap = 0.38f; h.lost = 0.24f; h.stub = 0.22f; h.room = 0.165f; h.gap = 0.165f; h.kink = 0.36f; h.tip = 0.0075f;
	h.in = [](v3 p) { return p.y > 4.9f && p.y < 9.24f && p.x > -5.18f && p.x < -0.95f - 0.12f * (p.y - 5.0f) && std::fabs(p.z) < 0.80f ? 1.0f : 0.0f; };
	grower g(h); g.dress(a, 0.62f, 0.98f, 0.32f, 0.30f, 0.52f, 0.5f); g.dress(d, 0.30f, 0.98f, 0.30f, 0.34f, 0.58f, 0.5f); g.dress(f, 0.26f, 0.98f, 0.28f, 0.38f, 0.62f, 0.5f); g.dress(c2, 0.34f, 0.98f, 0.32f, 0.34f, 0.58f, 0.5f);
	g.lead(a); g.lead(c2); g.lead(d); g.lead(f); g.run();
	habit k; k.seed = sd + 40; k.role = 1; k.pull = V(0.0f, -0.9f, 0); k.drag = 0.50f; k.longy = 0.55f; k.ang0 = 24; k.ang1 = 58; k.side = 0.30f; k.snap = 0.40f; k.lost = 0.05f; k.stub = 0.30f; k.kink = 0.46f; k.flat = 1.0f; k.room = 0.060f; k.wig = 0.18f; k.gap = 0.10f; k.tip = 0.0070f;
	k.in = [](v3 p) { return p.y > 0.03f && p.y < 0.58f && p.x > 0.80f && p.x < 2.40f && p.z > -0.60f && p.z < 0.85f ? 1.0f : 0.0f; };      // 只往下长，不往上支棱
	grower q(k); q.dress(r1, 0.45f, 0.84f, 0.26f, 0.20f, 0.38f); q.dress(r2, 0.50f, 0.80f, 0.24f, 0.26f, 0.46f); q.dress(r4, 0.40f, 0.80f, 0.20f, 0.30f, 0.50f); q.run(); (void)r3;
	for (strand& e : T) if (e.role == 1 && e.from >= 0 && (T[e.from].dead || e.p.back().x > 2.0f || e.p.back().y > 0.50f)) e.dead = true;      // 根梢往上翘、往外支的不要
	for (strand& e : T) if (!e.role && (e.kind || e.r[0] < 0.05f) && ((e.from >= 0 && T[e.from].dead) || e.p.back().x > -1.02f - 0.13f * (e.p.back().y - 5.0f))) e.dead = true;      // 右边的天让出来：往右支的细枝都不要
	const float lid = 8.70f, squeeze = 0.715f;                          // 最高不过 9.45 米：顶上那几根细梢往下压一点，别处不动
	std::vector<char> moved(T.size(), 0);
	for (size_t i = 0; i < T.size(); i++) { for (v3& q : T[i].p) if (q.y > lid) { q.y = lid + (q.y - lid) * squeeze; moved[i] = 1; } if (moved[i]) finish(T[i]); }
	for (strand& e : T) if (e.from >= 0 && moved[e.from]) { const strand& m = T[e.from]; float b = 1e9f; for (size_t z = 0; z < m.p.size(); z++) { const float g = len(m.p[z] - e.p[0]); if (g < b) { b = g; e.born = m.s[z]; } } }
	return (int)T.size();
}
static const int PLANTED = plant(3);
#define EXTRA
#define OTHER
#define MOSS(p, up) (0.50f * (up) + 0.6f * step01(1.4f, 0.0f, (p).y) - 0.74f)
#define TEXEL 0.0053f
#include "deadwood.hpp"
const hide HIDE = {0.052f, 0.24f, 0.021f, 0.013f, 0.42f, 0.8f};
static const rock STONES[] = {{V(0.98f, 0.40f, 0.50f), 0.090f, 0.8f, 1.2f, 1.0f, 41}, {V(1.20f, 0.45f, 0.26f), 0.105f, 1.0f, 1.15f, 0.9f, 42}, {V(1.02f, 0.02f, 0.62f), 0.090f, 0.8f, 1.3f, 1.0f, 43}, {V(1.52f, 0.01f, 0.40f), 0.125f, 0.9f, 1.4f, 1.0f, 44}, {V(1.30f, 0.02f, 0.86f), 0.065f, 0.9f, 1.2f, 1.0f, 45}, {V(1.94f, 0.00f, 0.52f), 0.075f, 1.0f, 1.3f, 1.0f, 46}};
// 跟着根翘起来的那块土：上头是草根缠着的一层皮，往右越来越高；底下空着，后头还连着地，所以口子里是黑的
static float slab(v3 p) {
	const float n0 = gn(V(p.x * 1.9f, 0.4f, p.z * 1.9f), 731), n1 = gn(p * 4.5f, 732), u = sat((p.x - 0.20f) / 1.10f);
	const float top = 0.40f + 0.16f * u + 0.05f * n0 + 0.026f * gn(V(p.x * 5.0f, 1.3f, p.z * 5.0f), 733), sod = step01(top - 0.13f, top - 0.05f, p.y);
	const float shut = step01(-0.06f, -0.40f, p.z + 0.12f * gn(V(p.x * 2.2f, 1.1f, 0.0f), 734)) * step01(1.12f, 0.80f, p.x);                       // 后头靠里还连着地，靠右头是通的
	const float bot = mix(-0.10f + 0.46f * std::pow(sat((p.x - 0.42f) / 0.80f), 0.70f) + 0.06f * gn(V(p.x * 3.4f, 2.3f, p.z * 3.4f), 738), -0.30f, shut);
	const float right = 1.26f + 0.16f * gn(V(0.3f, p.y * 3.0f, p.z * 2.4f), 736) - 0.30f * sqr(p.z - 0.05f) + 0.08f * sod, front = 0.60f + 0.09f * gn(V(p.x * 2.1f, p.y * 1.4f, 0.6f), 735) + 0.04f * n1 + 0.06f * sod - 0.12f * u;
	float d = smax(p.y - top, bot - p.y, 0.05f); d = smax(d, p.x - right, 0.06f); d = smax(d, p.z - front, 0.06f); d = smax(d, -0.62f - p.z, 0.05f); d = smax(d, 0.0f - p.x, 0.05f);
	return d * 0.72f;
}
static float extra(v3 p, float d, spot* h, bool) {
	if (p.y > 1.3f || p.x < -0.2f) return d;
	float e = slab(p); if (e < 0.09f) e = crumb(p, e, 0.034f, 5.5f) * 0.88f;
	int m = 3; for (const rock& q : STONES) { if (dot(p - q.c, p - q.c) > sqr(q.r * 2.4f)) continue; float s = boulder(p, q); if (s < e) m = 2; e = smin(e, s, 0.012f); }
	if (e < d) h->mat = m;
	return smin(d, e, 0.028f);
}
static float other_skin(v3 p, const spot&, float d) {
	const cell c = worley(p * 30.0f, 683, 1.0f);
	return d + 0.0080f * fbm(p * 26.0f, 4, 684, 0.62f) + 0.0045f * std::fabs(gn(p * 60.0f, 685)) - 0.0085f * step01(0.32f, 0.18f, c.f1) * (rnd(c.id) < 0.26f ? 1.0f : 0.0f) + 0.0014f * gn(p * 170.0f, 686);
}
static Paint other_paint(v3 p, v3 n, const spot&, float cave, float edge) {
	const cell c = worley(p * 30.0f, 683, 1.0f); const float grit = rnd(c.id) < 0.26f && c.f1 < 0.26f ? 1.0f : 0.0f, dark = step01(0.30f, 0.52f, p.y + 0.08f * gn(p * V(2.2f, 3.0f, 2.2f), 741)), dry = step01(-0.10f, 0.35f, gn(p * 3.7f, 704) + 0.35f * n.y + 0.4f * edge - 0.3f * cave);
	float t = mix(0.120f, 0.080f, dark) * mix(0.72f, 1.30f, dry) * (1.0f + 0.45f * gn(p * 11.0f, 701) + 0.5f * gn(p * 70.0f, 702)) * mix(1.0f, 0.30f, cave) * (1.0f + 0.7f * edge); t = mix(t, 0.22f * (0.7f + 0.6f * rnd(mixh(c.id + 3))), grit);
	return {V(1.10f, 1.0f, 0.86f) * t, mix(0.98f, 0.80f, step01(0.05f, 0.40f, gn(p * 6.0f, 703) + 0.4f * cave)), 0.50f};
}
static float cover(v3 q, const spot& h) {
	if (h.t < 0 || h.mat || T[h.t].role == 3) return -1.0f;
	if (T[h.t].role == 1) return 0.26f + 0.7f * gn(q * V(3.4f, 3.0f, 3.4f), 721);
	const float eye = bell(q.x - axis(q.y), 0.30f) * step01(1.5f, 2.1f, q.y) * step01(4.5f, 3.9f, q.y);      // 口子边上没有皮，磨得光光的
	return 0.40f + 0.62f * gn(q * V(1.8f, 1.4f, 2.2f), 721) + 0.22f * gn(q * 8.0f, 722) - 1.1f * eye - 0.50f * step01(4.6f, 7.4f, q.y) - (h.r < 0.045f ? 0.35f : 0.0f) - (h.end < 9.0f ? 1.3f * step01(0.60f, 0.10f, h.end) : 0.0f);
}
static const bool HASHED = (SOIL = {{-0.35f, 0.05f, 0.95f, 0.75f, 0.09f}, {1.10f, 0.30f, 0.60f, 0.50f, 0.045f}, {2.36f, 0.10f, 0.26f, 0.26f, 0.10f}}, hash_all(BOX), true);
