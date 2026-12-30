// 悬着的石阶：山沟改了道，从石阶底下钻过去，土全带走了；踏步石一块咬着一块，卡在两头当中没掉，往下坠了一掌，底下透着天。四米升两米。
// 谁做的：开山路的石匠，踏步石又长又厚，每一块的前沿都压在下一块的后背上，跟搭瓦一样。怎么坏的：水把路基掏穿了；第六级从当中断开，朝镜头的半截掉在沟底，裂口里也透着天。
// 看点：一串石头往下坠着，底下一个大亮洞，左边矮右边高；右边那面断坎一人多高，石头一层一层龇着，几条老根垂在洞口。后头的地在这儿要留个口子，天才透得出来。
#define TAME
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.80f}};
static const int VAR = 37;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.58f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const int STEPS = 11, SNAPPED = 5;
static inline float sag(float i) { const float t = sat((i - 1.8f) / 6.8f); return -0.150f * std::pow(std::sin(3.14159265f * t), 1.35f); }
static inline float top_at(int i) { return 0.186f + 0.1815f * i + sag((float)i); }
// 洞口两边：贴着踏步底下的那几层还一层一层往外探着，托住了两头；底下掏进去。左边矮，脚下淤着一堆；右边高
static inline float left_side(float y) { return 1.12f + 0.40f * step01(0.02f, 0.34f, y) + 0.36f * sqr(step01(-0.12f, -0.56f, y)); }
static inline float right_side(float y) { return 2.96f + 0.08f * bell(y - 0.55f, 0.30f) - 0.44f * step01(0.70f, 1.12f, y) - 0.42f * sqr(step01(0.10f, -0.52f, y)); }
static std::vector<block> make() {
	std::vector<block> q; int id = 700;
	for (int i = 0; i < STEPS; i++) {
		const bool hangs = i >= 3 && i <= 7; const float x0 = 0.400f + 0.300f * i, w = 0.470f + 0.030f * (rnd1(i, 1901) - 0.5f), h = 0.104f + 0.010f * (rnd1(i, 1902) - 0.3f), y = top_at(i);
		const float roll = 0.45f * (sag(i + 0.5f) - sag(i - 0.5f)) / 0.30f + (hangs ? 0.085f : 0.012f) * (rnd1(i, 1903) - 0.5f);
		v3 at = V(x0 + w * 0.5f, y - h, 0.010f + (hangs ? 0.050f : 0.030f) * (rnd1(i, 1904) - 0.5f)), half = V(w * 0.5f, h, 0.985f + 0.040f * (rnd1(i, 1905) - 0.5f)); float snap = 0.0f;
		if (i == SNAPPED) { half.z = 0.670f; at.z = -0.300f; snap = 0.17f; }
		q.push_back({at, half, (hangs ? 0.040f : 0.014f) * (rnd1(i, 1906) - 0.5f), 0.026f + (hangs ? 0.030f : 0.0f) * (rnd1(i, 1907) - 0.5f), roll, id++, 0.30f + 0.12f * rnd1(i, 1908), i % 3 == 0 ? 2 : 1, 0, 0.90f + 0.20f * rnd1(i, 1909), 0.024f, snap, 0.012f, i == 7 ? -0.30f : 0.0f});
	}
	// 断下来的半截，斜插在沟底；还有一块从左边坎上翻下来的
	q.push_back({V(1.860f, -0.330f, 0.800f), V(0.232f, 0.100f, 0.350f), 0.34f, 0.05f, -0.46f, id++, 0.36f, 2, 0, 1.06f, 0, 0.14f, 0.014f, 0});
	q.push_back({V(1.500f, -0.420f, 1.180f), V(0.170f, 0.090f, 0.150f), -0.50f, 0.16f, 0.24f, id++, 0.80f, 2, 0, 0.74f, 0, 0, 0.018f, 0});
	// 两头的坎：毛石一层压一层，层厚不匀，靠洞口的那一头长一块短一块地龇着
	for (int side = 0; side < 2; side++) {
		float y = -0.56f;
		for (int row = 0; row < 26; row++) {
			const float hr = 0.052f + 0.034f * rnd1(row + side * 50, 1911), cy = y + hr; y += 2.0f * hr + 0.004f; if (cy > 1.75f) break;
			const float edge = side ? right_side(cy) : left_side(cy), jut = 0.13f * (rnd1(row + side * 50, 1912) - 0.45f);
			float x = side ? edge + jut : edge + jut;
			for (int k = 0; k < 9; k++) {
				const int s = side * 4000 + row * 40 + k; const float w = 0.17f + 0.27f * std::pow(rnd1(s, 1913), 1.3f), cx = side ? x + w * 0.5f : x - w * 0.5f; x += side ? w + 0.008f : -(w + 0.008f);
				if (side ? cx > 3.74f : cx < 0.46f) break;
				const float under = 0.186f + 0.1815f * (cx - 0.40f) / 0.300f - 0.190f, deep = under - cy;
				if (deep < hr * 0.55f || deep > (side ? 1.62f : 0.86f)) continue;
				if (rnd1(s, 1914) < 0.09f && deep > 0.25f) continue;                 // 掉了的，留个黑窟窿
				const float back = side ? 0.10f * sqr(step01(0.30f, 1.30f, deep)) : 0.05f * step01(0.3f, 0.9f, deep);                   // 坎往外撇一点：底下比上头靠前
				q.push_back({V(cx, cy, 0.770f + back + 0.060f * (rnd1(s, 1915) - 0.5f) + 0.05f * bell(deep - 0.70f, 0.35f) * side), V(w * 0.5f - 0.004f, hr - 0.002f, 0.180f + 0.05f * rnd1(s, 1916)), 0.10f * (rnd1(s, 1917) - 0.5f), 0.06f * (rnd1(s, 1918) - 0.5f), 0.05f * (rnd1(s, 1919) - 0.5f), id++, 0.72f + 0.20f * rnd1(s, 1920), rnd1(s, 1921) < 0.4f ? 2 : 1, 0, 0.56f + 0.26f * rnd1(s, 1922), 0, 0, 0.014f, 0});
			}
		}
	}
	// 还夹在踏步底下没掉的几块，两头的腋窝里多，当中一块也没有
	const float C[7][6] = {{1.560f, 0.440f, 0.600f, 0.090f, 0.050f, 0.4f}, {1.600f, 0.450f, 0.100f, 0.110f, 0.056f, -0.3f}, {1.700f, 0.520f, 0.660f, 0.050f, 0.036f, 1.0f}, {2.560f, 0.990f, 0.600f, 0.080f, 0.050f, -0.5f}, {2.520f, 0.980f, 0.050f, 0.090f, 0.050f, 0.6f}, {2.470f, 0.965f, 0.690f, 0.046f, 0.034f, 0.2f}, {1.460f, 0.300f, 0.720f, 0.060f, 0.044f, 1.2f}};
	for (int i = 0; i < 7; i++) q.push_back({V(C[i][0], C[i][1], C[i][2]), V(C[i][3], C[i][4], C[i][3] * 1.1f), C[i][5], 0.3f * (rnd1(i, 1931) - 0.5f), 0.5f * (rnd1(i, 1932) - 0.5f), id++, 0.85f, 2, 0, 0.60f + 0.2f * rnd1(i, 1933), 0, 0, 0.012f, 0});
	// 沟底：滚下来的、水冲来的
	for (int i = 0; i < 15; i++) {
		const float r = 0.040f + 0.085f * std::pow(rnd1(i, 1941), 2.0f), x = 1.46f + 1.20f * rnd1(i, 1942), z = -0.85f + 2.30f * rnd1(i, 1943);
		q.push_back({V(x, -0.465f + r * 0.30f - 0.05f * (z > 0.9f), z), V(r * (1.1f + 0.5f * rnd1(i, 1944)), r * (0.55f + 0.3f * rnd1(i, 1945)), r), 6.28f * rnd1(i, 1946), 0.4f * (rnd1(i, 1947) - 0.5f), 0.4f * (rnd1(i, 1948) - 0.5f), id++, 0.80f, 2, 0, 0.56f + 0.24f * rnd1(i, 1949), 0, 0, 0.012f, 0});
	}
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
// 垂在洞口的老根：右边坎里头长出来的，几条粗的，断头是撕开的
static const v3 K0[] = {V(2.86f, 0.98f, 0.72f), V(2.66f, 0.90f, 0.86f), V(2.58f, 0.66f, 0.83f), V(2.60f, 0.40f, 0.87f), V(2.50f, 0.16f, 0.84f)};
static const v3 K1[] = {V(2.62f, 1.00f, 0.80f), V(2.44f, 0.90f, 0.84f), V(2.36f, 0.72f, 0.87f), V(2.39f, 0.54f, 0.85f)};
static const v3 K2[] = {V(3.10f, 0.98f, 0.52f), V(2.84f, 0.80f, 0.46f), V(2.78f, 0.46f, 0.50f), V(2.84f, 0.12f, 0.46f), V(2.80f, -0.10f, 0.50f)};
static const v3 K3[] = {V(1.10f, 0.26f, 0.76f), V(1.32f, 0.16f, 0.84f), V(1.38f, -0.04f, 0.86f), V(1.36f, -0.18f, 0.84f)};
static const v3 K4[] = {V(2.59f, 0.56f, 0.84f), V(2.69f, 0.42f, 0.90f), V(2.68f, 0.28f, 0.93f)};
static const strand STRAND[] = {{K0, 5, 0.026f, 0.010f, 10, 1951}, {K1, 4, 0.015f, 0.009f, 10, 1952}, {K2, 5, 0.022f, 0.009f, 10, 1953}, {K3, 4, 0.016f, 0.009f, 10, 1954}, {K4, 3, 0.012f, 0.008f, 10, 1955}};
static const bool STRUNG = (string_up(STRAND, 5, 0.40f), true);
static float cut(v3 p) {
	const float x = p.x + 0.050f * gn(V(p.y * 2.2f, 0.5f, p.z * 1.8f), 1961) + 0.020f * gn(V(p.y * 7.0f, 0.5f, p.z * 6.0f), 1962), floor_ = -0.500f + 0.080f * gn(V(p.x * 1.6f, 0.5f, p.z * 1.4f), 1963) + 0.030f * gn(V(p.x * 5.0f, 0.5f, p.z * 5.0f), 1964) + 0.10f * sqr((p.x - 1.98f) / 0.70f) - 0.05f * step01(0.6f, 1.3f, p.z);
	return std::fmax(std::fmax(left_side(p.y) + 0.10f - x, x - right_side(p.y) + 0.05f), floor_ - p.y);                    // 土比石头多退进去一掌，石头才龇得出来
}
static float dig(v3 p) { const float y = p.y - (p.x - R0) / (R1 - R0) * RISE; return 0.66f * step01(2.70f, 2.86f, p.x) * step01(-1.72f, -1.45f, y) * step01(-0.44f, -0.62f, y) + 0.30f * step01(1.50f, 1.24f, p.x) * step01(-0.98f, -0.76f, y) * step01(-0.44f, -0.62f, y); }
static float extra(v3 p, int* k) { *k = 10; return cords(p, 0.10f).d; }
#define PLUG 0.20f
#define GULLY 0.6f
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.08f, 0.48f); }
static float FRESH(v3 p) { return 0.40f * step01(0.16f, 0.05f, std::fabs(p.z - 0.33f)) * step01(0.30f, 0.24f, std::fabs(p.x - (0.40f + 0.30f * SNAPPED + 0.235f))) * step01(0.80f, 0.90f, p.y); }          // 断茬新一点
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.02f, 0.024f, 0.46f, 0.10f, 1}, {1, 3.18f, 0.034f, 1.66f, 0.90f, 2}, {1, 3.42f, 0.020f, 1.80f, 1.30f, 3}};
static float extra_skin(v3 p, float d, int) { on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { on_cord o = cords(p); return o.which < 0 ? Paint{V(0.06f, 0.055f, 0.05f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < STEPS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), -0.665f - p.y);
	}
}
