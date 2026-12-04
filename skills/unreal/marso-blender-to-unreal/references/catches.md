# Catches when taking Blender assets to Unreal

Each line is a fault that reaches an Unreal project without any error, with what prevents it. `export_asset.preflight` checks the ones marked **(checked)**; `export_asset.export` handles the ones marked **(handled)**; `import_unreal.py` handles the ones marked **(import)**; Marso's own import and `library_material` handle those marked **(Marso)**, when the Marso Unreal plugin is used.

Contents: [Geometry and scale](#geometry-and-scale) · [UVs](#uvs) · [Maps and materials](#maps-and-materials) · [Import, Nanite and collision](#import-nanite-and-collision) · [Marso assets](#marso-assets) · [Sending again](#sending-again) · [Editor and checking](#editor-and-checking)

## Geometry and scale

- **FBX unit scale makes the mesh 100 times too small.** The export applies unit scale with `FBX_SCALE_NONE` **(handled)**; the import compares the bounds with Blender's (`size_matches`) **(import)**.
- **Flipped normals look fine in Blender and show as holes in Unreal.** Blender draws both sides of every face, in the viewport and in renders. Unreal draws only the front, so a flipped face is a hole, or shows the far side of the object through it. Look before export with Viewport Overlays > **Face Orientation** (blue is the front, red the back) or with **Backface Culling** on. A closed mesh with a negative volume is inside out **(checked)**; open meshes and single flipped faces need that look. Fix with Mesh > Normals > Recalculate Outside on closed parts, or Flip on the faces. Only a masked surface, such as an alpha card or a leaf, is sent two-sided, and only when Blender's Backface Culling is off for its material **(handled)**.
- **An object whose selection is locked exports an empty file** with "export selected" **(checked, handled)**.
- **Object scale and modifiers left unapplied** arrive differently from what Blender shows. The export applies both on its copy **(handled)**. A negative scale mirrors the mesh and turns its faces inside out; the export turns them back **(checked, handled)**. A mirror that comes from a parent stops the export: apply the parent's scale first.
- **The object's place and turn in the scene are not exported.** The asset keeps the object's origin as its pivot and the object's own axes **(handled)**; `preflight` says when the object is turned.
- **The front.** By the usual convention a Blender asset's front faces -Y. Unreal's frame is Blender's with Y negated, and the FBX export and Marso's importers keep that relation. Fix a wrong facing by turning the actor, never by scaling -1.

## UVs

- **Unreal reads the first UV layer, not the active one.** Maps made on a second layer land scrambled. The export moves the layer the maps read to the front on its copy **(checked, handled)**. Never reorder layers on the live object.
- **Maps that read several UV layers:** Unreal gets only the first **(checked)**. Bake them onto one layer.
- **Box projection, Generated or Object coordinates have no Unreal equivalent.** Write the projection into a UV layer or bake it **(checked)**.
- **The maps fit the UVs they were made on.** If the UVs changed after the maps were made, the maps land wrong: make the maps again first.

## Maps and materials

- **Normal maps need their green channel flipped** (Blender and Marso write OpenGL, Unreal expects DirectX). Without it each UV island's bumps tilt a different way: dark triangular patches in the lit view while base colour looks fine **(import, Marso)**. `validate_marso_assets` warns about it on a Marso asset.
- **Data maps (roughness, metallic, specular, opacity) are linear.** Read as sRGB they shift every value. The export writes each as a raw greyscale map and the import reads it as linear **(handled, import, Marso)**.
- **Marso's ior map is a specular level, not an IOR.** It goes to Unreal's Specular unchanged **(handled, Marso)**. Never wire it to an IOR by hand.
- **Only image maps travel.** Hue/Saturation, Mix, Math, Color Ramp and similar nodes between a map and the shader are lost; the asset shows the untouched maps **(checked)**. Bake the result into maps, or for a Marso asset make a new PBR asset from the look.
- **A normal strength other than 1** is not carried over; the export lists it as `unsupported` **(handled)**.
- **An alpha read from the colour map's alpha channel can vanish** under texture compression, and the surface turns invisible. The export gives the alpha a greyscale map of its own **(checked, handled)**.
- **Object-linked material slots are not part of the mesh.** The export puts the object's materials on the mesh it sends, so every actor of that mesh takes them **(checked, handled)**.
- **Unreal's FBX importer ignores its own options under Interchange**, the default in recent versions. The import switches to the legacy importer for its one call and restores the setting **(import)**. On an engine without that switch the default importer may run: `size_matches` and the slot list show whether the options took.
- **Glass and translucent surfaces are made opaque** and listed as `unsupported` **(handled)**: build a translucent material by hand. Translucent materials stay one-sided, and their meshes stay off Nanite **(import)**.
- **A colour fixed by a tweak in Unreal hides a fault upstream.** Trace a wrong colour back to Blender first.
- **A map over 4096 px** is slow to import and may be more than the project wants: `preflight` warns (`max_texture` changes the size) **(checked)**. Resize it in Blender or accept it.
- **A parent material without the expected parameter names** leaves that map unset; the import lists each one under the slot's `unsupported` **(import)**.
- **Two assets with a material of the same name** would share one instance if instances were named by material alone. The import names each `MI_<mesh>_<material>` **(import)**.

## Import, Nanite and collision

- **A Nanite flag set as a property, with no rebuild, builds no Nanite data**, and tessellation or displacement then do nothing. The import turns Nanite on through the editor subsystem, which rebuilds the mesh, and reads the setting back as `nanite_enabled` **(import)**. Unreal's Python gives no Nanite triangle count; with the Marso Unreal plugin, `model_info` reports Nanite. Nanite is a project choice: the import leaves it off unless asked, and keeps it on a mesh that already has it.
- **Displacement shows only on Nanite meshes.** The plain route carries no height map.
- **Vertex colours** are dropped by Unreal's default FBX options, and a mesh without them reads white. The import keeps them when the mesh has them **(import)**.
- **Imported without collision**, line traces and placement checks find nothing on the mesh. The import has the importer generate collision, adds one convex shape if a new mesh got none, and reports `collision_shapes` **(import)**. Check the fit where collision matters.

## Marso assets

- **Import without placing** (`spawn: false`). By default an import places an actor, selects it and moves the view.
- **An asset not yet minted** has no real-world scale or authored physics; it gets a stand-in collider. A library import is not refreshed by itself when minting finishes: import again with `reimport: true`.
- **A Retexture of a mesh already in the project arrives as a look of that mesh**, not a new mesh, unless Merge retextures into looks is off.
- **The library import can recentre a pivot** that sits far to one side of the mesh. An asset that must keep its Blender origin exactly takes the plain route.
- **A minted asset brings its own colliders.** The plain route replaces them with generated collision: say so in the report.

## Sending again

- **A mesh of the same name that came from somewhere else** would be replaced. The import marks its own meshes and stops at any other unless told to replace it **(import)**.
- **A new mesh or file name makes a second asset** beside the one the actors use. Keep the mesh's name and the file name on every send.
- **A re-import keeps old material slot names**, and slot order follows the FBX, not Blender. The import matches slots by name. A slot that holds its own instance gets it again; a slot where the user or Marso put another material keeps that material, named in `notes` **(import)**.
- **A changed texture with the same name** is imported again with replace, also when its instance is kept **(import)**.
- **A re-import generates collision a second time** from the options stored on the asset, doubling the shapes. The import turns that off for a mesh already in the project, which keeps the collision it has **(import)**.
- **A material instance the user tuned is lost if it is rebuilt.** The import keeps an existing instance unless told to rebuild it **(import)**.
- **Changing a shared mesh changes every actor using it:** name it in the report.

## Editor and checking

- **Two editors open on one project:** saves of assets the other editor holds fail, and a tool may answer from the wrong editor. The import names each asset that did not save **(import)**. Close the second editor before saving.
- **Right after a texture import the editor draws a placeholder** while shaders compile. Take the frame again a minute later.
- **One bad frame is not a fault yet.** Take a second frame from another position before blaming the asset.
- **A scene capture without global illumination** comes out black in shade. Judge the lit look in the viewport; use the base colour view to check the maps.
