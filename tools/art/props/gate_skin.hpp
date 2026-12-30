#pragma once
// gate 的皮：贴真崖、淋雨、颜色
extern "C" void prepare() {
	SHUT = 0.16f; EDGE = 0.75f; SLIM = 0.18f;
	hew(BOX, {0.052f, 0.0200f, 2.2f, 220, 0.0016f, 0.140f, 2.2f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * (1.0f - 0.80f * fresh(p)) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.40f, 1.0f, 75.0f, 0.5f, 0.4f, 0.8f, 0.3f); return c; }
static const float TONE = 0.72f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return step01(0.7f, 0.0f, p.y); }
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
