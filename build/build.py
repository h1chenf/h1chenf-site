"""把 docs/01–07 生成网页。用法：python3 build/build.py docs public/index.html build/template.html

哪些内容上网页，由文档里的行尾标记决定（在 GitHub 上看不见）：
  <!-- 剧透 -->    结局、净火蜡、主角怎么死的这类，不上网页
  <!-- 内部 -->    制作备注、管线、只给协作者看的规则，不上网页
  <!-- 上网页 -->  「待讨论」默认不上网页，标了这个的小节才上，归到"构思中"
标在标题上管整节（连同下面的小标题），标在别的行上只管那一行和它缩进的子项。
「未涉及」整段不上网页。08 美术统一感规范是执行标准，只留在仓库里。
"""
import pathlib
import re
import sys

import markdown

CH = [("01-世界观.md", "world", "世界观", "World"), ("02-剧情.md", "story", "剧情", "Story"),
      ("03-角色.md", "people", "角色", "Characters"), ("04-美术.md", "art", "美术", "Art"),
      ("05-战斗.md", "combat", "战斗", "Combat"), ("06-地图与关卡.md", "map", "地图与关卡", "Map"),
      ("07-音乐与声音.md", "sound", "音乐与声音", "Sound")]


def fig(src, w, h, alt, left, right, cls=""):
    return (f'<figure class="fig {cls}"><div class="box"><img src="images/{src}" width="{w}" height="{h}" loading="lazy" decoding="async" alt="{alt}"></div>'
            f'<figcaption><span>{left}</span><span>{right}</span></figcaption></figure>')


# 章节配图：（章节, 小节标题）→ 图，插在那个小节的标题下面。图片放在 public/images/
FIG = {
    ("people", "主角外形"): fig("luoying-v1.webp", 1024, 1024, "裸影的早期概念图", "裸影", "早期概念图"),
    ("people", "洇影：已经在游戏里的"): fig("foes.webp", 2280, 880, "六只洇影在游戏里出招", "伏闩、负笼、悬帷、缄伞、倾担、滞渡", "实机画面", "wide"),
    ("combat", "十个技能"): fig("skills.webp", 2400, 649, "缠丝、翻鹞、穿针三个技能的逐格画面", "缠丝、翻鹞、穿针", "逐格画面", "wide"),
}

MARK = re.compile(r"[ \t]*<!--\s*(剧透|内部|上网页)\s*-->[ \t]*$")
SPOILER = ("净火蜡", "入火世界", "真结局", "坏结局", "普通结局", "隐藏终战", "收针", "抽尽")
TMP = "（暂定）"


def public(md, name):
    """按标记挑出能上网页的行，返回（正文, 构思中）两段 markdown。"""
    done, idea = [], []
    part, hide, indent = "", 0, None        # 在哪个二级标题下；正在跳过几级标题的小节（0 = 没在跳过）；正在跳过缩进多深的子项
    for line in md.splitlines():
        m = MARK.search(line)
        tag, line = (m.group(1), line[:m.start()]) if m else ("", line)
        if "<!--" in line:
            sys.exit(f"{name}：看不懂的标记，只能写在行尾，只认 剧透 / 内部 / 上网页：{line.strip()}")
        head = re.match(r"(#{1,6}) +(.*)", line)
        if head:
            level, title, indent = len(head.group(1)), head.group(2), None
            if level <= 2:
                part, hide = title if level == 2 else "", 0
                continue
            if hide and level > hide:       # 还在跳过的小节里面
                continue
            waiting = part == "待讨论" and level == 3 and tag != "上网页"
            hide = level if waiting or tag in ("剧透", "内部") else 0
        elif line.strip():
            depth = len(line) - len(line.lstrip())
            if indent is not None and depth > indent:
                continue
            indent = depth if tag else None
            if tag:
                continue
        if hide:
            continue
        if part == "已定":
            done.append(line)
        elif part == "待讨论" and (head or idea):
            idea.append(line)
    text = "\n".join(done), "\n".join(idea)
    leak = [w for w in SPOILER if w in "".join(text)]
    if leak:
        sys.exit(f"{name}：要上网页的内容里有剧透词 {leak}，请在那一行或那个标题的行尾加 <!-- 剧透 -->")
    return text


def fix(md):
    parts = re.split(r"(```[\s\S]*?```)", md)
    for i in range(0, len(parts), 2):
        s = parts[i]
        s = re.sub(r"(?m)^ {2,3}(- )", r"    \1", s)                    # 2、3 空格缩进的子列表
        s = re.sub(r"(?m)^(?!\s*(?:[-*]|\d+\.)\s)(.+)\n(?=\s*(?:[-*]|\d+\.)\s)", r"\1\n\n", s)  # 列表前补空行
        parts[i] = s
    return "".join(parts)


def render(md, aid, ids):
    """markdown → html：### 变 h4，「（暂定）」变小标签，小节带上 id 和配图。"""
    h = markdown.markdown(fix(md), extensions=["tables", "fenced_code"])
    h = h.replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")
    h = re.sub(r"<(/?)h4>", r"<\1h5>", h)

    def section(m):
        title = m.group(1)
        name = title.replace(TMP, "")
        ids[name] = f"{aid}-{len(ids) + 1}"
        tmp = '<span class="tmp">暂定</span>' if TMP in title else ""
        return f'<h4 id="{ids[name]}">{name}{tmp}</h4>' + FIG.get((aid, name), "")
    return re.sub(r"<h3>(.*?)</h3>", section, h)


def main(src, out, tpl):
    pages, ids = [], {}
    for no, (fn, aid, title, en) in enumerate(CH, 1):
        done, idea = public((src / fn).read_text(encoding="utf-8"), fn)
        ids[f"{no:02d}"] = here = {}
        body = render(done, aid, here)
        if idea.strip():
            body += '<h3 class="lab open"><span>构思中 · IN PROGRESS</span></h3>' + render(idea, aid, here)
        pages.append(body)
    missing = [k for k in FIG if k[1] not in {n for d in ids.values() for n in d}]
    if missing:
        sys.exit(f"配图找不到对应的小节：{missing}")

    def link(m):        # 「见 04「烛塔：针塔」」→ 跳到那个小节；小节没上网页就只留文字，并在日志里提醒
        no, name = m.group(1), m.group(2)
        if name in ids.get(no, {}):
            return f'<a href="#{ids[no][name]}">{m.group(0)}</a>'
        print(f"提醒：引用的小节没上网页或者不存在：{m.group(0)}")
        return m.group(0)

    secs, nav = [], []
    for no, ((_, aid, title, en), body) in enumerate(zip(CH, pages), 1):
        body = re.sub(r"(0[1-9])「([^」]+)」", link, body)
        secs.append(f'<section class="chap" id="{aid}"><div class="sep" data-words="{en.upper()},{title}"></div>'
                    f'<header class="chead"><span class="no">{no:02d}</span><h2>{title}</h2><span class="en">{en}</span></header>'
                    f'<div class="doc">{body}</div></section>')
        nav.append(f'<a class="btn" href="#{aid}"><span>{title}</span><kbd>{no:02d}</kbd></a>')
    page = tpl.read_text(encoding="utf-8").replace("{{NAV}}", "".join(nav)).replace("{{CHAPTERS}}", "\n".join(secs))
    out.write_text(page, encoding="utf-8")
    print("ok", out.stat().st_size)


if __name__ == "__main__":
    main(*map(pathlib.Path, sys.argv[1:4]))
