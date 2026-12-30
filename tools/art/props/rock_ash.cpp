// 灰埋了半截的石头：枯灰岗上的一块石头，层是立着斜的，右头齐齐断成一面陡壁。风从右头来，灰绕过石头落在背风的左边，越积越长，拖成一条坡，一直埋到石头的肩膀。
// 坡顶是一条薄薄的脊，弯着往左走，一路低下去；雨不停地砸，灰面上全是小坑，结了一层壳。当中塌下来一块，断口朝右，看得见灰是一层一层落下来的：深一层浅一层。
// 影子：右头一面陡壁，壁脚隔着一道空当是一条低坎；顶上几个往右翘的石头尖；往左一条长坡，坡当中掉下去一级，再往左又露出一小块石头。
// 坡别堆成圆包（像坟），别跟石头一样高地裹上去（像一头趴着的兽）；石头的尖要露出来一大截，灰的脊要利。
#include "core.hpp"
static const box BOX = {{-1.80f, -0.12f, -1.02f}, {1.80f, 1.12f, 1.14f}};
#include "erode.hpp"

static const plane H[] = {                                                                   // 右头那块：立着的层，往右上挑
	side(1.0f, 0.10f, 0.12f, 0.520f), side(0.80f, -0.10f, 0.60f, 0.560f), side(-1.0f, 0.10f, 0.20f, 0.640f), side(-0.42f, 0.90f, 0.10f, 0.420f), side(0.36f, 0.93f, -0.05f, 0.540f), side(-0.20f, 0.36f, 0.91f, 0.470f),
	side(0.10f, 0.10f, -1.0f, 0.460f), side(0.70f, 0.20f, -0.68f, 0.520f), side(0.0f, -1.0f, 0.0f, 0.620f),
};
static const plane H2[] = {                                                                  // 左边露出来的那一小块
	side(1.0f, 0.34f, 0.10f, 0.200f), side(-0.86f, 0.50f, 0.10f, 0.230f), side(0.10f, 0.40f, 0.91f, 0.200f), side(0.0f, 0.30f, -0.95f, 0.220f), side(-0.10f, 1.0f, 0.0f, 0.230f), side(0.0f, -1.0f, 0.0f, 0.300f), side(0.56f, 0.80f, 0.20f, 0.235f),
};
static const v3 ONE = {0.660f, 0.400f, -0.060f}, TWO = {-0.800f, 0.205f, 0.150f};
static inline float lie0(v3 p) { return 0.80f * p.y - 0.58f * p.x + 0.12f * p.z + 0.020f * gn(p * 1.6f, 71); }      // 层往右上挑，三十五度
static float rock(v3 p) {
	v3 w = V(gn(p * 1.7f, 1), 0.6f * gn(p * 1.7f + V(31, 0, 0), 2), gn(p * 1.7f + V(0, 47, 0), 3)) * 0.045f;
	float a = hull(into(p - ONE, 0.16f, 0.0f, 0.0f) + w, H, 9, 0.020f), b = hull(into(p - TWO, -0.30f, 0.0f, 0.06f) + w, H2, 7, 0.014f), d = std::fmin(a, b);
	if (d > 0.35f) return d;
	d -= 0.062f * strata(lie0(p) + 1.0f, p, 0.140f, 29, 0.90f, 0.10f) + 0.016f * strata(lie0(p) + 1.02f, p, 0.052f, 22, 0.40f);      // 硬层往外伸，顶上就成了一排往右翘的尖
	d += 0.030f * facets(p, 0.36f, 23) + 0.012f * facets(p + V(3, 0, 0), 0.13f, 24);
	return d;
}
// 灰：脊在哪（z）、多高，都是 x 的函数；后头照灰自己站得住的坡度往下落，前头那面浇了雨缓一截
static inline float crest_z(float x) { return -0.060f + 0.130f * std::sin(1.9f * x + 0.5f) + 0.030f * std::sin(5.3f * x); }
static inline float crest_y(float x) {
	float u = sat((x + 1.70f) / 1.90f), y = 0.690f * std::pow(u, 1.10f);                          // 从左头 0 爬到石头肩膀，绕到石头跟前就低下去
	return y * (1.0f - 1.12f * step01(-0.02f, 1.16f, x));
}
static float slump(v3 p) {                                                                   // 塌掉的那一块：断口的面在哪（负的在塌掉的那边）。断口朝右、朝跟前，弯的
	float e = (p.x + 0.330f) - 0.42f * (p.z - 0.05f) + 0.050f * gn(V(p.x * 4.0f, p.y * 3.0f, p.z * 4.0f), 41) + 0.016f * gn(p * V(14.0f, 6.0f, 14.0f), 42);
	return e;
}
static float ash_top(v3 p, bool cut) {
	// 左头那条尾巴往跟前摊得缓，逆光擦得着，是亮的；靠着石头这截陡，整面背光，只有脊上一道亮边
	const float tail = step01(-0.62f, -1.02f, p.x), z = p.z - crest_z(p.x);
	float y = crest_y(p.x) - (z > 0 ? mix(0.740f, 0.250f, tail) * z - mix(0.16f, 0.0f, tail) * z * z + tail * 1.2f * std::pow(std::fmax(z - 0.42f, 0.0f), 1.3f) : -0.700f * z);
	y += 0.020f * gn(V(p.x * 2.2f, 0.5f, p.z * 2.6f), 43) + 0.008f * gn(V(p.x * 6.0f, 0.5f, p.z * 6.0f), 44);
	if (cut) {                                                                              // 塌下去的那块：断口右边低一级，往前淌出一条舌头
		float e = slump(p), in = step01(0.0f, 0.05f, e) * step01(0.62f, 0.34f, e) * step01(-0.10f, 0.02f, z) ;
		y -= 0.150f * in * step01(0.70f, 0.26f, z);
	}
	return y;
}
// 迎风的右头：风撞上石头往下翻，灰站不到石头跟前，隔着一道空当堆起一条低低的坎，绕着石头脚弯过去。它朝着光，是这件里最亮的灰
static float bank(v3 p) {
	const float r = hull(into(V(p.x, 0.10f, p.z) - ONE, 0.16f, 0.0f, 0.0f), H, 9, 0.14f) + 0.055f * gn(p * V(1.9f, 0, 1.9f), 57) + 0.042f * gn(p * V(5.0f, 0, 5.0f), 59) + 0.012f * gn(p * V(15.0f, 0, 15.0f), 61), a = std::atan2(p.z + 0.10f, p.x - 0.45f);      // a：0 正右，往跟前是正
	const float h = 0.158f * step01(1.02f, 0.42f, std::fabs(a - 0.52f)) * (1.0f + 0.30f * gn(p * V(2.1f, 0, 2.1f), 58)), at = 0.150f + 0.05f * a;      // 坎要长、要矮、顶上平着走：尖尖的一小堆是坟。只堆在跟前这半边，绕到后头合成一圈，当中一个黑坑，是个水盆
	return h - (r < at ? 0.95f * (at - r) : 0.37f * std::pow(std::fmax(r - at - 0.02f, 0.0f), 0.90f)) - 0.012f - 0.09f * sqr(std::fmax(p.x - 1.36f, 0.0f) / 0.38f) + 0.020f * gn(p * V(3.6f, 0, 3.6f), 60);
}
static float ash_d(v3 p) {
	float d = (p.y - ash_top(p, true)) * 0.78f;
	if (p.x > 0.55f) d = smin(d, (p.y - bank(p)) * 0.70f, 0.02f);
	float r = std::sqrt(sqr((p.x + 0.02f) / (p.x < -0.02f ? 1.72f : 1.70f)) + sqr((p.z - 0.04f) / 0.98f)) + 0.09f * gn(p * V(2.6f, 0, 2.6f), 45);
	// 脚下：摊平、收没
	float skirt = (p.y - (0.030f * step01(1.02f, 0.70f, r) + 0.010f * gn(p * V(5.0f, 0, 5.0f), 46) - 0.040f * step01(0.86f, 1.06f, r))) * 0.90f;
	return smin(d, skirt, 0.10f);
}
static float base(v3 p) { return std::fmin(rock(p), ash_d(p)); }
static bool is_ash(v3 p) { return ash_d(p) < rock(p); }
static float lie(v3 p) { return lie0(p) + 1.0f; }
static float torn(v3 p) { return is_ash(p) ? 1.0f : 0.70f; }                                  // 石头少磨一点：斜着的层是这件的脸，磨秃了就剩一坨
struct lane { float x, z, dx, dz, w, deep; };                                                  // 雨沟三道，都窄；一冲多，斜层就看不见了
static const lane LANE[] = {{0.820f, 0.060f, 0.99f, 0.10f, 0.050f, 0.90f}, {0.900f, -0.220f, 0.98f, -0.16f, 0.028f, 0.60f}, {0.520f, 0.200f, 0.16f, 0.98f, 0.026f, 0.50f}};
static float gutter(v3 p) {
	if (is_ash(p)) return 0.0f;
	float w = 0, bend = 0.035f * gn(V(p.x * 3.0f, p.y * 3.0f, p.z * 3.0f), 35);
	for (const lane& k : LANE) { float ex = p.x - k.x, ez = p.z - k.z, on = ex * k.dx + ez * k.dz, off = std::fabs(-ex * k.dz + ez * k.dx + bend); w = std::fmax(w, k.deep * step01(1.15f * k.w, 0.55f * k.w, off) * step01(-0.10f, 0.02f, on)); }
	return w;
}
extern "C" void prepare() {
	if (form_only(base)) return;
	wear w; w.seed = 53; w.fin = 0.012f; w.old = 150; w.old_hi = 0.060f; w.soft = 1; w.drizzle = 0.00005f; w.leaf = 0.0030f; w.crumb = 0.0032f; w.gut = 0.00016f;
	w.chips = 0; w.foot = 0.06f; w.share = 0; w.least = 200;
	weather(base, lie, torn, gutter, w);
	no_pans(G, 0.005f, 0.30f, is_ash);
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
static float fresh(v3) { return 0.0f; }
static const v3 DIP = norm(V(-0.58f, 0.80f, 0.12f));                                           // 层朝哪边：顺着层裂开几道，斜着的黑线就是它们
static const crack CRACK[] = {{norm(V(0.94f, 0.10f, 0.30f)), 0.700f, 0.050f, 0.5f, 141}, {DIP, -0.250f, 0.012f, 0.9f, 151}, {DIP, -0.115f, 0.014f, 0.45f, 152}, {DIP, 0.045f, 0.012f, 0.8f, 153}, {DIP, 0.185f, 0.014f, 0.5f, 154}, {DIP, 0.560f, 0.012f, 0.7f, 155}, {DIP, 0.690f, 0.012f, 0.5f, 156}};
static const seam SEAM[] = {{9.0f, 0.012f, 0.013f, 171}};
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 0.420f, 0.040f, 0.90f, 0.30f, 1}, {1, 0.640f, 0.014f, 0.95f, 0.38f, 2}};
static float crown(v3 p) { return step01(0.50f, 0.90f, p.y); }
static float sore(v3 p) { return 0.5f; }
static const float FILM = 0.4f;
static const float PITS = 0.8f;
#define DENT 0.5f
#define WETROUGH 0.45f
#define OWN_SKIN
#include "limestone.hpp"
// 雨砸的坑：一个一个小碗，沿口鼓一圈；大的稀，小的密，朝天的面上才有
static float pock(v3 p, float many, int s, float share, float* in) {
	cell c = worley(V(p.x, 0.5f * p.y, p.z) * many + V(gn(p * 30.0f, s + 1), 0, gn(p * 30.0f, s + 2)) * 0.12f, s, 0.95f); float r = 0.22f + 0.20f * rnd(mixh(c.id + 7)), q = c.f1 / r; *in = step01(1.0f, 0.6f, q);
	if (rnd(c.id) > share) { *in = 0; return 0.0f; }
	return r / many * (0.36f * std::fmax(1.0f - q * q, 0.0f) - 0.06f * bell(q - 1.15f, 0.25f));
}
static inline float layers(v3 p) { float y = p.y + 0.02f * gn(p * V(2.0f, 1.0f, 2.0f), 47) + 0.05f * p.x; return 0.6f * gn(V(0.5f, y * 46.0f, 0.5f), 48) + 0.4f * gn(V(3.5f, y * 120.0f, 1.5f), 49); }
static float cutface(v3 p, v3 n) { return step01(0.72f, 0.45f, n.y); }                       // 断口上（1）看得见一层一层
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.04f || d < -0.04f) return d;
	if (!is_ash(p)) return rock_skin(p);
	const float h = 0.012f; v3 n = norm(V(body(p + V(h, 0, 0)) - body(p - V(h, 0, 0)), body(p + V(0, h, 0)) - body(p - V(0, h, 0)), body(p + V(0, 0, h)) - body(p - V(0, 0, h))));
	float a, b, up = 1.0f - cutface(p, n), g = d + 0.0020f * fbm(p * 14.0f, 4, 163, 0.55f) + 0.0006f * fbm(p * 80.0f, 2, 162, 0.6f);
	g += up * (pock(p, 13.0f, 821, 0.10f, &a) + pock(p, 27.0f, 831, 0.60f, &b));
	return g - (1.0f - up) * 0.0042f * layers(p);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	const float facing = step01(0.02f, 0.32f, dot(n, V(0.45f, 0.55f, -0.70f)));                  // 朝光的（1）还是背光的（0）：背光那面两样都黑，颜色得拉开了给，朝光的照平常
	if (!is_ash(p)) { Paint r = rock_paint(p, n, flow, ao, cave, edge); r.alb = r.alb * mix(0.38f, 0.54f, facing); return r; }      // 石头压暗，灰提亮，不然两样粘成一块
	Paint c; float a, b, cut = cutface(p, n); pock(p, 13.0f, 821, 0.10f, &a); pock(p, 27.0f, 831, 0.60f, &b);
	float t = 0.600f * (1.0f + 0.22f * fbm(p * 5.0f, 3, 191) + 0.20f * gn(p * 90.0f, 192)) * (1.0f + 0.5f * edge) * mix(1.0f, 0.45f, cave);
	t *= mix(1.0f - 0.22f * a - 0.12f * b, 1.0f + 0.85f * layers(p), cut);
	t *= mix(0.22f, 1.0f, step01(0.030f, 0.150f, p.y + 0.055f * gn(p * V(5.0f, 0, 5.0f), 194) + 0.030f * gn(p * V(17.0f, 0, 17.0f), 195)));      // 脚下吃饱了水，黑一圈，跟泥地接得上
	t = std::fmin(t * mix(1.55f, 1.0f, facing), 0.88f);
	c.alb = V(1.0f, 0.99f, 0.97f) * t;
	c.rough = 0.97f; c.damp = 0.10f + 0.10f * a;                                              // 灰吃水，湿了也是哑的：写湿了反光，脚下反而亮一圈
	return c;
}
#include "kernels.hpp"
