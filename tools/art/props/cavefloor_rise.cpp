// 洞里的干地·往上一段：四米里头升一米二。老岩层一级一级往右高上去，长一级短一级，沿儿断得参差；
// 多少双脚从上头走过去，把岩层磨出一道凹槽，槽是弯的，先贴着后头走，到半腰拐到前头，再拐回来；槽里的石头磨圆了，发亮，台阶的棱到槽里就没了，填着踩实的土。
// 前头是断开的岩层，一层一层看得见，底下的探出来，上头的缩进去。左右两头各留半米平的，接得上别的干地。原点在左头走的面上：左头高 0，右头高 1.2。
#include "core.hpp"
static const box BOX = {{-2.14f, -1.02f, -1.36f}, {2.14f, 1.98f, 1.90f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_crag.hpp"
#define OWN_TURN
#define SQUASH 0.22f
#include "cave_scan.hpp"
static inline float ring_(float x, float f, float z, int s) { const float r = f * 0.6366f, a = 1.5707963f * x; return gn(V(std::cos(a) * r, z * f + s * 2.7f, std::sin(a) * r), s); }
static float bed(v3 p) { return p.y - 0.030f * p.x + 0.03f * gn(p * 0.7f, 71) + 0.010f * gn(p * 2.3f, 72); }
static const float UP = 1.2f;                                                       // 一共升多少
static inline float walk(float x) { return UP * sat((x + 1.5f) / 3.0f); }                // 人的脚走的那条线：头尾各平半米，当中一条直坡
static inline float slope_(float x) { return x > -1.5f && x < 1.5f ? 1.077f : 1.0f; }
static inline float path_z(float x) { return -0.10f + 0.27f * std::sin(1.9f * x + 0.5f) * step01(2.0f, 1.3f, std::fabs(x)) + 0.05f * gn(V(x * 1.4f, 0.3f, 0.7f), 45); }          // 槽心：弯着走
// ---------------- 一级一级的岩层 ----------------
struct step_ { float x, y, skew, f; };                                               // 这一级从哪儿开始、面有多高、沿儿斜多少、前头断在哪
static const step_ ST[] = {{-9.0f, 0.005f, 0.0f, 0.86f}, {-1.56f, 0.175f, 0.22f, 1.45f}, {-1.14f, 0.290f, -0.30f, 1.42f}, {-0.84f, 0.520f, 0.16f, 1.34f}, {-0.28f, 0.625f, -0.24f, 1.30f}, {0.00f, 0.860f, 0.34f, 1.20f}, {0.56f, 1.030f, -0.20f, 1.14f}, {0.98f, 1.205f, 0.14f, 1.06f}};
static const int STEPS = 8;
// 后头的石头比路高一两级（同一层早一截就出来了），前头的低一截，不挡脚；左右两头收回来，好接别的
static inline float riser_x(float z, int i) {
	const float back_ = 0.42f * step01(-0.42f, -0.62f, z + 0.05f * gn(V(z, i * 1.9f, 1.3f), 44)) + 0.48f * step01(-0.84f, -0.98f, z + 0.10f * (rnd1(i, 43) - 0.5f)), front_ = 0.34f * step01(0.36f, 0.72f, z);
	return ST[i].x + ST[i].skew * z * 0.6f + 0.17f * gn(V(z * 1.1f, i * 1.9f, 0.3f), 46) - 0.05f + 0.05f * gn(V(z * 3.6f, i * 1.9f, 0.3f), 47) - back_ + front_;
}
static float ledges(v3 p) {
	float d = 9.0f;
	const float st = strata(bed(p), p, 0.085f, 74, 0.7f);
	for (int i = 0; i < STEPS; i++) {
		const step_& s = ST[i];
		if (p.y > s.y + 0.35f) continue;
		const float below = s.y - p.y, fc = facets(p * V(1, 0.8f, 1) + V(0, 0, i * 1.7f), 0.30f, 75 + i), chip_ = 0.014f * facets(p, 0.10f, 65);
		const float side = i ? (riser_x(p.z, i) - p.x + 0.035f * fc + 0.030f * st + chip_ + 0.045f * step01(0.075f, 0.105f, below)) * 0.88f : -9.0f;                       // 朝左的台阶脸，底下掏进去一点
		const float front = (p.z - s.f - 0.20f * gn(V(p.x * 1.0f, 0.7f, 0.6f), 48) - 0.05f * gn(V(p.x * 2.6f, i * 2.1f, 0.6f), 49) - 0.055f * facets(p * V(1, 0.8f, 1), 0.34f, 74) - 0.045f * st + chip_) * 0.85f;          // 前脸：上头一层比下头一层缩进去，往下是一整面
		const float top = (p.y - s.y - 0.012f * gn(V(p.x * 2.2f, i * 1.3f, p.z * 1.6f), 51) + 0.020f * step01(0.10f, 0.125f, gn(V(p.x * 1.2f + i, 0.4f, p.z * 1.4f), 53) + 0.3f * gn(V(p.x * 4.6f, 0.4f, p.z * 4.6f), 54)) - 0.03f * (p.x - s.x) * (i ? 0.4f : 0.0f) * step01(0.0f, 0.4f, std::fabs(p.x - 2.0f))) * 0.95f;
		d = std::fmin(d, smax(smax(side, front, 0.016f), top, 0.010f));
	}
	// 左头的前沿矮下去一级，跟平地那两样的前沿差不多高，接起来不露切面
	return std::fmin(d, smax((p.z - 1.44f - 0.10f * gn(V(p.x * 1.4f, 0.7f, 2.6f), 48) - 0.05f * facets(p * V(1, 0.8f, 1), 0.34f, 74) - 0.045f * st) * 0.85f, (p.y + 0.20f + 0.05f * step01(1.08f, 1.16f, p.z + 0.10f * gn(V(p.x * 2.1f, 0.2f, 1.4f), 50)) - 0.012f * gn(V(p.x * 2.2f, 4.3f, p.z * 1.6f), 51)) * 0.95f, 0.012f));
}
static inline float gutter(float x, float z) { const float a = std::fabs(z - path_z(x)) / 0.47f; return walk(x) - 0.014f + 0.060f * a * a + 0.42f * std::pow(std::fmax(a - 0.62f, 0.0f), 1.6f) + 0.008f * gn(V(x * 2.4f, 0.3f, z * 2.4f), 57); }          // 踩出来的槽：底是平的，两边圆着上来
static float rear(v3 p) {                                                          // 最后头：没踩过的老石头，几块高的，不排成一条
	if (p.z > -0.35f) return 9.0f;
	static const fallen H[] = {{{-1.46f, 0.22f, -1.14f}, {0.46f, 0.30f, 0.32f}, 0.16f, 0.10f, 0.12f, 81, 0.020f}, {{-0.16f, 0.86f, -1.18f}, {0.40f, 0.34f, 0.30f}, -0.42f, 0.10f, 0.20f, 82, 0.022f}, {{0.66f, 1.22f, -1.20f}, {0.30f, 0.18f, 0.24f}, 0.30f, 0.08f, -0.16f, 84, 0.016f}, {{1.36f, 1.36f, -1.14f}, {0.48f, 0.24f, 0.30f}, 0.24f, 0.12f, 0.10f, 86, 0.022f}};
	float d = 9.0f; for (const fallen& f : H) d = std::fmin(d, crag(p, f));
	return d;
}
static float land(v3 p) {
	float d = std::fmin(ledges(p), rear(p));
	const float off = std::fabs(p.z - path_z(p.x)) - 0.60f - 0.05f * gn(V(p.x * 2.6f, 0.3f, p.y * 2.6f), 68), g = (p.y - gutter(p.x, p.z)) / (slope_(p.x) * 1.15f);
	if (off < 0.2f && p.y < walk(p.x) + 0.55f) d = smax(d, std::fmin(g, -off), 0.030f);                       // 磨掉
	const float a = std::fabs(p.z - path_z(p.x)) / 0.47f;
	d = smin(d, std::fmax((p.y - walk(p.x) + 0.020f + 0.045f * a * a - 0.006f * gn(V(p.x * 5.0f, 0.3f, p.z * 5.0f), 67)) / slope_(p.x), std::fabs(p.z - path_z(p.x)) - 0.62f), 0.020f);          // 台阶根上踩实的土
	if (p.y < walk(p.x) + 0.3f) d = std::fmin(d, scree(p, 0.026f, 313, [](float x, float z) { return std::fabs(x) > 1.92f ? 0.0f : 0.55f * step01(0.36f, 0.50f, std::fabs(z - path_z(x))) * step01(1.05f, 0.85f, z); }, [](float x, float z) { float y = z > 0.70f ? -0.20f : 0.005f; for (int i = 1; i < STEPS && x > riser_x(z, i); i++) y = ST[i].y; return std::fmin(y, std::fmax(gutter(x, z), walk(x) - 0.02f)); }));
	return smax(d, (p.z - 1.74f + 0.30f * std::fmax(walk(p.x) - 0.60f - p.y, 0.0f)) * 0.9f, 0.012f);
}
#define FALLS {{-1.02f, 0.36f, -0.62f}, {0.15f, 0.09f, 0.11f}, 0.4f, 0.16f, 0.20f, 41, 0.012f}, {{0.24f, 0.60f, 0.84f}, {0.15f, 0.09f, 0.11f}, -0.5f, 0.10f, -0.12f, 42, 0.012f}, {{-1.60f, -0.14f, 1.02f}, {0.17f, 0.10f, 0.13f}, 0.8f, 0.14f, 0.12f, 43, 0.012f}, {{-0.66f, 0.27f, 1.12f}, {0.11f, 0.06f, 0.08f}, 0.3f, 0.10f, 0.16f, 44, 0.010f}
static inline float worn_(v3 p) { return step01(0.50f, 0.26f, std::fabs(p.z - path_z(p.x))) * step01(0.12f, 0.03f, std::fabs(p.y - walk(p.x))); }
#define EDGY(p) (1.0f - 0.85f * worn_(p))
#define WORN(p) worn_(p)
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.55f, 0.70f, 11.0f, 6.4f, 0.4f, 1.0f, 0.5f); return c; }
static const coat& FINE() { static const coat c("rock_2", 0.18f, 0.85f, 3.0f, 4.4f, 1.3f, 0.8f, 0.5f); return c; }
static float grit(v3 p) { return mix(0.70f, 0.25f, worn_(p)); }
#include "cavefloor.hpp"
static float fresh(v3 p) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.90f, 0.10f, -0.42f)), -0.90f, 0.05f, 0.7f, 151}, {norm(V(0.86f, 0.20f, 0.46f)), 0.80f, 0.05f, 0.7f, 155}};
static const seam SEAM[] = {{0.40f, 0.012f, 0.014f, 171}, {-0.32f, 0.014f, 0.016f, 172}};
static const float LOW = 0.001f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat(0.12f + 0.35f * gn(p * V(1.6f, 1.0f, 1.6f), 222) + 0.35f * step01(-0.3f, -0.8f, p.y - walk(p.x))); }
static float polish(v3 p) { return 0.65f * worn_(p); }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 1.0f;
static const float PITS = 0.15f;
#define FOOT(p) 9.0f
#define FLOOR_Y -99.0f
#define UNDER
#include "cave_rock.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
