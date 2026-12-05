"""One authorized request per call. Only the host supplies configuration."""
import http.client
import json
import os
from pathlib import Path
import subprocess
import tempfile
from urllib.parse import urlsplit

# Fixed arguments prevent messages and model output from becoming shell input.
CLI = {
    "codex": (["exec", "--ephemeral", "--sandbox", "read-only", "--skip-git-repo-check"], "OPENAI_API_KEY"),
    "claude": (["-p", "--tools", "", "--no-session-persistence"], "ANTHROPIC_API_KEY"),
    "gemini": (["--approval-mode", "plan", "-p", "Answer the supplied message."], "GEMINI_API_KEY"),
    "opencode": (["run", "--agent", "plan"], "OPENAI_API_KEY"),
}
MAX_BYTES = 1_048_576


def number(config, key, default=None, minimum=1):
    value = config.get(key, default)
    if type(value) is not int or value < minimum:
        raise ValueError(f"invalid provider setting {key}")
    return value


def cli(config, message, timeout, key):
    args, credential = CLI[config["kind"]]
    executable = Path(config["executable"])
    if not executable.is_absolute() or executable.suffix.lower() in (".bat", ".cmd"):
        raise ValueError("provide an absolute executable path")
    if "maxTokens" in config or "maxCostMicros" in config:
        raise ValueError("CLI does not support hard request budgets")
    args = [str(executable), *args]
    if config.get("model"):
        args += ["--model", config["model"]]
    with tempfile.TemporaryDirectory() as root, tempfile.TemporaryFile() as out:
        env = {k: os.environ[k] for k in ("PATH", "SystemRoot") if k in os.environ}
        env.update(HOME=root, USERPROFILE=root, TMPDIR=root, TEMP=root, TMP=root)
        if key:
            env[credential] = key
        completed = subprocess.run(args, input=message.encode(), cwd=root, env=env,
                                   stdout=out, stderr=subprocess.DEVNULL, timeout=timeout)
        if completed.returncode:
            raise RuntimeError("provider command failed")
        if out.tell() > MAX_BYTES:
            raise ValueError("provider output too large")
        out.seek(0)
        return out.read().decode()


def chat(config, message, timeout, key):
    kind = config["kind"]
    if kind not in ("openai", "ollama", "hermes"):
        raise ValueError("unknown provider")
    url = urlsplit(config["url"])
    if not url.hostname or url.username is not None or url.query or url.fragment:
        raise ValueError("invalid provider endpoint")
    if url.scheme == "https":
        connection = http.client.HTTPSConnection
    elif url.scheme == "http" and url.hostname in ("127.0.0.1", "::1", "localhost"):
        connection = http.client.HTTPConnection
    else:
        raise ValueError("remote providers require HTTPS")
    tokens = number(config, "maxTokens", 1024)
    payload = {"model": config["model"], "stream": False,
               "messages": [{"role": "user", "content": message}]}
    if kind == "ollama":
        payload["options"] = {"num_predict": tokens}
    else:
        payload["max_completion_tokens" if kind == "openai" else "max_tokens"] = tokens
    body = json.dumps(payload).encode()
    if "maxCostMicros" in config:
        # Reserve one input token per serialized byte plus deployment-specific overhead.
        cost = (len(body) + number(config, "overheadTokens", 0, 0)) * number(config, "inputMicrosPerToken", minimum=0)
        cost += tokens * number(config, "outputMicrosPerToken", minimum=0)
        if cost > number(config, "maxCostMicros", minimum=0):
            raise ValueError("provider budget exhausted")
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    client = connection(url.hostname, url.port, timeout=timeout)
    try:
        client.request("POST", url.path or "/", body, headers)
        with client.getresponse() as response:
            if response.status != 200:
                raise RuntimeError(f"provider HTTP {response.status}")
            raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError("provider output too large")
            data = json.loads(raw)
            return (data if kind == "ollama" else data["choices"][0])["message"]["content"]
    finally:
        client.close()


def dispatch(provider_config: dict, message: str) -> str:
    if provider_config.get("enabled") is not True:
        raise PermissionError("provider disabled")
    if not isinstance(message, str) or not message.strip() or len(message.encode()) > MAX_BYTES:
        raise ValueError("invalid provider message")
    timeout = number(provider_config, "timeout", 60)
    key = os.environ[provider_config["keyEnv"]] if "keyEnv" in provider_config else None
    call = cli if provider_config["kind"] in CLI else chat
    result = call(provider_config, message, timeout, key)
    if not isinstance(result, str) or not result.strip():
        raise ValueError("empty provider response")
    return result
