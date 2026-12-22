extends RefCounted
## 《烛城》基准色板：原样抄自 docs/08 第 7.3 节，改色先改规范。
## 引线颜色不在规范色板里，单独放在 THREAD_CANDIDATES。

const PALETTE: Dictionary = {
	"ink_player": Color(0.045, 0.048, 0.060),
	"ink_bleed": Color(0.065, 0.072, 0.088),
	"fg_frame": Color(0.030, 0.032, 0.038),
	"ground_stone": Color(0.095, 0.105, 0.120),
	"ground_wet_edge": Color(0.46, 0.49, 0.52),
	"alley_mid_wall": Color(0.24, 0.26, 0.29),
	"rain_mist_bg": Color(0.38, 0.42, 0.46),
	"moss_dark": Color(0.16, 0.25, 0.17),
	"shop_plaster": Color(0.36, 0.32, 0.27),
	"shop_wood": Color(0.18, 0.145, 0.115),
	"shop_lamp_glow": Color(0.98, 0.74, 0.38),
	"hemp_wrap": Color(0.74, 0.70, 0.62),
	"wax_husk": Color(0.78, 0.76, 0.71),
	"white_tower": Color(0.76, 0.78, 0.76),
	"peak_flame": Color(1.0, 0.96, 0.86),
	"vfx_parry_gold": Color(1.0, 0.86, 0.44),
	"vfx_blade_edge": Color(0.88, 0.87, 0.82),
	"vfx_crimson": Color(0.88, 0.34, 0.30),
}

## 活扣引线颜色（08 第 8 节第 2 条）：用户 2026-12-14 定为“黑”，其余保留作对照。
const THREAD_CANDIDATES: Dictionary = {
	"黑": Color(0.0, 0.0, 0.0),
	"暗红": Color(0.58, 0.17, 0.15),
	"浅灰白": Color(0.82, 0.82, 0.80),
	"素麻": Color(0.74, 0.70, 0.62),
}


static func c(key: String) -> Color:
	var col: Color = PALETTE[key]
	return col
