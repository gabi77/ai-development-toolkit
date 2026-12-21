# AI privacy & data preflight — phase 1

[Français](privacy-security.fr.md)

This is **defence in depth**, not an execution sandbox, zero-data-retention guarantee,
DLP certification or complete detection of sensitive information. The local runtime
protects its own headless provider adapter and optional SessionStart hook only. Direct Claude Code/Codex sessions,
MCPs, native hooks, searches, browser extensions and other clients are **not intercepted**. The toolkit SessionStart hook emits no notes without an authorized Claude policy and passing data check.
Run the toolkit from a trusted host; an agent that can change the runtime or policy can
bypass this check. Do not mount the original project, home directory or credential stores
into an agent environment.

## Classification: default deny

Run from the installed project (or replace the prefix with `python3 runtime/cli.py` in the
source checkout). Inspect the effective toolkit policy:

```bash
python3 .ai-toolkit/runtime/cli.py privacy-policy
```

| Classification | External adapters |
|---|---|
| unclassified / invalid | blocked |
| public | explicitly listed providers only |
| internal | explicitly listed providers only, after organizational authorization |
| confidential | blocked |
| critical | blocked |

Preview, review, then apply an operator-owned project policy:

```bash
python3 .ai-toolkit/runtime/cli.py privacy-policy --classification internal --allow-provider claude
python3 .ai-toolkit/runtime/cli.py privacy-policy --classification internal --allow-provider claude --apply
```

Policy is stored in `.ai-toolkit/state/privacy-policy.json` (ignored by Git in installed projects).
Applying a new policy **replaces** the prior provider list; omitting providers denies all.
No external calls or configuration writes are performed during preview. A policy is not
consent to any particular disclosure. The operator must still review every input and
recipient and confirm existing execution flags. Provider terms, training opt-out,
retention and processing region must be verified separately. Prior to 6.7.0, Codex remained blocked by its
native adapter; 6.7.0 uses the restricted OpenAI API instead (not Codex CLI).

## Exact payload checks

```bash
python3 .ai-toolkit/runtime/cli.py privacy-check brief.md --provider claude
```

This checks one explicitly selected regular UTF-8 file. The actual assembled prompt is
checked again by the adapter, including the Git diff, role contracts and prior advice.
Heuristics reuse the memory auditor and include token prefixes, credentials, JWTs, emails
and remote access references. All findings block; no overrides, matched values or excerpts
are printed. False positives are possible: remove unnecessary sensitive references or
use an approved local-only environment. False negatives are also possible: review all data.
This check does not validate provider availability, isolation or retention.

For cross-review, the existing dry run returns the SHA-256 of the diff. Inspect the
actual diff locally before confirming it:

```bash
python3 .ai-toolkit/runtime/cli.py review --base main --head HEAD
git diff --no-ext-diff --no-textconv main HEAD --
python3 .ai-toolkit/runtime/cli.py review --base main --head HEAD --execute --confirm-sha REVIEWED_SHA
```

A missing or changed SHA blocks the request. The adapter blocks missing/invalid policy,
unauthorized providers or detected content. Protected paths are refused, including
deleted or renamed files. No raw patch is included in the preflight report.

## Detached private snapshot

Create an explicit file-only selection; never copy the repository wholesale:

```bash
python3 .ai-toolkit/runtime/cli.py privacy-snapshot --include src/Example.php --include tests/ExampleTest.php
```

Review every selected file and SHA-256 returned by the offline preview. Choose a private
directory outside the source project, owned by you and mode 0700:

```bash
mkdir -m 700 "$HOME/ai-private-exports"
python3 .ai-toolkit/runtime/cli.py privacy-snapshot --include src/Example.php --include tests/ExampleTest.php --destination-parent "$HOME/ai-private-exports" --confirm-sha REVIEWED_SHA
```

The snapshot is newly created in a random private directory (files 0600); no Git history,
hidden folders, model configuration, dependencies, memory, known credentials, database
exports or logs are included. No symlink, hardlink, FIFO or binary text is accepted.
A single blocked file prevents the entire export. Selected bytes, names and contents
are bound to the digest; a changed file requires a new preview. Limits: 200 files,
512 KiB per file, 8 MiB total. Secure descriptor-based reads require POSIX (Linux/macOS);
unsupported systems fail closed. No files are automatically uploaded, sent, executed,
synced back or removed. Manage the export's lifecycle locally.

For a real boundary, use a dedicated VM or hardened rootless container, with only the
reviewed export, no host Docker socket or cloud credentials, and network access disabled
for local-only work. Do not start a hosted model for confidential/critical data. For cloud
work, enforce egress outside the agent process, allow only approved destinations, and
inspect actual request bodies using a trusted API gateway where supported. A firewall
allowlist alone does not filter prompts sent via TLS. These enforcement layers, local
model routing, gateway integration and adversarial network testing are future phases,
not features claimed by this first increment.

## Rootless offline runner (6.5.0)

`privacy-sandbox --include src/Example.php --image sha256:IMAGE_ID --command /bin/cat /workspace/src/Example.php` previews a detached selection. Supply `--confirm-sha DIGEST` **before** `--command` to execute. The trusted local image must be installed and reviewed independently; no image pull or installation occurs. Linux only, non-root operator, private rootless Docker socket, cgroup v2 limits. Container inspection verifies read-only root/workspace, no network, reduced capabilities, resource limits and exactly the intended bind mounts before starting. The rootless container's UID 0 maps to the unprivileged operator; never use rootful Docker. Only /tmp is temporary writable storage. Output is bounded; generated patches are untrusted and never synchronized. Cloud clients cannot operate in this offline runner; it is a foundation for isolated analysis, not a way to bypass network policy. A VM offers a stronger boundary. Real Docker configuration requires separate validation.

## Outbound transport (6.6.0)

`privacy-network` lists the fixed destination policy offline. The sandbox still has no network. The new host-side transport refuses arbitrary URLs, non-public DNS answers, redirects, proxy environment and repeated POSTs; it connects to a validated IP and verifies TLS for the fixed provider hostname. Only Anthropic Messages and OpenAI Responses endpoints are supported. Body data is checked through the project privacy policy. Size and socket-time limits apply; operating-system DNS resolution is not an absolute deadline. This transport is not a machine-wide firewall and is not exposed as a listening proxy or remote shell. The next phase adds the explicit, restricted API broker; native client traffic is not intercepted.

## Text-only API broker (6.7.0)

Configure a reviewed exact model ID using `privacy-api-config --provider claude --model CLAUDE_ID --apply` or `--provider codex --model OPENAI_ID --apply` (the provider label now denotes the OpenAI Responses API, not the Codex CLI). Set the corresponding API key securely in the operator environment. `privacy-api brief.md --provider claude` previews the exact request; add `--confirm-sha DIGEST` after review. Automated provider adapters now use this broker exclusively: no native CLI fallback, home-directory authentication, tools, MCP, attachments, arbitrary URLs or streaming. Model IDs are separate from privacy authorization; missing configuration/credentials blocks. OpenAI requests set store=false, which is not a contractual Zero Data Retention guarantee. API billing and retention are separate from subscriptions. Transport and model outputs are untrusted; no commands are executed.

## Local models (6.8.0)

`privacy-local brief.md --image sha256:IMAGE_ID --model /absolute/model.gguf --model-sha MODEL_SHA256` previews offline local inference. Add `--confirm-sha REQUEST_SHA256` after reviewing the model, prompt and resource limits. The operator must supply a trusted, already installed image containing a compatible llama.cpp `llama-cli` (default /app/llama-cli, override with --executable) and a user-owned GGUF model, no automatic downloads. The model's full SHA-256 is checked before execution. Use resource limits appropriate for the model. The isolated runner receives the selected prompt and model file read-only, with no network, no host credentials and no fallback. Confidential content may be explicitly analysed locally; protected file paths remain refused. The local image/model and runtime must be trusted, and real inference is not claimed until tested on the target machine. Output remains local and untrusted.

## Monitoring and adversarial checks (6.9.0)

`privacy-audit` summarizes the last 500 metadata-only events (action, provider, classification, decision, time). It never stores prompt text, model output, matched values, file names, URLs or API keys. Preview remains non-mutating; execution audit must succeed before a provider call or isolated execution. Missing completion evidence after a send is not evidence that no transmission occurred. This local record is not tamper-proof or comprehensive monitoring of the host.

On an operator-controlled **Linux rootless Docker** host with a reviewed already-present Python image, opt in to a real synthetic probe:

```bash
TOOLKIT_REAL_PRIVACY_DOCKER=1 TOOLKIT_PRIVACY_IMAGE=sha256:IMAGE_ID python3 -m unittest discover -s tests -p test_privacy_docker_integration.py -v
```

The fixture verifies only selected files, read-only writes, absent host socket, loopback-only network and a denied test-network connection. This is not a container escape proof. Keep direct native sessions separately isolated by the OS or run them in a dedicated VM; no generic interactive cloud CLI relay is provided. No real cloud or model calls in standard CI.
