shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
// 拱洞里看下去的河：一片退进雾里的水，横着的细纹慢慢走；船的倒影被水纹扯开。
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform vec3 near_col = vec3(0.4);   // 拱沿底下
uniform vec3 far_col = vec3(0.45);   // 往里
uniform float rip = 0.05;
uniform vec4 boat = vec4(-7.0, 70.0, 2.7, 0.3);       // 船在哪（左右、往里）、半长、倒影多深
uniform vec3 dark = vec3(0.25);
varying vec3 at;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float into = -at.z;
	float n = texture(noise, vec2(at.x * 0.020 + TIME * 0.0045, into * 0.16 - TIME * 0.004)).r * 0.6 + texture(noise, vec2(at.x * 0.047 - TIME * 0.006, into * 0.37 + TIME * 0.007)).g * 0.4 - 0.5;
	vec3 c = mix(near_col, far_col, smoothstep(38.0, 74.0, into)) + rip * 2.0 * n;
	float d = boat.y - into;                                            // 倒影从船底往镜头这边铺
	float x = (at.x - boat.x + n * 5.0 * clamp(d * 0.25, 0.0, 1.0)) / boat.z;
	float m = smoothstep(1.05, 0.75, abs(x)) * smoothstep(-0.4, 0.3, d) * smoothstep(9.0, 1.0, d) * (0.75 + 1.2 * n);
	c = mix(c, dark, clamp(m * boat.w, 0.0, 1.0));
	c += vec3(rip * 3.0) * smoothstep(0.10, 0.20, n) * exp(-pow((d - 0.6) / 1.3, 2.0)) * smoothstep(2.4, 0.9, abs(x));
	ALBEDO = c;
}
