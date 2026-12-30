shader_type spatial;
render_mode cull_disabled;
// 试验房里的人和敌人：还是全画面最黑的一块，但表面是真的，灯和逆光照得到，边上那一线亮是光自己打出来的，不是描的边。
// uniform 的名字照 look/silhouette.gdshader。灰模里敌人挨刀是发白（改 tint）；这间身后就是一片亮雾，一发白就化进雾里看不见了，
// 所以身子一直是黑的，挨刀那几格轮廓往外炸开一圈毛边，再收回来，像墨洇开（主美定的）。推多远由 skin.gd 看着 tint 给。

uniform vec3 tint = vec3(0.045, 0.048, 0.060);       // 这里只当“正在挨刀”的记号，颜色不用它
uniform float burst = 0.0;                           // 轮廓顺着法线推几米，0 = 平常；法线朝里的网格给负数
uniform float roll = 0.0;                            // 每一格换一副毛边
uniform float away = 1.0;                            // 刀把墨往哪边带：1 往右，-1 往左
uniform float rough : hint_range(0.05, 1.0) = 0.62;
uniform float sheen : hint_range(0.0, 1.0) = 0.42;   // 反光多强。0 = 纯黑的影子，只挡光

const vec3 INK = vec3(0.045, 0.048, 0.060);

vec3 to_linear(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

float dice(vec3 p) {
	return fract(sin(dot(floor(p), vec3(12.9898, 78.233, 37.719)) + roll) * 43758.5453);
}

void vertex() {
	if (burst != 0.0) {
		// 不是匀匀的一圈疙瘩：身子只胀开一点，七处里有一处甩出一条墨舌头，最长两拃，朝下的多。
		// 往哪儿甩：顺着刀去的方向，再带上“从身子往外”那一半。光顺着刀甩，鹤伏着的时候墨全甩在自己背上，看不见。
		vec3 q = VERTEX * 15.0;
		float r = dice(q);
		float tip = clamp(1.0 - length(fract(q) - 0.5) * 1.5, 0.0, 1.0);
		vec3 fling = vec3(away, 0.25 - 0.95 * fract(r * 17.0), 0.0);
		fling = (fling * mat3(MODEL_MATRIX)) / dot(MODEL_MATRIX[0].xyz, MODEL_MATRIX[0].xyz);
		fling = normalize(fling * 0.8 + NORMAL * sign(burst) * vec3(0.6, 0.6, 0.0));
		VERTEX += NORMAL * burst * (0.15 + 0.35 * r) + fling * abs(burst) * smoothstep(0.84, 0.97, r) * tip * tip * 9.0;
	}
}

void fragment() {
	// 朝着镜头的面，法线就得朝着镜头。不能看 FRONT_FACING：人和鹤朝左是整个镜像过来的，鹤那份网格的法线又全朝里，
	// 照它翻会翻反，朝着镜头的一面反倒被身后的灯和逆光照灰，腿就化进台基里。
	if (dot(NORMAL, VIEW) < 0.0) {
		NORMAL = -NORMAL;
	}
	// 底色压得比灰模里还黑：灰模那个数是平涂的，这里还要加上灯照出来的
	// 挨刀那几格什么光都不吃，就是一团黑墨：胀开的面大，一受光就露出一块块平板。
	float lit = burst == 0.0 ? 1.0 : 0.0;
	ALBEDO = to_linear(INK) * 0.35 * lit;
	ROUGHNESS = rough;
	SPECULAR = sheen * lit;
}
