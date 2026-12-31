"""把 docs/01–07 读成一章一章的小节。

哪些内容上网页，由文档里的行尾标记决定（在 GitHub 上看不见）：
  <!-- 剧透 -->    结局、净火蜡、主角怎么死的这类，不上网页
  <!-- 内部 -->    制作备注、管线、只给协作者看的规则，不上网页
  <!-- 上网页 -->  「待讨论」默认不上网页，标了这个的小节才上，归到“构思中”
标在标题上管整节（连同下面的小标题），标在别的行上只管那一行和它缩进的子项。
「未涉及」整段不上网页。08 美术统一感规范是执行标准，只留在仓库里。
"""
import html
import re
import sys
from dataclasses import dataclass, field

import markdown

MARK = re.compile(r"[ \t]*<!--\s*(剧透|内部|上网页)\s*-->[ \t]*$")
SPOILER = ("净火蜡", "入火世界", "真结局", "坏结局", "普通结局", "隐藏终战", "收针", "抽尽")
TMP = "（暂定）"
REF = re.compile(r"(0[1-9])「([^」]+)」")


@dataclass
class Section:
    title: str
    draft: bool                                    # 标题带（暂定）
    idea: bool                                     # 来自「待讨论」，归到“构思中”
    source: str
    html: str = ""

    @property
    def id(self):
        return re.sub(r"\s+", "-", self.title)

    @property
    def text(self):                                # 给搜索和悬浮预览用的纯文字
        t = re.sub(r"<figure.*?</figure>", "", self.html, flags=re.S)
        t = re.sub(r"</(p|li|h\d|tr|dt|dd|div)>", "\n", t)
        t = re.sub(r"</t[dh]>", "　", t)
        return re.sub(r"\s*\n\s*", "\n", html.unescape(re.sub(r"<[^>]+>", "", t))).strip()


@dataclass
class Chapter:
    no: str
    id: str
    title: str
    rise: float
    sections: list = field(default_factory=list)

    @property
    def settled(self):
        return [s for s in self.sections if not s.idea]

    @property
    def ideas(self):
        return [s for s in self.sections if s.idea]


def public(md, name):
    """按标记挑出能上网页的行，返回（正文, 构思中）两段 markdown。"""
    done, idea = [], []
    part, hide, indent = "", 0, None               # 在哪个二级标题下；正在跳过几级标题的小节（0 = 没在跳过）；正在跳过缩进多深的子项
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
            if hide and level > hide:              # 还在跳过的小节里面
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


def tidy(md):
    """docs 里的写法比标准 markdown 随意一点，先补齐再转"""
    parts = re.split(r"(```[\s\S]*?```)", md)
    for i in range(0, len(parts), 2):
        s = re.sub(r"(?m)^ {2,3}(- )", r"    \1", parts[i])                 # 2、3 空格缩进的子列表
        s = re.sub(r"([：。])\*\* ", r"\1**", re.sub(r'"([^"\n]+)"', r"“\1”", s))      # 直引号换成弯的；全角标点后面不用再空一格
        parts[i] = re.sub(r"(?m)^(?!\s*(?:[-*]|\d+\.)\s)(.+)\n(?=\s*(?:[-*]|\d+\.)\s)", r"\1\n\n", s)      # 列表前补空行
    return "".join(parts)


def split(md, idea):
    """按 ### 切成小节"""
    for block in re.split(r"(?m)^(?=### )", md):
        if not block.strip():
            continue
        if not block.startswith("### "):
            sys.exit(f"正文要放在 ### 小节里：{block.strip()[:40]}")
        title, _, body = block[4:].partition("\n")
        yield Section(title.replace(TMP, "").strip(), TMP in title, idea, body)


def table(source):
    """小节里的第一张表：（前面的 md, 表头, 每一行, 后面的 md）。单元格已经转成 html。没有表就给 None"""
    m = re.search(r"(?m)^\|.+\|[ \t]*\n\|(?:[ \t]*:?-+:?[ \t]*\|)+[ \t]*\n(?:\|.*\|[ \t]*(?:\n|$))+", source)
    if not m:
        return None
    rows = [[c.strip() for c in line.strip().strip("|").split("|")] for line in m.group(0).strip().splitlines()]
    return source[:m.start()], [c.replace(TMP, "") for c in rows[0]], [[inline(c) for c in r] for r in rows[2:]], source[m.end():]


def to_html(md):
    h = markdown.markdown(tidy(md), extensions=["tables", "fenced_code"])
    h = re.sub(r"<(/?)h4>", r"<\1h3>", h)
    return re.sub(r"<table>.*?</table>", label_cells, h, flags=re.S)


def inline(md):
    return re.sub(r"^<p>|</p>$", "", markdown.markdown(tidy(md)))


def label_cells(m):
    """每个格子带上自己那一列的名字：手机上一行摊成一张卡片时要用"""
    t = m.group(0).replace(TMP, "")
    heads = re.findall(r"<th[^>]*>(.*?)</th>", t)

    def row(r):
        cells = iter(heads)
        return re.sub(r"<td[^>]*>", lambda _: f'<td data-label="{html.escape(next(cells, ""))}">', r.group(0))
    return '<div class="table">' + re.sub(r"<tr>.*?</tr>", row, t, flags=re.S) + "</div>"


def load(folder, config):
    chapters = []
    for no, c in enumerate(config["chapter"], 1):
        done, idea = public((folder / c["file"]).read_text(encoding="utf-8"), c["file"])
        chapters.append(Chapter(f"{no:02d}", c["id"], c["title"], c["rise"], [*split(done, False), *split(idea, True)]))
    return chapters


def link_refs(chapters, url):
    """「见 04「烛塔：针塔」」→ 跳到那个小节；小节没上网页就只留文字，返回这些落空的引用"""
    where = {(c.no, s.title): (c, s) for c in chapters for s in c.sections}
    lost = []
    for c in chapters:
        for s in c.sections:
            def link(m):
                hit = where.get((m.group(1), m.group(2)))
                if not hit:
                    lost.append(f"{c.no}「{s.title}」里的 {m.group(0)}")
                    return m.group(0)
                return f'<a class="ref" href="{url(hit[0].id, hit[1].id, c.id)}" data-ref="{hit[0].id}/{hit[1].id}">{m.group(0)}</a>'
            s.html = REF.sub(link, s.html)
    return lost
