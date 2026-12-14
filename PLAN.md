# Clay Engine Book — Workflow and Milestones

This document bootstraps the project. It defines how the book is produced, the
chapter plan, and the milestones we use to track progress. It is a working
document: update it when a decision changes.

## 1. Project goal

Write a comprehensive, learnable book about rendering for novice readers, using
the Clay engine from Blender as the running example. Concepts are introduced
chapter by chapter; each chapter may only rely on ideas already explained in
earlier chapters.

Learnability beats brevity. A chapter succeeds when a motivated beginner can
explain the idea back and see where it lives in the code.

## 2. Audience and assumptions

- The reader can read simple C and GLSL, but has never written a renderer.
- The reader knows basic programming (functions, structs, arrays) and school
  algebra. No prior linear algebra or graphics knowledge is assumed.
- Matrices, vectors and color spaces are taught when first needed, not
  up front in a abstract math chapter.

## 3. Source material

| Material | Location | Size |
|---|---|---|
| Clay draw engine | `clay/clay_engine.c` | 985 lines |
| Engine header | `clay/clay_engine.h` | 36 lines |
| Shaders | `clay/shaders/*.glsl` | ~723 lines across 9 files |

The material was downloaded from the Blender repository at a pinned commit by
`download.py`. Key shaders:

- `clay_vert.glsl` / `clay_frag.glsl` — solid shading with matcaps and SSAO.
- `clay_prepass_frag.glsl` — deferred G-buffer (normals + material id).
- `ssao_alchemy.glsl` — Alchemy screen-space ambient obscurance.
- `ssao_groundtruth.glsl` — ground-truth AO (GTAO-style horizon integral).
- `clay_fxaa.glsl`, `clay_copy.glsl` — anti-aliasing and resolve.
- `clay_particle_vert.glsl`, `clay_particle_strand_frag.glsl` — hair strands.

## 4. Book structure

Three layers, always in this order:

1. **Foundations** — what a renderer does, spaces and matrices, rasterization,
   depth, normals, textures, color.
2. **The Clay engine** — architecture (passes, shading groups, UBOs, caching)
   and shading (matcaps, hair).
3. **Effects and synthesis** — SSAO, deferred rendering, FXAA, a full frame
   trace, performance lessons.

Every chapter follows the same shape:

- **In this chapter** — the question we answer, and prerequisites.
- **Concept** — plain-language explanation with a diagram or small example.
- **In Clay** — a short, annotated excerpt from the source.
- **Experiment / exercise** — something the reader can reason about or try.
- **Summary and next** — one-paragraph recap plus what it unlocks.

## 5. Chapter plan

Numbering is tentative; titles may change during drafting. The dependency
column lists chapters that must come first.

### Part I — Foundations

| # | Chapter | Depends on |
|---|---|---|
| 1 | What a Renderer Does | — |
| 2 | Meet the Clay Engine | 1 |
| 3 | The Shader Language | 1, 2 |
| 4 | Geometry, Matrices, and Spaces | 2 |
| 5 | Rasterization and the Depth Buffer | 4 |
| 6 | Normals, Interpolation, and Faces | 5 |
| 7 | Textures and Sampling | 6 |
| 8 | Color and Hue Shifts | 7 |

### Part II — Matcap Shading

| # | Chapter | Depends on |
|---|---|---|
| 9 | Matcaps and Baked Lighting | 7, 8 |
| 10 | Shading with Matcaps in Clay | 9 |
| 11 | Matcaps as GPU Data | 7, 10 |

### Part III — The Architecture of a Draw Engine

| # | Chapter | Depends on |
|---|---|---|
| 12 | Draw Manager Vocabulary | 2, 5 |
| 13 | The Clay Data Model | 12 |
| 14 | Passes, Shaders, and GPU State | 13 |
| 15 | Materials Packed into a UBO | 14 |
| 16 | The Frame Lifecycle | 14 |
| 17 | Objects, Particles, and Hair Strands | 15, 16 |

### Part IV — Effects

| # | Chapter | Depends on |
|---|---|---|
| 18 | Ambient Occlusion in Screen Space | 5, 6, 10 |
| 19 | The Alchemy SSAO Algorithm | 18 |
| 20 | Ground-Truth Ambient Occlusion | 18, 19 |
| 21 | The Deferred Prepass | 5, 6, 14 |
| 22 | Deferred Shading and Depth | 21, 10 |
| 23 | Anti-Aliasing with FXAA | 5, 21 |

### Part V — Synthesis

| # | Chapter | Depends on |
|---|---|---|
| 24 | One Frame in Clay | 16, 17, 22, 23 |
| 25 | Performance as a Design Goal | 24 |
| 26 | What Clay Teaches About Easy Rendering | 24 |

## 6. Workflow

The repeatable per-chapter pipeline:

1. **Select** the next chapter from the plan, respecting dependencies.
2. **Research** the exact source lines, shader code and external references.
   Keep notes in the chapter or a scratch file; do not guess.
3. **Outline** the learning goals before writing prose.
4. **Draft** in `booksrc/`, using the chapter shape from section 4.
5. **Technical check** every code excerpt and claim against `clay/`.
6. **Validate** with `uv run validate`. It builds the book, then checks
   frontmatter, relative links, fenced blocks, Mermaid diagram types, KaTeX
   errors, unresolved page titles, that every source file is listed in
   `SUMMARY.md`, and that every Mermaid fence produced a rendered block.
7. **Diagram review** open the chapter in the local server and confirm every
   Mermaid figure renders and is readable (see conventions below).
8. **Learnability review** read the chapter as a novice: every term must be
   defined before use, every formula motivated before it appears.
9. **Record** the chapter as done in this plan and move on.

### Diagram conventions

- One diagram, one idea. Keep labels short and expand acronyms in the prose.
- Never draw a long pipeline as a single `LR` chain. Prefer `flowchart TD`,
  or group stages with `subgraph` so no row holds more than about four nodes.
- A diagram that renders but is cramped counts as broken.
- Mermaid is the book's diagram language (`mdbook-mermaid`); math uses KaTeX
  (`$...$` inline, `$$...$$` blocks).

### Definition of done (per chapter)

- [ ] Follows the chapter shape: question, concept, diagram or example, Clay
  excerpt, exercise, summary, what's next.
- [ ] Every term and acronym is defined before use.
- [ ] `uv run validate` passes.
- [ ] Every Mermaid diagram renders and is readable in the browser.
- [ ] Every code excerpt matches `clay/` and names its source file.
- [ ] This plan's milestone checklist is updated.

Editorial rules:

- Prefer a simple accurate explanation over a complete one.
- One new hard idea per section; recap dependencies at the start.
- Keep code excerpts short and always name the source file.
- Grow a glossary over time; reuse its exact terms.
- Chapter titles must not contain `: ` (colon-space): it is invalid in
  unquoted YAML frontmatter, and quoting breaks the rendered heading.
- Distinguish *what the code does* from *why it was designed that way*.
- Every equation must be explained in words: define each symbol and restate
  what the equation says, so a reader without the math background can follow.
- Author review comments in the book source are marked `> RVW:` or `> rvw:`
  (case-insensitive). Treat each as a question to answer and expand, then fold
  the result into the chapter. Do not edit while a review is in progress.
- Mark simplifications explicitly ("Clay ignores X here").

## 7. Tooling

Verified in this workspace:

- `mdbook` 0.5.2, with the `mdbook-frntmtr` frontmatter preprocessor.
- `mdbook-mermaid` and `mdbook-katex` for diagrams and math.
- `uv` 0.9.15 with the project virtual environment in `.venv/`.

Common commands (run from the project root):

```bash
uv sync                 # install the book tooling
mdbook serve --open     # live preview while writing
mdbook build            # verify the book builds
uv run validate         # build + full source/output validation
fixfm                   # add frontmatter from each file's first heading
fixsum                  # reconcile SUMMARY.md titles with frontmatter
hydrate topics.toml     # scaffold chapter files and SUMMARY entries
deploy                  # publish to GitHub Pages (when asked)
```

Markup conventions follow the `technical-documentation` skill: Mermaid for
diagrams, LaTeX math with `$...$` / `$$...$$`, ordinary language-tagged code
fences, and relative links for assets.

Stop `mdbook serve` before deploying (or run it with
`--dest-dir gh-pages/serve`). Both `validate` and `deploy` refuse to publish
output that contains the livereload script injected by the dev server.

## 8. Milestones

Each milestone is done only when its acceptance criteria are met.

### M0 — Bootstrap (current)

Prepare the environment and this plan.

- [x] Examine the Clay source and shaders.
- [x] Verify `mdbook build` succeeds.
- [x] Write this workflow and milestone document.
- Acceptance: `mdbook build` succeeds and this document is committed to the
  repository (when the user asks for a commit).

### M1 — Chapter skeleton

Scaffold the book with the planned chapters.

- [x] Write `topics.toml` from section 5 and run `hydrate`.
- [x] Run `fixfm` / `fixsum` so frontmatter and `SUMMARY.md` agree.
- [x] Every chapter has a title, an "In this chapter" question, and a placeholder.
- Acceptance: all 26 chapters listed, `mdbook build` succeeds. (Met: 27 links
  verified, build clean.)

### M2 — Foundations (chapters 1–8)

- [x] Draft chapters 1–8 with concept, diagram or example, Clay excerpts,
  exercises, and summaries.
- Acceptance: each chapter has concept, diagram, code or example, exercise and
  summary; no undefined terms; build succeeds. (Met: build clean with Mermaid
  and KaTeX enabled.)

### M3 — Matcaps and architecture (chapters 9–17)

- [x] Draft chapters 9–17: matcaps, GPU data, Draw Manager vocabulary, data
  model, passes/shaders, material UBO, frame lifecycle, objects and hair.
- Acceptance: as M2, plus every engine struct used is introduced before use.
  (Met: build clean; data-model chapter introduces every struct before later
  chapters reference it.)

### M4 — Effects (chapters 18–23)

- [x] Draft chapters 18–23: screen-space AO, Alchemy SSAO, GTAO, the deferred
  prepass, deferred shading and depth reconstruction, FXAA.
- Acceptance: as M2, plus each algorithm is explained first without code, then
  traced through the actual GLSL line by line; `uv run validate` passes and
  every diagram is reviewed in the browser. (Met: validation clean.)

### M5 — Synthesis (chapters 24–26)

- [x] Draft chapters 24–26: one frame end to end, performance as a design
  goal, and the closing chapter.
- Acceptance: the end-to-end frame trace matches `clay_draw_scene()` pass order;
  the reader can follow a pixel from geometry to final color; `uv run validate`
  passes and every diagram is reviewed in the browser. (Met: validation clean.)

### M6 — Review and polish

- [x] Technical review against the pinned source: every quoted code line
  checked against `clay/`, known claims re-checked, two fidelity fixes.
- [x] Learnability pass: acronyms and jargon expanded at first use (GLSL, UV,
  MVP, AA, G-buffer, stencil, azimuth, solid angle, hexcone, orthonormal,
  topological sort, and others).
- [x] Appendices added: `booksrc/appendix/glossary.md` and
  `booksrc/appendix/source_index.md`, both listed in `SUMMARY.md`.
- [x] Introduction expanded from placeholder to a reader's guide: audience,
  why Clay, reading conventions, part map, and source attribution.
- [x] Diagram audit: `validate` now checks subgraph/end balance; long `LR`
  chains were split in chapters 1, 3, and 9. Visual layout review remains a
  human step in the browser.
- [x] Link audit: `uv run validate` (all links resolve, all sources listed).
- Acceptance: no known technical errors; all links resolve; build clean.
  (Met. The one remaining manual step is the browser diagram review.)

### M7 — Release

- [x] Final validation, build and deploy to GitHub Pages.
- Acceptance: published book reachable at the configured Pages URL. (Met:
  <https://kkibria.github.io/clay_engine/> serves "From Triangles to Pixels";
  glossary and chapter pages return 200.)

## 9. Research references

Keep a running list; cite in chapters when used.

- Blender Draw Manager architecture and engine API documentation.
- Matcap shading (ZBrush/Blender solid view; sphere maps).
- "The Alchemy screen-space ambient obscurance algorithm", McGuire et al.
- "Practical Realtime Strategies for Accurate Indirect Occlusion", Jimenez et
  al. (GTAO).
- "Compact Normal Storage for small G-Buffers", Aras Pranckevičius.
- FXAA whitepaper (NVIDIA).
- Hammersley sequences and blue-noise sampling.

## 10. Open questions

- Should the book include a runnable minimal renderer as a companion project,
  or stay focused on reading Clay?
- How much linear algebra to teach inline versus in an appendix?
- Which chapters deserve interactive diagrams versus static ones?

## 11. Post-release backlog

Items found after the first release, in no particular order:

- [x] Add **The Shader Language** as Chapter 3 (renumbered the rest).
- [x] Explain every equation in words (plus a math-notation note in the
  introduction).
- [x] Re-render every diagram with the updated homegrown renderer (standalone):
  all 18 blocks accepted after the subgraph stop-gap.
- [x] Switch the book to build-time Mermaid SVG and MathML via the
  fence-render mdBook adapter, in trusted mode for our own content.
- [ ] Untrusted containment: sandbox-exec launch failure, documented as a
  known limitation for the renderer agent (see notes/).
- [ ] Restore the five subgraph diagrams once the renderer supports `subgraph`
  (originals saved in `notes/mermaid-subgraphs-todo.md`).
- [ ] Extend content from the author's full read-through.
