# Alien Spaceship SOP Build Study

Source scene:

```text
/obj/Alien_spaceship
/Users/fengruiding/Downloads/[完结] Houdini20.5中掌握Cops纹理/Texturing in COPs - Houdini files/Texturing in COPs - Lesson 1 -  Alien Body.hiplc
```

This note is a read-only study of the existing Houdini network. No nodes were edited while collecting this structure.

## Network Overview

The `Alien_spaceship` object is a dense SOP network:

- SOP nodes: `128`
- Internal connections: `140`
- Final display/render node: `merge8`
- Most-used node types: `xform`, `copytopoints`, `groupcreate`, `merge`, `line`, `vdbfrompolygons`, `vdbcombine`

![Full SOP network layout](assets/alien_spaceship_build/alien_spaceship_network_layout.svg)

![Most used node types](assets/alien_spaceship_build/alien_spaceship_node_type_counts.svg)

## High-Level Construction Logic

The important lesson is that the model is not built as many independent objects placed together. It is built as several procedural chains that gradually converge into a final output.

![Construction pipeline](assets/alien_spaceship_build/alien_spaceship_construction_pipeline.svg)

The overall pattern is:

```text
basic primitives / curves
-> groups and splits
-> local transforms and shaping
-> repeated details with copy/mirror/sweep
-> VDB fusion for organic connected forms
-> mesh cleanup / remesh / smoothing
-> UV and curvature/AO preparation
-> final merge output
```

## Key Modeling Ideas

### 1. Build with chains, not loose parts

Most branches start from a simple primitive, then each node does one clear transformation. Examples:

```text
sphere2 -> carve1 -> convert1 -> transform3/4 -> name2/name3 -> merge3 -> uvlayout1
line1 -> sweep1 -> magnet1 -> smooth1 -> subdivide1
line4 -> transform14 -> merge5 -> fuse3 -> join1 -> resample2 -> resample3
```

This gives the model a readable history. Every piece can be traced back to its source curve or primitive.

### 2. Use groups and split nodes as structure

The file uses `groupcreate`, `groupexpand`, and `split` to separate semantic parts before shaping them. This is much cleaner than duplicating disconnected geometry manually.

Typical flow:

```text
sphere1 -> group1 -> groupexpand1 -> split1
group6 -> group7 -> group8 -> uvflatten1 -> uvlayout2
```

For our own models, important regions should become named groups early: crown band, spikes, gems, bevel rings, scarf body, scarf tail, snow buttons, etc.

### 3. Repeated details are generated, not hand-placed

The network relies heavily on:

```text
copytopoints
copyxform
mirror
matchsize
resample
```

This is the correct pattern for radial or repeated details. For a crown, gems, beads, small ornaments, spike balls, and decorative trims should be distributed from points or curve positions, not placed as unrelated transforms.

### 4. Curves become geometry through sweep

Several branches use `line`, `resample`, `join`, and `sweep` to turn guide curves into tubes, antennae, rims, or decorative strokes.

This is useful for:

- crown scrollwork
- raised golden trim
- scarf folds
- branch arms
- snowman smile stones

The curve is the design control, and `sweep` gives thickness.

### 5. Complex organic forms are fused with VDB

The strongest part of the network is the VDB chain:

```text
vdbfrompolygons1
vdbfrompolygons2
vdbcombine1
vdbfrompolygons3
vdbcombine2
vdbfrompolygons4
vdbcombine3
vdbfrompolygons5
vdbcombine4
vdbfrompolygons6
vdbcombine5
vdbfrompolygons7
vdbcombine6
vdbsmooth1
convertvdb1
```

This solves the "separate pieces do not feel connected" problem. The author builds parts separately, converts them to volumes, combines them, smooths the result, then converts back to polygons.

For our crown, we should use this only where parts need to become one continuous piece. For hard-surface commercial jewelry, we may prefer poly modeling and bevels for crisp edges, but the principle still matters: the final surface must be connected by design, not just visually overlapping.

### 6. Cleanup is part of the model, not an afterthought

After VDB fusion, the network continues:

```text
vdbsmooth1
-> convertvdb1
-> exoside_quadremesher1
-> attribdelete1
-> smooth4
-> group6/group7/group8
-> uvflatten1
-> uvlayout2
-> measure_curvature1
-> physical_ambient_occlusion2
-> merge8
```

This is important. The model does not stop once the shape appears. It continues into remeshing, attribute cleanup, UVs, curvature, and AO preparation.

## Layout Discipline

The node graph is spatially organized into functional regions:

| Region | Role |
| --- | --- |
| Left/center upper area | base primitives, eye/body split, early naming and UV branches |
| Middle tall area | eye/detail construction and copy-to-points setup |
| Right area | antenna/detail appendages, sweep and mirror branches |
| Lower middle | curve panel, VDB fusion, remesh, UV, curvature, AO |
| Bottom | final display/render merge |

This matters because the graph remains readable even with 128 nodes. A good Houdini asset should not only look good in the viewport; the network should also explain itself.

## Camera View Study

Learning cameras were added under `/obj` with the prefix `LEARN_alien_cam_`. They are only for documentation screenshots. During stage capture, the script temporarily switched the SOP display/render flag to each target node and restored the original `128` SOP flag states afterward.

Final model views:

| Front | Back |
| --- | --- |
| ![Alien spaceship front](assets/alien_spaceship_build/camera_views/final_front.jpg) | ![Alien spaceship back](assets/alien_spaceship_build/camera_views/final_back.jpg) |

| Left | Right |
| --- | --- |
| ![Alien spaceship left](assets/alien_spaceship_build/camera_views/final_left.jpg) | ![Alien spaceship right](assets/alien_spaceship_build/camera_views/final_right.jpg) |

| Top | Bottom |
| --- | --- |
| ![Alien spaceship top](assets/alien_spaceship_build/camera_views/final_top.jpg) | ![Alien spaceship bottom](assets/alien_spaceship_build/camera_views/final_bottom.jpg) |

| Isometric | Back Isometric |
| --- | --- |
| ![Alien spaceship isometric](assets/alien_spaceship_build/camera_views/final_iso.jpg) | ![Alien spaceship back isometric](assets/alien_spaceship_build/camera_views/final_iso_back.jpg) |

## Stage Visual Study

Each stage is captured from `iso`, `top`, and `right` cameras. This makes it easier to see whether the current node stage is producing surface area, thickness, volume fusion, or final cleanup.

The relationship between node and image is simple: for each row below, the capture script temporarily set that SOP node as the display/render node. The screenshot is therefore the geometry state at that exact point in the chain, not the final model with that node selected.

| Stage | Displayed node | What the image proves |
| --- | --- | --- |
| 01 | `sphere1` | The asset begins from simple analytic primitives, not from a finished mesh. |
| 02 | `split1` | The author isolates a region with group/split before shaping it further. |
| 03 | `OUT_EYE` | A side branch can become a named sub-assembly before joining the main model. |
| 04 | `sweep5` | Curves are converted into real thickness through sweep, useful for trim and panels. |
| 05 | `vdbcombine6` | Many separate branches are fused into one continuous volume. |
| 06 | `convertvdb1` | The volume result is converted back into polygon geometry for cleanup. |
| 07 | `physical_ambient_occlusion2` | After shape completion, the network prepares shading/curvature/AO data. |
| 08 | `merge8` | The final output is a controlled merge, not a random visible intermediate node. |

### 01 Source Body Sphere

Node: `/obj/Alien_spaceship/sphere1`

This is the raw source primitive. In the images, the important thing is not beauty; it shows that the model starts with a controllable mathematical shape. Any downstream edit can still refer back to this sphere.

| Iso | Top | Right |
| --- | --- | --- |
| ![source sphere iso](assets/alien_spaceship_build/camera_views/01_source_body_sphere_iso.jpg) | ![source sphere top](assets/alien_spaceship_build/camera_views/01_source_body_sphere_top.jpg) | ![source sphere right](assets/alien_spaceship_build/camera_views/01_source_body_sphere_right.jpg) |

### 02 Group Expand Split

Node: `/obj/Alien_spaceship/split1`

This image is the result after `sphere1 -> group1 -> groupexpand1 -> split1`. The stage proves the author is not blindly deleting or placing pieces. They define a region, expand the selection, and split it into a controllable component.

For our assets, this is the pattern for crown wall cutouts, gem seats, snowman facial regions, scarf regions, and any part that needs later independent treatment.

| Iso | Top | Right |
| --- | --- | --- |
| ![group split iso](assets/alien_spaceship_build/camera_views/02_group_expand_split_iso.jpg) | ![group split top](assets/alien_spaceship_build/camera_views/02_group_expand_split_top.jpg) | ![group split right](assets/alien_spaceship_build/camera_views/02_group_expand_split_right.jpg) |

### 03 Eye Branch Output

Node: `/obj/Alien_spaceship/OUT_EYE`

This is a named sub-assembly output. Upstream, several eye-related branches are transformed, named, merged, UV-projected, and then collected into `OUT_EYE`.

The image should be read as "one part is finished enough to be referenced elsewhere." This is better than making every object branch run directly into the final merge. Named intermediate outputs make a complex asset debuggable.

| Iso | Top | Right |
| --- | --- | --- |
| ![eye branch iso](assets/alien_spaceship_build/camera_views/03_eye_branch_output_iso.jpg) | ![eye branch top](assets/alien_spaceship_build/camera_views/03_eye_branch_output_top.jpg) | ![eye branch right](assets/alien_spaceship_build/camera_views/03_eye_branch_output_right.jpg) |

### 04 Curve Panel Sweep

Node: `/obj/Alien_spaceship/sweep5`

This stage shows a curve-derived surface. The upstream chain uses lines, transforms, merge/fuse/join, resample, mirror/copy, then `sweep5` to give the curve physical thickness.

The image is important because it shows a procedural modeling idea: draw the path first, then generate the surface from the path. For a crown, this is how raised gold trim, scrollwork, bead rails, and edge piping should be built.

| Iso | Top | Right |
| --- | --- | --- |
| ![curve panel iso](assets/alien_spaceship_build/camera_views/04_curve_panel_sweep_iso.jpg) | ![curve panel top](assets/alien_spaceship_build/camera_views/04_curve_panel_sweep_top.jpg) | ![curve panel right](assets/alien_spaceship_build/camera_views/04_curve_panel_sweep_right.jpg) |

### 05 VDB Fusion

Node: `/obj/Alien_spaceship/vdbcombine6`

This is the main "make separate branches become one body" stage. Multiple branches are converted through `vdbfrompolygons` and accumulated through `vdbcombine1` to `vdbcombine6`.

If the image looks blobby or less clean than the final result, that is expected. At this point the graph is solving connection and continuity first. Surface polish comes later.

| Iso | Top | Right |
| --- | --- | --- |
| ![vdb fusion iso](assets/alien_spaceship_build/camera_views/05_vdb_fusion_iso.jpg) | ![vdb fusion top](assets/alien_spaceship_build/camera_views/05_vdb_fusion_top.jpg) | ![vdb fusion right](assets/alien_spaceship_build/camera_views/05_vdb_fusion_right.jpg) |

### 06 Mesh Cleanup

Node: `/obj/Alien_spaceship/convertvdb1`

This is where the fused VDB becomes polygon geometry again. The images should be compared with stage 05: the purpose is to move from "volume field" back to a mesh that can be smoothed, remeshed, grouped, UVed, and shaded.

This stage is a warning for our own work: volume fusion alone is not final geometry. It needs conversion and cleanup nodes after it.

| Iso | Top | Right |
| --- | --- | --- |
| ![mesh cleanup iso](assets/alien_spaceship_build/camera_views/06_mesh_cleanup_iso.jpg) | ![mesh cleanup top](assets/alien_spaceship_build/camera_views/06_mesh_cleanup_top.jpg) | ![mesh cleanup right](assets/alien_spaceship_build/camera_views/06_mesh_cleanup_right.jpg) |

### 07 Retopo UV AO

Node: `/obj/Alien_spaceship/physical_ambient_occlusion2`

This stage sits after `exoside_quadremesher1`, `attribdelete1`, `smooth4`, grouped UV preparation, `uvflatten1`, `uvlayout2`, and `measure_curvature1`. The image represents a model that is no longer just shape; it is being prepared for material and texture work.

For production assets, this is the difference between a viewport prototype and a usable model. The graph keeps material/UV/AO preparation in the same visible chain.

| Iso | Top | Right |
| --- | --- | --- |
| ![retopo uv ao iso](assets/alien_spaceship_build/camera_views/07_retopo_uv_ao_iso.jpg) | ![retopo uv ao top](assets/alien_spaceship_build/camera_views/07_retopo_uv_ao_top.jpg) | ![retopo uv ao right](assets/alien_spaceship_build/camera_views/07_retopo_uv_ao_right.jpg) |

### 08 Final Merge

Node: `/obj/Alien_spaceship/merge8`

This is the final display/render node. It combines the AO-prepared main body with another split branch. The image should match the final asset view because this is the authored output.

The main lesson is organizational: the model has one clear final node. A downstream user does not need to guess which of 128 nodes is the real result.

| Iso | Top | Right |
| --- | --- | --- |
| ![final merge iso](assets/alien_spaceship_build/camera_views/08_final_merge8_iso.jpg) | ![final merge top](assets/alien_spaceship_build/camera_views/08_final_merge8_top.jpg) | ![final merge right](assets/alien_spaceship_build/camera_views/08_final_merge8_right.jpg) |

## What We Should Copy For Future Assets

For the crown or snowman assets, the better SOP standard should be:

```text
SOURCE
-> SHAPE
-> GROUP / NAME
-> REPEAT / MIRROR / COPY
-> CONNECT / FUSE / BOOLEAN / VDB if needed
-> BEVEL / SMOOTH / REMESH
-> UV / MATERIAL GROUPS
-> OUT
```

Practical rules:

- One major object should have one main final output node.
- Every visible part should be reachable through a node chain.
- Repeated details should come from points, curves, or copy nodes.
- Overlapping parts are not enough; important surfaces need real thickness and real connection.
- Use groups/names before merge points so downstream edits remain controlled.
- Put cleanup and UV nodes near the end.
- Keep node layout readable: source nodes high, final output low, side branches spaced by function.

## Current Important Difference From Our Earlier Crown Attempt

The previous crown attempts had too many independent objects and disconnected decorative pieces. This spaceship network shows the better pattern:

```text
many controlled branches
-> deliberate merge points
-> real fusion/cleanup stage
-> one final output
```

For a commercial-looking crown, we should rebuild from a planned SOP chain instead of placing pieces independently:

```text
ring profile curve
-> revolve/sweep into thick band
-> top silhouette curve
-> extrude/thicken crown wall
-> bevels
-> radial point layout
-> copy spikes/gems/pearls to points
-> trim curves swept into raised gold lines
-> final merge
-> bevel/fuse/normal/uv/material groups
-> OUT_CROWN
```

## Raw Read-Only Dump

The structured node dump used for this study is saved here:

```text
agent-knowledge/cases/user/alien-spaceship-sop-build/assets/alien_spaceship_build/network.json
agent-knowledge/cases/user/alien-spaceship-sop-build/assets/alien_spaceship_build/camera_views/manifest.json
```
