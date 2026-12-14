---

title: Performance as a Design Goal

---

# {{ page.title }}

## In this chapter

> Which Clay decisions exist for speed rather than correctness?

A viewport must respond while the user drags, sculpts, and orbits. That
constraint explains many choices we have seen without naming them as
performance decisions. This chapter collects them and turns them into general
principles.

A caveat first: this book analyzes the code, not benchmark results. We are
reasoning about intent and mechanical cost, not claiming measured speedups. The
source comments and structure are the evidence; a profiler would be the next
step.

## The central trade

Every performance decision buys something by giving something else up:

| Decision | Buys | Pays |
|---|---|---|
| Matcap shading | no lighting math, no light setup | frozen lighting |
| Texture array for matcaps | one bind, one sampler | fixed layer size and format |
| Shader variants via `#define` | no runtime branches in hot code | more programs to compile |
| Material UBO + dedup | few uploads, few state changes | CPU-side packing and search |
| Backface culling | fewer fragments | wrong for open surfaces |
| Culled-first pass order | less overdraw | slightly more complex ordering |
| Deferred path | neighbor access, one shade per pixel | G-buffer bandwidth |
| RG8 encoded normals | half the G-buffer traffic | precision loss, dithering |
| SSAO sample caching | no rebuild when unchanged | invalidation logic |
| FXAA | no MSAA cost | blurring, no true coverage |

None of these is "free speed". Each is a bet about which cost matters in a
viewport.

## Principle 1: do expensive work once

Shaders are compiled once per engine lifetime. The matcap array is uploaded
once. SSAO disk samples are rebuilt only when the sample count changes. The
material-id integer array is static.

```c
if (sldata->sampling_ubo && (sldata->cached_sample_num != ssao_samples)) {
	DRW_UBO_FREE_SAFE(sldata->sampling_ubo);
	DRW_TEXTURE_FREE_SAFE(sldata->jitter_tx);
}

if (sldata->sampling_ubo == NULL) {
	float *samples = create_disk_samples(ssao_samples);
	sldata->jitter_tx = create_jitter_texture(ssao_samples);
	...
	sldata->cached_sample_num = ssao_samples;
}
```

The invalidation condition is the interesting part: cache on the *input that
determines the result*, not on time.

## Principle 2: minimize state changes

GPUs dislike being told to switch shaders, textures, and buffers. Clay:

- binds matcap textures and UBOs persistently, once per pass,
- groups draws by material id into shading groups,
- uses one texture array instead of 24 textures,
- uploads one material UBO instead of per-object uniforms.

The `first_shgrp` flag is a two-line embodiment of this principle.

## Principle 3: reject work as early as possible

- Objects are culled before any draw call.
- Back faces are culled before rasterization.
- The depth test can reject fragments before shading (early-z).
- The deferred shading pass discards pixels with id zero.
- FXAA skips low-contrast regions.

The earlier a rejection happens in the pipeline, the more work it saves. This
is why the culled passes are drawn first: their fragments are more likely to
fail the depth test and never reach the shader.

## Principle 4: move work to where it is cheapest

- Hair brightness randomness is computed per vertex and interpolated flat,
  rather than per fragment.
- Matcap average colors are computed on the CPU while loading, not per pixel.
- The normal encoding is done in the prepass, where it is written once,
  instead of being recomputed in each consumer.
- Shader variants let the compiler delete unused branches.

The general question: *who needs this value, how often, and can it be computed
once and reused?*

## Principle 5: spend precision where it matters

The G-buffer stores normals in 16 bits, ids in 16, depth in the hardware format.
Matcaps are 8-bit. Material parameters are floats but few. Meanwhile positions
and matrices stay full precision.

The dithering in the prepass is a precision technique: rather than storing more
bits, spread the error so the eye does not see it as bands.

## Principle 6: choose the algorithm for the bottleneck

Alchemy SSAO is sample-bound: fewer, better-distributed samples. GTAO is
horizon-bound: more per-direction work, fewer wasted samples. Deferred is
bandwidth-bound but unlocks neighbor access. FXAA is cheap but approximate.

There is no universally best choice; there is a bottleneck and a budget.

## How you would verify this

The honest next step is measurement:

- Time the viewport with AO on and off, at different sample counts.
- Inspect the passes in Blender's GPU profiler or an external debugger.
- Count draw calls and texture binds.
- Compare the prepass bandwidth against the savings in shading.

Only then can you say which of the table's bets actually pays. The code is a
set of hypotheses; the profiler is the experiment.

## Exercise

1. Pick three rows of the table. For each, describe a scene where the trade is
   clearly good and one where it is clearly bad.
2. The material search is linear. Estimate when that becomes visible, and
   propose a measurement that would show it.
3. The deferred path is only enabled when AO is needed. What would you measure
   to decide whether to enable it always?
4. Culled-first ordering helps only if depth rejects fragments early. What
   shader feature would disable early-z, and does Clay use it?

## Summary

Clay's performance design is a stack of trades: cache expensive resources,
minimize state changes, reject early, compute at the cheapest stage, spend
precision where it shows, and match the algorithm to the bottleneck. The code
makes the bets; a profiler would judge them.

## What's next

We have followed Clay from a triangle to a frame and from a frame to a design
philosophy. The final chapter asks what the whole exercise teaches about making
rendering *easy*.
