// 白天的几间共用：太阳穿过花窗的影子、反光用的天、亮处慢慢收住。放在 common.gdshaderinc 后头引。
uniform vec3 sun_dir = vec3(0.0, 1.0, 0.0); // 太阳在哪边
uniform vec3 sun_col = vec3(0.0); // 正对着太阳的白东西多照到多少光
uniform sampler2D cookie : filter_linear_mipmap, repeat_disable, hint_default_white; // 顺着太阳看过去的花窗：黑的挡光，白的漏光
uniform sampler2D cookie_far : filter_linear, repeat_disable, hint_default_black; // 那儿的花窗离得多远
uniform vec4 sun_u = vec4(0.0); // 世界里的点 → 那张图的横、竖
uniform vec4 sun_v = vec4(0.0);
uniform vec2 sun_deep = vec2(0.0, 1.0); // cookie_far 里 0 和 1 各是顺着太阳第几米
uniform float sun_grain = 0.02; // 那张图一格几米
uniform float sun_soft = 0.0093; // 影子边隔一米化开几米：太阳有半度宽
uniform sampler2D around : filter_linear_mipmap, repeat_enable, hint_default_white; // 四周一圈，糊过，给反光用；存的是开方再除以 2

// 这一点晒得到几成太阳：花窗离得越远，影子边越糊
float sunny(vec3 p) {
	vec2 uv = vec2(dot(vec4(p, 1.0), sun_u), dot(vec4(p, 1.0), sun_v));
	float far = max(mix(sun_deep.x, sun_deep.y, texture(cookie_far, uv).r) - dot(p, sun_dir), 0.0);
	float lod = log2(far * sun_soft / sun_grain + 1.0);
	vec2 e = exp2(lod) * 0.30 / vec2(textureSize(cookie, 0));
	lod = max(lod - 0.8, 0.0);
	return 0.25 * (textureLod(cookie, uv + e * vec2(0.9, 0.35), lod).r + textureLod(cookie, uv + e * vec2(-0.35, 0.9), lod).r + textureLod(cookie, uv + e * vec2(-0.9, -0.35), lod).r + textureLod(cookie, uv + e * vec2(0.35, -0.9), lod).r);
}

vec2 round_uv(vec3 d) { // 朝哪边 → 全景图上哪一点：正前方在最左边一列
	return vec2(atan(d.x, -d.z) / 6.2831853, 0.5 - asin(clamp(d.y, -1.0, 1.0)) / 3.1415927);
}

vec3 reflected(vec3 r, float blur) {
	vec3 c = textureLod(around, round_uv(r), blur).rgb;
	return c * c * 2.0;
}

// 亮处慢慢收住，云和蜡的亮面不会死白一片
vec3 ease(vec3 c) {
	vec3 k = max(c - 0.62, vec3(0.0));
	return min(c, vec3(0.62)) + 0.36 * (1.0 - exp(-k / 0.36));
}
