#!/usr/bin/env python3
"""校验 Obsidian 笔记库的结构、链接与版式约定。"""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".obsidian", ".opencode", ".zed", ".github", "scripts", "templates"}

LINK_RE = re.compile(r"!?\[\[([^\]|#]+?)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]")
EMBED_RE = re.compile(r"!\[\[([^\]|#]+?\.svg)(?:[|#][^\]]*)?\]\]")
CAPTION_RE = re.compile(r"\*\*图(\d+[a-z]?)：\*\*")
SECRET_START_RE = re.compile(r"^\s*>\s*\[!secret\]")
SECRET_HEADER_RE = re.compile(r"^\s*>\s*\[!secret\]- 答案\s*$")
CALLOUT_START_RE = re.compile(r"^\s*>\s*\[!")
NOTE_NAME_RE = re.compile(r"^(\d{2})-(.+)$")
SVG_NAME_RE = re.compile(r"^(\d{2})-图(\d+[a-z]?)-(.+)\.svg$")
EXAM_NAME_RE = re.compile(r"^(\d{4}-\d{4})学年真题$")


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []

    def error(self, path: Path, line: int, message: str) -> None:
        location = path.relative_to(ROOT).as_posix()
        if line:
            self.errors.append(f"{location}:{line}: {message}")
        else:
            self.errors.append(f"{location}: {message}")


def read_text(path: Path, report: Report) -> str | None:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        report.error(path, 0, f"无法读取：{exc}")
        return None
    if raw.startswith(b"\xef\xbb\xbf"):
        report.error(path, 1, "文件带 UTF-8 BOM")
        raw = raw[3:]
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        report.error(path, 0, f"不是合法的 UTF-8 文本：{exc}")
        return None


def code_free_lines(text: str):
    """逐行产出内容，跳过围栏代码块并去掉行内代码。"""
    in_fence = False
    for lineno, line in enumerate(text.splitlines(), 1):
        if re.match(r"^\s*(```|~~~)", line):
            in_fence = not in_fence
            yield lineno, "", False
            continue
        if in_fence:
            yield lineno, "", False
            continue
        cleaned = re.sub(r"`+[^`]*`+", "", line)
        yield lineno, cleaned, True


def check_hygiene(path: Path, text: str, report: Report) -> None:
    if "\r" in text:
        report.error(path, 0, "包含 CR 或 CRLF 行尾，应统一为 LF")
    lines = text.splitlines()
    for lineno, line in enumerate(lines, 1):
        if line.rstrip(" \t") != line:
            report.error(path, lineno, "行尾有多余空白")
        if "\t" in line:
            report.error(path, lineno, "包含制表符")
    if text and not text.endswith("\n"):
        report.error(path, len(lines), "文件末尾缺少换行")


def extract_links(text: str) -> list[str]:
    targets = []
    for _, line, usable in code_free_lines(text):
        if not usable:
            continue
        for match in LINK_RE.finditer(line):
            target = match.group(1).strip().rstrip("\\")
            targets.append(target.rsplit("/", 1)[-1])
    return targets


def check_links(path: Path, text: str, md_stems: set[str], svg_names: set[str], report: Report) -> None:
    for lineno, line, usable in code_free_lines(text):
        if not usable:
            continue
        for match in LINK_RE.finditer(line):
            target = match.group(1).strip().rstrip("\\")
            if not target:
                continue
            name = target.rsplit("/", 1)[-1]
            if name.endswith(".svg"):
                if name not in svg_names:
                    report.error(path, lineno, f"图片嵌入目标不存在：{target}")
            else:
                stem = name[:-3] if name.endswith(".md") else name
                if stem not in md_stems:
                    report.error(path, lineno, f"双链目标不存在：{target}")
        if line.lstrip().startswith("|"):
            for match in re.finditer(r"\[\[([^\]]+)\]\]", line):
                if re.search(r"(?<!\\)\|", match.group(1)):
                    report.error(path, lineno, "表格中的双链别名分隔符应写作 \\|")


def check_formulas(path: Path, text: str, report: Report) -> None:
    count = sum(line.count("$$") for _, line, usable in code_free_lines(text) if usable)
    if count % 2:
        report.error(path, 0, "$$ 公式定界符未配对")


def next_nonempty(lines: list[str], start: int) -> str:
    for line in lines[start:]:
        if line.strip():
            return line
    return ""


def check_secret_callouts(path: Path, text: str, report: Report) -> None:
    lines = text.splitlines()
    in_fence = False
    for index, line in enumerate(lines):
        if re.match(r"^\s*(```|~~~)", line):
            in_fence = not in_fence
            continue
        if in_fence or not SECRET_START_RE.match(line):
            continue
        if not SECRET_HEADER_RE.match(line):
            report.error(path, index + 1, "折叠答案标题应写作 > [!secret]- 答案")
        j = index + 1
        while j < len(lines):
            current = lines[j]
            if current.startswith(">"):
                j += 1
                continue
            following = next_nonempty(lines, j + 1)
            if not current.strip():
                if following.startswith(">") and not CALLOUT_START_RE.match(following):
                    report.error(path, j + 1, "折叠答案内空行缺少 >，会截断答案块")
                    j += 1
                    continue
                break
            if following.startswith(">") and not CALLOUT_START_RE.match(following):
                report.error(path, j + 1, "折叠答案内容未以 > 开头，可能漏出折叠块")
            break


def parse_frontmatter(text: str) -> dict | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        return None
    data: dict = {}
    key = None
    for raw in lines[1:end]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        match = re.match(r"^([A-Za-z0-9_\u4e00-\u9fff]+):\s*(.*)$", raw)
        if match:
            key = match.group(1)
            value = match.group(2).strip()
            if value == "":
                data[key] = []
            elif value.startswith("[") and value.endswith("]"):
                data[key] = [
                    item.strip().strip("'\"")
                    for item in value[1:-1].split(",")
                    if item.strip()
                ]
            else:
                data[key] = value.strip("'\"")
        elif raw.lstrip().startswith("- ") and key is not None:
            if not isinstance(data.get(key), list):
                data[key] = []
            data[key].append(raw.lstrip()[2:].strip().strip("'\""))
    return data


def check_note(
    path: Path,
    text: str,
    kind: str,
    subject_name: str,
    subject_index_stem: str,
    report: Report,
) -> None:
    frontmatter = parse_frontmatter(text)
    if frontmatter is None:
        report.error(path, 1, "缺少 YAML frontmatter")
        return
    title = frontmatter.get("title")
    if not isinstance(title, str) or not title:
        report.error(path, 1, "frontmatter 缺少 title")
    if frontmatter.get("课程") != subject_name:
        report.error(path, 1, f"frontmatter 的「课程」应为 {subject_name}")
    tags = frontmatter.get("tags", [])
    if isinstance(tags, str):
        tags = [tags]
    if not isinstance(tags, list):
        tags = []

    h1_lines = [match.group(1).strip() for match in re.finditer(r"^#\s+(.+?)\s*$", text, re.M)]
    if len(h1_lines) != 1:
        report.error(path, 0, f"一级标题应恰好一个，实际 {len(h1_lines)} 个")
    elif isinstance(title, str) and h1_lines[0] != title:
        report.error(path, 0, "一级标题与 frontmatter title 不一致")

    last_line = next((line.strip() for line in reversed(text.splitlines()) if line.strip()), "")

    if kind in ("course", "math", "pending"):
        for required in ("课程笔记", subject_name):
            if required not in tags:
                report.error(path, 1, f"tags 缺少「{required}」")
        if kind == "math" and "数学工具" not in tags:
            report.error(path, 1, "tags 缺少「数学工具」")
        if kind == "pending" and "待整理" not in tags:
            report.error(path, 1, "tags 缺少「待整理」")
        match = NOTE_NAME_RE.match(path.stem)
        if not match:
            report.error(path, 0, "文件名应为 NN-主题：问题？.md")
        else:
            if not path.stem.endswith("？"):
                report.error(path, 0, "课程笔记文件名应以「？」结尾")
            if isinstance(title, str) and title != match.group(2):
                report.error(path, 0, "title 应等于去掉 NN- 编号后的文件名")
        if "## 文末评论 · Q&A" not in text:
            report.error(path, 0, "缺少「## 文末评论 · Q&A」小节")
        if "[[课程笔记索引]]" not in last_line:
            report.error(path, 0, "文末导航应以「返回 [[课程笔记索引]]」收尾")
        if kind == "pending" and "> [!info] 待整理笔记" not in text:
            report.error(path, 0, "待整理笔记缺少「> [!info] 待整理笔记」提示块")

    elif kind == "exam":
        if "真题" not in tags or subject_name not in tags:
            report.error(path, 1, "tags 应包含「真题」与学科名")
        for required in ("学年", "学期", "卷别", "满分"):
            if required not in frontmatter:
                report.error(path, 1, f"frontmatter 缺少「{required}」")
        match = EXAM_NAME_RE.match(path.stem)
        if not match:
            report.error(path, 0, "真题文件名应为 YYYY-YYYY学年真题.md")
        else:
            year = match.group(1)
            if frontmatter.get("学年") != year:
                report.error(path, 1, f"frontmatter 的「学年」应为 {year}")
            if f"{subject_name}/{year}" not in tags:
                report.error(path, 1, f"tags 缺少「{subject_name}/{year}」")
        if "> [!info] 考试信息" not in text:
            report.error(path, 0, "缺少「> [!info] 考试信息」提示块")
        if f"[[{subject_index_stem}]]" not in last_line:
            report.error(path, 0, "文末导航应返回学科索引")

    elif kind == "course_index":
        if "索引" not in tags or "课程笔记" not in tags:
            report.error(path, 1, "tags 应包含「索引」与「课程笔记」")
        if isinstance(title, str) and title != path.stem:
            report.error(path, 0, "索引页 title 应与文件名一致")
        if "[[README" not in last_line:
            report.error(path, 0, "索引页文末应返回 [[README|项目主页]]")

    elif kind == "subject_index":
        if "索引" not in tags:
            report.error(path, 1, "tags 缺少「索引」")
        if isinstance(title, str) and title != path.stem:
            report.error(path, 0, "索引页 title 应与文件名一致")
        if "[[README" not in last_line:
            report.error(path, 0, "索引页文末应返回 [[README|项目主页]]")


def check_note_figures(path: Path, text: str, assets: Path, report: Report) -> None:
    embeds = EMBED_RE.findall(text)
    captions = CAPTION_RE.findall(text)
    if len(embeds) != len(captions):
        report.error(
            path,
            0,
            f"图片嵌入数量（{len(embeds)}）与图注数量（{len(captions)}）不一致",
        )
        return
    note_no = path.stem[:2]
    for embed, caption in zip(embeds, captions):
        if "/" in embed:
            report.error(path, 0, f"嵌入图片请使用短链接：{embed}")
        if not embed.startswith(f"{note_no}-图{caption}-"):
            report.error(path, 0, f"图注「图{caption}」与嵌入图片 {embed} 的编号不一致")
        if not (assets / embed).is_file():
            report.error(path, 0, f"图片不在本篇的 assets/ 目录中：{embed}")


def check_numbering(paths: list[Path], require_contiguous: bool, report: Report) -> None:
    groups: dict[Path, list[Path]] = defaultdict(list)
    for path in paths:
        groups[path.parent].append(path)
    for parent, items in groups.items():
        seen: dict[int, Path] = {}
        for path in sorted(items):
            match = NOTE_NAME_RE.match(path.stem)
            if not match:
                continue
            number = int(match.group(1))
            if number in seen:
                report.error(path, 0, f"编号重复：{number:02d}")
            seen[number] = path
        if require_contiguous and sorted(seen) != list(range(1, len(seen) + 1)):
            numbers = "、".join(f"{n:02d}" for n in sorted(seen))
            report.error(parent, 0, f"笔记编号应从 01 连续递增，实际为：{numbers}")


def check_svg(path: Path, strict: bool, report: Report) -> None:
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        report.error(path, 0, f"SVG 不是合法的 XML：{exc}")
        return
    tag = root.tag.rsplit("}", 1)[-1]
    if tag != "svg":
        report.error(path, 0, "根元素不是 <svg>")
        return
    if strict:
        if not root.attrib.get("viewBox"):
            report.error(path, 0, "SVG 缺少 viewBox")
        has_title = any(
            child.tag.rsplit("}", 1)[-1] == "title" and (child.text or "").strip()
            for child in list(root)
        )
        if not has_title:
            report.error(path, 0, "SVG 缺少非空的 <title>")


def check_assets(subject_dir: Path, texts: dict[Path, str], report: Report) -> None:
    for assets in sorted(p for p in subject_dir.rglob("assets") if p.is_dir()):
        is_exam_assets = assets.parent.name == "01-历年真题"
        if is_exam_assets:
            continue
        notes = [p for p in assets.parent.glob("*.md") if NOTE_NAME_RE.match(p.stem)]
        for svg in sorted(assets.glob("*.svg")):
            match = SVG_NAME_RE.match(svg.name)
            if not match:
                report.error(svg, 0, "SVG 文件名应为 NN-图号-图片名称.svg")
                continue
            prefix = match.group(1)
            matching = [
                note
                for note in notes
                if NOTE_NAME_RE.match(note.stem).group(1) == prefix
            ]
            if len(matching) != 1:
                report.error(svg, 0, f"找不到编号为 {prefix} 的唯一对应笔记")
                continue
            note_text = texts.get(matching[0], "")
            if svg.name not in set(EMBED_RE.findall(note_text)):
                report.error(svg, 0, f"SVG 未被对应笔记 {matching[0].name} 嵌入")


def check_readme_count(
    readme: Path, text: str, index_stem: str, actual: int, report: Report
) -> None:
    found = False
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.lstrip().startswith("|") or f"[[{index_stem}]]" not in line:
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        numbers = [int(cell) for cell in cells if cell.isdigit()]
        if numbers:
            found = True
            if numbers[-1] != actual:
                report.error(
                    readme,
                    lineno,
                    f"{index_stem} 的篇数写作 {numbers[-1]}，实际为 {actual}",
                )
    if not found:
        report.error(readme, 0, f"README 主索引表未找到 {index_stem} 的篇数")


def check_subject(
    subject_dir: Path,
    md_files: list[Path],
    texts: dict[Path, str],
    svg_files: list[Path],
    report: Report,
) -> None:
    subject_name = re.sub(r"^\d{2}-", "", subject_dir.name)
    exam_dir = subject_dir / "01-历年真题"
    course_dir = subject_dir / "02-课程笔记"
    pending_dir = subject_dir / "98-待整理"
    math_dir = course_dir / "99-数学工具"
    subject_index = subject_dir / f"{subject_name}索引.md"
    course_index = course_dir / "课程笔记索引.md"
    subject_index_stem = subject_index.stem

    for required_path in (subject_index, course_index):
        if not required_path.is_file():
            report.error(subject_dir, 0, f"缺少索引页：{required_path.name}")

    subject_md = [p for p in md_files if subject_dir in p.parents]
    kinds: dict[Path, str] = {}
    for path in subject_md:
        kind = None
        if path == subject_index:
            kind = "subject_index"
        elif path == course_index:
            kind = "course_index"
        elif exam_dir in path.parents:
            if path.parent != exam_dir:
                report.error(path, 0, "真题应直接放在 01-历年真题/ 下")
            kind = "exam"
        elif course_dir in path.parents:
            if math_dir in path.parents:
                kind = "math"
            elif path.parent.parent == course_dir:
                kind = "course"
            else:
                report.error(path, 0, "课程笔记应放在 02-课程笔记/NN-章名/ 下")
        elif pending_dir in path.parents:
            kind = "pending"
        else:
            report.error(path, 0, "笔记不在约定的学科目录下")
        if kind is None:
            continue
        kinds[path] = kind
        check_note(path, texts.get(path, ""), kind, subject_name, subject_index_stem, report)

    course_notes = [p for p, k in kinds.items() if k == "course"]
    math_notes = [p for p, k in kinds.items() if k == "math"]
    pending_notes = [p for p, k in kinds.items() if k == "pending"]
    exam_notes = [p for p, k in kinds.items() if k == "exam"]

    check_numbering(course_notes, True, report)
    check_numbering(math_notes, True, report)
    check_numbering(pending_notes, False, report)

    for path in course_notes + math_notes + pending_notes:
        check_note_figures(path, texts.get(path, ""), path.parent / "assets", report)

    expected_notes = course_notes + math_notes + pending_notes
    expected_stems = {p.stem for p in expected_notes}
    if course_index.is_file():
        course_text = texts.get(course_index, "")
        linked = set(extract_links(course_text))
        missing = sorted(expected_stems - linked)
        if missing:
            report.error(course_index, 0, "索引未列出以下正文笔记：" + "、".join(missing))
        by_stem = {p.stem: p for p in expected_notes}
        last_number: dict[str, int] = {}
        for target in extract_links(course_text):
            path = by_stem.get(target)
            if path is None:
                continue
            match = NOTE_NAME_RE.match(path.stem)
            if not match:
                continue
            number = int(match.group(1))
            parent_key = path.parent.relative_to(subject_dir).as_posix()
            if parent_key in last_number and number <= last_number[parent_key]:
                report.error(
                    course_index,
                    0,
                    f"索引中的篇目顺序与文件编号不一致：{path.stem}",
                )
            last_number[parent_key] = number

    exam_stems = {p.stem for p in exam_notes}
    if subject_index.is_file():
        subject_text = texts.get(subject_index, "")
        missing_exams = sorted(exam_stems - set(extract_links(subject_text)))
        if missing_exams:
            report.error(
                subject_index, 0, "索引未列出以下真题：" + "、".join(missing_exams)
            )

    readme = ROOT / "README.md"
    if readme in texts:
        check_readme_count(readme, texts[readme], course_index.stem, len(expected_stems), report)
        check_readme_count(readme, texts[readme], subject_index.stem, len(exam_stems), report)

    check_assets(subject_dir, texts, report)


def main() -> int:
    report = Report()
    md_files: list[Path] = []
    svg_files: list[Path] = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        relative_parts = path.relative_to(ROOT).parts
        if any(part in SKIP_DIRS for part in relative_parts):
            continue
        if path.suffix == ".md":
            md_files.append(path)
        elif path.suffix == ".svg":
            svg_files.append(path)

    texts: dict[Path, str] = {}
    for path in md_files + svg_files:
        text = read_text(path, report)
        if text is None:
            continue
        texts[path] = text
        check_hygiene(path, text, report)

    md_stems = {path.stem for path in md_files}
    svg_names = {path.name for path in svg_files}

    buckets: dict[str, list[Path]] = defaultdict(list)
    for path in md_files + svg_files:
        buckets[path.name].append(path)
    for name, paths in sorted(buckets.items()):
        if len(paths) > 1:
            joined = "、".join(p.relative_to(ROOT).as_posix() for p in paths)
            report.error(paths[0], 0, f"文件名重复：{name}（{joined}）")

    for path in md_files:
        text = texts.get(path)
        if text is None:
            continue
        check_links(path, text, md_stems, svg_names, report)
        check_formulas(path, text, report)
        check_secret_callouts(path, text, report)

    for path in svg_files:
        if path.parent.name != "assets":
            report.error(path, 0, "SVG 应放在对应的 assets/ 目录下")
        is_exam_asset = (
            path.parent.name == "assets" and path.parent.parent.name == "01-历年真题"
        )
        check_svg(path, strict=not is_exam_asset, report=report)

    subject_dirs = sorted(
        p for p in ROOT.iterdir() if p.is_dir() and re.match(r"^\d{2}-.+", p.name)
    )
    for subject_dir in subject_dirs:
        check_subject(subject_dir, md_files, texts, svg_files, report)

    if report.errors:
        print(f"校验失败：发现 {len(report.errors)} 个问题")
        for error in report.errors:
            print(f"  - {error}")
        return 1

    print(
        "校验通过："
        f"{len(md_files)} 个 Markdown、{len(svg_files)} 个 SVG 均符合约定"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
