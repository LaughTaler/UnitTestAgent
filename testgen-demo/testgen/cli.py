import argparse
import csv
import json
import os
import re
import sys
import tempfile
import tomllib
from pathlib import Path

from .framework import Framework, FrameworkError
from .inputs import InputError, gather_source, read_requirements
from .models import ChatCompletions, ModelError
from .workflow import WorkflowError, run_workflow


ROOT = Path(__file__).resolve().parent.parent
LABELS = {"analysis": "分析", "oracle": "确定预期", "generate": "生成代码", "review": "审查"}


def progress(stage):
    _, separator, name = stage.partition(":")
    message = f"按审查意见从「{LABELS[name]}」阶段返修" if separator else LABELS[stage]
    print(f"[testgen] {message}", file=sys.stderr, flush=True)


def write_output(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", newline="\n", delete=False) as handle:
        temp = Path(handle.name)
        handle.write(content)
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def load_role_prompts(roles, config_path):
    prompts = {}
    for role in LABELS:
        override = roles[role].get("prompt_file")
        if override is None:
            path = ROOT / "prompts" / f"{role}.md"
        elif isinstance(override, str) and override.strip():
            path = config_path.parent / override
        else:
            raise InputError(f"{role} 的 prompt_file 应为非空路径。")
        try:
            prompt = path.read_text(encoding="utf-8-sig").strip()
        except (OSError, UnicodeError) as error:
            raise InputError(f"无法读取 {role} 的提示词文件 {path.resolve()}。{error}") from None
        if not prompt:
            raise InputError(f"{role} 的提示词文件为空：{path.resolve()}。")
        prompts[role] = prompt
    return prompts


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m testgen", description="从需求和 C/C++ 源码生成可审查的单元测试。")
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("generate", help="运行分析、预言、生成和审查流程。")
    generate.add_argument("--requirements", type=Path, required=True, help="UTF-8 格式的 CSV、Markdown 或 TXT 需求文件。")
    generate.add_argument("--source", type=Path, required=True, help="项目源码根目录。")
    generate.add_argument("--target", help="函数名（可含 C++ 限定名）或模块源文件的相对路径。")
    generate.add_argument("--requirement-id", action="append", default=[], help="按需求编号选取输入条款，可重复。")
    generate.add_argument("--context", action="append", default=[], help="补充项目内源码、头文件或构建文件的相对路径，可重复。")
    generate.add_argument("--out", type=Path, default=ROOT / "generated", help="测试文件输出目录。")
    generate.add_argument("--trace", action="store_true", help="另外保存测试计划和各阶段结果。")
    generate.add_argument("--framework", type=Path, default=ROOT / "framework_profiles" / "gtest.toml", help="测试框架配置路径，默认 GoogleTest。")
    generate.add_argument("--models", type=Path, default=ROOT / "config" / "models.toml", help="模型服务与角色配置路径。")
    generate.add_argument("--keys", type=Path, default=ROOT / "config" / "api_keys.local.env", help="API Key 文件路径。")
    args = parser.parse_args(argv)

    try:
        root = args.source.resolve()
        out = args.out.resolve()
        if out == root:
            raise InputError("--out 应使用独立的目录，不能与项目源码根目录相同。")
        requirements = read_requirements(args.requirements, args.requirement_id)
        framework = Framework(args.framework, ROOT)
        source = gather_source(root, args.target, requirements, args.context, out)
        model_config = tomllib.loads(args.models.read_text(encoding="utf-8-sig"))
        role_prompts = load_role_prompts(model_config["roles"], args.models.resolve())
        client = ChatCompletions(model_config, args.keys)
        print(f"[testgen] 读取 {len(requirements)} 条需求片段和 {len(source['files'])} 份源码或构建文件片段。", file=sys.stderr)
        result = run_workflow(client, source, requirements, framework, progress, role_prompts)
        stem = re.sub(r"[^a-zA-Z0-9_]+", "_", result.target).strip("_") or "unit"
        if args.trace:
            write_output(out / f"{stem}_plan.json", json.dumps(result.trace, ensure_ascii=False, indent=2) + "\n")
        for message in result.messages:
            print(f"[testgen] {message}", file=sys.stderr)
        if result.code is None:
            return 3
        path = out / f"{stem}_test{framework.profile['extension']}"
        write_output(path, result.code)
        print(f"已生成 {path}")
        return 0
    except (InputError, FrameworkError, ModelError, WorkflowError, OSError, UnicodeError, csv.Error, tomllib.TOMLDecodeError, KeyError, ValueError) as error:
        print(f"[testgen] {error}", file=sys.stderr)
        return 2
