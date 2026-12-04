---
name: marso-blender-to-unreal
description: "Use when taking one Blender model with PBR materials into an Unreal project as a Static Mesh, sending it again after a change in Blender, or checking how it arrived."
license: Apache-2.0
---

# Take one Blender asset to Unreal

## Overview

This skill takes one finished Blender model with PBR image maps into the open Unreal project as one Static Mesh with its materials, then checks it there. It has two routes:

- the **plain route** needs only Blender and Unreal with its Python Editor Script Plugin, and works for any model;
- the **Marso library route** imports a Marso asset through the Marso Unreal plugin (closed beta, by invitation), with Marso's own materials, scale and physics.

It keeps what is there. The Blender scene is left as it was: the export works on a temporary copy. Nothing stays in the level except what the user asked for. A material instance that already exists in Unreal is kept, because the user may have tuned it, and so is a material the user put on a slot. A file the export did not write, and a mesh the import did not make, are never replaced without the user's yes.

It makes nothing new: no modelling, texturing or generation. It never installs the Marso Unreal plugin or says where to get it; with no plugin answering, it takes the plain route. Placing many assets, set pieces and levels belong to the other Unreal skills, when installed; without them, this skill still delivers the one asset.

Read [catches](references/catches.md) before the first export of a session. Each line is a fault that goes wrong without an error.

## Quick reference

| Request | Do this | Read first |
| --- | --- | --- |
| Send this model to Unreal | [Prepare in Blender](#prepare-in-blender), then [Choose the route](#choose-the-route) | [catches](references/catches.md) |
| Send it again after a fix | The same route, the same mesh and file names, then [Check](#check) | [catches](references/catches.md), *Sending again* |
| Did it arrive right? | [Check](#check) | nothing |
| Replace the materials it got earlier | [Plain route](#plain-route) with `--rebuild-materials`, after the user agrees | nothing |

## Prepare in Blender

Run `scripts/export_asset.py` inside Blender through whatever tool runs Python inside Blender in this session: add this skill's `scripts` folder to `sys.path`, then `import export_asset`.

1. Run `export_asset.preflight("<object>")`. It reads only.
2. Fix every `errors` entry in Blender: a closed mesh that is inside out, no faces, no material, a slot in use with no material, no UV layer.
3. Check the normals by eye. Blender draws both sides of every face, so a flipped face looks fine there and is a hole in Unreal. Turn on Viewport Overlays > Face Orientation: red on an outside surface is flipped. Turn the overlay off again afterwards. `preflight` catches a whole closed mesh turned inside out, not single faces or open meshes. With no view of the viewport and nobody to look, report the normals as checked by `preflight` only.
4. Read every `warnings` entry against [catches](references/catches.md). Node tweaks between a map and the shader, box or object projection and glass do not reach Unreal: bake the look into maps, or accept the loss.
5. Each accepted loss needs the user's yes. With nobody to answer, fix what a bake or a UV layer fixes, continue, and name each remaining loss in the report.

Done when `preflight` reports no errors, Face Orientation shows no red on outside surfaces or that check is reported as not made, and each warning is fixed or recorded as accepted.

## Choose the route

| Situation | Route |
| --- | --- |
| No Marso Unreal plugin answers, or the model is not a Marso asset | [Plain route](#plain-route) |
| A Marso asset unchanged since its last Marso job, and the Marso Unreal plugin answers | [Marso library route](#marso-library-route) |
| A Marso asset changed in Blender since that job (repaired, scaled, origin moved), its maps unchanged | [Plain route](#plain-route) for the mesh, Marso materials as its step 5 says |
| The asset must keep its Blender origin exactly (it joins others by its pivot, or a level is laid out from Blender) | [Plain route](#plain-route): the library import may recentre a pivot that sits far off the mesh |

## Plain route

1. **Agree the names.** The destination content folder, the mesh name and the file name come from the user or from how the project already names things. `/Game/Props/Lantern` and `SM_Lantern` below are examples. With nobody to answer and nothing to follow, use `/Game/Imported/<Name>` and record it as inferred. The import's own names are fixed: `MI_<mesh>_<material>` for instances and the export's file names for maps.
2. **Export.** In Blender: `export_asset.export("<object>", r"<folder>/<Mesh>.fbx")`. It writes the FBX, a `<Mesh>.json` manifest and a `<Mesh>_textures` folder. Its result names the UV layer exported first, the slots, the dimensions and what did not travel (`unsupported`). The asset keeps the object's origin and own axes, not its place or turn in the scene. A file at that path from anything else stops the export: choose another path, or pass `overwrite=True` only when the user agrees.
3. **Run `scripts/import_unreal.py` in the Unreal editor.** Use a tool that runs Unreal Python: the Marso Unreal plugin's `unreal_python` tool or `execute_python` command, another Unreal Python tool, or Python remote execution. From such a tool:
   `import runpy; run = runpy.run_path(r"<skill>/scripts/import_unreal.py")["run"]`
   `run(r"<folder>/<Mesh>.json", "/Game/Props/Lantern")`
   Without one, ask the user to type this into the editor's console (Cmd) and paste back the JSON line it prints:
   `py "<skill>/scripts/import_unreal.py" "<folder>/<Mesh>.json" /Game/Props/Lantern`
   With nobody to answer, stop here and report the export and that command.
4. **Read its JSON.** It gives `engine`, `importer`, the mesh path, `reimport`, `bounds_m` beside `blender_dimensions_m`, `size_matches`, triangles, `nanite_enabled`, `collision_shapes`, each slot with its instance and `state` (`built` or `kept`), `skipped`, `notes` and `save_failed`. A `kept` instance was already there and was not changed; its maps are still imported again. A slot with `on_mesh` kept another material the user or Marso had put on it. The import stops if a mesh of that name is already at the destination and did not come from this script: ask, then choose another name or pass `--replace-mesh`. With nobody to answer, use another name and record it.
5. **Marso materials instead** (Marso Unreal plugin only): for a Marso asset, put Marso's own instance on each slot with `library_material {asset_id, asset_path, slot}`, one call for each slot with that material's PBR asset ID.

Options, each only when the user or the project asks for it:

| Option | Effect |
| --- | --- |
| `--nanite` (`nanite=True`) | Builds Nanite and reads it back as `nanite_enabled`. Off by default; never on a translucent asset. A mesh that already has Nanite keeps it. |
| `--rebuild-materials` | Rebuilds instances that exist. Needs the user's yes; with nobody to answer, keep them. |
| `--replace-mesh` | Replaces a mesh of that name that this script did not import. Needs the user's yes. |
| `--material-folder`, `--texture-folder` | Where instances and maps go. Default: `Materials` and `Textures` in the destination's parent folder, or in the destination itself when it sits directly under `/Game`. |
| `--parent <material path>` | Uses the project's own parent material, which must have the parameter names in the script's header. |

Done when the mesh exists, every slot has an instance, `size_matches` is true, and nothing is in `skipped` or `save_failed` without a reason.

## Marso library route

Through the Marso Unreal plugin's MCP tools, call `marso_state` first. Find a command with `marso_search` and read its schema with `marso_describe`, then run it with `marso_run`. A command that returns `job_id` runs in the background: wait with `marso_wait`, at most 50 seconds a call, and never resubmit on a timeout.

1. If `editor.pie_running` is true, ask the user to stop Play In Editor first. With nobody to answer, stop and report it.
2. `mint_status {asset_ids}` with the asset's PBR asset ID. An asset not yet minted imports without real-world scale or its authored physics: check every minute, for up to ten minutes, then import it and report it as not minted.
3. `import_assets {asset_ids, spawn: false, keep_parts: false}`. If the asset is not in the open project: `sync_projects`, `open_project {project_id}`, then import again.
4. Read the result: the mesh path; `added_as_look` with `look` when it is a Retexture of a mesh already here; `minted`. Once an import made before minting is minted, rebuild it in place with `reimport: true`.

Done when the asset has a content path and its mint state is reported.

## Check

With the Marso Unreal plugin, use its commands; without it, use Unreal Python or ask the user to look.

1. **Size.** The bounds in Unreal match the Blender dimensions within 1 %: `size_matches` from the import, or `model_info {asset_path}`. A factor of 100 is the FBX unit scale.
2. **Lint** (Marso assets, Marso Unreal plugin only): `validate_marso_assets {asset_path}` has no errors.
3. **Look.** Place one probe actor away from the user's work and frame it. Take one frame lit and one in the base colour view (`set_view_mode {mode}` with `base_color`, then `viewport_screenshot`; or Buffer Visualization > Base Color in the viewport). Look for holes (flipped faces), missing or misplaced maps, dark triangular patches (normal map green channel), a mirrored front, a wrong size beside a known object.
4. **Again after compiling.** Right after a texture import the editor can draw placeholders. Before blaming the asset, take the frame again a minute later and from a second position.
5. **Clean up and save.** Set the view mode back to `lit`. Delete the probe unless the user asked for the asset to be placed. A name in `save_failed` usually means a second editor holds the asset: report it.

With no way to take a frame and nobody to look, report the look as not checked.

Done when the size matches, both frames have been opened or the look is reported as not checked, and every asset is saved or its failure reported.

## Report

Report:

- the route and why, the mesh path, and each inferred name;
- each slot with its instance, and whether it was built or kept;
- the bounds beside Blender's, triangles, Nanite and collision shapes;
- the importer and the engine version;
- everything in `unsupported`, `skipped` and `notes`, and whether everything saved;
- for a Marso asset, its asset ID and mint state;
- what was not checked: how well the collision fits, the user's lighting, LODs.

Done when the final message holds each item above.

## Worked example: a repaired lantern

1. A lantern has a metal and a glass slot. Its hook was rebuilt in Blender and its origin moved to the top of the hook. The user's props live under `/Game/Props`, named `SM_<Name>`.
2. `preflight` reports no errors and one warning: the glass is transmissive. The user accepts an opaque stand-in for now. Face Orientation shows no red.
3. The mesh changed, so the plain route. `export` writes `SM_Lantern.fbx`, `SM_Lantern.json` and five maps; `unsupported` names the glass.
4. `import_unreal.py` imports the mesh to `/Game/Props/Lantern` and builds `MI_Lantern_metal` and `MI_Lantern_glass`. `importer` is `legacy`, `bounds_m` is 0.21 × 0.21 × 0.48, `size_matches` is true and `collision_shapes` is 1. Nanite stays off: nobody asked for it.
5. The base colour frame shows both maps. The first lit frame shows grey placeholders; a minute later it shows a closed lantern hanging from its pivot. The probe is deleted.
6. The report names the opaque glass as not carried over, the two built instances, and the collision fit and LODs as not checked.

## Common mistakes

- Trusting Blender's view for normals: it draws back faces, Unreal does not. Check Face Orientation before export.
- Exporting by hand with the active UV layer or FBX unit scale: use `export`, which puts the right layer first at scale 1.
- Importing normal maps as they are: Blender's are OpenGL, so their green channel is flipped in Unreal.
- Renaming the mesh or file between sends: Unreal makes a second asset beside the one the actors use.
- Rebuilding a material instance the user tuned: keep it unless the user agrees.
- Turning Nanite on, or choosing folders and mesh names, because another project does: follow this project and the user.
- Judging a frame taken right after an import: shaders may still be compiling.
- Stopping because no Marso Unreal plugin answers: the plain route needs none.
