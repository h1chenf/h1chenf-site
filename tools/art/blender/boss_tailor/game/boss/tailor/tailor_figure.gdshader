// 裁缝那张实时渲的 3D 图贴到画面上：颜色已经乘过透明度（边上不会有黑圈）。挨刀往雾色提一点；落败后从上往下化开。
shader_type canvas_item;
render_mode blend_premul_alpha;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec3 mist = vec3(0.50, 0.51, 0.53);
uniform vec3 ink = vec3(0.030, 0.031, 0.036);
uniform float flash = 0.0;
uniform float dissolve = 0.0;
uniform float top_y = 0.0;
uniform float bot_y = 1.0;
uniform vec4 veil = vec4(0.0);      // 她在大白幕后头：画面上这两段（左右左右）被幕挡着
uniform float ground_y = 1e6;      // 扎进地里的那一截刃不画
// 压平：明暗切成四块平的（墨、暗、亮、刃光）。用户 12-22 看了平涂说不行（没有细节），默认关着；画风定了再换
uniform float fine = 1.0;          // 画布比 1080 小几成，抹匀的圈跟着缩
uniform float flat_look : hint_range(0.0, 1.0) = 0.0;
uniform vec3 cut_at = vec3(0.085, 0.27, 0.60);
uniform vec3 tone0 = vec3(0.040, 0.043, 0.052);
uniform vec3 tone1 = vec3(0.115, 0.124, 0.150);
uniform vec3 tone2 = vec3(0.330, 0.350, 0.390);
uniform vec3 tone3 = vec3(0.700, 0.715, 0.735);

varying float wy;
varying float wx;

void vertex() {
	vec2 w = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	wx = w.x;
	wy = w.y;
}

void fragment() {
	vec4 t = texture(TEXTURE, UV);
	if (flat_look > 0.0 && t.a > 0.0) {
		// 先把周围两个像素抹匀再切，碎点子并成整块，块和块的边也不起锯齿
		vec4 m = t * 2.0;
		for (int i = 0; i < 8; i++) {
			float a8 = float(i) * 0.7853982;
			m += textureLod(TEXTURE, UV + vec2(cos(a8), sin(a8)) * TEXTURE_PIXEL_SIZE * (i % 2 == 0 ? 2.0 : 1.2) * fine, 0.0);
		}
		float l = dot(m.rgb / max(m.a, 0.001), vec3(0.2126, 0.7152, 0.0722));
		float w = max(fwidth(l) * 0.8, 0.008);
		vec3 q = mix(tone0, tone1, smoothstep(cut_at.x - w, cut_at.x + w, l));
		q = mix(q, tone2, smoothstep(cut_at.y - w, cut_at.y + w, l));
		q = mix(q, tone3, smoothstep(cut_at.z - w, cut_at.z + w, l));
		t.rgb = mix(t.rgb, q * t.a, flat_look);
	}
	if (t.a > 0.0) {
		// 银发和刃上的冷白再亮也压在最亮那一档以下；金的、红的预警不动
		vec3 q = t.rgb / t.a;
		float l = dot(q, vec3(0.2126, 0.7152, 0.0722));
		float hi = max(q.r, max(q.g, q.b));
		float cold = 1.0 - smoothstep(0.15, 0.35, (hi - min(q.r, min(q.g, q.b))) / max(hi, 0.001));
		float k = min(l, 0.76) + 0.11 * (1.0 - exp(-max(l - 0.76, 0.0) / 0.11));
		t.rgb *= mix(1.0, k / max(l, 0.0001), cold);
	}
	vec3 c = mix(t.rgb, mist * t.a, 0.30 * flash);
	float a = t.a;
	float up = step(wy, ground_y);
	up *= 1.0 - max(smoothstep(veil.x - 1.0, veil.x + 1.0, wx) * step(wx, veil.y), smoothstep(veil.w + 1.0, veil.w - 1.0, wx) * step(veil.z, wx));
	c *= up;
	a *= up;
	if (dissolve > 0.0) {
		c = mix(c, ink * a, clamp(dissolve * 2.0, 0.0, 0.9));
		float n = texture(noise_tex, UV * vec2(9.0, 4.0)).r;
		float h = clamp((wy - top_y) / max(bot_y - top_y, 1.0), 0.0, 1.0);
		float k = smoothstep(-0.04, 0.04, h - (dissolve * 1.25 - 0.1 + (n - 0.5) * 0.22));
		c *= k;
		a *= k;
	}
	COLOR = vec4(c, a);
}
