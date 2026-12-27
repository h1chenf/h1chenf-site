shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
// 倾担的身子和灯笼纸共用这一个。写的都是屏幕上看到的数，不用换成线性的。
// 模型的点颜色：身子上，红 = 这块墨浅几成，绿 = 多湿，蓝 = 是不是灯笼的骨架；灯笼纸上，蓝 = 是哪一头的（0 前 1 后）。
uniform vec3 tint = vec3(0.045, 0.048, 0.060);         // 墨的底色
uniform float pale = 0.0;                              // 浅的那几块再亮多少
uniform vec3 sky = vec3(0.0);                          // 朝上的面沾多少天光，湿的多沾
uniform vec4 lamp = vec4(0.0);                         // 门口那盏灯：在哪、照多亮
uniform vec3 warm = vec3(1.0, 0.66, 0.36);
uniform float own = 0.0;                               // 自己提的灯照回自己身上多亮
uniform float lantern = 0.0;                           // 1 = 这块是灯笼纸
uniform vec2 lit = vec2(0.0, 1.0);                     // 前头、后头那盏各多亮
uniform vec3 paper = vec3(0.95, 0.78, 0.52);           // 点着的纸，当中那一块
uniform vec3 rim = vec3(0.80, 0.55, 0.30);             // 点着的纸，边上
uniform vec3 paper_off = vec3(0.11, 0.115, 0.125);     // 没亮的纸
uniform float hot = 0.0;                               // 挨刀亮一下
uniform float edge = 100.0;                            // 倒下化成墨：这个高度以上的已经没了
varying vec3 at;
varying vec3 n;
varying vec3 kind;

float lump(vec2 p) {
	vec2 i = floor(p);
	vec2 f = smoothstep(0.0, 1.0, fract(p));
	vec4 h = fract(sin(vec4(i.x + i.y * 57.0, i.x + 1.0 + i.y * 57.0, i.x + i.y * 57.0 + 57.0, i.x + i.y * 57.0 + 58.0)) * 43758.5453);
	return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y);
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	n = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	kind = COLOR.rgb;
}

void fragment() {
	if (at.y > edge + (lump(at.xy * vec2(14.0, 5.0)) - 0.5) * 0.6) {
		discard;
	}
	vec3 m = normalize(n);
	if (lantern > 0.5) {
		float k = mix(lit.x, lit.y, kind.b) * (0.94 + 0.06 * (0.6 * sin(TIME * 3.1) + 0.4 * sin(TIME * 7.3 + 1.0)));
		vec3 on = mix(rim, paper, smoothstep(0.15, 0.85, abs(m.z)));
		ALBEDO = mix(paper_off, on, clamp(k, 0.0, 1.0));
	} else {
		vec3 l = lamp.xyz - at;
		float k = lamp.w * clamp(dot(m, normalize(l)) * 0.8 + 0.2, 0.0, 1.0) / (1.0 + dot(l, l));
		ALBEDO = tint + pale * kind.r + sky * smoothstep(0.1, 1.0, m.y) * (0.5 + kind.g) + warm * k + vec3(0.20, 0.21, 0.22) * hot;
	}
}
