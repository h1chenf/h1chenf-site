shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://rooms/street/sway.gdshaderinc"
// 近处那条街：模型是真的，颜色是画好的三张长卷，照“没动的时候在哪儿”贴回去。
// 长卷左右是平着推过去的，上下和“平时”那个镜头一模一样。正着看一张；朝左、朝右的面正着看不见，另外各有一张斜看的。
// 透明度那一格存的是画的时候那儿离镜头多远：对不上，说明那一点当时被前头的东西挡住了，换一张看；都对不上，才用这样料自己的颜色。
// 跟前的雾现加：越往里越淡进天色里，贴着地的、屋跟前的各一层，慢慢飘。
uniform sampler2D front : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D from_left : filter_linear_mipmap_anisotropic, repeat_disable;       // 从左往右斜着看：看得见朝左的面
uniform sampler2D from_right : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D plain : filter_nearest, repeat_disable;                             // 每样料一个底色：横着是哪样料，竖着是哪一堆里的；透明度是雾沾多少（灯不沾，水洼少沾）
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform sampler2D sky : filter_linear, repeat_disable;
uniform vec4 sky_box = vec4(-0.40, 0.40, -0.26, 0.215);                               // 天那张图左右、上下看到多斜
uniform float drift = 0.0;                                                            // 天上的云挪到哪了，和 sky.gdshader 一样

uniform vec3 haze = vec3(3.0, 40.0, 0.0);              // 从多深起、多深褪掉六成、最多褪几成
uniform vec4 low = vec4(-0.6, 5.2, 3.6, 0.0);          // 贴地的雾：从多深到多深起来，多高没了，多浓
uniform vec3 mid_x = vec3(0.0, 0.0, 1.0);              // 贴地的雾两头收：左边从哪到哪起来，两头剩几成
uniform vec4 wall = vec4(0.25, 1.3, 3.0, 0.0);         // 屋跟前的雾：从多深到多深起来，多高没了，多浓
uniform float wall_else = 1.0;                         // 屋跟前以外剩几成
uniform vec2 yard = vec2(0.0, 6.0);                    // 台地尽头那座木架子跟前的雾：多浓，多高没了
uniform vec3 mist = vec3(0.5);
uniform vec4 lamp = vec4(0.0);                         // 倾担提的那盏灯：在哪、多亮（照在地上和近处）
uniform vec3 lost = vec3(0.5);                          // 离得远、又哪张画里都没露过面的，拿这个颜色顶
uniform sampler2D wet : filter_linear, repeat_disable;  // 地上多湿，1 是水洼
uniform vec4 pool = vec4(1.0, 1.0, 1.0, 0.0);           // 水洼里照出来的东西乘上这个颜色；最后一格是照得多清楚，0 就不算

const float D0 = 29.729207;
const float CZ = 3.736757;
const float CT = 0.998488;
const float ST = 0.054972;
const vec4 BOX = vec4(-20.5, 20.5, -0.215, 0.275);
const float SIDE = 0.25;
const vec2 FAR = vec2(-3.6, 18.0);
const vec2 RIDGE = vec2(-7.0, 0.0797);                 // 左边那座屋的屋脊：到哪为止，脊瓦的尖看上去有多斜

varying vec3 at;                      // 没动的时候在哪：左右、高、往里
varying vec3 now;                     // 现在在哪
varying flat vec3 face;
varying flat vec3 kind;

void vertex() {
	at = vec3(VERTEX.x, VERTEX.y, -VERTEX.z);
	face = NORMAL;
	kind = COLOR.rgb;
	VERTEX = sway(VERTEX, CUSTOM0, TIME);
	now = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

vec2 spot(vec3 p, float side) {
	float s = (p.y - CZ) / (p.z + D0);
	float q = (ST + s * CT) / (CT - s * ST);
	return vec2((p.x - p.z * side - BOX.x) / (BOX.y - BOX.x), (BOX.w - q) / (BOX.w - BOX.z));
}

// 四个邻点里只取远近对得上的；全对得上就照常取（带缩小的层级，远处不闪）。透明度返回有几成对得上
vec4 pick(sampler2D s, vec2 uv, float deep, float slack) {
	deep = min(deep, FAR.y);
	vec2 size = vec2(textureSize(s, 0));
	vec2 p = uv * size - 0.5;
	ivec2 i = ivec2(floor(p));
	ivec2 top = ivec2(size) - 1;
	vec2 f = fract(p);
	vec4 a = texelFetch(s, clamp(i, ivec2(0), top), 0);
	vec4 b = texelFetch(s, clamp(i + ivec2(1, 0), ivec2(0), top), 0);
	vec4 c = texelFetch(s, clamp(i + ivec2(0, 1), ivec2(0), top), 0);
	vec4 d = texelFetch(s, clamp(i + ivec2(1, 1), ivec2(0), top), 0);
	vec4 z = vec4(a.a, b.a, c.a, d.a) * (255.0 / 254.0) * (FAR.y - FAR.x) + FAR.x;
	vec4 m = vec4(1.0) - smoothstep(vec4(slack), vec4(slack * 1.8), abs(z - deep));
	// 再粗一层也对得上，才照常取：不然旁边前头那样东西的颜色会混进来，沿着它的边留一道亮缝
	float wide = abs(textureLod(s, uv, 1.0).a * (255.0 / 254.0) * (FAR.y - FAR.x) + FAR.x - deep);
	if (min(min(m.x, m.y), min(m.z, m.w)) > 0.98 && wide < slack * 1.4) {
		return vec4(texture(s, uv).rgb, 1.0);
	}
	vec4 w = vec4((1.0 - f.x) * (1.0 - f.y), f.x * (1.0 - f.y), (1.0 - f.x) * f.y, f.x * f.y) * m;
	float sum = w.x + w.y + w.z + w.w;
	return vec4((a.rgb * w.x + b.rgb * w.y + c.rgb * w.z + d.rgb * w.w) / max(sum, 0.001), clamp(sum * 3.0, 0.0, 1.0));
}

// 这一点正上头 up 米，正着的和斜着的两张里有没有露过面
vec4 above(vec3 p, float up, bool lefty, float slack) {
	vec3 over = p + vec3(0.0, up, 0.0);
	float loose = slack + 0.4 * up;
	vec4 got = pick(front, spot(over, 0.0), p.z, loose);
	if (got.a < 0.95) {
		vec4 more = lefty ? pick(from_left, spot(over, SIDE), p.z, loose) : pick(from_right, spot(over, -SIDE), p.z, loose);
		got = mix(more, vec4(got.rgb, max(got.a, more.a)), got.a);
	}
	return got;
}

// 水洼里照出来的屋、矮墙、车：眼睛看到水面，翻上去再往里走，走到正面那张长卷上记着的远近跟前，照着的就是它。
// 倒影不能画死在长卷上：它跟着镜头走，画死了镜头一挪就歪。没碰着东西，照着的是天，长卷上画的就是天的水色
vec4 mirrored(vec3 g, vec3 eye) {
	vec3 d = g - vec3(eye.xy, -eye.z);
	vec2 r = vec2(d.x, -d.y) / d.z;
	vec2 size = vec2(textureSize(front, 0));
	float was = 0.0;
	for (int i = 1; i <= 52; i++) {
		float s = 0.115 * float(i) + 0.75 * float(max(i - 43, 0));        // 五米以内有车轮这种细东西，一步只许走一两个点；再往里都是墙，步子放大
		vec3 p = vec3(g.xy + r * s, g.z + s);
		float over = p.z - (texelFetch(front, ivec2(spot(p, 0.0) * size), 0).a * (255.0 / 254.0) * (FAR.y - FAR.x) + FAR.x);
		if (over > 0.04 && over < 0.95) {
			float a = was;
			float b = s;
			for (int k = 0; k < 4; k++) {
				float m = (a + b) * 0.5;
				p = vec3(g.xy + r * m, g.z + m);
				over = p.z - (texelFetch(front, ivec2(spot(p, 0.0) * size), 0).a * (255.0 / 254.0) * (FAR.y - FAR.x) + FAR.x);
				if (over > 0.04 && over < 0.95) {
					b = m;
				} else {
					a = m;
				}
			}
			p = vec3(g.xy + r * b, g.z + b);
			return vec4(textureLod(front, spot(p, 0.0), 0.0).rgb, 1.0);
		}
		was = s;
	}
	return vec4(0.0);
}

void fragment() {
	float slack = 0.17 + 1.5 * fwidth(at.z) + 0.07 * max(at.z - 6.0, 0.0);       // 远处的模型减面减得多，松一点
	vec3 toward = face * sign(dot(face, CAMERA_POSITION_WORLD - now) + 0.0001);      // 模型的面有的朝里有的朝外，看得见的那一面总是冲着镜头
	bool side = abs(toward.x) > 0.55 && abs(toward.x) > abs(toward.z);
	bool lefty = side ? toward.x < 0.0 : now.x > CAMERA_POSITION_WORLD.x;
	vec4 own = texelFetch(plain, ivec2(int(kind.r * 255.0 + 0.5), int(kind.g * 255.0 + 0.5)), 0);
	vec3 col = mix(own.rgb * (0.45 + 0.75 * kind.b), lost, smoothstep(5.0, 13.0, at.z) * smoothstep(3.0, 0.2, at.y));
	vec4 got = vec4(0.0);
	vec3 p = at;
	if (at.z > 7.0 && at.x < RIDGE.x) {
		// 看景的镜头高一些，看得见屋脊后头的一条，画的时候全被脊瓦挡着：顺着脊瓦尖上头那一行的颜色接下来
		p.y = max(p.y, CZ + RIDGE.y * (at.z + D0));
	}
	if (!side) {
		vec2 uv = spot(p, 0.0);
		got = pick(front, uv, at.z, slack);
		if (abs(face.y) > 0.7 && got.a > 0.0) {
			// 地是湿的，正着看和斜着看亮得不一样：快到前头那样东西挡住的地方，慢慢换成斜着看的那张，不留一道锯齿
			float near_by = smoothstep(slack, slack * 3.0, abs(textureLod(front, uv, 3.0).a * (255.0 / 254.0) * (FAR.y - FAR.x) + FAR.x - at.z));
			if (near_by > 0.01) {
				vec4 more = lefty ? pick(from_left, spot(p, SIDE), at.z, slack) : pick(from_right, spot(p, -SIDE), at.z, slack);
				got.rgb = mix(got.rgb, more.rgb, near_by * more.a);
			}
		}
	}
	if (got.a < 0.95) {
		vec4 more = lefty ? pick(from_left, spot(p, SIDE), at.z, slack) : pick(from_right, spot(p, -SIDE), at.z, slack);
		got = mix(more, vec4(got.rgb, max(got.a, more.a)), got.a);
		if (got.a < 0.95) {
			more = side ? pick(front, spot(p, 0.0), at.z, slack) : (lefty ? pick(from_right, spot(p, -SIDE), at.z, slack) : pick(from_left, spot(p, SIDE), at.z, slack));
			got = mix(more, vec4(got.rgb, max(got.a, more.a)), got.a);
		}
	}
	for (int i = 1; i <= 3 && got.a < 0.95 && at.z > 7.0 && at.x < RIDGE.x; i++) {        // 崖脚往外撇的那一角，脊瓦尖上头是天：往里挪一点再取
		vec4 more = pick(front, spot(p - vec3(0.3 * float(i), 0.0, 0.0), 0.0), at.z, slack + 0.3);
		got = mix(more, vec4(got.rgb, max(got.a, more.a)), got.a);
	}
	// 远处别的东西露出来、哪张画里都没有的（灯后头那块崖的脚）：往上找到露着的那条边，顺着边上的颜色接下来
	if (got.a < 0.95 && at.z > 7.0) {
		float low_ = 0.0;
		float high = 0.0;
		vec4 found = vec4(0.0);
		for (int i = 1; i <= 7 && found.a < 0.95; i++) {
			low_ = high;
			high = 0.15 * float(i);
			found = above(at, high, lefty, slack);
		}
		for (int i = 0; i < 4 && found.a >= 0.95; i++) {
			float half_way = (low_ + high) * 0.5;
			vec4 more = above(at, half_way, lefty, slack);
			if (more.a >= 0.95) {
				high = half_way;
				found = more;
			} else {
				low_ = half_way;
			}
		}
		if (found.a >= 0.95) {
			vec4 more = above(at, high + 0.08, lefty, slack);        // 再高一点点：紧贴着边的那几个点沾着前头那样东西的颜色
			found = more.a >= 0.95 ? more : found;
		}
		got = mix(found, vec4(got.rgb, max(got.a, found.a)), got.a);
	}
	col = mix(col, got.rgb, got.a);
	if (pool.a > 0.0 && abs(face.y) > 0.7) {
		float w = smoothstep(0.52, 0.80, texture(wet, spot(at, 0.0)).r);
		if (w > 0.01) {
			float half_dot = 0.25 * fwidth(at.x);
			vec4 seen = mirrored(at - vec3(half_dot, 0.0, 0.0), CAMERA_POSITION_WORLD);
			vec4 beside = mirrored(at + vec3(half_dot, 0.0, 0.0), CAMERA_POSITION_WORLD);
			float k = seen.a + beside.a;
			col = mix(col, (seen.rgb * seen.a + beside.rgb * beside.a) / max(k, 0.5) * pool.rgb, 0.5 * k * w * pool.a);
		}
	}

	float puff = texture(noise, vec2(at.x * 0.031 - TIME * 0.0050, at.y * 0.085 + at.z * 0.021)).r * 0.62 + texture(noise, vec2(at.x * 0.083 + TIME * 0.0071, at.y * 0.19 - at.z * 0.05 + TIME * 0.0016)).g * 0.38;
	vec3 look = now - CAMERA_POSITION_WORLD;
	vec2 slant = look.xy / max(-look.z, 0.1);
	vec3 far = texture(sky, vec2((slant.x - sky_box.x) / (sky_box.y - sky_box.x) + drift, (sky_box.w - slant.y) / (sky_box.w - sky_box.z))).rgb;
	float ground = 1.5 * smoothstep(6.0, 8.3, at.x);
	float h = at.y - ground;
	if (lamp.w > 0.0) {
		vec3 l = now - lamp.xyz;
		float k = lamp.w / (1.0 + 2.2 * dot(l, l)) * step(-0.4, h);
		col += (vec3(1.0) - col) * (col * vec3(3.4, 2.1, 1.0) + vec3(0.055, 0.034, 0.016)) * k;      // 越亮的地方加得越少，不会照成一团白
	}
	float away = haze.z * (1.0 - exp(-max(at.z - haze.x, 0.0) / haze.y)) * (0.85 + 0.3 * puff);
	col = mix(col, far, away * own.a);
	float x2 = mix(mid_x.z, 1.0, smoothstep(mid_x.x, mid_x.y, at.x) * smoothstep(10.5, 5.5, at.x));
	float a = low.w * smoothstep(low.x, low.y, at.z) * smoothstep(low.z, 0.0, h) * x2 * (0.55 + 0.9 * puff);
	float b = wall.w * smoothstep(wall.x, wall.y, at.z) * smoothstep(wall.z, 0.2, h) * mix(wall_else, 1.0, smoothstep(-4.4, -6.6, at.x)) * (0.70 + 0.6 * puff);
	float c = yard.x * smoothstep(8.6, 10.8, at.x) * smoothstep(0.3, 1.6, at.z) * smoothstep(yard.y, 1.2, h) * (0.70 + 0.6 * puff);
	col = mix(col, mist, clamp(max(max(a, b), c), 0.0, 0.9) * own.a * step(-0.35, h));
	ALBEDO = col;
}
