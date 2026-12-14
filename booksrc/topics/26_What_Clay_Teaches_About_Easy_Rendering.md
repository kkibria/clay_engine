---

title: What Clay Teaches About Easy Rendering

---

# {{ page.title }}

## In this chapter

> What general lessons should we carry to other renderers?

We began with a question: what happens between a 3D scene and the pixels on
screen? We end having read a real renderer, line by line, and having built the
mental model to understand it. This closing chapter gathers what the exercise
teaches.

```mermaid
flowchart TD
    F[Foundations] --> C[Clay]
    C --> A[Architecture]
    A --> E[Effects]
    E --> S[Reading any renderer]
```

## Easy is not simple

Clay is not a simple program. It has framebuffers, UBOs, shader variants, a
deferred path, and two ambient occlusion algorithms. What makes it *easy* is
that every piece is small enough to hold in your head, and each piece has a name
and a reason.

That is the real meaning of "easy rendering": not that rendering is trivial,
but that it decomposes. A frame is a sequence of questions, each answered by a
short piece of code:

- Where is this vertex on screen? *(matrices)*
- Which pixel does this triangle cover? *(rasterization)*
- Which surface is in front? *(depth test)*
- Which way does it face? *(normals)*
- What does it look like? *(matcap lookup)*
- How is it affected by nearby geometry? *(SSAO)*
- What parameters does it need? *(UBOs, shading groups)*
- How do we clean up the edges? *(FXAA)*

Once the questions are separated, none of the answers is mysterious.

## Layers hide complexity

Clay works because Blender's Draw Manager owns the plumbing: windows, GPU
contexts, batching, culling. Clay owns the rendering decisions. The shaders own
the per-pixel math. The GPU owns the fixed-function stages.

Every layer is a contract. A good renderer is not one clever algorithm; it is a
stack of clear contracts. When you read unfamiliar graphics code, ask which
layer it belongs to. The vocabulary usually tells you: `DRW_`, `GPU_`, `BKE_`.

## Approximation is a design tool

The Clay viewport is full of approximations: matcaps instead of lights, SSAO
instead of global illumination, FXAA instead of supersampling, a disk instead
of a hemisphere. Each one is chosen with open eyes, and each one is honest
about what it gives up.

The lesson is not "approximate everything". It is that you should know which
question you are answering, how accurately it needs answering, and what the
accurate answer would cost. That judgment is the core skill of graphics
engineering.

## Data layout is half the work

Many of Clay's most interesting decisions are about memory, not math:

- one texture array instead of 24 textures,
- a 48-byte material struct aligned to std140,
- normals in 16 bits plus a sign bit hidden in an integer,
- one fullscreen pass reading a G-buffer instead of shading every triangle.

The algorithm is often the easy part; making the data flow efficient is what
takes experience.

## Read real code

Tutorials teach concepts. Real code teaches judgment: when to cache, when to
approximate, when a comment explains a choice and when it hides one. Clay is an
unusually good specimen because it is small enough to finish and real enough to
matter.

As you read other engines, keep the habits from this book:

1. Start at the entry points and follow the data.
2. Ask what problem each function solves before asking how.
3. Keep a glossary; graphics is dense with names.
4. Distinguish the algorithm from the optimization.
5. When something looks wrong, check the bounds twice. (We found a latent clamp bug in the material UBO this way.)

## Where to go next

- **Write one.** A triangle, then a depth buffer, then a matcap, then SSAO.
  Each step is a chapter of this book made executable.
- **Read a bigger engine.** EEVEE is the natural next step: Blender's
  physically based viewport renderer shares the same Draw Manager vocabulary.
- **Learn the math properly.** Linear algebra, then a little calculus for the
  integrals in AO. The intuition you built here will make the formalism land.
- **Go to the sources.** Real-Time Rendering, the Activision GTAO course, the
  Alchemy paper, the FXAA whitepaper, and the Blender developer documentation
  are all cited in this book's plan.

## Summary

The distance between "I don't understand rendering" and "I can read a renderer"
is not one big leap. It is a sequence of small, named ideas: clip space,
fragments, depth, normals, samples, passes. You have crossed that distance with
a real engine in hand. The next renderer will be easier, and the one after that
easier still.

That is what "easy rendering" means.
