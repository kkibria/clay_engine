---

title: The Shader Language

---

# {{ page.title }}

## In this chapter

> What is a shader, and how do you read GLSL?

Every effect in this book is implemented in a **shader**: a small program that runs on the GPU. Clay's C code decides *what* to draw; the shaders decide *how* each vertex and pixel looks. This chapter introduces the language the rest of the book uses, GLSL, and the mental model you need to read it.

## What a shader is

A shader is a function that the GPU runs many times in parallel:

- A **vertex shader** runs once per vertex.
- A **fragment shader** runs once per fragment (a candidate pixel).

You write one program. The hardware runs it thousands or millions of times, with different inputs each time. That is the key idea: you are not writing a loop over vertices; you are writing the body of a loop the GPU provides.

```mermaid
flowchart TD
    A[Attributes] --> B[Vertex program]
    B --> C[gl_Position]
    C --> D[Interpolated values]
    D --> E[Fragment program]
    E --> F[Color output]
```

The GPU wires the stages together. The vertex shader's outputs are interpolated across each triangle by the rasterizer (Chapter 5), and the fragment shader receives the interpolated values.

## Three kinds of data

GLSL distinguishes data by where it comes from:

| Keyword | Direction | Lifetime |
|---|---|---|
| `in` | into this stage | per vertex or fragment |
| `out` | out of this stage | handed to the next stage |
| `uniform` | set by the CPU | constant for a whole draw call |

A vertex attribute such as a position is an `in` to the vertex shader. A varying such as a normal is an `out` of the vertex shader and an `in` to the fragment shader. A matrix or material parameter is a `uniform`: the C code uploads it once, and every invocation sees the same value.

This is exactly the structure Clay uses: `pos` and `nor` are `in`, `normal` is `out` of the vertex shader, and `ModelViewProjectionMatrix` is a `uniform`.

## A minimal pair

Here is a complete, generic vertex shader (not from Clay):

```glsl
in vec3 pos;
uniform mat4 mvp;

void main()
{
	gl_Position = mvp * vec4(pos, 1.0);
}
```

And a fragment shader to go with it:

```glsl
out vec4 fragColor;

void main()
{
	fragColor = vec4(1.0, 0.5, 0.2, 1.0);
}
```

`main` is the entry point. `gl_Position` and `fragColor` are outputs the pipeline knows about: clip-space position and the color written to the framebuffer.

## GLSL in ten lines

GLSL looks like C with built-in vectors and matrices:

```glsl
float a = 1.0;              // scalar
vec3 n = vec3(0.0, 0.0, 1.0); // three floats
vec2 xy = n.xy;            // swizzle: pick components
vec3 m = n * 2.0;           // component-wise arithmetic
float d = dot(n, m);        // dot product
float l = length(n);        // Euclidean length
mat3 r = mat3(1.0);         // identity 3x3
```

Things worth knowing:

- **Swizzles** select and reorder components: `.x`, `.yz`, `.rgb`, `.st`. They are the same four components under different names.
- **Vector arithmetic** is component-wise: `a + b` adds element by element.
- **Matrices** multiply vectors with `*`; order matters.
- **Functions** are built in: `dot`, `cross`, `length`, `normalize`, `mix`, `clamp`, `texture`.

GLSL has no pointers, no dynamic allocation, and no recursion in the stages we use. It is deliberately a small language.

## Qualifiers you will see in Clay

- `flat out vec3 normal;` / `flat in vec3 normal;` disables interpolation: every fragment gets the provoking vertex's value (Chapter 6).
- `layout(location = 0) out vec2 outNormals;` assigns an output to a specific framebuffer attachment. The prepass uses two outputs at once (Chapter 21).
- `uniform sampler2D depthtex;` declares a texture you can sample with `texture(depthtex, uv)`.
- `#ifdef USE_AO ... #endif` is the C preprocessor. Clay compiles the same source into several variants (Chapter 14).

## The execution model, precisely

For each vertex, the GPU runs the vertex shader with that vertex's attributes. The output `gl_Position` goes to the rasterizer. For each covered pixel, the GPU interpolates the other outputs and runs the fragment shader.

Two consequences follow:

1. **A fragment shader cannot move a pixel.** The pixel's position was fixed by rasterization. The fragment shader can only choose its color, discard it, or write to other attachments.
2. **A vertex shader cannot see other vertices.** Each invocation is independent. Anything that needs neighbors must happen elsewhere: on the CPU, in a later pass, or in a fragment shader reading a texture.

The last point is why Clay's ambient occlusion is a fragment pass reading a depth texture, not something clever in the vertex shader.

## How Clay organizes its shaders

Clay has a small library of GLSL files (Chapter 2):

- `clay_vert.glsl` transforms positions and normals.
- `clay_frag.glsl` does matcap shading, hue shifts, and the deferred fullscreen path.
- `clay_prepass_frag.glsl` writes normals and ids.
- `ssao_alchemy.glsl` and `ssao_groundtruth.glsl` compute ambient occlusion.
- `clay_fxaa.glsl` and `clay_copy.glsl` finish the image.
- `clay_particle_vert.glsl` and `clay_particle_strand_frag.glsl` shade hair.

The C code compiles them, sometimes concatenating two files into one program, and supplies their uniforms. From here on, whenever a chapter shows GLSL, you can identify the stage, the inputs, and the outputs.

## Exercise

1. In Clay's vertex shader (Chapter 4), identify every `in`, `out`, and `uniform`.
2. Write a fragment shader that colors a surface by its normal: `fragColor = vec4(normal, 1.0);`. What range do the colors have, and why?
3. Why can a fragment shader not change `gl_FragCoord`?
4. What does `flat` change about the value a fragment receives?

## Summary

A shader is a program run in parallel per vertex or per fragment. GLSL provides C-like syntax with vectors, matrices, and three data directions: `in`, `out`, and `uniform`. The vertex stage sets clip-space positions; the rasterizer interpolates; the fragment stage chooses colors. Keeping the stages and their limits in mind makes every shader in the book readable.

## What's next

We can now read shader code. Next, the geometry it operates on: vertices, matrices, and the chain of coordinate spaces that ends at the screen.
