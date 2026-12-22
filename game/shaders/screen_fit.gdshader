shader_type canvas_item;
// 12-17 画面外框（screen.gd）：把游戏画布按比例贴满窗口里的框。画布贴图要用线性取样。
//   pixel_art = true（像素房间 640×360）：锐利放大。每个屏幕像素先找到它落在哪个像素格里，格子中间取格子本色，
//     只有离格子边不到半个屏幕像素的地方才和隔壁格子线性过渡。窗口是整数倍时每个屏幕像素都取在格子正中，
//     结果和最近点放大逐像素一样；不是整数倍时不会出现有的格子宽、有的格子窄。
//   pixel_art = false（残亭油画 1920×1080）：框比画布小就在每个屏幕像素的覆盖范围里取 4×4 个点平均（约等于按面积缩小），
//     框比画布大就直接线性放大。
uniform vec2 src_size = vec2(640.0, 360.0);    // 画布像素
uniform vec2 dst_size = vec2(1920.0, 1080.0);  // 框在屏幕上的像素
uniform bool pixel_art = true;

void fragment() {
	vec2 scale = dst_size / src_size;
	if (pixel_art) {
		vec2 k = max(scale, vec2(1.0));
		vec2 texel = UV * src_size;
		vec2 cell = floor(texel);
		vec2 d = fract(texel) - 0.5;                 // 离格子中心多远（格子为单位）
		vec2 keep = 0.5 - 0.5 / k;                   // 这么近以内取本色
		vec2 f = (d - clamp(d, -keep, keep)) * k + 0.5;
		COLOR = texture(TEXTURE, (cell + f) / src_size);
	} else if (scale.x < 1.0 || scale.y < 1.0) {
		vec2 foot = 1.0 / dst_size;                  // 一个屏幕像素在贴图坐标里有多大
		vec4 sum = vec4(0.0);
		for (int j = 0; j < 4; j++) {
			for (int i = 0; i < 4; i++) {
				vec2 o = (vec2(float(i), float(j)) + 0.5) * 0.25 - 0.5;
				sum += texture(TEXTURE, UV + o * foot);
			}
		}
		COLOR = sum * (1.0 / 16.0);
	} else {
		COLOR = texture(TEXTURE, UV);
	}
}
