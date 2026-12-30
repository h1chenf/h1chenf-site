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
static float wetfoot(v3 p) { return step01(-2.9f, -3.7f, p.y) * step01(112.0f, 114.0f, p.x + AT); }                      // 水边那只石脚，贴水的一截是湿的
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
