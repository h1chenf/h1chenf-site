// 挂在崖外的箱子：从路边滑出去，绳子卡住了，没人下去捞。会慢慢晃、慢慢转。原点在绳子卡住的那一点，绳子一米八。
// 绳子原先是四股，磨得只剩一股半；箱盖一头的合页掉了，掀开一条缝，里头的一件衣裳滑出来半截。
#define FLOOR_Y -9.0f
#include "core.hpp"
static const box BOX{V(-0.58f, -3.18f, -0.46f), V(0.62f, 0.08f, 0.50f)};
static const float CELL = 0.0060f, LOW = -9.0f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"

// 箱子自己的坐标：绳子勒在左上角那头，所以右头往下栽
static const seat AT_ = {V(0.0f, -2.120f, 0.0f), 0.42f, 0.05f, -0.436f};                       // 绳子拴在哪儿决定它歪多少：总结要正好在箱子重心的正上头
static const v3 R = V(0.385f, 0.205f, 0.225f);
static const crate CASE = {V(0.385f, 0.205f, 0.225f), 0.0110f, 3, 3, 2, false, false, false, 20, 0.8f, 1.0f};
static inline v3 loc(v3 p) { return in_(p, AT_); }
static inline v3 wor(v3 l) { return out_(l, AT_); }
static const seat LID = {V(0.045f, 0.207f, -0.225f), 0.0f, -0.10f, 0.115f};                        // 盖子往低的那头滑出去一截，低的那头掀起来
static void lid(v3 l, hit& h) {
	v3 b = in_(l, LID); float far = brick(b - V(0, 0.02f, 0.24f), V(0.43f, 0.06f, 0.27f), 0.0f); if (far > 0.05f) { h.d = std::fmin(h.d, far); return; }
	const float W[3] = {0.076f, 0.088f, 0.072f}; float z = -0.006f; for (int i = 0; i < 3; i++) { float zc = z + W[i]; z += 2 * W[i]; put(h, board(b, {V(0.004f * (i - 1), 0.0125f, zc), V(R.x + 0.014f, 0.0105f, W[i] - 0.0012f), 0, 0, 0, 46 + i, true, 0.005f})); }
	for (float x : {-0.300f, 0.310f}) put(h, board(b, {V(x, 0.0310f, 0.232f), V(0.226f, 0.0080f, 0.026f), 1.5708f, 0, 0, x < 0 ? 49 : 50, true, 0.004f}));
}
static std::vector<strand> ropes() {
	const float w = 0.0110f; std::vector<strand> k; auto at = [&](float x, float y, float z) { return wor(V(x, y, z)); };
	v3 K = wor(V(-0.168f, R.y + 0.155f, 0.0f));                                                      // 四道绳在箱子上头打的总结
	// 横着勒两道
	k.push_back(route({at(-0.225f, R.y + 0.052f, 0.18f), at(-0.225f, R.y + 0.040f, R.z + 0.022f), at(-0.220f, -R.y - w, R.z + w), at(-0.215f, -R.y - w, -R.z - w), at(-0.222f, R.y + 0.030f, -R.z - w)}, 0.022f, 0.0098f, 61, true, 0.002f, 1.25f));
	k.push_back(route({at(0.180f, R.y + 0.050f, 0.18f), at(0.184f, R.y + 0.040f, R.z + 0.022f), at(0.190f, -R.y - w, R.z + w), at(0.196f, -R.y - w, -R.z - w), at(0.182f, R.y + 0.030f, -R.z - w)}, 0.022f, 0.0098f, 62, true, 0.002f, 1.25f));
	// 吊着的四股：从箱子两道绳上牵到总结，再往上
	k.push_back(lay({at(-0.225f, R.y + 0.050f, 0.16f), at(-0.222f, R.y + 0.110f, 0.10f), K}, 0.0098f, 63, 1.25f)); k.push_back(lay({at(-0.222f, R.y + 0.036f, -0.18f), at(-0.220f, R.y + 0.100f, -0.10f), K}, 0.0098f, 64, 1.25f));
	k.push_back(lay({at(0.182f, R.y + 0.050f, 0.12f), at(0.040f, R.y + 0.100f, 0.080f), at(-0.120f, R.y + 0.140f, 0.040f), K}, 0.0098f, 65, 1.25f)); k.push_back(lay({at(0.182f, R.y + 0.040f, -0.10f), at(0.030f, R.y + 0.092f, -0.060f), at(-0.130f, R.y + 0.140f, -0.020f), K}, 0.0098f, 66, 1.25f));
	k.push_back(trefoil(K, V(0, 0.1f, 1), V(0, 1, 0), 0.036f, 0.0110f, 67, 1.25f, 0.7f, 0.2f));
	// 主绳：往上到卡住的地方；当中一段磨断了，剩两根细的绷着
	v3 T = V(0, 0.03f, 0), M0 = mix(K, T, 0.56f), M1 = mix(K, T, 0.72f);
	k.push_back(lay({K, mix(K, M0, 0.5f) + V(0.003f, 0, 0), M0}, 0.0150f, 68, 1.2f, 1.0f)); k.push_back(lay({T, mix(T, M1, 0.5f), M1}, 0.0150f, 69, 1.2f, 1.0f));
	k.push_back(lay({M0 - V(0, 0.05f, 0), mix(M0, M1, 0.5f) + V(0.007f, 0, 0.004f), M1 + V(0, 0.05f, 0)}, 0.0062f, 70, 1.3f)); k.push_back(lay({M0 - V(0, 0.05f, 0), mix(M0, M1, 0.5f) + V(-0.005f, 0, -0.003f), M1 + V(0, 0.05f, 0)}, 0.0048f, 71, 1.3f));
	k.push_back(lay({K + V(0.01f, 0.0f, 0.02f), K + V(-0.060f, -0.030f, 0.040f), K + V(-0.110f, -0.140f, 0.050f), K + V(-0.120f, -0.300f, 0.050f), K + V(-0.104f, -0.440f, 0.048f)}, 0.0095f, 72, 1.2f, 1.0f));       // 甩在外头的绳头
	return k;
}
static const std::vector<strand> TIE = ropes();
// 滑出来的衣裳：一只袖子从低的那头的缝里出来，搭过箱沿直直地垂着
static const v3 C0 = wor(V(R.x - 0.010f, R.y + 0.012f, 0.080f));
static hit garment(v3 p) {
	hit h; h.mat = CLOTH; h.id = 90; h.tone = 0.60f; v3 q = p - C0; float s = -q.y; if (s < -0.12f || s > 0.86f || len(V(q.x - 0.03f, 0, q.z)) > 0.26f) { h.d = std::fmax(std::fmax(-0.08f - s, s - 0.82f), len(V(q.x - 0.03f, 0, q.z)) - 0.22f); if (h.d < 0.02f) h.d = 0.02f; return h; }
	float w = 0.085f - 0.024f * step01(0.10f, 0.40f, s) + 0.018f * step01(0.52f, 0.70f, s), xc = 0.040f + 0.014f * std::sin(s * 6.0f + 0.5f) - 0.05f * step01(0.06f, -0.06f, s), u = (q.x - xc) / w;
	float fold = (0.010f + 0.014f * step01(0.0f, 0.25f, s)) * std::sin(u * 5.2f + 1.4f * std::sin(s * 5.0f)) + 0.006f * std::sin(u * 13.0f + s * 11.0f), z = q.z - fold;
	h.t = q.x; h.a = s; float hem = 0.740f + 0.030f * gn(V(q.x * 14.0f, 0.5f, 0), 761) + 0.016f * gn(V(q.x * 50.0f, 0.5f, 0), 762) + 0.030f * u;
	h.d = smax(smax(std::fabs(z) - 0.0065f, (std::fabs(u) - 1.0f) * w, 0.004f), std::fmax(s - hem, -0.05f - s), 0.003f) * 0.60f; return h;
}
static void build(v3 p, hit& h) {
	v3 l = loc(p); float far = brick(l, R + V(0.05f, 0.05f, 0.05f), 0.0f);
	if (far < 0.08f) { hit k; crated(k, l, CASE); if (l.y > R.y - 0.024f && std::fabs(l.x) < R.x - 0.022f && std::fabs(l.z) < R.z - 0.022f) k.d = std::fmax(k.d, l.y - R.y + 0.050f); put(h, k); } else h.d = std::fmin(h.d, far);
	lid(l, h);
	for (float x : {-0.290f, 0.285f}) { float o = std::fmax(std::fabs(l.y + 0.012f) - R.y + 0.012f, std::fabs(l.z) - R.z); put(h, iron(smax(smax(std::fabs(o - 0.0022f) - 0.0022f, std::fabs(l.x - x) - 0.0165f, 0.0018f), l.y - R.y + 0.012f, 0.002f), V(l.x - x, l.y, l.z), x < 0 ? 51 : 52, 0.15f)); }
	for (const strand& k : TIE) put(h, rope(p, k));
	put(h, garment(p));
}
extern "C" void prepare() { cast(1.7f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
