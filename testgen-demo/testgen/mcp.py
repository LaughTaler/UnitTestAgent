"""Local MCP client for tool discovery and request-response calls over stdio."""

import asyncio
import json
import os
import tomllib
from pathlib import Path


SUPPORTED_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
DEFAULT_ENV = {
    "PATH", "PATHEXT", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC",
    "TEMP", "TMP", "TMPDIR", "HOME", "USER", "USERNAME", "USERPROFILE",
    "LOCALAPPDATA", "APPDATA", "PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMDATA", "LANG",
}


class McpError(Exception):
    pass


class StdioMcpClient:
    def __init__(self, config_path: Path, server_name: str):
        config_path = config_path.resolve()
        config = tomllib.loads(config_path.read_text(encoding="utf-8-sig"))
        servers = config.get("servers", {})
        if not isinstance(servers, dict) or not isinstance(servers.get(server_name), dict):
            raise McpError(f"MCP 配置中没有服务 {server_name}：{config_path}")
        options = servers[server_name]
        command = options.get("command")
        args = options.get("args", [])
        cwd = options.get("cwd", ".")
        timeout = options.get("timeout_seconds", 30)
        inherit_env = options.get("inherit_env", [])
        if not isinstance(command, str) or not command.strip():
            raise McpError(f"{server_name} 的 command 应为可执行程序名或路径。")
        if not isinstance(args, list) or not all(isinstance(value, str) for value in args):
            raise McpError(f"{server_name} 的 args 应为字符串数组。")
        if not isinstance(cwd, str) or not cwd.strip():
            raise McpError(f"{server_name} 的 cwd 应为目录路径。")
        if type(timeout) not in (int, float) or not 0 < timeout < float("inf"):
            raise McpError(f"{server_name} 的 timeout_seconds 应为有限正数。")
        if not isinstance(inherit_env, list) or not all(isinstance(value, str) for value in inherit_env):
            raise McpError(f"{server_name} 的 inherit_env 应为环境变量名数组。")

        self.name = server_name
        self.cwd = (config_path.parent / cwd).resolve()
        executable = str((self.cwd / command).resolve()) if "/" in command or "\\" in command else command
        self.argv = [executable, *args]
        self.timeout = timeout
        env_names = DEFAULT_ENV | set(inherit_env)
        if os.name == "nt":
            env_names = {name.upper() for name in env_names}
        self.env = {name: value for name, value in os.environ.items() if name in env_names}
        self.process = None
        self.request_id = 0
        self.request_lock = asyncio.Lock()

    async def __aenter__(self):
        if self.process is not None:
            raise McpError(f"MCP 服务 {self.name} 已连接。")
        try:
            self.process = await asyncio.create_subprocess_exec(
                *self.argv, cwd=self.cwd, env=self.env,
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                limit=16 * 1024 * 1024,
            )
        except OSError as error:
            raise McpError(f"无法启动 MCP 服务 {self.name}：{error}") from error

        try:
            info = await self._request("initialize", {
                "protocolVersion": SUPPORTED_VERSIONS[0],
                "capabilities": {},
                "clientInfo": {"name": "testgen-demo", "version": "0.1.0"},
            })
            version = info.get("protocolVersion")
            if version not in SUPPORTED_VERSIONS:
                raise McpError(f"MCP 服务 {self.name} 使用了不受支持的协议版本 {version!r}。")
            capabilities = info.get("capabilities")
            if not isinstance(capabilities, dict) or not isinstance(capabilities.get("tools"), dict):
                raise McpError(f"MCP 服务 {self.name} 没有声明 tools 能力。")
            async with asyncio.timeout(self.timeout):
                await self._send({"method": "notifications/initialized"})
        except TimeoutError as error:
            await self._close()
            raise McpError(f"MCP 服务 {self.name} 初始化通知超时。") from error
        except BaseException:
            await self._close()
            raise
        return self

    async def __aexit__(self, *exc):
        await self._close()

    async def list_tools(self) -> list[dict]:
        tools = []
        params = {}
        seen = set()
        async with self.request_lock:
            while True:
                response = await self._request("tools/list", params)
                page = response.get("tools")
                if not isinstance(page, list) or not all(isinstance(item, dict) for item in page):
                    raise McpError(f"MCP 服务 {self.name} 返回了无效的工具列表。")
                tools.extend(page)
                cursor = response.get("nextCursor")
                if cursor is None:
                    return tools
                if not isinstance(cursor, str) or not cursor or cursor in seen:
                    raise McpError(f"MCP 服务 {self.name} 返回了无效或重复的分页游标。")
                seen.add(cursor)
                params = {"cursor": cursor}

    async def call_tool(self, name: str, arguments: dict | None = None) -> dict:
        if not name or (arguments is not None and not isinstance(arguments, dict)):
            raise McpError("MCP 调用需要工具名，参数必须为 JSON 对象。")
        async with self.request_lock:
            return await self._request("tools/call", {"name": name, "arguments": arguments or {}})

    async def _send(self, message):
        data = json.dumps({"jsonrpc": "2.0", **message}, ensure_ascii=True, allow_nan=False)
        try:
            self.process.stdin.write(data.encode("utf-8") + b"\n")
            await self.process.stdin.drain()
        except (BrokenPipeError, ConnectionResetError) as error:
            raise McpError(f"MCP 服务 {self.name} 已关闭输入。") from error

    async def _request(self, method, params):
        if self.process is None:
            raise McpError(f"MCP 服务 {self.name} 尚未连接。")
        self.request_id += 1
        request_id = self.request_id
        try:
            async with asyncio.timeout(self.timeout):
                await self._send({"id": request_id, "method": method, "params": params})
                return await self._read_result(request_id, method)
        except TimeoutError as error:
            raise McpError(f"MCP 服务 {self.name} 的 {method} 超时（{self.timeout} 秒）。") from error

    async def _read_result(self, request_id, method):
        while True:
            try:
                raw = await self.process.stdout.readline()
                if not raw:
                    raise McpError(f"MCP 服务 {self.name} 在回复 {method} 前断开。")
                reply = json.loads(raw.decode("utf-8"))
            except (UnicodeError, ValueError) as error:
                raise McpError(f"MCP 服务 {self.name} 的 stdout 消息无效：{error}") from error
            if not isinstance(reply, dict) or reply.get("jsonrpc") != "2.0":
                raise McpError(f"MCP 服务 {self.name} 的 stdout 应只输出 JSON-RPC 2.0 消息。")

            if "method" in reply:
                if "id" in reply:
                    if reply["method"] == "ping":
                        await self._send({"id": reply["id"], "result": {}})
                    else:
                        await self._send({"id": reply["id"], "error": {"code": -32601, "message": "Method not supported"}})
                continue
            if reply.get("id") != request_id:
                continue
            if "error" in reply:
                error = reply["error"]
                detail = error.get("message", "未知错误") if isinstance(error, dict) else "未知错误"
                raise McpError(f"MCP 服务 {self.name} 的 {method} 失败：{detail}")
            if not isinstance(reply.get("result"), dict):
                raise McpError(f"MCP 服务 {self.name} 的 {method} 返回了无效结果。")
            return reply["result"]

    async def _close(self):
        process, self.process = self.process, None
        if process is None:
            return
        process.stdin.close()
        try:
            await asyncio.wait_for(process.communicate(), timeout=2)
        except TimeoutError:
            if process.returncode is None:
                try:
                    process.kill()
                except ProcessLookupError:
                    pass
            try:
                await asyncio.wait_for(process.communicate(), timeout=2)
            except TimeoutError as error:
                raise McpError(f"MCP 服务 {self.name} 关闭后通信管道仍未断开。") from error
