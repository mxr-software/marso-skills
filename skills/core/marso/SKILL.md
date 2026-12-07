---
name: marso
description: "Coordinate Marso image, asset and scene workflows: edit, reuse, generate, model, texture and place. Start here for broad or multi-stage requests; preserve explicit modelling/generation intent."
license: Apache-2.0
---

# Work with Marso

Translate the requested outcome into the appropriate workflow. Marso runs inside an application. In Blender, every Marso operation runs through the Marso add-on, reached through the Blender MCP tools. In Unreal Engine, it runs through the Marso Unreal plugin's own MCP server; `marso-unreal-setup` installs that plugin from its release page. Inspect the connected application's capabilities first. If Blender or the add-on is missing, say that both are required and use `marso-blender-setup` when installed; for Unreal, use `marso-unreal-setup` when installed, and never fetch the Marso Unreal plugin any other way. If an operation is missing, report the specific gap and continue supported work.

With both applications connected, act in the one the request or the open plan names. With neither named, ask once which; with nobody to answer, stop and report that the application was not named. Assets are made in Blender (generation, modelling, Retexture); the Unreal skills find, import, place and arrange them in a level.

For a multi-stage task, name the workflow for each stage before executing it and load the applicable installed skill. This includes assets being built for a film, tutorial, demonstration or render. A custom builder or presentation recipe can create geometry or shots, but does not replace the Marso texture workflow's input validation, operation selection and result checks. Do not assume an installed skill was followed: retain the actual handoff and check results with the project.

## Choose from intent

An explicit request to generate or model takes precedence over the defaults below. When "make an asset" is ambiguous, infer from the required result; ask only when the choice materially affects the deliverable and the brief does not resolve it.

| Desired result | Route |
| --- | --- |
| A finished result end to end in Blender, or a workflow named by the user: a textured asset from a brief or image, a textured modular kit, a set piece built from many repeated parts, or a realistic look for an asset already in the scene | The matching workflow when installed: `marso-make-asset`, `marso-make-kit`, `marso-make-set-piece` or `marso-make-realistic`. Each orders the skills below and sets the stops. A request for one stage still goes to that stage's skill. |
| Generate or edit an image, or author realistic appearance references and style images | `marso-image` when installed. Image work does not automatically authorize mesh generation or Retexture. |
| Generate an asset from an image or description; organic or complex forms where approximate reconstruction is acceptable | `marso-generate` when installed: live model selection, reusable user preferences, and several meshes as one batch. |
| Model editable structured geometry; controlled topology, animation preparation, articulation or precise modular interfaces | Agent modelling through the target application's control tools. In Blender, use `marso-blender-asset` or `marso-blender-kit` when installed, then `marso-blender-uv` for the shared UV atlas. Pass on any path signals: named poly path, triangle budget, platform, use or closest view. |
| Find reference images for a realistic model, or check a model's proportions and shape against a reference | `marso-blender-reference` when installed; without it, the modelling skill's own reference step. |
| Unwrap, repair or check UVs (seams, stretch, texel density, one atlas for each texture target), or prepare a modelled asset's UVs for texturing | `marso-blender-uv` when installed; without it, the texture skill's automatic assembly preparation. |
| Change an existing asset's appearance, add a texture or restyle | Retexture the existing geometry straight into PBR, then final material review. A large or busy single object (a wagon, a vehicle) is split into texture targets first, by the texture skill; it is not a set piece. In Blender, use `marso-blender-texture` when installed; use `marso-image` for a requested image-reference authoring stage. |
| Create a reusable 2D PBR material from a flat image, make a swatch tileable or add height | Use the image-material route in `marso-blender-texture`; choose tiling and displacement for the intended surface. |
| Keep its current appearance and add PBR | In Blender, use `marso-blender-texture` and its PBR-only route, including input validation; do not silently restyle or regenerate the shape. |
| Populate a scene with differently labelled/finished cans, boxes or other repeated shapes | Group by actual geometry; one master per shape family, multiple appearances, then instances. Use the texture skill's appearance-families route. Different weapon/shield silhouettes remain distinct geometry; identical chairs need ordinary instances. |
| Make N styles of the same asset | One preserved source, independent Restyle branches for each look; use the texture skill's variants workflow. |
| Animate or control a change from clean to dirty, rusty, wet or scorched | Source-based PBR states, then the Blender texture skill's appearance-state workflow for a slider/mask. Geometry damage and physical simulation are separate tasks. |
| Plan one object made of many repeated parts (a market stall, a stocked bookcase, a shop display): what to model, instance or generate, the variants, and where each instance sits | `marso-set-piece` when installed; in Blender, `marso-blender-set-piece` then readies the masters and places the instances. A kit is for parts that fit together in many arrangements; a scene is a whole room. |
| Build components that fit together or decompose a reference into reusable parts | Kit design with explicit dimensions and interfaces; `marso-blender-kit` in Blender. |
| Arrange an existing kit | Composition with the kit's real connectors and material assignments; `marso-blender-compose` in Blender. |
| Break photographs of a room or environment into its objects, or get a scene graph from images | Scene decomposition; `marso-scene-decompose` when installed. Do not send a whole-room image straight to 3D generation. |
| Decide how many assets a scene needs, what to generate or model, or write each object's reference brief from a scene graph | Asset planning from the graph; `marso-scene-graph` when installed, then the routes above for each asset. |
| Build a scene from a prompt, reconstruct photographs, or complete a Blender scene | Use `marso-scene` when installed; see [complete scene workflow](references/scene-workflow.md). Coordinate decomposition, planning, reuse/generation/modelling, placement and finish; do not stop at the graph. |
| Generate an already reviewed scene asset plan | `marso-blender-scene-assets`; preserve non-generation routes for their own handoffs. |
| Block out a room, graybox or establish its shell/camera fit | `marso-blender-blockout`; stop at proxies when that is the requested deliverable. |
| Compose a shot, make a camera move or handheld walkthrough | `marso-blender-camera`, then requested rendering. Preserve the existing scene. |
| Light an existing scene realistically, composite, reduce render time/memory, or render a Blender scene | `marso-blender-render` when installed. |
| Make a build film, asset breakdown, tutorial or showcase that needs new textured Blender assets | Model (`marso-blender-asset`/`marso-blender-kit`), unwrap (`marso-blender-uv`), finish (`marso-blender-texture`), then render. Reuse accepted assets when no new asset work was requested. |
| Use something already in the library, or check for one before generating | `marso-library` when installed: resolve a selected asset directly, or search by description/image. Do not generate a replacement for an asset the user chose to reuse. |
| Set up Unreal Engine for Marso, including installing, updating, connecting to or checking the Marso Unreal plugin | `marso-unreal-setup` when installed. Without it, name the skill and the release page `https://marso.app/plugins/unreal`, and stop the Unreal step. |
| Open, save or inspect an Unreal level; move, group, hide or delete its actors | `marso-unreal-level` when installed. Without it, name the skill and stop the Unreal step. |
| Find, import or place library assets in an Unreal level, or switch an Unreal mesh's looks | `marso-unreal-library` when installed. Without it, name the skill and stop the Unreal step. A part the library lacks is made in Blender first. |
| Take one Blender model with its PBR materials into an Unreal project, send it again after a change, or check how it arrived | `marso-blender-to-unreal` when installed; its plain route needs no Marso Unreal plugin. Without it, name the skill and stop that step. |
| Place a planned set piece in an Unreal level, or move one already placed | `marso-unreal-set-piece` when installed, from the placement list `marso-set-piece` wrote. Without it, name the skill and stop the Unreal step. |
| A finished Unreal result end to end, or an Unreal workflow named by the user: a set piece made in Blender and staged in a level, or a level dressed from the library and shot | `marso-stage-set-piece` or `marso-dress-level` when installed. Without them, name the workflow and stop. A request for one stage still goes to that stage's skill. |
| Greybox an Unreal level, swap its blockouts for library assets, or suggest library assets that suit it | `marso-unreal-blockout` when installed. Without it, name the skill and stop the Unreal step. |
| Light an Unreal level, set up shots or render stills of it | `marso-unreal-stage` when installed; stills only. Without it, name the skill and stop the Unreal step. |

Organic/complex forms favour generation as a starting point; structured, articulated or modular objects favour agent modelling. These are workflow defaults, not quality guarantees. Generated meshes can need retopology, part separation and scale correction; agent-built meshes still need topology and fit checks. A hybrid can generate decoration while modelling functional joints and mating surfaces. Preserve explicit user intent and explain a material tradeoff before substituting routes.

For an unspecified creation route, compare achievable visual quality and effort against the actual constraints, not just whether the object is manufactured. Static hand tools with shaped grips, forged heads or complex small fittings can favour library reuse or generation over basic scripted modelling. Exact mating surfaces, working articulation and controlled topology still favour modelling or a deliberate hybrid. Inspect an accepted master before reuse; independent colour, material and wear variations can then use Retexture followed by PBR from that preserved source. Different silhouettes require different masters, not texture prompts.

## Discover the connection

Inspect the tools actually available: Blender control and the Marso add-on's commands inside it, or the Marso Unreal plugin's MCP tools. An installed skill supplies instructions, not a connection. For missing Blender setup, use `marso-blender-setup` when installed. Companion skills are separately installable; do not read assumed sibling paths. If a required specialist is absent, identify it or continue only through verified tools and their documented capabilities.

Read runtime schemas and capabilities before using generation parameters. Use the installed tool prefix rather than inventing one. Do not change accounts, stored defaults or project destinations merely to establish a preferred route. Keep setup and capability discovery non-generating.

Modelled assets take a low-, medium- or high-poly path: a polygon budget plus a modelling style. Resolve it from the user's specification (named path, budget, platform such as mobile game or VR, or use such as film close-up), then the existing scene's asset density and camera distance, then the coordinating workflow's per-master decision, defaulting to medium-poly. `marso-blender-asset` owns the detailed rule. A supplied object photo sets the design, not the path.

For recurring generation, establish the user's preferred model/options once and reuse supported choices. Record explicit preferences through supported host memory or a local project record; never claim memory that is not available. Set scene-level geometry/texture targets for multi-object work, rather than repeatedly asking each prop's polygon count. Read live capabilities before every new run.

## Preserve reusable intent

For a set, keep the same appearance-brief identity and approved reference across tasks, with each component's material roles and grain direction. The Blender texture skill maintains that brief with the asset or kit. An appearance reference guides similarity; it does not lock pixels across module boundaries.

Distinguish shape variants from style variants. Style variants branch from the unchanged original mesh, UVs and source appearance, not from the previous Restyle result. A request to refine a specific returned version may deliberately use that version as the new source; record that choice. Keep a clear source-to-result mapping and descriptive style labels. Keep managed material names stable during jobs and on legacy name-based prepared state; rename after application only with verified identity-based tracking or a supported rename operation.

Explicit cumulative appearance states are a separate route: state 1 may feed state 2, then state 3, with PBR for every state. Preserve the original and intermediate results, record the selected lineage, and use the texture skill's state workflow to verify correspondence and controls. Independent finishes still default to sibling branches.

For agent-modelled assets that will be textured, show neutral-clay previews and wait for the user's approval of the current geometry before Marso Retexture or PBR. Honour an explicit review waiver or existing approval of unchanged geometry. A finished-asset request alone does not waive model review; directly retexturing an existing unchanged asset needs no extra model-approval step.

## Complete the chosen workflow

Follow job IDs to completion, inspect results and preserve originals. A timeout is not permission to resubmit. Deliver the saved asset or project, the chosen route, source and output identifiers where available, and the checks actually performed. State untested visual or application behaviour. A generated PBR result is not by itself proof of animation readiness, modular fit or validated simulation physics.
