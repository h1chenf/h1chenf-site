// 数日子的绳：墙上一根橛子，挂着一根小棍，棍上系着八根绳，一天打一个结。一根打满了换一根，越早的越黑、越碎，有一根断了。最右边是最后一根，只打到一半，往下就没再打了。
// 摆的时候原点贴着墙根，橛子在离地一米四的地方，人抬手就够得着。贴着亮墙摆，或者挂在后头是天、是雾的地方；贴着黑木头看不见。
#include "core.hpp"
static const box BOX{V(-0.25f, 0.18f, -0.05f), V(0.25f, 1.45f, 0.10f)};
static const float CELL = 0.0030f, LOW = 0.001f;
#include "goods.hpp"
#include "rods.hpp"
#include "tangle.hpp"
#include "thin.hpp"

static const v3 PEG0 = V(-0.052f, 1.390f, -0.045f), PEG1 = V(-0.045f, 1.412f, 0.064f);
static const limb STICK = grow({V(-0.232f, 1.216f, 0.008f), V(-0.176f, 1.236f, 0.018f), V(-0.090f, 1.240f, 0.010f), V(-0.018f, 1.270f, 0.019f), V(0.060f, 1.276f, 0.012f), V(0.128f, 1.306f, 0.016f), V(0.206f, 1.316f, 0.006f)}, {0.0092f, 0.0108f, 0.0122f, 0.0114f, 0.0112f, 0.0096f, 0.0080f}, 6, 0.80f), STUB = grow({V(0.052f, 1.276f, 0.013f), V(0.066f, 1.298f, 0.017f), V(0.070f, 1.318f, 0.021f)}, {0.0085f, 0.0068f, 0.0058f}, 7, 0.80f);                // 一根歪棍，挂歪了：旧的几根全溜到低的那头挤着，最后那根单在一边
static v3 along(float x, v3* d, float* r) { const strand& k = STICK.k; size_t i = 0; while (i + 2 < k.q.size() && k.q[i + 1].x < x) i++; float t = sat((x - k.q[i].x) / std::fmax(k.q[i + 1].x - k.q[i].x, 1e-6f)); *d = norm(k.q[i + 1] - k.q[i]); *r = mix(STICK.r[i], STICK.r[i + 1], t); return mix(k.q[i], k.q[i + 1], t); }
static const int N = 8;
static const float LEN[N] = {0.84f, 0.96f, 0.47f, 1.00f, 0.75f, 0.92f, 0.60f, 1.03f}, FULL[N] = {0.97f, 0.95f, 0.99f, 0.96f, 0.97f, 0.93f, 0.97f, 0.47f}, AT[N] = {-0.178f, -0.150f, -0.121f, -0.094f, -0.064f, -0.030f, 0.012f, 0.146f};
static const float R_ = 0.0055f;
static tangle hung() {
	tangle t;
	// 绕棍两道再往下走：from = 从哪一侧下去
	auto hitch = [&](float x, float turns, float slant, std::vector<v3>& k) { v3 d; float r; v3 c = along(x, &d, &r); v3 u = norm(V(0, 1, 0) - d * d.y), w = cross(d, u); int n = (int)(turns * 12); for (int i = 0; i <= n; i++) { float f = i / (float)n, a = 6.2831853f * (turns * f + 0.25f - turns); k.push_back(c + d * (slant * (f - 0.5f)) + (u * std::cos(a) + w * std::sin(a)) * (r + R_ * 0.85f)); } };
	// 挂在橛子上的那根
	{ std::vector<v3> k, e; hitch(-0.206f, 2.2f, 0.022f, k); v3 c = mix(PEG0, PEG1, 0.70f); k.push_back(V(-0.150f, 1.302f, 0.030f)); for (int j = 0; j <= 6; j++) { float a = (0.80f - 0.60f * j / 6.0f) * 3.14159f; k.push_back(c + V(std::cos(a) * 0.0195f, std::sin(a) * 0.0195f, 0.002f * j - 0.006f)); } k.push_back(V(0.066f, 1.366f, 0.030f)); hitch(0.182f, 2.2f, -0.022f, e); std::reverse(e.begin(), e.end()); for (v3 q : e) k.push_back(q); strand w = lay(k, R_, 28, 1.0f, 0.0f, false, 3); t.add(w); THIN.push_back(thread(w, 0.0018f, 5)); }
	for (int i = 0; i < N; i++) {
		std::vector<v3> k; hitch(AT[i], 1.7f + 0.1f * (i % 3), 0.013f, k); size_t top = k.size(); v3 s = k.back(); float lean = i == N - 1 ? 0.006f : 0.075f * (rnd1(i, 731) - 0.42f);
		for (int j = 1; j <= 30; j++) { float u = j / 30.0f, y = s.y - 0.012f - u * LEN[i]; k.push_back(V(s.x + lean * u + (0.011f * gn(V(y * 6.0f, i * 3.7f, 0.5f), 732) + 0.006f * gn(V(y * 19.0f, i * 3.7f, 4.5f), 733)) * sat(u * 4.0f), y, mix(s.z, i & 1 ? 0.008f : 0.032f, std::pow(u, 0.4f)) + 0.006f * gn(V(y * 9.0f, i * 3.7f, 7.5f), 735) * sat(u * 4.0f))); }
		strand w = lay(k, R_, 20 + i, 1.0f, 0.0f, false, 4); t.add(w); float s0 = w.s[std::min(top * 4, w.s.size() - 1)], end = w.s.back();
		// 一天一个结：隔得不匀，有的紧有的松，有几天隔得开，有几天打了两回
		std::vector<float> at, big; float g = s0 + 0.045f; int d = 0; size_t f = 0;
		while (g < s0 + (end - s0) * FULL[i]) {
			int id = i * 60 + d; while (f + 2 < w.s.size() && w.s[f + 1] < g) f++; v3 p = mix(w.q[f], w.q[f + 1], sat((g - w.s[f]) / std::fmax(w.s[f + 1] - w.s[f], 1e-6f))); float b = 0.0080f * (0.88f + 0.26f * rnd1(id, 736)) * (rnd1(id, 737) < 0.07f ? 1.30f : 1.0f);
			t.add(trefoil(p, V(rnd1(id, 738) - 0.5f, 0.30f * (rnd1(id, 739) - 0.5f), 0.9f), V(0, 1, 0), b, 0.0050f, 20 + i, 1.0f, 0.55f, 6.28f * rnd1(id, 740))); at.push_back(g); big.push_back(b * 0.95f + 0.0034f);
			g += 0.0350f + 0.0110f * rnd1(id, 741) + (rnd1(id, 742) < 0.05f ? 0.030f : 0.0f); d++;
		}
		THIN.push_back(knotted(w, at, big, 0.0030f, 5));
		// 绳头散成几绺
		v3 q = w.q.back(); for (int j = 0; j < 4; j++) { v3 e = q + V(0.013f * (rnd1(i * 9 + j, 743) - 0.5f), -0.012f - 0.012f * rnd1(i * 9 + j, 744), 0.010f * (rnd1(i * 9 + j, 745) - 0.5f)); t.b.push_back({q + V(0, 0.004f, 0), e, 0.0024f, 0, 20 + i}); }
	}
	t.index(); return t;
}
static const tangle HANG = hung();
static void build(v3 p, hit& h) {
	{ const float L = len(PEG1 - PEG0); float s, d = seg(p, PEG0, PEG1, 0.0155f, 0.0120f, &s); v3 a = norm(PEG1 - PEG0), e = p - PEG0 - a * dot(p - PEG0, a); hit t; t.id = 5; t.t = (s - 0.5f) * L; t.a = e.x; t.b = e.y; t.L = L * 0.5f; t.W = 0.5f; t.deep = 0.5f; t.worn = 0.35f; t.tone = 0.8f; float f = -9.0f; for (int i = 0; i < 6; i++) { float g = i * 1.0472f + 0.3f; f = std::fmax(f, e.x * std::cos(g) + e.y * std::sin(g) - mix(0.0148f, 0.0108f, s)); } float y = dot(p - PEG0, a); t.d = smax(std::fmax(f, d - 0.001f), std::fmax(-y, y - L - 0.002f - 0.003f * gn(p * 120.0f, 746)), 0.0025f) * 0.9f; put(h, t); }                // 木橛子：削了六面，外头一截磨圆了
	for (const limb* m : {&STICK, &STUB}) { hit t = branch(p, *m, 0.35f); t.W = 0.5f; put(h, t); }
	if (!NO_THIN) put(h, HANG.at(p));
}
extern "C" void prepare() { cast(1.6f, false); }
// ==== 往下只管细处和颜色 ====
static float soak(v3) { return 0.0f; }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat != ROPE) return;
	int i = q.id - 20; const float old[N + 1] = {0.55f, 0.86f, 0.62f, 1.02f, 0.70f, 0.94f, 0.80f, 1.75f, 0.60f};            // 最早的最黑，最新那根还是麻的本色
	float hand = i == N - 1 ? 0.0f : 0.35f * step01(0.0f, 0.4f, gn(p * V(9, 5, 9), 751)); c.alb = c.alb * old[i < 0 || i > N ? 0 : i] * (1.0f - hand); c.rough = 0.90f; c.damp = 0.15f;
}
#include "goods_end.hpp"
