// 吊灯的绳子：从针眼里穿过去、折回来，在自己身上缠两圈打个结，剩一截绳头耷拉着。灯芯头在 (0, 1, 0)，绳子一直往上到 y = 1 + DROP。
#include "core.hpp"
static const float DROP = 1.48f;                                         // 挂的那一点到灯芯多远；换一根枝子就改这个数
static const box BOX{V(-0.060f, 1.340f, -0.060f), V(0.075f, 1.0f + DROP + 0.03f, 0.060f)};
static const float CELL = 0.0030f, LOW = 0.02f;
#include "goods.hpp"
static const float TOP = 1.476f, R = 0.0098f;                              // 针眼的顶（跟 lamp_cage.cpp 对着）、绳子多粗（半径）
static const float EX = 0.0055f;
static std::vector<v3> main_() {
	std::vector<v3> q; q.push_back(V(0.000f, 1.0f + DROP, 0.000f));
	for (float y : {2.15f, 1.90f, 1.74f}) if (y < 1.0f + DROP - 0.1f) q.push_back(V(0.0035f * std::sin(y * 9.0f), y, 0.0030f * std::cos(y * 7.0f)));
	for (v3 e : {V(0.002f, 1.640f, -0.004f), V(EX - 0.003f, 1.560f, -0.0105f), V(EX, 1.500f, -0.0165f), V(EX, 1.470f, -0.0175f), V(EX, 1.4560f, -0.0100f), V(EX + 0.001f, 1.4540f, 0.0020f), V(EX + 0.002f, 1.4600f, 0.0130f), V(EX + 0.003f, 1.482f, 0.0180f), V(EX + 0.003f, 1.520f, 0.0155f), V(EX + 0.004f, 1.546f, 0.0130f)}) q.push_back(e);
	// 折上来以后绕着主绳缠两圈，绳头从右边甩出来
	for (int i = 0; i <= 16; i++) { float a = 1.35f - i * 0.785398f, y = 1.558f + 0.0118f * i * 0.285f * 1.0f; float rr = 0.0190f; q.push_back(V(0.0015f + rr * std::cos(a), y + 0.010f * (i / 8.0f), rr * std::sin(a) - 0.004f)); }
	for (v3 e : {V(0.0300f, 1.622f, 0.016f), V(0.0410f, 1.604f, 0.021f), V(0.0450f, 1.572f, 0.021f), V(0.0440f, 1.535f, 0.019f), V(0.0480f, 1.500f, 0.018f)}) q.push_back(e);
	return q;
}
static const strand CORD = lay(main_(), R, 71, 0.95f, 0.75f);
static void build(v3 p, hit& h) { put(h, rope(p, CORD)); }
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return 0.0f; }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {}
#include "goods_end.hpp"
