---
name: marso-library
description: "Find, reuse and import existing Marso library assets by name, image or asset id. Use before unnecessary generation, or to source meshes for scene instances and new texture variants."
license: Apache-2.0
---

# Reuse assets from Marso

Reuse is a first-class creation route. Preserve a user-selected asset and its identifiers; generation is a fallback only when it fits the request.

1. Discover the add-on's search and import schemas. Read [search and selection](references/search.md) when searching. A cached name search is not proof that the whole library has no match.
2. If the user supplies an exact asset id or has already chosen a candidate, resolve and inspect that asset directly. Do not search for substitutes or ask them to choose it again.
3. Otherwise search with both a short description and a tight unmarked picture of the object. Crop the picture from the user's photographs or reference images when they show the object. Search by description alone only when no picture of the object exists, and say so in the report.
   Keep only 3D assets with PBR: results that carry both a `mesh_asset_id` and a `pbr_asset_id`. Leave out material swatches, raw meshes and every other kind of media unless the user asked for that kind by name.
   Show each plausible candidate with its thumbnail (the result's `thumbnail_path`), its name and its material differences. Respect an already delegated reuse decision; record your selection as an agent decision. A similarity score alone is not user approval.
   For scene reuse, inspect silhouette, proportions, required parts, dimensions and intended viewing distance as well as appearance. Classify a candidate as suitable unchanged, suitable geometry needing a new finish, or unsuitable; Retexture cannot repair a shape mismatch. Verify a real `pbr_asset_id`, completed mint state and a usable USD package before treating it as scene-ready. Raw meshes, image-only/material-only results, pending/failed minting and unknown status do not qualify. In Blender use `mint_status`, then `import_scene_asset` with `require_minted: true` when supported; do not bypass the gate through a generic import command. Read live schemas rather than inventing a minted-only search filter.
4. Import through the verified command, preserving returned asset/source ids and scale. Check geometry, material dependencies and suitability for the requested use. Verify the asset anchor, dimensions and relative part positions/rotations before placement or instancing. An origin at zero does not prove centred geometry. Correct placement through one asset transform; never centre each part independently or normalise away intentional scale. If import changed internal relationships, inspect the source file/route rather than hiding the defect with placement adjustments.
5. For repeated objects, share mesh data or use collection instances where supported; keep independent entity transforms. For style variants, preserve the original and isolate material bindings by style before Retexture. Create each required style once, then reuse it. Never restyle all linked copies accidentally.

For placement driven by a photographed scene graph, use `marso-blender-place-scene` when installed. A single asset in an existing scene can be placed through verified Blender controls without creating a graph. For new looks use `marso-blender-texture`. These companions are optional until the task requires them. Do not read assumed sibling paths.

Deliver the actual reused asset ids, instance/style mapping and saved file. If a requested source is unavailable, report that gap instead of generating an unrequested replacement.
