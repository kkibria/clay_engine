---

title: Passes, Shaders, and GPU State

---

# {{ page.title }}

## In this chapter

> How does Clay configure the GPU for each pass?

Clay runs the same fragment shader in several flavors: with and without
ambient occlusion, smooth or flat normals, forward or deferred. It also has
passes with completely different state, like the wireframe hair pass. This
chapter is about how those variants are built and how each pass is configured.

## One source, many programs

GLSL supports preprocessor directives, and Clay leans on them heavily. The
shader source is compiled several times with different `#define` blocks:

```c
#define SHADER_DEFINES_NO_AO \
	"#define MAX_MATERIAL " STRINGIFY(MAX_CLAY_MAT) "\n" \
	"#define USE_ROTATION\n" \
	"#define USE_HSV\n"

#define SHADER_DEFINES \
	SHADER_DEFINES_NO_AO \
	"#define USE_AO\n"
```

Then the programs are created:

```c
e_data.clay_sh = DRW_shader_create(
        datatoc_clay_vert_glsl, NULL, datatoc_clay_frag_glsl,
        SHADER_DEFINES_NO_AO);
e_data.clay_flat_sh = DRW_shader_create(
        datatoc_clay_vert_glsl, NULL, datatoc_clay_frag_glsl,
        SHADER_DEFINES_NO_AO
        "#define USE_FLAT_NORMAL\n");
e_data.clay_prepass_sh = DRW_shader_create(
        datatoc_clay_vert_glsl, NULL, datatoc_clay_prepass_frag_glsl,
        SHADER_DEFINES);
...
```

The result is a small family:

| Program | Fragment source | Notable defines |
|---|---|---|
| `clay_sh` | `clay_frag` | rotation, HSV |
| `clay_flat_sh` | `clay_frag` | rotation, HSV, flat normal |
| `clay_prepass_sh` | `clay_prepass_frag` | AO, rotation, HSV |
| `clay_prepass_flat_sh` | `clay_prepass_frag` | same, flat normal |
| `clay_deferred_shading_sh` | `clay_frag` + `ssao_alchemy` | AO, deferred shading |
| `fxaa_sh` | common FXAA + `clay_fxaa` | — |
| `copy_sh` | `clay_copy` | — |
| `hair_sh` | particle vert + strand frag | `MAX_MATERIAL` |

Why compile variants instead of branching at runtime? Because a `#define`
produces specialized machine code with dead branches removed. The AO sampling
loop, for example, simply disappears from the non-AO program. The cost is more
programs to manage, which Clay pays once at init.

## Composing shader sources

Some programs need code from two files. Clay concatenates them at runtime:

```c
char *matcap_with_ao = BLI_string_joinN(
        datatoc_clay_frag_glsl,
        datatoc_ssao_alchemy_glsl);

e_data.clay_deferred_shading_sh = DRW_shader_create_fullscreen(
        matcap_with_ao,
        SHADER_DEFINES
        "#define DEFERRED_SHADING\n");
```

`clay_frag.glsl` declares a prototype for `ssao_factors` and calls it; the
implementation lives in `ssao_alchemy.glsl`. Joining the strings produces one
translation unit. The FXAA program is assembled the same way from Blender's
shared FXAA library and `clay_fxaa.glsl`.

The `datatoc_` arrays are generated at build time: Blender embeds each shader
file into the C binary as a string. That is why the source appears as an
`extern char[]` rather than a file path.

## Fullscreen versus geometry programs

`DRW_shader_create` is for programs that draw geometry. `DRW_shader_create_fullscreen`
is for post-processing: it supplies a vertex shader that emits a full-screen
triangle, so the fragment shader runs once per pixel. That is why the deferred
shading, FXAA, and copy programs only provide a fragment source.

## Passes and their state

`clay_cache_init` creates every pass each frame. The important ones:

| Pass | State | Purpose |
|---|---|---|
| `clay_ps` | color, depth, `LESS_EQUAL` | solid forward shading |
| `clay_cull_ps` | + cull back | solid, closed geometry |
| `clay_flat_ps` / `clay_flat_cull_ps` | same, flat normals | sculpt mode |
| `clay_pre_ps` etc. | color, depth | deferred G-buffer |
| `clay_deferred_ps` | color only | fullscreen shading |
| `hair_pass` | color, depth, **wire** | hair strands |
| `fxaa_ps` | color only | anti-aliasing |
| `copy_ps` | color only | resolve back to the color buffer |

The hair pass uses `DRW_STATE_WIRE` because hair strands are drawn as line
primitives, not filled triangles. The deferred and post-processing passes write
only color, because they cover the whole screen and do not need a depth test.

## The deferred pass is special

Most passes are containers that get filled with shading groups as objects are
populated. The deferred shading pass is different: it is created and completed
immediately in `clay_cache_init`:

```c
psl->clay_deferred_ps = DRW_pass_create("Clay Deferred Shading", DRW_STATE_WRITE_COLOR);
DRWShadingGroup *grp = CLAY_shgroup_deferred_shading_create(psl->clay_deferred_ps, stl->g_data);
DRW_shgroup_call_add(grp, DRW_cache_fullscreen_quad_get(), NULL);
```

There is exactly one shading group and one fullscreen quad. The geometry is
irrelevant; the fragment shader does all the work by reading the G-buffer.

## Exercise

1. Which programs contain `USE_AO`? Which contain `USE_FLAT_NORMAL`?
2. Why does the deferred program need `ssao_alchemy.glsl` appended, while the
   forward program does not?
3. The prepass program is compiled with `USE_AO`, but the prepass shader never
   samples AO. Is that a bug, a waste, or harmless? Explain.
4. Why can `copy_ps` use `DRW_STATE_WRITE_COLOR` alone?

## Summary

Clay compiles a family of shader variants from shared sources using `#define`
blocks, concatenates sources when one program needs code from two files, and
configures each pass with explicit GPU state. Compile-time specialization keeps
the hot shaders lean at the cost of managing several programs.

## What's next

A shader needs parameters. Next: how Clay packs materials into a UBO, deduplicates
them, and indexes shading groups by material id.
