---
metadata-version: "1.0.0"
title: "Runtime providers"
description: "Configure a single approved model request and its resource limits."
document-type: "reference"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-04"
---

# Runtime providers

The [provider adapter](providers.py) accepts one host-selected configuration and a plain-text message. A provider must be explicitly enabled. Keep the configuration in protected operator storage. Never load endpoints, executable paths or credential selectors from a worker message or an untrusted checkout. Provider replies are untrusted text and confer no approval or authority.

## HTTP providers

Example of one local Ollama provider, disabled until the operator authorizes it.

```json
{
  "kind": "ollama",
  "enabled": false,
  "url": "http://127.0.0.1:11434/api/chat",
  "model": "replace-with-installed-model",
  "timeout": 60,
  "maxTokens": 1024
}
```

| Kind | Full endpoint path | Requested generation limit |
| --- | --- | --- |
| [ollama](https://docs.ollama.com/api/chat) | /api/chat | options.num_predict |
| [openai](https://platform.openai.com/docs/api-reference/chat/create) | /v1/chat/completions | max_completion_tokens |
| [hermes](https://hermes-agent.nousresearch.com/docs/user-guide/features/api-server) | /v1/chat/completions | max_tokens |

Use HTTPS except for loopback. No redirects are followed. Set `keyEnv` to the name of a dedicated provider secret in the host environment when authentication is required. Supply an approved model name and confirm support for the request fields on the deployed endpoint. Disable tools and external side effects on the serving endpoint for inference-only use.

`maxTokens` defaults to 1024 output tokens. With `maxCostMicros`, set nonnegative integer `inputMicrosPerToken` and `outputMicrosPerToken` in millionths of the billing currency, rounding rates up. The adapter declines requests whose estimated cost exceeds the limit. It reserves one input token per serialized request byte plus optional `overheadTokens` for server-added context and charges the full output allowance for admission. Use provider-side quotas for actual spending, additional agent turns, cached context and tool calls. The estimate is per attempt and does not reconcile invoices.

## CLI providers

Set `kind` to `codex`, `claude`, `gemini` or `opencode` and `executable` to an absolute native executable or isolated launcher path. Pin and verify the installed CLI version in the deployment. The host sends the message on standard input in a temporary working directory with a temporary home. It forwards PATH, SystemRoot where available and a dedicated credential selected by `keyEnv` if configured.

| Kind | Invocation | Credential destination |
| --- | --- | --- |
| [codex](https://developers.openai.com/codex/cli/reference/) | exec, ephemeral read-only sandbox | OPENAI_API_KEY |
| [claude](https://code.claude.com/docs/en/cli-reference) | print with tools disabled and no session persistence | ANTHROPIC_API_KEY |
| [gemini](https://geminicli.com/docs/cli/headless/) | headless plan mode | GEMINI_API_KEY |
| [opencode](https://opencode.ai/docs/cli/commands/) | run with the plan agent | OPENAI_API_KEY |

The optional `model` is passed with `--model`. CLI providers reject token or cost limits they cannot enforce. If metering is mandatory, select a metered HTTP endpoint. Run command providers through an OS-isolated launcher that denies access to host storage, credentials and the suite authority. A temporary directory and CLI permission flags alone do not isolate processes. The launcher must terminate descendants on cancellation.

For both transports, messages and responses are limited to 1 MiB. The default `timeout` is 60 seconds for a command or an HTTP socket operation. The runtime controls activation leases and retry eligibility. Reconcile uncertain external effects before another attempt.
