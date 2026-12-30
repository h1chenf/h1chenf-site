// 出城门洞那座山的右半：洞口右上塌剩的一级台阶、右边那座墩子、山的右沿。原点在村里 x -39.0、路面、路中线。大形在 gate.hpp。
#include "core.hpp"
#define AT 4.5f
#define SIDE 1
#define FLOOR_Y -0.45f
static const box BOX = {{-9.0f, -0.45f, -13.2f}, {6.6f, 12.2f, -0.35f}};
#include "gate.hpp"
#include "gate_end.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_04", 5.6f, V(30.5f, 5.0f, 0), V(33.0f, 5.0f, 0), V(29.0f, 5.0f, 0), 7.0f, 14.0f, 1.55f, 0.60f, 0.26f); return c; }
#include "gate_skin.hpp"
