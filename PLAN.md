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
| 3 | Geometry, Matrices, and Spaces | 2 |
| 4 | Rasterization and the Depth Buffer | 3 |
| 5 | Normals, Interpolation, and Faces | 4 |
| 6 | Textures and Sampling | 5 |
| 7 | Color and Hue Shifts | 6 |

### Part II — Matcap Shading

| # | Chapter | Depends on |
|---|---|---|
| 8 | Matcaps and Baked Lighting | 6, 7 |
| 9 | Shading with Matcaps in Clay | 8 |
| 10 | Matcaps as GPU Data | 6, 9 |

### Part III — The Architecture of a Draw Engine

| # | Chapter | Depends on |
|---|---|---|
| 11 | Draw Manager Vocabulary | 2, 4 |
| 12 | The Clay Data Model | 11 |
| 13 | Passes, Shaders, and GPU State | 12 |
| 14 | Materials Packed into a UBO | 13 |
| 15 | The Frame Lifecycle | 13 |
| 16 | Objects, Particles, and Hair Strands | 14, 15 |

### Part IV — Effects

| # | Chapter | Depends on |
|---|---|---|
| 17 | Ambient Occlusion in Screen Space | 4, 5, 9 |
| 18 | The Alchemy SSAO Algorithm | 17 |
| 19 | Ground-Truth Ambient Occlusion | 17, 18 |
| 20 | The Deferred Prepass | 4, 5, 13 |
| 21 | Deferred Shading and Depth | 20, 9 |
| 22 | Anti-Aliasing with FXAA | 4, 20 |

### Part V — Synthesis

| # | Chapter | Depends on |
|---|---|---|
| 23 | One Frame in Clay | 15, 16, 21, 22 |
| 24 | Performance as a Design Goal | 23 |
| 25 | What Clay Teaches About Easy Rendering | 23 |

## 6. Workflow

The repeatable per-chapter pipeline:

1. **Select** the next chapter from the plan, respecting dependencies.
2. **Research** the exact source lines, shader code and external references.
   Keep notes in the chapter or a scratch file; do not guess.
3. **Outline** the learning goals before writing prose.
4. **Draft** in `booksrc/`, using the chapter shape from section 4.
5. **Technical check** every code excerpt and claim against `clay/`.
6. **Build check** with `mdbook build` (or `mdbook serve` while writing).
7. **Learnability review** read the chapter as a novice: every term must be
   defined before use, every formula motivated before it appears.
8. **Record** the chapter as done in this plan and move on.

Editorial rules:

- Prefer a simple accurate explanation over a complete one.
- One new hard idea per section; recap dependencies at the start.
- Keep code excerpts short and always name the source file.
- Grow a glossary over time; reuse its exact terms.
- Chapter titles must not contain `: ` (colon-space): it is invalid in
  unquoted YAML frontmatter, and quoting breaks the rendered heading.
- Distinguish *what the code does* from *why it was designed that way*.
- Mark simplifications explicitly ("Clay ignores X here").

## 7. Tooling

Verified in this workspace:

- `mdbook` 0.5.2, with the `mdbook-frntmtr` frontmatter preprocessor.
- `fence-render` 0.1.0 for Mermaid/math fences in the documented environment.
- `uv` 0.9.15 with the project virtual environment in `.venv/`.

Common commands (run from the project root):

```bash
uv sync                 # install the book tooling
mdbook serve --open     # live preview while writing
mdbook build            # verify the book builds
fixfm                   # add frontmatter from each file's first heading
fixsum                  # reconcile SUMMARY.md titles with frontmatter
hydrate topics.toml     # scaffold chapter files and SUMMARY entries
deploy                  # publish to GitHub Pages (when asked)
```

Markup conventions follow the `technical-documentation` skill: Mermaid for
diagrams, LaTeX math with `$...$` / `$$...$$`, ordinary language-tagged code
fences, and relative links for assets.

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
- Acceptance: all 25 chapters listed, `mdbook build` succeeds. (Met: 26 links
  verified, build clean.)

### M2 — Foundations (chapters 1–7)

- [x] Draft chapters 1–7 with concept, diagram or example, Clay excerpts,
  exercises, and summaries.
- Acceptance: each chapter has concept, diagram, code or example, exercise and
  summary; no undefined terms; build succeeds. (Met: build clean with Mermaid
  and KaTeX enabled.)

### M3 — Matcaps and architecture (chapters 8–16)

- [x] Draft chapters 8–16: matcaps, GPU data, Draw Manager vocabulary, data
  model, passes/shaders, material UBO, frame lifecycle, objects and hair.
- Acceptance: as M2, plus every engine struct used is introduced before use.
  (Met: build clean; data-model chapter introduces every struct before later
  chapters reference it.)

### M4 — Effects (chapters 17–22)

- Acceptance: as M2, plus each algorithm is explained first without code, then
  traced through the actual GLSL line by line.

### M5 — Synthesis (chapters 23–25)

- Acceptance: the end-to-end frame trace matches `clay_draw_scene()` pass order;
  the reader can follow a pixel from geometry to final color.

### M6 — Review and polish

- Technical review against the pinned source.
- Learnability read-through by a novice reader.
- Glossary, index of source files, diagram and link audit.
- Acceptance: no known technical errors; all links resolve; build clean.

### M7 — Release

- Final build and deploy to GitHub Pages.
- Acceptance: published book reachable at the configured Pages URL.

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
