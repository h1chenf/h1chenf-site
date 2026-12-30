// 出城门洞那座山的左半：洞口左边立着的裂面、门额的左大半、出了画的左边那座墩子。原点在村里 x -49.5、路面、路中线。大形在 gate.hpp。
#include "core.hpp"
#define AT -6.0f
#define SIDE -1
#define FLOOR_Y -0.45f
static const box BOX = {{-8.3f, -0.45f, -11.8f}, {8.3f, 12.2f, -0.35f}};
#include "gate.hpp"
#include "gate_end.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", 5.6f, V(64.0f, 5.0f, 0), V(61.0f, 5.0f, 0), V(63.0f, 5.0f, 0), 7.0f, 14.0f, 1.55f, 0.60f, 0.26f); return c; }
#include "gate_skin.hpp"
