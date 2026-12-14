# TODO: restore Mermaid subgraphs

The renderer used for diagram checks does not support Mermaid `subgraph` yet.
As a stop gap, the diagrams below were flattened to plain `flowchart TD` flows.
When subgraph support lands, restore each original block, re-render, and remove
the item from this list.

- [ ] Renderer supports `subgraph`
- [ ] Restore the five diagrams below
- [ ] Re-render all diagrams and review the multi-row layout

## `booksrc/topics/01_What_a_Renderer_Does.md`

```mermaid
flowchart LR
    subgraph CPU["Draw preparation (CPU)"]
        A[Scene data]
    end
    subgraph GPU["GPU pipeline"]
        B[Vertex processing] --> C[Primitive assembly] --> D[Rasterization]
        D --> E[Fragment shading] --> F[Depth test and blending]
    end
    subgraph POST["Post-processing"]
        G[Image-space effects] --> H[Image]
    end
    A --> B
    F --> G
```

## `booksrc/topics/03_The_Shader_Language.md`

```mermaid
flowchart LR
    subgraph VERTEX["Vertex shader (per vertex)"]
        A[Attributes] --> B[Vertex program]
        B --> C[gl_Position]
    end
    subgraph RASTER["Rasterizer"]
        C --> D[Interpolated values]
    end
    subgraph FRAGMENT["Fragment shader (per fragment)"]
        D --> E[Fragment program]
        E --> F[Color output]
    end
```

## `booksrc/topics/10_Shading_with_Matcaps_in_Clay.md`

```mermaid
flowchart LR
    subgraph LOOKUP["Matcap lookup"]
        N[Normal] --> R[Rotate] --> M[Map to disc] --> T[Matcap fetch]
    end
    subgraph ADJUST["Color adjustments"]
        A[Cavity tint] --> H[Hue / saturation] --> E[Edge highlight] --> O[Output color]
    end
    T --> A
```

## `booksrc/topics/21_The_Deferred_Prepass.md`

```mermaid
flowchart LR
    subgraph GEOM["Geometry pass"]
        G[Objects] --> B[G-buffer]
    end
    subgraph SHADE["Shading pass"]
        B --> F[Fullscreen fragment]
        F --> C[Color]
    end
```

## `booksrc/topics/23_Anti-Aliasing_with_FXAA.md`

```mermaid
flowchart LR
    subgraph DETECT["Edge detection"]
        C[Color] --> L[Luma]
        L --> G[Contrast in a neighborhood]
    end
    subgraph BLEND["Blending"]
        G --> D[Edge direction]
        D --> O[Offset along edge]
        O --> B[Blend neighbor colors]
    end
    B --> R[Result]
```
