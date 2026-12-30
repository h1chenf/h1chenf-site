shader_type spatial;
render_mode cull_back;
// 晾布的绳子、夹子：跟布一起动，表面照常
#include "dry_move.gdshaderinc"

uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D arm_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float wet : hint_range(0.0, 1.0) = 0.45;
uniform float lift = 1.0;
uniform float grey : hint_range(0.0, 1.0) = 1.0;

void vertex() {
	ivec2 at = where_(UV2);
	vec3 b = beat(TIME);
	vec3 na, ta, nb, tb;
	face(at, b.x, na, ta);
	face(at, b.y, nb, tb);
	VERTEX = mix(spot(at, b.x), spot(at, b.y), b.z);
	NORMAL = normalize(mix(na, nb, b.z));
	TANGENT = normalize(mix(ta, tb, b.z));
	BINORMAL = cross(NORMAL, TANGENT);
}

void fragment() {
	vec3 arm = texture(arm_tex, UV).rgb;
	vec3 col = texture(albedo_tex, UV).rgb * lift * mix(1.0, 0.52, wet);
	ALBEDO = mix(col, vec3(dot(col, vec3(0.2126, 0.7152, 0.0722))), grey);
	NORMAL_MAP = texture(normal_tex, UV).rgb;
	ROUGHNESS = mix(arm.g, arm.g * 0.42, wet);
	AO = arm.r;
	AO_LIGHT_AFFECT = 0.35;
	SPECULAR = 0.5;
}
