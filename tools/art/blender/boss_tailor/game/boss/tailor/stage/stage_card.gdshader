// 戏台的一层画：立在它自己那个纵深上的一块板（台面那层是平放的）。
// 图是从 (0, -16, 1.055) 那个机位渲的，这里按“这一点从那个机位看过去落在图里哪儿”取色，所以镜头左右走，各层错开的量是真的。
shader_type spatial;
render_mode unshaded, cull_disabled;
#include "stage_light.gdshaderinc"

uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 box = vec4(0.0, 0.0, 1512.0, 864.0);      // 这张图在整幅 1512×864 里占哪一块
uniform sampler2D lamp_tex : filter_linear_mipmap_anisotropic, repeat_disable;      // 只剩油灯的那一份
uniform vec4 lamp_box = vec4(0.0);
uniform bool use_alpha = false;
uniform float fade = 1.0;
uniform float glass = 0.0;                             // 场灯暗了，窗纸后头的天光还亮着几成
uniform float floor_on = 0.0;                          // 这一层里有台面：追光照在上面
uniform sampler2D wheel_tex : filter_linear, repeat_disable;       // 八音盒的转轮：横着排的 10 格
uniform vec4 wheel_box = vec4(0.0);
uniform float wheel_at = 0.0;                          // 转到第几格

varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float d = CAM_Z - wp.z;
	vec2 p = vec2(756.0 + 1152.0 * wp.x / d, 641.0 + 1152.0 * (1.055 - wp.y) / d);
	vec2 uv = (p - box.xy) / (box.zw - box.xy);
	vec4 c = texture(tex, uv);
	if (wheel_box.z > 0.0 && p.x > wheel_box.x && p.x < wheel_box.z && p.y > wheel_box.y && p.y < wheel_box.w) {
		vec2 q = (p - wheel_box.xy) / (wheel_box.zw - wheel_box.xy);
		float f = floor(wheel_at);
		float k = fract(wheel_at);
		vec4 a = textureLod(wheel_tex, vec2((q.x + mod(f, 10.0)) * 0.1, q.y), 0.0);
		vec4 b = textureLod(wheel_tex, vec2((q.x + mod(f + 1.0, 10.0)) * 0.1, q.y), 0.0);
		c = mix(a, b, k);
	}
	vec3 y = to_lin(c.rgb);
	float s = 0.0;
	if (floor_on > 0.0 && wp.y < 0.05) {
		s = spot_at(spot, vec2(wp.x, -wp.z)) + spot_at(spot_b, vec2(wp.x, -wp.z));
	}
	float win = glass * smoothstep(0.075, 0.24, dot(y, vec3(0.2126, 0.7152, 0.0722)));
	y = shoulder(y * (dim_to(y, max(house, win) - 0.07 * lamp) + s));
	if (lamp_box.z > 0.0 && lamp > 0.0) {
		vec4 l = texture(lamp_tex, (p - lamp_box.xy) / (lamp_box.zw - lamp_box.xy));
		y += to_lin(l.rgb) * l.a * lamp;
	}
	ALBEDO = show(y);
	if (use_alpha) {
		ALPHA = c.a * fade;
	}
}
