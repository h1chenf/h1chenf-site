// 背景那张画，和它怎么被火照亮。两层：黑白灰的，和被火照亮以后有颜色的。每一笔记着自己要多亮的火才露出来，
// 火够了就从灰的换成有颜色的。背景自己用，压在地上的影子也用：影子里就是火没照到的那张画。
uniform sampler2D quiet : filter_linear_mipmap, repeat_disable;
uniform sampler2D full : filter_linear_mipmap, repeat_disable;
uniform sampler2D order : filter_linear_mipmap, repeat_disable;
uniform vec4 map = vec4(1.0, 1.0, 0.0, 0.0);         // 屏幕上的点 → 画上的点
uniform vec4 fire[4];                // 在画上哪儿（3840×2160 的像素）、多亮、照多远（米）
uniform vec4 gleam;                  // 每处火在湿地上映出多亮
const float PER = 206.0;             // 打架那个面上一米有多少像素
const float FLOOR = 1322.0;          // 从这一行往下是地

// block：火被挡掉几成
vec3 painted(vec2 uv, float block) {
	vec2 at = uv * vec2(3840.0, 2160.0);
	bool ground = at.y > FLOOR;
	float e = 0.0;
	float shine = 0.0;
	for (int i = 0; i < 4; i++) {
		vec2 d = (at - fire[i].xy) / PER;
		if (ground) {
			d.y = (at.y - 1470.0) / PER * 4.2;          // 地是斜着看的，往后一点点就很远
			float w = (at.x - fire[i].x) / (16.0 + 0.26 * (at.y - 1340.0)) * 0.72;
			shine = max(shine, gleam[i] * exp(-w * w));
		}
		e += fire[i].z * exp(-dot(d, d) / (fire[i].w * fire[i].w));
	}
	vec3 o = texture(order, uv).rgb;
	vec3 grey = texture(quiet, uv).rgb;
	if (e + shine <= 0.0) {
		return grey;
	}
	vec3 c = lin(grey) * (1.0 - 0.45 * block * smoothstep(0.04, 0.5, e));
	e *= 1.0 - block;
	shine *= 1.0 - block;
	float on = ground ? smoothstep(-0.16, 0.16, (e - o.r) * 1.7) * smoothstep(0.03, 0.12, e) : smoothstep(-0.05, 0.05, e - o.r);
	c = mix(c, lin(texture(full, uv).rgb) * (0.16 + min(e, 1.25)), on * 0.95);
	float dab = smoothstep(-0.05, 0.05, shine - o.g) * step(o.g, 0.985);
	float k = o.g / max(shine, 0.001);
	c = mix(c, k < 0.42 ? lin(vec3(1.0, 0.941, 0.753)) : (k < 0.74 ? lin(vec3(1.0, 0.812, 0.455)) : lin(vec3(0.961, 0.604, 0.267))), dab * 0.9);
	return scr(c);
}
