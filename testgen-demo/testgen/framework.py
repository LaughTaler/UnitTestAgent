import re
import tomllib
from string import Template


class FrameworkError(Exception):
    pass


class Framework:
    def __init__(self, profile_path, root):
        self.profile = tomllib.loads(profile_path.read_text(encoding="utf-8"))
        self.source = (root / self.profile["template"]).read_text(encoding="utf-8")
        parts = re.split(r"(?m)^@@CASE@@\s*$", self.source)
        if len(parts) != 2:
            raise FrameworkError("模板必须包含一行 @@CASE@@，用于分隔文件与单个用例模板。")
        self.file_template, self.case_template = (Template(part.strip()) for part in parts)
        self.assertions = self.profile["assertions"]
        if not re.fullmatch(r"\.[a-zA-Z0-9]+", self.profile["extension"]):
            raise FrameworkError("框架扩展名无效。")

    def rules(self):
        return {
            "name": self.profile["name"], "template": self.source,
            "assertion_kinds": list(self.assertions),
        }

    def render(self, draft, plan):
        headers = []
        for header in draft["headers"]:
            include = f'#include "{header["name"]}"'
            if header["extern_c"]:
                include = f'extern "C" {{\n{include}\n}}'
            if include not in headers:
                headers.append(include)

        tests = []
        for case in draft["cases"]:
            source_case = plan[case["id"]]
            references = [f'{row["document"]}:{row["lines"][0]}' for row in source_case["evidence"]]
            body = [*case["setup"], *case["exercise"]]
            for check in case["assertions"]:
                body.append(Template(self.assertions[check["kind"]]).substitute(
                    actual=check["actual"], expected=check.get("expected", ""),
                ))
            body_text = "\n".join(f"    {line}" if line else "" for line in "\n".join(body).splitlines())
            tests.append(self.case_template.substitute(
                requirement=", ".join(dict.fromkeys(references)), scenario=case["id"],
                suite=case["suite"], name=case["name"], body=body_text,
            ))
        return self.file_template.substitute(project_headers="\n".join(headers), test_cases="\n\n".join(tests)) + "\n"
