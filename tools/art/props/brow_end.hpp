#pragma once
// brow 的后半：贴真崖、淋雨、颜色。MAIN() 各件自己写
extern "C" void prepare() {
	SHUT = 0.13f; EDGE = 0.75f; SLIM = 0.14f;
	hew(BOX, {0.034f, 0.0130f, 2.2f, 420, 0.0011f, 0.100f, 1.5f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * (1.0f - 0.80f * fresh(p)) * step01(1.20f, 1.60f, p.z + 4.0f * step01(-0.75f, -1.6f, p.y)) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const float TONE = 0.72f;
static float lip(v3 p) { return std::fmax(SHELF - p.y, 0.0f); }
static float wetfoot(v3 p) { return step01(-3.1f, -3.65f, p.y); }                                                        // 贴水的一截是湿的（水在路面往下 3.58）
// 掏空的地方里头那面：水淘出来不久，没有那层黑垢，淡一些；背着光还得看得见（主美要 1.5 到 2.5）
static float inner(v3 p) { return step01(0.6f, -1.2f, p.z) * step01(-0.55f, -0.75f, p.y); }
#define SHADE(p) (1.0f + 1.1f * inner(p))
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
