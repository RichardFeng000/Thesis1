# Houdini Node Catalog Summary

Total node documentation files: 4720

## Counts by Context

| Context | Count | What it is for |
|---|---:|---|
| vop | 1198 | Visual programming/operator networks for shaders, VEX-like logic, materials, fields. |
| sop | 1144 | Geometry modeling, attributes, simulation prep, procedural geometry. |
| dop | 590 | Dynamics simulation nodes: rigid bodies, fluids, pyro, particles, solvers. |
| apex | 533 | APEX rigging/animation graph nodes and low-level graph operations. |
| cop | 248 | Copernicus/image processing nodes. |
| lop | 178 | Solaris/USD scene graph, layout, lighting, materials, rendering. |
| shop | 162 | Shader/material operator nodes. |
| cop2 | 150 | Legacy compositing/image processing nodes. |
| top | 149 | PDG/TOP task graph automation and batch processing. |
| chop | 137 | Channel/audio/motion signal processing. |
| obj | 98 | Object-level containers, cameras, lights, geometry objects. |
| out | 55 | Render/output driver nodes. |
| obj_state | 26 | Viewport state/tools for object-level interaction. |
| vex | 20 | VEX-related node docs. |
| manager | 13 | Network manager/root context docs. |
| sop_state | 12 | Viewport state/tools for SOP-level interaction. |
| generic_state | 4 | Generic viewport interaction states. |
| dop_state | 1 | Dynamics viewport states. |
|  | 1 | Other Houdini node/state documentation. |
| pop_state | 1 | Particle viewport states. |

## Examples

### sop

- `musclerigstrokebuilder` (Object_musclerig@musclerigstrokebuilder): The object-level Muscle tools are now deprecated. See the new SOP-based [Muscles & Tissue|/muscles/index] system.
- `musclestrokebuilder` (Muscle Stroke Builder): Assists the creation of a Muscle or Muscle Rig by allowing you to draw a stroke on a projection surface.
- `_executionprovider_common` (_executionprovider_common): Execution Provider:
- `_fracture_common` (_fracture_common): Fracture Direction:
- `_heightfield_common` (_heightfield_common): Height Layer:
- `_kinefx_common` (_kinefx_common): rFoot and lFoot joints selected, Mode = Evaluate Pose, Color = White to Red
- `_layoutbrush` (_layoutbrush): This node is designed to customize the behavior of the [Layout LOP|Node:lop/layout]. See the [help for Layout|Node:lop/layout] for more information.
- `_mkl_note` (_mkl_note): NOTE:
- `_ml_attributeserialization_common` (_ml_attributeserialization_common): Attribute Type:
- `_ml_example_batch` (_ml_example_batch): Batch:
- `_ml_generate_common` (_ml_generate_common): Random Seed:
- `_ml_poseserialization_common` (_ml_poseserialization_common): Joint Group:

### obj

- `agentcam` (Agent Cam): Create and attach camera to a crowd agent.
- `alembicarchive` (Alembic Archive): Loads the objects from an Alembic scene archive (`.abc`) file into the object level.
- `alembicxform` (Alembic Xform): Loads only the transform from an object or objects in an Alembic scene archive (`.abc`).
- `ambient` (Ambient Light): Adds a constant level of light to every surface in the scene (or in the light's mask), coming from no specific direction.
- `autobonechaininterface` (Auto Bone Chain Interface): The Auto Bone Chain Interface is created by the IK from Objects and IK from Bones tools on the Rigging shelf.
- `autorigs` (Autorigs Digital Asset (Deprecated)): (Deprecated) The Autorigs Digital Asset is created by the Autorigs Python Panel. It is not intended to be used on it's own.
- `module_arm` (Autorigs - Arm Module): (Deprecated) The Autorigs - Arm Module Asset is created by the Autorigs Python Panel. It is not intended to be used on it's own.
- `module_foot` (Autorigs - Foot Module): (Deprecated) The Autorigs - Foot Module Asset is created by the Autorigs Python Panel. It is not intended to be used on it's own.
- `module_hand` (Autorigs - Hand Module): (Deprecated) The Autorigs - Hand Module Asset is created by the Autorigs Python Panel. It is not intended to be used on it's own.
- `module_head` (Autorigs - HEAD Module): (Deprecated) The Autorigs - HEAD Module Asset is created by the Autorigs Python Panel. It is not intended to be used on it's own.
- `module_leg` (Autorigs - Leg Module): (Deprecated) The Autorigs - Leg Module Asset is created by the Autorigs Python Panel. It is not intended to be used on it's own.
- `module_master` (Autorigs - Master Module): (Deprecated) The Autorigs - Master Module Asset is created by the Autorigs Python Panel. It is not intended to be used on it's own.

### lop

- `_asset_info` (_asset_info): Asset Info Count:
- `_component` (_component): *This node is part of the network created by the [Component Builder tool|/solaris/component_builder]*. The component builder network gives you a framework in LOPs to create a Component model (usually a prop, such as a chair or tree) and export it to USD for re-use.
- `_constraints` (= Solaris constraints): Source:
- `_custom_data` (_custom_data): Custom Data Count:
- `_instances` (_instances): Instances:
- `_lensdistortion` (_lensdistortion): Use the parameters of this section to add radial and tangential distortion to the layer. Radial distortion (__k#__ parameters) turns straight lines into circular arcs, while tangential distortion (__p#__ parameters) moves pixels as if they're tilting along an axis to create linear displacement. For example, use this node to create a wide zoom effect or mirror effect where the image bulges outwards.
- `_primpattern` (_primpattern): Primitives:
- `_render_prims` (_render_prims): Radius:
- `_sampling` (_sampling): Sampling Behavior:
- `_simple_prims` (= Creating vs. editing prims): Action:
- `_skyatmosphere` (_skyatmosphere): ~~~ Rayleigh ~~~
- `_snippet_token` (_snippet_token): * In VEX snippets, you can use `@` variable names containing colons (`:`). This makes it easier to automatically bind certain USD attribute names (for example `i@primvars:foo`). (These names are not normally legal in names in VEX source code. The node automatically encodes these kinds of names when used in a snippet.)

### dop

- `_parameter_locals` (_parameter_locals): ﻿#type: include
- `activevalue` (Active Value): Marks a simulation object as active or passive.
- `affector` (Affector): Creates affector relationships between groups of objects.
- `agentarcingcliplayer` (Agent Arcing Clip Layer): Blends between a set of animation clips based on the agent's turn rate.
- `agentcliplayer` (Agent Clip Layer): Layers additional animation clips onto an agent.
- `agentlookat` (Agent Look At): Chooses an object/position for the head of an agent to look at.
- `agentlookat` (Agent Look At): Chooses an object/position for the head of an agent to look at.
- `agentlookat` (Agent Look At): Defines a target that an agent can turn its head to look at.
- `agentlookatapply` (Agent Look At Apply): Moves the head of an agent to look at a target.
- `agentlookatapply` (Agent Look At Apply): Moves the head of an agent to look at a target.
- `agentlookatapply` (Agent Look At Apply): Adjusts the agent's skeleton to look at a target.
- `agentterrainadaptation` (Agent Terrain Adaptation): Adapts the legs of a biped agent to conform to terrain.

### top

- `_oidn_common` (_oidn_common): Training Dataset:
- `_python_venv_common` (_python_venv_common): Environment Path:
- `_scheduler_common` (= Network Requirements): Working Directory:
- `_scheduler_task_env_common` (_scheduler_task_env_common): Environment Variables:
- `attributearray` (Attribute Array): Creates and modifies array attributes on work items.
- `attributeclassify` (Attribute Classify): Creates a new attribute to classify work items by their unique attribute values
- `attributecopy` (Attribute Copy): Copies attributes from work items in one branch onto work items in another branch.
- `attributecreate` (Attribute Create): Creates or sets an attribute on all incoming work items.
- `attributedelete` (Attribute Delete): Removes attributes from work items.
- `attributedictionary` (Attribute Dictionary): Modifies dictionary attributes by adding key/value pairs, removing keys, or merging existing dictionaries
- `attributefromfile` (Attribute from File): Parses attribute values from a file into work items.
- `attributefromparameters` (Attribute from Parameters): Creates a dictionary attribute filled with parameters from a target node

### vop

- `CVEX_shader` (CVEX Shader): Container for a CVEX shader implementation.
- `DelayedReadArchive` (Delayed Read Archive): This procedural will load a RIB file at render time.
- `_kinefx_common` (_kinefx_common): World Transform:
- `_materialx` (MaterialX): MaterialX VOP nodes let you build MaterialX shaders for use with the Karma renderer.
- `aaflownoise` (Anti-Aliased Flow Noise): Generates anti-aliased (fractional brownian motion) noise by using the derivative information of the incoming position to compute band-limited noise.
- `aanoise` (Anti-Aliased Noise): Generates anti-aliased noise by using the derivative information of the incoming position to compute band-limited noise.
- `aarampparm` (Anti-Aliased Ramp Parameter): This node may be used to create a ramp interface on a material, similar to
- `abs` (Absolute): Computes the absolute value of the argument.
- `add` (Add): Outputs the sum of its inputs.
- `addattrib::2.0` (Add Attribute): Adds a new attribute.
- `addconst` (Add Constant): Adds the specified constant value to the incoming integer, float, vector or vector4 value.
- `addgroup` (Add Point to Group): Adds the point specified to the group given.

### chop

- `acoustic` (Acoustic): Design audio filters and sound materials for the spatial audio system.
- `agent` (Agent): Imports an animation clip from an agent primitive.
- `area` (Area): Calculates the area under a channel's graph, which is the same as calculating the integral of a channel, or integrating the channel.
- `attribute` (Attribute): Adds, removes or updates attributes of the input chop.
- `audioin` (Audio In): Receives audio input from the analog audio ports or the digital port.
- `band` (Band EQ): A 14-band equalizer which filters audio input channels in the same way that a conventional band equalizer uses a bank of sliders to filter fixed-frequency bands of sound.
- `beat` (Beat): Manually tap the beat of a piece of music, and automatically generate a repeating ramp or pulse that continues to keep time with the music after the taps stop.
- `blend` (Blend): Combines two or more chops in input 2, 3 and so on, by using a set of blending channels in input 1.
- `blendpose` (BlendPose): Performs multi-dimensional, example-based interpolation of channels.
- `channel` (Channel): Creates channels from the value of its parameters.
- `channelwrangle` (Channel Wrangle): Runs a VEX snippet to modify channel data.
- `common` (= Channel): Align:

### cop

- `_input_descriptions` (= Mask): mask:
- `_parameter_descriptions` (= Border): Border:
- `autostereogram` (Auto Stereogram): Generates an image with a 3D illusion.
- `average` (Combine Layers): Combines all input layers.
- `bakegeometrytextures` (Bake Geometry Textures): Generates textures by baking between a low-resolution and high-resolution mesh at interactive speeds.
- `bend` (Bend): Curves images using handles or a captured region.
- `blend` (Blend): Blends two layers together.
- `block_begin` (Block Begin): Start of a block, containing its inputs.
- `block_end` (Block End): End of a block, declaring its outputs.
- `blocktogeo` (Block to Geometry): Compiles a block and produces its geometry representation.
- `blur` (Blur): Applies a blur to a layer.
- `bokeh` (Bokeh): Creates a Bokeh effect by expanding each pixel by an aperture shape.

### apex

- `Abs<T>` (Abs<T>): Computes the absolute value.
- `Acos` (Acos): Computes the inverse cosine.
- `Add<T>` (Add<T>): Calculates the sum of the input values.
- `AlmostEquals<T>` (AlmostEquals<T>): Checks if two values are almost equal.
- `And` (And): Performs a logical AND operation.
- `Asin` (Asin): Computes the inverse sine.
- `Atan` (Atan): Computes the inverse tangent.
- `Atan2` (Atan2): Computes the inverse tangent of y/x.
- `Average<T>` (Average<T>): Computes the average of the input values.
- `BitwiseAnd` (BitwiseAnd): Performs a bitwise AND operation.
- `BitwiseNot` (BitwiseNot): Performs a bitwise inversion of each bit of an integer.
- `BitwiseOr` (BitwiseOr): Performs a bitwise OR operation.

