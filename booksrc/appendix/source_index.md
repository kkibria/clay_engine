---

title: Source Index

---

# {{ page.title }}

Where each source file is discussed. Use this as a map when you want to read
the code alongside a chapter.

## Clay sources

| File | Chapters |
|---|---|
| `clay/clay_engine.c` | 2, 11, 13, 14, 15, 16, 17, 18, 19, 21, 23, 24, 25 |
| `clay/clay_engine.h` | 2, 13 |
| `clay/shaders/clay_vert.glsl` | 4, 6 |
| `clay/shaders/clay_frag.glsl` | 8, 10, 18, 21, 22 |
| `clay/shaders/clay_prepass_frag.glsl` | 6, 21 |
| `clay/shaders/ssao_alchemy.glsl` | 18, 19 |
| `clay/shaders/ssao_groundtruth.glsl` | 20 |
| `clay/shaders/clay_fxaa.glsl` | 23 |
| `clay/shaders/clay_copy.glsl` | 23 |
| `clay/shaders/clay_particle_vert.glsl` | 17 |
| `clay/shaders/clay_particle_strand_frag.glsl` | 17 |

## Project tooling

| File | Purpose |
|---|---|
| `book.toml` | mdBook configuration and preprocessors |
| `booksrc/SUMMARY.md` | Table of contents |
| `topics.toml` | Chapter list used by `hydrate` |
| `src/clay_engine/hydrate.py` | Scaffolds chapters from `topics.toml` |
| `src/clay_engine/fixfm.py` | Adds frontmatter from headings |
| `src/clay_engine/scan.py` | Reconciles `SUMMARY.md` titles |
| `src/clay_engine/deploy.py` | Publishes to GitHub Pages |
| `src/clay_engine/validate.py` | Builds and checks the book |
| `download.py` | Fetches the pinned Clay sources from Blender |
