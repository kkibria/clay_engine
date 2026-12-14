# mdBook launch failure: investigation report

**Date:** 2026-12-14
**Scope:** determine which component invokes `sandbox-exec`, capture the exact
invocation and failure, and compare with the fence-render mdBook integration
contract. No book files or fence-render implementation were modified; nothing
was reinstalled and no security settings were changed.

## Conclusion (verified)

1. **`sandbox-exec` is invoked by fence-render itself**, not by the book's build
   configuration and not by the coding-agent execution environment.
2. The immediate `execvp() ... Operation not permitted` failure occurs because
   the adapter is launched through the `/Users/user/.local/bin/fence-render`
   **symlink**. Launching the same adapter through the resolved deployment path
   removes the exec failure.
3. Even through the resolved path, the containment probe still fails: the math
   worker exits with **SIGABRT** and Mermaid stays disabled because "engine
   isolation is unverified". That second failure's cause is **not yet
   verified** (see Hypotheses).
4. In trusted mode (`fence-render mdbook --trust trusted`), the adapter renders
   both Mermaid (embedded SVG data URI) and math (MathML) successfully. Trust is
   an explicit operator decision, not a fix for the sandbox failure.

## Component determination

| Candidate | Evidence | Verdict |
|---|---|---|
| Book build config | `book.toml` contains only `frntmtr`, `mermaid`, `katex` preprocessors; no sandbox or fence-render entry | not the invoker |
| Coding-agent environment | Nested `sandbox-exec -p '(version 1)(allow default)' /bin/echo` succeeds, and so does nested exec of the fence-render symlink | not the invoker |
| fence-render | Binary embeds `/usr/bin/sandbox-exec` and the SBPL profiles; error text is prefixed `sandbox-exec:` and surfaced as `render-failed` by fence-render | **invoker** |

The outer environment is not blocking nested sandboxing: a probe under an
allow-default profile executed both `/Users/user/.local/bin/fence-render` and
its resolved target successfully.

## Actual mdBook configuration

The book as committed does **not** use fence-render:

```toml
[preprocessor.frntmtr]
command = "mdbook-frntmtr"
template = "fm.template"

[preprocessor.mermaid]
command = "mdbook-mermaid"

[preprocessor.katex]
command = "mdbook-katex"
```

The failing integration was tested with the supported adapter form:

```toml
[preprocessor.fence]
command = "fence-render mdbook"
```

`command` is resolved through `PATH`, and `PATH` contains
`/Users/user/.local/bin` first, so mdBook launches the **symlink**.

Executable path:

```
/Users/user/.local/bin/fence-render
  -> /Users/user/.local/share/fence-render/deployments/M8A-20261213/renderer/bin/fence-render
fence-render 0.1.0 (schema 1, native-mermaid/v1 worker protocol 3, KaTeX 0.16.4)
```

Relevant environment: `PATH` starts with `/Users/user/.local/bin`;
`TMPDIR=/var/folders/.../T/` (a symlinked path); `FENCE_RENDER_TRUSTED_ROOTS`
and `FENCE_RENDER_EXECUTABLE` are unset by default.

## Direct adapter test (mdBook preprocessor protocol)

The exact mdBook 0.5.2 payload was captured with an identity `tee`
preprocessor in a scratch book. It has the shape:

```json
[
  {"root": "...", "renderer": "html", "mdbook_version": "0.5.2", "config": {...}},
  {"items": [{"Chapter": {"name": "...", "content": "...", "number": [1],
                          "sub_items": [], "path": "test.md",
                          "source_path": "test.md", "parent_names": []}}]}
]
```

Command (faithful to mdBook's invocation, run from the book root):

```bash
FENCE_RENDER_TRUSTED_ROOTS=<root> fence-render mdbook < dump.json
```

- **Exit status:** 0 (tolerant mode; stderr carries diagnostics)
- **stdout:** unchanged chapter content (readable source fallback)
- **stderr (adapter via symlink):**

```
{"schema_version":1,"severity":"error","code":"unsafe-renderer-disabled",
 "renderer":"mermaid","source_path":".../booksrc/test.md","byte_start":29,"byte_end":80,
 "message":"unsafe-renderer-disabled: engine isolation is unverified", ...}
{"schema_version":1,"severity":"error","code":"unsafe-renderer-disabled",
 "renderer":"math","source_path":".../booksrc/test.md","byte_start":89,"byte_end":97,
 "message":"unsafe-renderer-disabled: render-failed: exit=exit status: 71
 sandbox-exec: execvp() of '/Users/user/.local/bin/fence-render' failed: Operation not permitted\n", ...}
```

## Path differential

Same payload, same environment, only the invoked executable path differs:

| Invocation | Isolation probe result |
|---|---|
| symlink `/Users/user/.local/bin/fence-render` | `render-failed: exit=exit status: 71 sandbox-exec: execvp() of '/Users/user/.local/bin/fence-render' failed: Operation not permitted` |
| resolved deployment path | `render-failed: exit=signal: 6 (SIGABRT)` |
| symlink + `FENCE_RENDER_EXECUTABLE=<resolved>` | same exec failure, naming the symlink path |
| resolved + `FENCE_RENDER_EXECUTABLE=<resolved>` | same SIGABRT |

So `FENCE_RENDER_EXECUTABLE` does **not** change the path used for the worker
re-exec in this invocation; the path the adapter was launched through does.

The same differential appears in the adapter: through the symlink, math fails
with the exec error; through the resolved path, math fails with SIGABRT while
Mermaid remains disabled.

With `--trust trusted`, the same adapter produced an embedded
`data:image/svg+xml` Mermaid image and MathML math, with no stderr.

## Embedded SBPL profiles (from the fence-render binary)

Two profiles are present as strings:

```
(version 1)
(allow default)
(deny network-outbound (remote ip "*:*"))
(deny network-inbound (local ip "*:*"))
(deny network-bind (local ip "*:*"))
```

and a strict worker profile:

```
(version 1)
(deny default)
(allow process-info* process-fork sysctl-read mach-lookup)
(allow file-read-metadata)
(allow file-read* (subpath "/System") (subpath "/usr/lib") (subpath "/usr/share")
    (subpath "/Library/Apple") (subpath "/Library/Fonts") (subpath "/opt/homebrew/lib")
    (subpath "/opt/homebrew/Cellar/graphviz") ... (literal "/dev/null") (literal "/dev/urandom") ...)
(allow file-write* (subpath ...))
(allow process-exec (literal ...))
(allow signal (target self))
```

The `process-exec` rule is a literal allowlist, which is why the path used to
exec matters.

## Contract comparison

The shared documentation contract says:

- mdBook uses fence-render's preprocessor adapter: **matches** the tested form.
- "configure the verified absolute executable in operator settings": the tested
  form used `command = "fence-render mdbook"`, which resolves to a symlink
  rather than the verified absolute executable. The path differential is
  consistent with this being the contract mismatch.
- Staged adapters use `FENCE_RENDER_EXECUTABLE` and exact canonical roots in
  `FENCE_RENDER_TRUSTED_ROOTS`: observed `FENCE_RENDER_EXECUTABLE` had no effect
  on the sandbox exec path; `FENCE_RENDER_TRUSTED_ROOTS` alone did not make the
  adapter treat rendering as trusted (explicit `--trust trusted` did).

These observations may be implementation-specific; they are reported, not
declared contract violations.

## Observations vs hypotheses

**Observations**

- fence-render invokes `/usr/bin/sandbox-exec` with a deny-default worker
  profile whose `process-exec` rule is a literal allowlist.
- Exec through the symlink fails EPERM; exec through the resolved path does not.
- The resolved-path worker then aborts with SIGABRT.
- Trusted mode renders Mermaid and math successfully.
- Nested sandbox-exec with an allow-default profile works in this environment.

**Hypotheses (unverified)**

- The worker re-exec path is derived from the launched executable path without
  resolving the symlink, so the allowlist does not cover
  `/Users/user/.local/bin/fence-render`.
- The SIGABRT is a separate containment resource or worker bug; no evidence yet
  identifies the denied resource or the crash site.

## Not done

- No reinstall, no security-policy change, no workaround applied.
- The 25-chapter book was not modified.
- Sandbox denial logs for the SIGABRT were not captured.

## Status (accepted limitation)

The book project now uses the fence-render mdBook adapter in trusted mode
for its own author-trusted content. Untrusted native rendering stays
disabled by policy. The sandbox launch failure remains an explicitly
documented limitation until there is a practical reason to support that
execution path; the renderer agent owns the compatibility defects.
