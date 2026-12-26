shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_always, blend_mix;
// 后排的屋和树：同一个贴法，脚底下化进谷里的雾。
uniform sampler2D scroll : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D fade : filter_linear, repeat_disable;
uniform vec2 far_range = vec2(2.0, 22.0);
uniform float tilt = 0.055;
uniform float plane = -1.0;
varying float deep;
varying vec3 own;

void vertex() {
	deep = cos(tilt) * (-VERTEX.z + plane) - sin(tilt) * VERTEX.y;
	own = COLOR.rgb;
}

void fragment() {
	vec4 c = texture(scroll, UV);
	float behind = deep - mix(far_range.x, far_range.y, c.a);
	ALBEDO = mix(c.rgb, textureLod(scroll, UV, 4.5).rgb, smoothstep(0.35, 0.8, behind));
	ALPHA = texture(fade, UV).r;
}
