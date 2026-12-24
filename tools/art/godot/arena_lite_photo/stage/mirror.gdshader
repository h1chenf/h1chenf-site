// 镜子一样的地，两张图是 tools/art/blender/arena_lite_photo/mirror.py 从主镜头的位置渲的。
// 地 + 几成 × 倒影：地上的花纹跟着地走，倒影跟着镜头走。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled;
#include "color.gdshaderinc"
uniform sampler2D ground : source_color, filter_linear_mipmap_anisotropic, repeat_disable; // 减掉倒影以后的地；第四个通道：倒影看得见几成
uniform sampler2D glass : source_color, filter_linear_mipmap_anisotropic, repeat_disable; // 只有倒影，镜头站在几个位置上各看到的，从上往下叠着；第四个通道：1/倒影里的东西有多远
uniform vec3 stops = vec3(1.0, 0.0, 1.0); // 叠着几张、第一张在主镜头右边几米、隔几米一张
uniform vec3 home; // 主镜头在哪
uniform vec4 frame; // 图盖住的范围（镜头前一米处）：左右各多宽、最低、最高；最近的倒影是 1/多远
uniform vec3 fog = vec3(0.0354, 0.0400, 0.0495);
uniform float fog_start = 18.0;
uniform float fog_half = 30.0;
uniform float dim = 1.0; // 灯灭时往下压

// 从主镜头看过去的一点在图上的位置
vec2 spot(vec3 at) {
	vec2 t = at.xy / -at.z;
	return vec2(t.x / frame.x * 0.5 + 0.5, (frame.z - t.y) / (frame.z - frame.y));
}

// 第 i 张里的一点在叠起来的图上的位置，不越到上下两张里去
vec2 leaf(vec2 at, float i) {
	float edge = stops.x / float(textureSize(glass, 0).y);
	return vec2(at.x, (clamp(at.y, edge, 1.0 - edge) + i) / stops.x);
}

// 地上这一点照出来的是什么，从第 i 张里取。moved：镜头离主镜头多远
vec3 mirrored(vec3 at, vec3 moved, float i, bool srgb) {
	moved.x -= stops.y + stops.z * i;
	vec3 ray = at / -at.z;
	vec2 there = spot(at + moved);
	for (int n = 0; n < 3; n++) {
		there = spot(ray / max(textureLod(glass, leaf(there, i), 0.0).a * frame.w, 0.001) + moved);
	}
	return tex_in(texture(glass, leaf(there, i)).rgb, srgb);
}

void fragment() {
	vec3 moved = mat3(VIEW_MATRIX) * (CAMERA_POSITION_WORLD - home);
	float at = clamp((moved.x - stops.y) / stops.z, 0.0, stops.x - 1.0), left = floor(at);
	vec3 seen = mix(mirrored(VERTEX, moved, left, OUTPUT_IS_SRGB), mirrored(VERTEX, moved, min(left + 1.0, stops.x - 1.0), OUTPUT_IS_SRGB), at - left);
	vec4 g = texture(ground, spot(VERTEX + moved));
	vec3 c = tex_in(g.rgb, OUTPUT_IS_SRGB) + g.a * seen;
	ALBEDO = color_out(mix(c, fog, haze(length(VERTEX), fog_start, fog_half)) * dim, OUTPUT_IS_SRGB);
}
