# Fence-render Mermaid check: findings and questions

**Date:** 2026-12-14
**Project:** `clay_engine` book (`/Users/user/dev/clay_engine`)
**Renderer:** `fence-render 0.1.0` (schema 1, `native-mermaid/v1` worker
protocol 3, KaTeX 0.16.4), installed at
`/Users/user/.local/bin/fence-render` →
`/Users/user/.local/share/fence-render/deployments/M8A-20261213/renderer/bin/fence-render`
**Host:** macOS arm64 (Darwin 27.2.0)

## Goal

The renderer was updated to lay out flowcharts on multiple rows instead of one
long line. I wanted to re-render every Mermaid diagram in the book through it,
check that each diagram is accepted, and measure whether congested flows now
wrap. This document records what happened and what I need from the renderer
owner before I can complete that check.

## What I ran

All renders used the standalone CLI, for example:

```bash
fence-render render --no-cache \
  --root /Users/user/dev/clay_engine \
  --trust trusted \
  --assets-dir /tmp/clay_mmd_assets \
  --asset-url-prefix assets \
  booksrc/topics/01_What_a_Renderer_Does.md
```

Capability check:

```bash
fence-render version
fence-render doctor --json
```

## Findings

### 1. `doctor` reports a sandbox launch failure

`fence-render doctor --json` reports:

- Mermaid: `"available": true`, `"trusted_ready": true`, protocol 3,
  `"untrusted": "disabled"`.
- Isolation: `"verified": false` with
  `render-failed: exit=exit status: 71 sandbox-exec: execvp() of '/Users/user/.local/bin/fence-render' failed: Operation not permitted`.

The Mermaid worker is reported ready, but the isolation probe cannot launch.

### 2. Fresh renders produce no SVG (silent fallback)

With `--no-cache` and a fresh, empty assets directory, rendering a valid
Mermaid fence returns the Markdown with the fence unchanged and writes **no
SVG** to the assets directory. Example source:

````markdown
```mermaid
flowchart LR
    subgraph CPU["Draw preparation (CPU)"]
        A[Scene data]
    end
    A --> B[Next]
```
````

Observed: the command exits 0, prints the original block, and
`ls $ASSETS_DIR` is empty. This happened for the book's chapter 1 diagram as
well. I interpret the unchanged output as the documented tolerant source
fallback, but I cannot tell from the CLI output whether the worker failed or
whether I am using the invocation incorrectly.

Caveat: earlier runs appeared to produce SVGs. Those counts came from one
shared, accumulating assets directory and were not per-run evidence, and later
fresh directories stayed empty. I do not trust the earlier "success" counts.

### 3. Intermittent grammar rejection for identical input

The same Mermaid block was rejected with:

- code: `native-source_rejection`
- message: `label contains an unadmitted character`
- span: bytes 17–55, which is the line
  `subgraph CPU["Draw preparation (CPU)"]`

It was rejected three consecutive times, then the identical file passed
10 out of 10 runs. Two other diagrams also passed 10/10 in the same batch.
Earlier, the same simple file passed in several roots and was rejected when
the root was `/Users/user/dev/clay_engine`; later it was rejected in an empty
root too. The only consistent observation is **nondeterminism**: the same
input does not always get the same verdict.

### 4. Assets directory constraint

`--assets-dir` inside the project root is refused:

```
source-ownership: assets directory must be outside project root
```

Using a directory outside the root (e.g. `/tmp/clay_mmd_assets`) works as
input, though it stayed empty for the reasons above.

## What I could not do

- Confirm that any diagram actually rendered to SVG.
- Measure the new multi-row layout (row count, node spread, bounding box).
- Run the full audit over the book's Mermaid fences.

## Questions for the renderer owner

1. **Is the worker expected to run when `sandbox-exec` cannot launch fence-render
   in the host environment?** Is there a supported invocation or environment
   variable for a host that is already sandboxed, or does the installation need
   `fence-render setup` (or a repaired receipt) after the update?
2. **What is the correct way to collect rendered SVG output?** Is my
   `--assets-dir` + `--asset-url-prefix` invocation right? When the output
   Markdown is returned unchanged, is that the documented tolerant fallback, and
   where can I see the underlying diagnostic?
3. **Is the grammar supposed to admit `subgraph` titles containing parentheses**
   (e.g. `subgraph CPU["Draw preparation (CPU)"]`) and labeled edges
   (`B -- yes --> C`)? If yes, the intermittent rejection is a bug worth
   reproducing with the block in section 2.
4. **How should an automated check measure multi-row layout?** Is there a stable
   SVG structure, diagnostic, or counter I can use to assert "congested flows
   wrap" rather than eyeballing the image?

## Reproduction summary

- `fence-render doctor --json` → isolation `verified: false`, sandbox-exec
  execvp error.
- Repeated `fence-render render --no-cache ...` on the block in section 2 →
  unchanged source, empty assets; sometimes `native-source_rejection` with span
  17–55, sometimes accepted.
- `mdbook build` and the book's own `uv run validate` are independent of this
  and pass; the book uses browser-side `mdbook-mermaid` for its published
  diagrams.

## Update

Owner diagnosis: the renderer does not yet support Mermaid `subgraph`, and
that capability is being added. Five book diagrams currently use subgraphs
(chapters 1, 3, 10, 21, 23), so the full re-render audit should wait for that
support.

## Results after removing subgraphs

- All 18 Mermaid blocks in the book render through the standalone CLI
  (3 runs each) once the assets directory uses a **real, non-symlinked path**.
  Paths under `/tmp` or `$TMPDIR` silently fail; strict mode reports
  `unsafe-path: output/cache symlink`. Use e.g. `/private/var/...` directly.
- Constructs exercised and accepted: `flowchart TB`/`LR`, rectangle `[]` and
  diamond `{}` nodes, chained edges `A --> B --> C`, labeled edges
  `B -- yes --> C`, labels containing parentheses/commas/slashes/colons, and
  `sequenceDiagram` with `participant ... as`, `->>` and `-->>`.
- The only grammar gap found is `subgraph` (being added).
- The mdBook adapter (`fence-render mdbook`) still fails in this environment
  with `sandbox-exec: execvp() ... Operation not permitted`, so build-time SVG
  in the site is blocked by that launch issue, not by diagram syntax.
- Intermittent worker rejections were observed (identical input rejected and
  accepted at different times); repeated runs currently pass, but stability is
  worth verifying.
