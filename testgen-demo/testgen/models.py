import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class ModelError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read_key_file(path):
    keys = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if not line.strip() or line.lstrip().startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            keys[name.strip()] = value.strip().strip('"\'')
    return keys


class ChatCompletions:
    def __init__(self, config, keys_path):
        self.service = config["service"]
        self.roles = config["roles"]
        self.keys = read_key_file(keys_path)
        self.keys_path = keys_path
        base_url = self.service["base_url"].rstrip("/")
        url = urlsplit(base_url)
        if url.scheme not in ("http", "https") or not url.hostname or url.username or url.query or url.fragment:
            raise ModelError("模型服务地址应为不含认证信息、查询参数或片段的 HTTP(S) 地址。")
        self.endpoint = base_url + "/chat/completions"
        self.opener = build_opener(NoRedirect())
        for role in ("analysis", "oracle", "generate", "review"):
            model = self.role_option(role, "model")
            max_tokens = self.role_option(role, "max_tokens", 8192)
            timeout = self.role_option(role, "timeout_seconds", 180)
            if not isinstance(model, str) or not model.strip():
                raise ModelError(f"{role} 的 model 必须是非空模型名称。")
            if type(max_tokens) is not int or max_tokens <= 0:
                raise ModelError(f"{role} 的 max_tokens 必须是正整数。")
            if type(timeout) not in (int, float) or not 0 < timeout < float("inf"):
                raise ModelError(f"{role} 的 timeout_seconds 必须是有限正数。")
            if self.service.get("require_api_key", True) and not self.key_for(role):
                name = self.roles[role]["key_var"]
                raise ModelError(f"缺少 {role} 的 API Key。请在 {keys_path} 填写 {name} 或 DEEPSEEK_API_KEY。")

    def role_option(self, role, option, default=None):
        return self.roles[role].get(option, self.service.get(option, default))

    def key_for(self, role):
        for name in (self.roles[role]["key_var"], "DEEPSEEK_API_KEY"):
            value = os.environ.get(name, "").strip() or self.keys.get(name, "")
            if value:
                return value
        return ""

    def complete(self, role, instruction, context):
        body = {
            "model": self.role_option(role, "model"),
            "messages": [
                {"role": "system", "content": instruction},
                {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
            ],
            "max_tokens": self.role_option(role, "max_tokens", 8192),
        }
        if self.service.get("json_mode", True):
            body["response_format"] = {"type": "json_object"}

        headers = {"Content-Type": "application/json"}
        if key := self.key_for(role):
            headers["Authorization"] = f"Bearer {key}"
        request = Request(self.endpoint, json.dumps(body).encode("utf-8"), headers, method="POST")
        try:
            with self.opener.open(request, timeout=self.role_option(role, "timeout_seconds", 180)) as response:
                payload = json.load(response)
            choice = payload["choices"][0]
            if choice.get("finish_reason") == "length":
                raise ModelError(f"{role} 的响应超出长度限制，可缩小测试范围或调整 max_tokens。")
            content = choice["message"]["content"]
            result = json.loads(content)
        except HTTPError as error:
            raise ModelError(f"{role} 调用模型失败，HTTP {error.code}。请检查服务、模型和密钥配置。") from None
        except (URLError, TimeoutError):
            raise ModelError(f"{role} 无法连接模型服务或请求超时。") from None
        except (KeyError, IndexError, TypeError, ValueError):
            raise ModelError(f"{role} 没有返回可解析的 JSON。") from None
        if not isinstance(result, dict):
            raise ModelError(f"{role} 的响应必须是 JSON 对象。")
        return result
