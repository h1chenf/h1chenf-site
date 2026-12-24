// 比大小用的主角：黑剪影。
shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
void fragment() { ALBEDO = show(vec3(0.0022, 0.0022, 0.0027), FRAGCOORD.xy); }
