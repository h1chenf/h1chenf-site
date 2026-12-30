// 下崖的石阶：不是铺的。崖是一层一层往右下斜的石灰岩，最上头那层硬的断成一块一块，前后两排都是天生的大步子，四米八下三米二。
// 谁做的：大步子是天生的，人踩不了，当中那一溜后来凿过，十七级窄的，尖都挨着人走的那条直坡（关卡定的，差不过三厘米）；三处石头酥了，塞了石块。
// 怎么坏的：硬层底下那道软的让雨水掏空了，一块石头顺着层面往下溜了半步，歪在下一级上，后头留一道黑口子；靠镜头这边掉了两块，露出底下斜着的光溜溜的层面。
// 断口都跟层面垂直，所以每一级的立面往里斜着躲进黑里，亮的只有踏面和一条条斜着的石棱。
//   HALF 0 上半截（左右 0 到 4），1 下半截（4 到 8），2 整件（只看大形）
#define FLOOR_Y -4.70f
#include "core.hpp"
#include "block.hpp"
static const float LEN = 8.0f, RISE = -3.2f, R0 = 2.6f, R1 = 7.4f;
#if HALF == 0
static const box BOX = {{-0.44f, -3.94f, -2.95f}, {4.05f, 0.46f, 1.84f}};
#elif HALF == 1
static const box BOX = {{3.95f, -3.94f, -2.95f}, {8.04f, -0.42f, 1.92f}};
#else
static const box BOX = {{-0.44f, -4.62f, -2.95f}, {8.04f, 0.46f, 1.92f}};
#endif
static const int VAR = 13;
static const float CELL = 0.0088f;
static const slab S[] = {
	{0.02f, 0.46f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{7.58f, 7.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.03f, 0.00f},
	{0.36f, 0.60f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{7.56f, 8.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
// 落差太大的地方，后来的人垫的几块；还有崩下来的碎石头
static const block BLOCK[] = {
	{V(3.290f, -0.644f, -0.040f), V(0.160f, 0.102f, 0.640f),  0.018f, 0.000f, -0.035f, 1601, 0.50f, 1, 0, 0.95f, 0.008f, 0, 0.012f, 0},
	{V(4.706f, -1.590f,  0.010f), V(0.156f, 0.106f, 0.630f), -0.034f, -0.008f, -0.030f, 1602, 0.55f, 1, 0, 0.90f, 0.006f, 0, 0, 0},
	{V(6.108f, -2.525f, -0.020f), V(0.166f, 0.098f, 0.640f),  0.028f, 0.006f, -0.042f, 1603, 0.55f, 0, 0, 0.85f, 0.006f, 0, 0, 0},
	// 靠镜头这边掉下来的：一块顺着层面溜到水边，右头泡在水里；一块碎的站在水当中
	{V(7.130f, -3.385f, 1.470f), V(0.400f, 0.125f, 0.260f),  0.170f, 0.070f, -0.540f, 1604, 1.00f, 3, 0, 0.92f, 0, 0.03f, 0.020f, 0},
	{V(7.760f, -3.560f, 1.380f), V(0.200f, 0.190f, 0.165f), -0.620f, 0.160f, 0.210f, 1605, 1.00f, 3, 0, 0.88f, 0, 0, 0.018f, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);

// ---------------- 石层 ----------------
static const v3 DIP = {0.83205f, -0.55470f, 0.0f};                        // 石层往哪边倒下去：往右下，三十三度七，跟人走的那条线一样斜
static const v3 LIFT = {0.55330f, 0.82994f, 0.07100f};                    // 层面朝哪边：往上、往右，稍稍仰着朝镜头
static inline float along(v3 p) { return dot(p - V(R0, 0, 0), DIP); }
static inline float deep_in(v3 p) {                                       // 在走的那条斜线底下多深，垂直层面量
	const float s = along(p);
	const float t = -dot(p - V(R0, 0, 0), LIFT);
	return t + 0.034f * gn(V(s * 0.55f, p.z * 0.5f, 1.5f), 1610) + 0.009f * gn(V(s * 2.6f, p.z * 2.0f, 2.5f), 1611) + 0.150f * step01(0.35f, 1.1f, t) * gn(V(s * 0.42f, t * 1.15f, 5.5f), 1609);      // 越往下越不平行：一层厚一层薄，有的挤没了
}
struct layer { float t0, t1, out, len, miss; };                          // 从多深到多深；比别的探出来多少；一段多长；掉了几成
static const layer LAYER[] = {
	{0.335f, 0.405f,  0.120f, 0.85f, 0.22f},
	{0.405f, 0.560f,  0.000f, 1.55f, 0.20f},
	{0.560f, 1.120f,  0.090f, 4.60f, 0.00f},
	{1.215f, 1.330f,  0.020f, 1.10f, 0.25f},
	{1.330f, 1.400f, -0.060f, 0.62f, 0.35f},
	{1.400f, 1.640f,  0.050f, 2.10f, 0.10f},
	{1.700f, 2.420f,  0.100f, 5.20f, 0.00f},
	{2.530f, 2.650f, -0.030f, 0.90f, 0.25f},
	{2.650f, 3.300f,  0.080f, 4.20f, 0.00f},
	{3.400f, 4.600f,  0.060f, 3.60f, 0.00f},
};
static const int NL = sizeof(LAYER) / sizeof(LAYER[0]);
static inline float face_z(float s, float t) { return 1.420f + 0.055f * std::fmin(t, 1.5f) + 0.090f * gn(V(s * 0.42f, t * 0.7f, 3.5f), 1612) + 0.030f * gn(V(s * 1.7f, t * 1.5f, 4.5f), 1613); }
// 硬层一层一层，每层又断成长长短短的几段，各有各的进出；两层当中软的那道凹进去半条胳膊深
static float beds(v3 p) {
	const float s = along(p), t = deep_in(p), F = face_z(s, t);
	float d = smax((p.z - (F - 0.40f)) * 0.9f, (0.262f - t), 0.02f);       // 里头整的
	if (p.z < F - 0.62f || p.z > F + 0.40f) return d;
	const float tw = t + 0.012f * facets(p * V(1.0f, 1.0f, 0.6f), 0.21f, 1614) + 0.004f * gn(p * 11.0f, 1615);
	for (int j = 0; j < NL; j++) {
		const layer& L = LAYER[j];
		const float h = std::fabs(tw - 0.5f * (L.t0 + L.t1)) - 0.5f * (L.t1 - L.t0);
		if (h > d || h > 0.30f) continue;
		const float q = (s + 7.3f * rnd1(j, 1616)) / L.len; const int i0 = (int)std::floor(q);
		for (int i = i0 - 1; i <= i0 + 1; i++) {
			const uint32_t k = mixh((uint32_t)(i * 131 + j * 7919 + 77));
			const float a = i + 0.80f * (rnd(k) - 0.5f), b = i + 1 + 0.80f * (rnd(mixh((uint32_t)((i + 1) * 131 + j * 7919 + 77))) - 0.5f);      // 这一段从哪到哪
			const float lean = 1.10f * (rnd(mixh(k + 1)) - 0.5f);                                                                              // 断口不全是垂直的
			const float u = std::fabs(q + lean * (tw - L.t0) / L.len - 0.5f * (a + b)) - 0.5f * (b - a), side = u * L.len + 0.0025f + 0.0060f * rnd(mixh(k + 2)) + 0.014f * gn(p * V(4.0f, 4.0f, 4.0f), 1617);
			float out = L.out + 0.11f * (rnd(mixh(k + 3)) - 0.5f);
			if (rnd(mixh(k + 4)) < L.miss) out -= 0.13f + 0.16f * rnd(mixh(k + 5));
			const float z = p.z - F - out + 0.030f * facets(p, 0.33f, 1618 + j) + 0.10f * (rnd(mixh(k + 6)) - 0.5f) * (tw - 0.5f * (L.t0 + L.t1));
			// 左头：一层一层断在不同的地方，不是一刀切齐。底下那几层接着崖壁那边的崖（它搭进来到 x 0.28），路面往下六十厘米以内还得封到头
			const float ragged = 0.03f * gn(V(tw * 4.2f, j * 1.7f, 0.5f), 1637) + 0.026f * facets(p, 0.24f, 1638) + (j == 4 ? 0.10f : j == 5 ? 0.19f : j == 6 ? (tw < 2.05f ? 0.01f : 0.13f) : j == 7 ? 0.20f : j == 8 ? (tw < 2.98f ? 0.17f : 0.03f) : tw < 3.82f ? 0.20f : tw < 4.18f ? 0.05f : 0.16f);
			const float end = (j < 3 ? 0.56f + 0.30f * j + 0.05f * gn(p * V(2.0f, 3.0f, 3.0f), 1604) : p.y < -0.60f ? mix(-0.20f, std::fmin(ragged, 0.215f), step01(-0.60f, -0.70f, p.y)) : -9.0f) - p.x;
			d = std::fmin(d, smax(smax(smax(z * 0.95f, h, 0.014f), side, 0.010f), end * 0.9f, 0.012f));
		}
	}
	// 一道陡的大裂缝从上到下穿过好几层，右边那半整个错出来一点；大厚层上崩掉一大块，留下一个黑窝
	const float c = dot(p - V(3.05f, -1.0f, 1.4f), V(0.962f, 0.215f, 0.168f)) + 0.060f * gn(p * V(1.6f, 1.6f, 1.6f), 1619) + 0.016f * facets(p, 0.16f, 1620);
	d = smax(d, std::fmin(0.009f + 0.006f * gn(p * 3.0f, 1608) - std::fabs(c), t - 0.45f), 0.006f);
	const v3 e = into(p - V(5.150f, -2.560f, 1.560f), 0.10f, 0.0f, 0.60f); const v3 g = V(e.x / 0.80f, e.y / 0.34f, e.z / 0.36f);
	const float l = (len(V(g.x, g.y, g.z)) - 1.0f) * 0.34f;
	if (l < 0.12f) d = smax(d, -(l + 0.060f * facets(p, 0.27f, 1606) + 0.018f * chips(p, 0.10f, 1607)), 0.008f);
	return d;
}
// ---------------- 踩的那几级 ----------------
static const int NS = 10, NR = 3;                                         // 几级（头一级是崖顶的平台，末一级是底下的平地）；前后三排：靠镜头、当中、靠里
struct tread { float nose, y, tx; };                                      // 右沿在哪儿，踏面正中多高，往右低多少
static const tread STEP[NS] = {
	{2.740f, -0.012f, 0.010f}, {3.420f, -0.305f, 0.140f}, {3.960f, -0.712f, 0.090f}, {4.860f, -1.192f, 0.200f}, {5.300f, -1.638f, 0.055f},
	{6.040f, -2.032f, 0.150f}, {6.500f, -2.432f, 0.110f}, {7.020f, -2.758f, 0.170f}, {7.480f, -3.080f, 0.100f}, {9.900f, -3.205f, 0.004f}};
// 三排各自的零头：右沿错开多少、高低差多少、往里倒多少（断口斜着躲进去的角度）
static const float NOSE[NR][NS] = {
	{-0.15f, -0.16f,  0.07f, -0.24f,  0.12f, -0.05f,  0.05f, -0.17f,  0.02f, 0.0f},
	{ 0.00f,  0.03f, -0.04f,  0.02f, -0.02f,  0.03f,  0.02f, -0.03f,  0.03f, 0.0f},
	{-0.18f,  0.12f, -0.14f,  0.15f, -0.12f,  0.10f, -0.13f,  0.12f, -0.10f, 0.0f}};
static const float HIGH[NR][NS] = {
	{-0.020f, -0.070f, -0.035f, -0.110f, -0.045f, -0.060f, -0.085f, -0.040f, -0.050f, -0.010f},
	{ 0.000f,  0.000f,  0.000f,  0.000f,  0.000f,  0.000f,  0.000f,  0.000f,  0.000f,  0.000f},
	{ 0.030f,  0.075f,  0.040f,  0.115f,  0.060f,  0.095f,  0.050f,  0.105f,  0.040f,  0.010f}};
static const float LEAN[NR][NS] = {
	{0.52f, 0.66f, 0.48f, 0.70f, 0.58f, 0.62f, 0.50f, 0.66f, 0.55f, 0.0f},
	{0.62f, 0.58f, 0.66f, 0.60f, 0.52f, 0.64f, 0.60f, 0.56f, 0.62f, 0.0f},
	{0.55f, 0.50f, 0.62f, 0.56f, 0.66f, 0.50f, 0.58f, 0.62f, 0.52f, 0.0f}};
static const float CUT2[NS] = {-0.72f, -0.66f, -0.78f, -0.68f, -0.80f, -0.66f, -0.76f, -0.70f, -0.74f, -0.70f};       // 靠里那一排从哪儿起
static const float EDGE[NS] = {1.36f, 1.46f, 1.08f, 1.60f, 0.78f, 1.44f, 1.12f, 0.90f, 1.12f, 1.30f};       // 靠镜头那一排探到哪儿：掉了几块。退得够远，底下那层的沿才晒得着
static const bool ONE[NS] = {false, false, false, false, false, false, false, false, false, true};                                  // 前后一整块，没有缝
static const float BACK[NS] = {-2.42f, -2.58f, -2.30f, -2.62f, -2.36f, -2.55f, -2.28f, -2.50f, -2.60f, -2.44f};                 // 靠里收在哪儿
static const int SLID = 5; static const float SLIP = 0.310f;              // 溜下去的是哪一级、溜了多远
static inline float worn_z(float z) { return bell(z + 0.02f, 0.46f); }
// 一级：踏面底下、断口左边、前后两道缝当中，都占着才是石头。返回离它多远，over = 离踏面多高
static float ledge(v3 p, int i, int r, float* over) {
	const tread& a = STEP[i]; const float L0 = i ? STEP[i - 1].nose : 0.2f, xm = 0.5f * (L0 + a.nose), nose = a.nose + NOSE[r][i], w = worn_z(p.z), hew = step01(0.85f, 0.45f, std::fabs(p.z + 0.02f));
	const int h = i * 10 + r;
	const float high = r == 0 && i && i < 9 ? (R0 - nose) * (-RISE / (R1 - R0)) - 0.022f + a.tx * (nose - xm) - a.y : HIGH[r][i];      // 靠镜头这一排的尖刚好压在人走的线底下：只许低，高了挡脚
	const float tz = 0.050f * (rnd1(h, 1621) - 0.35f);                    // 稍稍往镜头这边低
	float y = a.y + high - a.tx * (p.x - xm) - tz * (p.z - (r == 0 ? 0.95f : r == 1 ? -0.25f : -1.75f));
	y += (0.024f * gn(V(p.x * 1.6f, h * 3.1f, p.z * 1.3f), 1622) + 0.012f * gn(V(p.x * 5.0f, h * 3.1f, p.z * 4.0f), 1623)) * mix(1.0f, 0.45f, hew);
	y -= w * (0.018f * bell(p.x - nose + 0.30f, 0.26f) + 0.075f * sqr(step01(nose - 0.34f, nose + 0.06f, p.x)));      // 脚磨出来的洼，右沿磨成一道缓缓的滑面
	float top = (p.y - y) * 0.99f; if (over) *over = p.y - y;
	const float yaw = 0.30f * (rnd1(h, 1624) - 0.5f), l = LEAN[r][i];
	const v3 J = norm(V(1.0f, -l, -yaw));
	const float yn = a.y + high - a.tx * (nose - xm);
	float brk = dot(p - V(nose, yn, r == 0 ? 0.95f : r == 1 ? -0.25f : -1.75f), J);
	if (std::fabs(brk) < 0.25f) brk += 0.030f * facets(p * V(1.0f, 0.8f, 1.0f), 0.30f, 1625 + r) + 0.022f * gn(p * V(2.2f, 3.0f, 2.2f), 1626) + 0.007f * gn(p * 9.0f, 1627);
	float d = smax(top, brk, 0.012f + 0.022f * w);
	const float gap = 0.006f, wob = 0.030f * gn(V(p.x * 1.5f, i * 2.3f, 0.5f), 1628) + 0.008f * gn(V(p.x * 6.0f, i * 2.3f, p.y * 4.0f), 1629);
	const bool fore = r == 0 || ONE[i], rear = r == 2 || ONE[i];
	const float z0 = rear ? BACK[i] - 0.20f * (p.y - y) : -0.30f, z1 = fore ? EDGE[i] : CUT2[i] - gap;
	float front = p.z - z1 - (fore ? 0.0f : wob), back = z0 - p.z + (rear ? 0.0f : wob);
	if (fore && std::fabs(front) < 0.25f) front += 0.035f * facets(p, 0.34f, 1631) + 0.045f * gn(V(p.x * 1.1f, p.y * 1.4f, h * 1.7f), 1632) + 0.012f * gn(p * 6.0f, 1633);
	if (rear && std::fabs(back) < 0.35f) back += 0.050f * facets(p, 0.36f, 1634) + 0.060f * gn(V(p.x * 1.2f, h * 1.7f, 0.5f), 1635);
	return smax(d, std::fmax(front, back), 0.014f);
}
// 当中凿出来的窄级：十七级，头一级的尖就是崖顶平台的边，末一级下来就是平地。凿的人没有尺子，有深有浅、有歪有正
static const int NC = 17;
struct nick { float x, y, yaw, lean, slope, z0, z1; };
static std::vector<nick> nicks() {
	std::vector<nick> q;
	for (int k = 0; k < NC; k++) {
		auto r = [&](int a) { return 2.0f * rnd1(k, a) - 1.0f; };
		q.push_back({R0 + (R1 - R0) / NC * k + (k ? 0.020f * r(1660) : 0.0f), RISE / NC * k + 0.007f * r(1661) + 0.014f, 0.055f * r(1662), 0.22f + 0.20f * r(1663), 0.050f + 0.035f * r(1664), -0.80f + 0.08f * r(1665), 0.63f + 0.08f * r(1666)});
	}
	return q;
}
static const std::vector<nick> NICK = nicks();
static inline bool stuffed(int k) { return k == 3 || k == 8 || k == 13; }      // 塞石块的那三级，底下的石头让开
static float hewn(v3 p, int* on, float* over) {
	float d = 9.0f;
	if (p.z > 1.35f || p.z < -1.3f || p.x < 0.2f) return d;
	const float worn = bell(p.z + 0.02f, 0.30f), wob = 0.030f * gn(p * V(2.4f, 2.0f, 2.4f), 1667) + 0.050f * facets(p, 0.30f, 1668);
	for (int k = 0; k < NC; k++) {
		const nick& c = NICK[k];
		if (p.x > c.x + 0.45f || p.y > c.y + 0.45f || stuffed(k)) continue;
		if (k && p.x < c.x - 0.95f && p.y < c.y - 0.25f) break;
		const float ahead = c.yaw * (p.z + 0.02f) + 0.012f * gn(V(p.z * 3.2f, k * 2.7f, 0.5f), 1669), ex = p.x - c.x - ahead;
		float y = c.y - 0.34f * ahead - c.slope * std::fmax(ex, -0.45f) + 0.009f * gn(V(p.x * 4.0f, k * 3.1f, p.z * 3.0f), 1670);
		y -= worn * (0.008f * bell(ex + 0.13f, 0.11f) + 0.012f * sqr(step01(-0.10f, 0.03f, ex)));
		const float top = p.y - y, brk = (ex + c.lean * (p.y - c.y)) * (1.0f / std::sqrt(1.0f + c.lean * c.lean)) + 0.010f * facets(p, 0.14f, 1671);
		const float e = smax(smax(top, brk, 0.012f + 0.014f * worn), smax((p.z - c.z1 + 0.45f * (p.y - c.y) + wob) * 0.90f, (c.z0 - p.z) * 0.95f + wob, 0.02f), 0.012f);
		if (e < d) { d = e; if (on) *on = 100 + k; if (over) *over = top; }
	}
	return d;
}
static const float SLOT = 0.250f;                                         // 踩的那层硬石头有多厚：再往下是掏空的软层
static float steps(v3 p, int* on, float* over) {
	float d = 9.0f, o = 9.0f; const float t = deep_in(p);
	for (int i = 0; i < NS; i++) {
		const float L0 = i ? STEP[i - 1].nose : -1.0f;
		if (p.x > STEP[i].nose + 0.55f || p.y > STEP[i].y + 0.62f) continue;
		if (i > 0 && p.x < L0 - 1.15f && p.y < STEP[i].y - 0.30f) break;      // 上头那几级已经把这儿占了
		for (int r = 0; r < NR; r++) {
			if (ONE[i] ? r != 1 : r == 1) continue;                         // 当中那一溜是凿出来的，见 hewn
			v3 q = p; float v;
			if (i == SLID && r == 0) {                                      // 溜下去的那块：左头跟上一级断开了，还转了一点
				q = p - DIP * SLIP; q = V(6.0f, 0, 0.3f) + roty(q - V(6.0f, 0, 0.3f), 0.070f); q.y += 0.055f * (q.x - 5.7f);
				v = ledge(q, i, r, &o);
				v = smax(v, -(dot(q - V(L0 + 0.045f, STEP[i].y + 0.05f, 0.3f), norm(V(1.0f, -0.62f, 0.05f))) + 0.020f * facets(q, 0.24f, 1636)), 0.012f);
				v = smax(v, deep_in(q) - SLOT + 0.020f, 0.02f);
			} else v = ledge(q, i, r, &o);
			if (v < d) { d = v; if (on) *on = i * 10 + r; if (over) *over = o; }
		}
	}
	d = smax(d, t - SLOT + 0.012f * gn(p * 4.0f, 1637), 0.020f);
	int k = -1; float v = 9.0f; const float h = smax(hewn(p, &k, &v), t - 0.42f, 0.02f);
	if (h < d) { d = h; if (on) *on = k; if (over) *over = v; }
	return d;
}
static inline float in_strip(v3 p) { return step01(0.62f, 0.45f, std::fabs(p.z + 0.06f)) * step01(-0.30f, -0.20f, p.y - (R0 - clampf(p.x, R0, R1)) * (-RISE / (R1 - R0))) * step01(2.2f, 2.5f, p.x) * step01(7.5f, 7.3f, p.x); }      // 脚走的那一溜：尖不能崩掉太多
static float rock(v3 p) {
	float d = steps(p, nullptr, nullptr);
	float b = beds(p);
	b = smax(b, -2.62f - p.z + 0.06f * gn(p * 1.3f, 1638), 0.05f);
	// 底下的石层不许高过踩的那一面：平台和底下平地是横着切过石层的
	float cap = p.x < 2.7f ? p.y + mix(0.030f, 0.095f, step01(1.95f, 2.25f, p.x)) + 0.02f * gn(p * V(1.5f, 0, 1.5f), 1639) : p.x > 7.2f ? p.y - RISE + 0.10f : -9.0f;
	d = std::fmin(d, smax(b, cap, 0.02f));
	// 磕碰：棱上
	d += (0.018f * std::fmax(chips(p, 0.13f, 1641), 0.0f) * step01(-0.02f, 0.01f, d) + 0.007f * chips(p, 0.050f, 1642) * step01(-0.015f, 0.005f, d)) * mix(1.0f, 0.45f, in_strip(p));
	// 两头收进路基里
	d = smax(d, std::fmin(dot(p - V(0.62f, -0.30f, 1.0f), norm(V(-0.90f, 0.40f, 0.14f))) + 0.05f * facets(p, 0.30f, 1643), p.y + 0.70f + 0.06f * facets(p, 0.30f, 1645)), 0.03f);      // 路基底下的石层一直铺到接缝
	return smax(d, dot(p - V(7.56f, RISE - 0.20f, 0.96f), norm(V(0.872f, 0.310f, 0.300f))) + 0.05f * facets(p, 0.30f, 1644), 0.02f);
}
static float dig(v3) { return 0.0f; }
static float cut(v3 p) { return std::fmax(0.95f - p.x, p.x - 7.24f); }                // 当中没有土，整个是石头
static float extra(v3 p, int* k) { *k = 4; return rock(p); }
#define OWN_PREPARE
#include "way.hpp"
extern "C" void prepare() {
	if (form_only(base)) return;
	auto mid = [](v3 p) { return step01(0.50f, 0.80f, p.x) * step01(7.60f, 7.35f, p.x); };
	auto seam = [](v3 p) { return step01(0.02f, 0.16f, std::fabs(p.x - 4.0f)); };                     // 两半截对接的地方两边各算各的，零头要一样，不许冲
	fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, 3.2f);
	std::vector<float> was = G.a;
	no_fins(G, 0.010f);
	knock(G, 700, 0.020f, 0.100f, 161, [&](v3 p, v3 n) { return mid(p) * seam(p) * (n.y > -0.5f ? 1.0f : 0.3f) * mix(1.0f, 0.30f, in_strip(p)); });
	soften(G, 3, 0.45f, [](v3) { return 1.0f; });
	erode(G, 120000, 240, 0.00010f, 0.0150f, 0.24f, 0.45f, 162, [&](v3 p, v3 n) { return mid(p) * seam(p) * step01(-0.4f, 0.0f, n.y) * step01(0.97f, 0.80f, n.y); });
	soften(G, 1, 0.35f, [](v3) { return 1.0f; });
	redistance(G, 4);
	knock(G, 460, 0.012f, 0.055f, 163, [&](v3 p, v3) { return 0.55f * mid(p) * seam(p) * mix(1.0f, 0.6f, in_strip(p)); }, true);
	#pragma omp parallel for schedule(static)
	for (int k = 0; k < G.nz; k++) for (int j = 0; j < G.ny; j++) for (int i = 0; i < G.nx; i++) {                   // 两头挨着石板路的地方原样放回去
		float x = G.o.x + i * G.h, w = step01(0.10f, 0.50f, x) * step01(7.92f, 7.50f, x);
		float& a = G.a[((size_t)k * G.ny + j) * G.nx + i];
		if (w < 1.0f) a = mix(was[((size_t)k * G.ny + j) * G.nx + i], a, w);
	}
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float walk(v3 p);
static float foot_worn(v3 p) { return worn_z(p.z); }
static float FRESH(v3 p) { return 0.45f * SCAR.at(p); }
#define FOOT(p) ((p).y + 3.56f)                                       // 水面在这儿：贴着水的一道长苔
static const float LOW = 0.20f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#define ROCK_BED(p) (-deep_in(p))
#define ROCK_LIP(p) (-over_tread(p))
// 背着光的立面常年淌水，长满了黑苔，只有新崩的茬口和层面的沿口露着石头本来的颜色
#define LAST_COAT(p, n, c) black_face(p, n, c)
static float over_tread(v3 p);
static void black_face(v3 p, v3 n, Paint& c);
#include "stonework.hpp"
static float over_tread(v3 p) {
	float o = 9; int on = -1; steps(p, &on, &o);
	if (on < 0) return -0.5f;
	if (on >= 100) return (on > 100 && p.x < NICK[on - 101].x - 0.04f) || std::fabs(o) > 0.5f ? -0.5f : o;
	const int i = on / 10, r = on % 10;
	if (i && p.x < STEP[i - 1].nose + NOSE[r][i - 1] - 0.06f) return -0.5f;      // 埋在上一级底下的那一段不是踏面
	return std::fabs(o) < 0.5f ? o : -0.5f;
}
static float walk(v3 p) {
	if (AT.kind == 3) return AT.e.y - BLOCK[AT.id].half.y;
	if (AT.kind != 4) return p.y - ramp(p.x);
	const float o = over_tread(p);
	return o > -0.10f ? o * 0.25f : o;                                    // 雨和磕碰让面低了几厘米，还算踏面
}
static void black_face(v3 p, v3 n, Paint& c) {
	if (AT.kind != 4 && AT.kind != 3) return;
	const float turned = step01(0.62f, 0.10f, n.y + 0.10f * gn(p * 9.0f, 1651)), bare = std::fmax(step01(0.18f, 0.42f, gn(p * V(1.6f, 2.6f, 1.6f), 1652) + 0.30f * gn(p * 8.0f, 1653)), 0.8f * SCAR.at(p));
	const float k = turned * mix(1.0f, 0.74f, bare);
	c.alb = c.alb * mix(1.0f, 0.33f, k); c.rough = mix(c.rough, 0.88f, 0.7f * k);
	// 踏面朝天，又往右下歪，正好冲着逆光，湿了会亮成一片，抢人：压暗、压糙，朝镜头收一点，只在脚磨过的那一溜留一点滑
	const float sky = step01(0.45f, 0.75f, n.y), foot = worn_z(p.z) * step01(-0.05f, 0.0f, walk(p));
	LEANING = mix(0.32f, 0.22f, foot) * sky * step01(-0.12f, -0.03f, walk(p));
	c.alb = c.alb * mix(1.0f, 0.55f, sky); c.rough = mix(c.rough, mix(0.90f, 0.74f, foot), sky); c.damp *= mix(1.0f, mix(0.35f, 0.70f, foot), sky);
}
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), -3.76f - p.y);          // 泡在水里的底不要
	}
}
