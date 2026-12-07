import csv
import io
import os
import re
from pathlib import Path


class InputError(Exception):
    pass


SOURCE_SUFFIXES = {".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx", ".cmake", ".mk"}
SKIP_DIRS = {".git", ".svn", "build", "out", "generated", "tests", "test", "unit-test", "unit_tests", "unittests"}
REQUIREMENT_LIMIT = 26_000
SOURCE_LIMIT = 50_000


def read_requirements(path, selected_ids):
    suffix = path.suffix.lower()
    if suffix not in {".csv", ".md", ".txt"}:
        raise InputError("需求文件应为 UTF-8 编码的 CSV、Markdown 或 TXT。")
    content = path.read_text(encoding="utf-8-sig")
    if suffix == ".csv":
        reader = csv.reader(io.StringIO(content, newline=""), strict=True)
        headings = next(reader, [])
        if not headings:
            raise InputError("需求 CSV 缺少表头。")
        end = reader.line_num
        records = []
        for row in reader:
            start, end = end + 1, reader.line_num
            fields = [f"{key}: {value.strip()}" for key, value in zip(headings, row) if value.strip()]
            if fields:
                records.append((start, end, "\n".join(fields)))
    else:
        records = []
        block = []
        heading_block = False
        for number, line in enumerate(content.splitlines(), 1):
            heading = suffix == ".md" and bool(re.match(r"^\s{0,3}#{1,6}\s+", line))
            if block and (heading or (not line.strip() and not heading_block)):
                records.append((block[0][0], block[-1][0], "\n".join(line for _, line in block)))
                block = []
                heading_block = False
            if line.strip() or heading_block:
                block.append((number, line))
            heading_block = heading_block or heading
        if block:
            records.append((block[0][0], block[-1][0], "\n".join(line for _, line in block)))

    selectors = {item: re.compile(rf"(?<![\w.\-]){re.escape(item)}(?![\w.\-])", re.I) for item in selected_ids}
    matched = set()
    result = []
    for start, end, value in records:
        matches = {item for item, pattern in selectors.items() if pattern.search(value)}
        if not selectors or matches:
            matched.update(matches)
            result.append({"ref": f"R{start}", "document": path.name, "lines": [start, end], "text": value})
    if missing := selectors.keys() - matched:
        raise InputError(f"需求文件中未找到以下编号：{', '.join(sorted(missing))}。")
    if not result:
        raise InputError("需求文件不含可用条款。")
    if sum(len(row["text"]) for row in result) > REQUIREMENT_LIMIT:
        raise InputError("需求内容超出首版输入范围，请用 --requirement-id 选取条款或提供相关节选。")
    return result


def allowed_source(path):
    name = path.name.lower()
    return (path.suffix.lower() in SOURCE_SUFFIXES or name in {"cmakelists.txt", "makefile"}) and not (
        name.startswith(("test_", "test-")) or re.search(r"[-_](?:test|tests|stub|stubs)\.", name)
    )


def find_sources(root, excluded):
    for location, dirs, files in os.walk(root):
        path = Path(location)
        dirs[:] = sorted(
            name for name in dirs
            if not name.startswith(".") and name.lower() not in SKIP_DIRS
            and not name.lower().startswith(("build-", "cmake-build-"))
            and not (path / name).is_symlink() and not (path / name).is_junction()
            and (path / name).resolve() not in excluded
        )
        for name in sorted(files):
            item = path / name
            if allowed_source(item) and not item.is_symlink():
                yield item


def excerpt(content, focus=None, max_lines=160):
    lines = content.splitlines()
    if len(lines) <= max_lines:
        start = 0
    elif focus is None:
        start = 0
    else:
        start = min(max(0, focus - 18), len(lines) - max_lines)
    return {
        "lines": [start + 1, min(start + max_lines, len(lines))],
        "total_lines": len(lines),
        "text": "\n".join(f"{n}: {line}" for n, line in enumerate(lines[start:start + max_lines], start + 1)),
    }


def gather_source(root, target, requirements, extra_paths, output_path):
    if not root.is_dir():
        raise InputError("--source 应指向存在的项目源码目录。")
    explicit = []
    for argument in extra_paths:
        path = (root / argument).resolve()
        if not path.is_relative_to(root) or not path.is_file() or not allowed_source(path):
            raise InputError(f"--context 必须指向项目内的生产源码、头文件或构建文件：{argument}")
        if any(part.lower() in SKIP_DIRS for part in path.relative_to(root).parts[:-1]):
            raise InputError(f"--context 不接受已有测试或生成目录中的文件：{argument}")
        if path not in explicit:
            explicit.append(path)

    hits = {}
    source_paths = list(find_sources(root, {output_path}))
    if not source_paths:
        raise InputError("项目目录中找不到 C/C++ 源码或头文件。")
    symbol = target.rsplit("::", 1)[-1] if target else ""
    identifier = re.compile(rf"\b{re.escape(symbol)}\s*\(") if symbol.isidentifier() else None
    requirements_text = " ".join(row["text"] for row in requirements).casefold()
    words = set(re.findall(r"[a-z][a-z0-9]{3,}", requirements_text))
    for path in source_paths:
        relative = path.relative_to(root).as_posix()
        name = path.name.casefold()
        score = sum(piece in words for piece in re.findall(r"[a-z][a-z0-9]{3,}", name))
        focuses = []
        if target and path.stat().st_size <= 2_000_000:
            content = path.read_text(encoding="utf-8-sig", errors="replace")
            if identifier and (matching := list(identifier.finditer(content))):
                definitions = [item for item in matching if re.match(r"[^;{}]{0,650}\)\s*(?:const\s*)?\{", content[item.end():])]
                first = (definitions or matching)[0]
                focuses.append(content.count("\n", 0, first.start()))
                score += 200 if definitions else 95
            if relative.casefold() == target.replace("\\", "/").casefold() or path.stem.casefold() == target.casefold():
                score += 220
        hits[path] = (score, focuses[0] if focuses else None)

    ranked = sorted(source_paths, key=lambda path: (-hits[path][0], path.suffix.lower() not in {".c", ".cpp", ".cc", ".cxx"}, len(path.parts), str(path)))
    if target and max(score for score, _ in hits.values()) < 90:
        raise InputError(f"本地源码中未定位到 {target}。请检查函数名，或指定模块文件的相对路径。")
    by_name = {}
    for path in ranked:
        by_name.setdefault(path.name, []).append(path)

    selected = []
    used_paths = set()
    remaining = SOURCE_LIMIT

    def add(path, required=False):
        nonlocal remaining
        if path in used_paths:
            return ""
        if path.stat().st_size > 2_000_000:
            if required:
                raise InputError(f"上下文文件过大：{path.relative_to(root)}。")
            return ""
        content = path.read_text(encoding="utf-8-sig", errors="replace")
        snippet = excerpt(content, hits.get(path, (0, None))[1], max_lines=280 if required else 140)
        if len(snippet["text"]) > remaining:
            if required:
                raise InputError(f"指定的上下文超出首版输入范围：{path.relative_to(root)}。")
            return ""
        snippet["path"] = path.relative_to(root).as_posix()
        remaining -= len(snippet["text"])
        selected.append(snippet)
        used_paths.add(path)
        return content

    focus_files = {
        path: add(path, required=path == ranked[0] or path in explicit)
        for path in dict.fromkeys([ranked[0], *explicit, *ranked[1:5]])
    }
    for path, content in focus_files.items():
        for include in dict.fromkeys(re.findall(r'^\s*#\s*include\s*["<]([^">]+)[">]', content, re.M)):
            candidates = by_name.get(Path(include).name, [])
            if candidates:
                dependency = min(candidates, key=lambda candidate: (candidate.parent != path.parent, not candidate.as_posix().endswith(include), len(candidate.parts)))
                add(dependency)

    for path in ranked:
        if path.name.casefold() in {"cmakelists.txt", "makefile"} and len(selected) < 18:
            add(path)
    for path in ranked:
        if len(selected) >= 18 or remaining < 800:
            break
        add(path)
    return {"requested_target": target, "files": selected, "scanned_file_count": len(source_paths)}
