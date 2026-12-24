// 地底针尖黑湖的石头和蜡：光已经烘在图里，这里只贴图，再隔着空气看。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled;
#include "color.gdshaderinc"
#include "needle_air.gdshaderinc"
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float dim = 1.0; // 灯灭时往下压
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	bool below = CAMERA_POSITION_WORLD.y < 0.0; // 在画倒影
	if (below && world.y < 0.0) {
		discard;
	}
	vec3 c = tex_in(texture(tex, UV).rgb, OUTPUT_IS_SRGB);
	if (below) { // 白针的倒影提一点，和 Blender 里一样
		c += vec3(0.192, 0.190, 0.200) * step(length(world.xz - vec2(0.05, -19.6)), 6.5) * step(world.y, 24.0);
	}
	ALBEDO = grain(color_out(through_air(c, world, CAMERA_POSITION_WORLD) * dim, OUTPUT_IS_SRGB), FRAGCOORD.xy);
}
