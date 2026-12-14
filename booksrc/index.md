---

title: Introduction

---

# {{ page.title }}

This book is a guided tour of rendering, using the Clay engine from Blender as
the running example. Clay is small enough to read in an afternoon and complete
enough to show every important idea: geometry, shading, ambient occlusion,
deferred rendering, and anti-aliasing.

## Who this is for

You should be comfortable reading simple code and remember school algebra. You
do not need to have written a renderer, used a GPU API, or even installed a 3D
program. Every graphics idea is introduced when it is needed, and each chapter
only relies on the ones before it.

## Why Clay

Clay is the engine behind Blender's Solid viewport shading. It is:

- **small** — about a thousand lines of C and seven hundred of GLSL,
- **real** — shipping code used by artists every day,
- **complete** — meshes, sculpting, hair, matcaps, ambient occlusion, a
  deferred path, and anti-aliasing.

That combination is rare. Toy renderers are easy to read but skip the hard
parts; production renderers have the hard parts but are too large to finish.
Clay fits in the middle, and it delegates the plumbing to Blender's Draw
Manager, leaving the rendering decisions visible.

## How to read it

The book is linear: each chapter depends on earlier ones, so read in order.
Every chapter follows the same shape:

- **In this chapter** — the question the chapter answers.
- **Concept** — the idea in plain language, with a diagram or example.
- **In Clay** — an annotated excerpt from the source.
- **Exercise** — something to reason about or try.
- **Summary and what's next** — a recap and what it unlocks.

Keep the Clay source open while you read. The `clay/` directory at the project
root contains the exact files the book quotes, and the Source Index appendix
maps each file to the chapters that discuss it.

## The shape of the book

| Part | Chapters | Theme |
|---|---|---|
| I | 1–8 | Foundations: geometry, rasterization, normals, textures, color |
| II | 9–11 | Matcap shading |
| III | 12–17 | The architecture of a draw engine |
| IV | 18–23 | Effects: SSAO, GTAO, deferred rendering, FXAA |
| V | 24–26 | Synthesis: one frame, performance, closing lessons |

The appendices hold a glossary and the source index.

## Conventions

- Code excerpts always name their source file. `...` marks lines omitted for
  brevity.
- Inline math uses `$...$` and display math uses `$$...$$`. Do not skip the
  formulas, but do not memorize them either: each one is explained in words.
- Terms are defined at first use. The glossary collects them.
- A note like "Clay ignores X here" marks a deliberate simplification in the
  engine, not a mistake in the book.

## A note on the math

The book uses less math than it may look like, and none of it requires
calculus:

- Letters in italics ($x$, $n_z$, $\theta$) are numbers. A subscript just names
  one: $n_x$ is the $x$ component of the normal $n$.
- Bold letters ($\mathbf{n}$, $\mathbf{p}$) are vectors: a list of numbers,
  usually a position or a direction.
- $\mathbf{u} \cdot \mathbf{v}$ is the dot product: multiply matching
  components and add. It measures how aligned two vectors are.
- A matrix is a grid of numbers that transforms a vector.
- The integral sign $\int$ appears as a fancy sum over directions. The text
  around it says what is being summed, and you never need to compute one by
  hand.

Every equation is followed by an explanation in words: what each symbol means
and what the equation says. If a symbol is unfamiliar, read the paragraph after
the equation before moving on.

## What this book is not

It is not a Blender manual, a GPU API tutorial, a ray-tracing book, or a
mathematics textbook. OpenGL and Vulkan details appear only where they explain
something you can see in Clay. The goal is understanding how a renderer thinks,
not mastering a particular framework.

## A note on the source

The Clay source code in `clay/` comes from Blender's source tree, downloaded at
a pinned commit by `download.py`. It is © Blender Foundation and licensed
GPL-2.0-or-later. The book quotes it for teaching, with attribution.

## Ready?

If you can follow a function and a fraction, you can follow this book. Start
with Chapter 1, and keep the source close.
