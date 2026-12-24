// 球桌：颜色从用户那张图上，照他那个镜头的位置投回到模型上（逐点算，镜头推近拉远都对得上）。
// 顶点色 a = 从他那个镜头看得见几成；看不见的面补一点暗木色。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 ref = vec4(1500.0, 256.5, 1.368, 5.8);        // 他那个镜头：焦距、天边第几行、多高、离人走的线几米
uniform vec4 box = vec4(0.0, 0.0, 1344.0, 768.0);          // 贴图盖住他图上哪一块
uniform vec3 wood = vec3(0.0024, 0.0015, 0.0012);
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float d = ref.w - wp.z;
	vec2 at = vec2(672.0 + ref.x * wp.x / d, ref.y - ref.x * (wp.y - ref.z) / d);
	vec3 c = lin(texture(tex, (at - box.xy) / box.zw, -0.5).rgb);
	c = mix(wood * (0.55 + 0.6 * smoothstep(0.0, 0.8, wp.y)), c, smoothstep(0.03, 0.35, COLOR.a));
	ALBEDO = show(c, FRAGCOORD.xy);
}
