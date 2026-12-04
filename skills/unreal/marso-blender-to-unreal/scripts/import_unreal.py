"""Import one asset written by export_asset.py into the open Unreal project: the mesh, its maps and a material
instance per slot, with no plugin beyond Unreal's own Python Editor Script Plugin.

Run inside the Unreal editor (Python), for example from the console:
    py "<skill>/scripts/import_unreal.py" "<folder>/<Name>.json" /Game/<Folder>/<Name> [options]

Options:
    --nanite                  build Nanite for the mesh (off by default; never for a translucent asset)
    --rebuild-materials       rebuild material instances that already exist (the default keeps them)
    --replace-mesh            replace a mesh of that name that this script did not import (the default refuses)
    --material-folder PATH    where the instances go      (default: <parent of destination>/Materials)
    --texture-folder PATH     where the maps go           (default: <parent of destination>/Textures)
    --parent PATH             an existing parent material to use instead of making M_BlenderPBR_v1; it must have
                              this script's parameter names (BaseColorMap, RoughnessMap, ... see _parent)

Or from any tool that runs Unreal Python:
    import runpy; runpy.run_path(path)["run"](manifest, destination, nanite=False, rebuild_materials=False,
                                               material_folder=None, texture_folder=None, parent=None,
                                               replace_mesh=False)

The names it gives are fixed: MI_<mesh>_<material> for instances (a leading SM_ of the mesh name is left out),
the map file names from the export for textures, and M_BlenderPBR_v1 for the parent it makes.

What it does, each step guarding a fault that otherwise arrives without an error:
- imports the FBX with the legacy importer where the engine has the switch, so its options apply (Interchange
  ignores FbxImportUI), at scale 1, as one combined Static Mesh with normals from the file, and vertex colours only
  when the mesh has them, and collision made by the importer (a mesh left with none gets one convex shape);
  `importer` in the result says which importer ran;
- imports each map with replace (a changed texture under the same name updates): colour maps sRGB, data maps linear
  as masks, normal maps as normal maps with the green channel flipped (Blender writes OpenGL, Unreal reads DirectX);
- builds one shared parent material once and a material instance per slot, named MI_<mesh>_<material> so two assets
  with a material of the same name never share one; an instance that already exists is left as it is (the user may
  have tuned it) unless --rebuild-materials;
- assigns each instance to the mesh slot of the same name; with --nanite, turns Nanite on through the editor
  subsystem, which rebuilds the mesh, and reads the setting back (`nanite_enabled`); `nanite_triangles` is filled
  only where the engine's Python offers a count (Unreal 5.7 does not);
- compares the mesh's bounds with Blender's dimensions (`size_matches`, within 1 %);
- on a second send, leaves a slot alone when the user put another material on it, and refuses to replace a mesh
  it did not import (it marks its own with a metadata tag) unless --replace-mesh;
- saves what it made and names any asset that would not save (another editor holding it).

Prints one JSON line: engine version, importer, mesh path, bounds (m), triangles, Nanite state, collision shapes, slots with their instances, textures, what was skipped, and save failures.
"""

import argparse
import json
import os
import struct
import sys
import tempfile
import zlib

import unreal

PARENT_NAME = "M_BlenderPBR_v1"
MEL = unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary


def _png(path, rgb):
    """A 4x4 single-colour PNG, standard library only (the parent's default textures)."""
    row = b"\x00" + bytes(rgb) * 4
    raw = row * 4
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 4, 8, 2, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    return path


def _import(filename, destination, name, options=None):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", filename)
    task.set_editor_property("destination_path", destination)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", False)
    if options is not None:
        task.set_editor_property("options", options)
    TOOLS.import_asset_tasks([task])
    paths = list(task.get_editor_property("imported_object_paths") or [])
    return [unreal.load_asset(p) for p in paths]


def _texture(filename, destination, name, role):
    assets = [a for a in _import(filename, destination, name) if isinstance(a, unreal.Texture2D)]
    if not assets:
        raise RuntimeError(f"texture did not import: {filename}")
    tex = assets[0]
    if role == "normal":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("flip_green_channel", True)
    elif role in ("base_color", "emissive"):
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
        tex.set_editor_property("srgb", True)
    else:
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("srgb", False)
    return tex


def _parent(folder, made):
    """The shared parent: every input is map x value, so a slot without a map takes its Blender value."""
    path = f"{folder}/{PARENT_NAME}"
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path)
    tmp = tempfile.mkdtemp()
    white = _texture(_png(os.path.join(tmp, "white.png"), (255, 255, 255)), folder, "T_BlenderPBR_White", "base_color")
    white_lin = _texture(_png(os.path.join(tmp, "white_lin.png"), (255, 255, 255)), folder,
                         "T_BlenderPBR_WhiteLinear", "roughness")
    made += [white, white_lin]
    mat = TOOLS.create_asset(PARENT_NAME, folder, unreal.Material, unreal.MaterialFactoryNew())
    S = unreal.MaterialSamplerType

    def tex(name, sampler, default, y):
        e = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -800, y)
        e.set_editor_property("parameter_name", name)
        e.set_editor_property("texture", default)
        e.set_editor_property("sampler_type", sampler)
        return e

    def scalar(name, value, y):
        e = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -800, y + 120)
        e.set_editor_property("parameter_name", name)
        e.set_editor_property("default_value", value)
        return e

    def vector(name, value, y):
        e = MEL.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -800, y + 120)
        e.set_editor_property("parameter_name", name)
        e.set_editor_property("default_value", unreal.LinearColor(*value))
        return e

    def mul(a, a_out, b, b_out, y):
        m = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -400, y)
        MEL.connect_material_expressions(a, a_out, m, "A")
        MEL.connect_material_expressions(b, b_out, m, "B")
        return m

    y = 0
    base = mul(tex("BaseColorMap", S.SAMPLERTYPE_COLOR, white, y), "RGB", vector("BaseColor", (1, 1, 1, 1), y), "", y)
    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    for name, default, prop in (("Roughness", 0.5, unreal.MaterialProperty.MP_ROUGHNESS),
                                ("Metallic", 0.0, unreal.MaterialProperty.MP_METALLIC),
                                ("Specular", 0.5, unreal.MaterialProperty.MP_SPECULAR),
                                ("Opacity", 1.0, unreal.MaterialProperty.MP_OPACITY_MASK)):
        y += 300
        m = mul(tex(f"{name}Map", S.SAMPLERTYPE_MASKS, white_lin, y), "R", scalar(name, default, y), "", y)
        MEL.connect_material_property(m, "", prop)
    y += 300
    normal = tex("NormalMap", S.SAMPLERTYPE_NORMAL,
                 unreal.load_asset("/Engine/EngineMaterials/DefaultNormal"), y)
    MEL.connect_material_property(normal, "RGB", unreal.MaterialProperty.MP_NORMAL)
    y += 300
    emis = mul(tex("EmissiveMap", S.SAMPLERTYPE_COLOR, white, y), "RGB", vector("Emissive", (0, 0, 0, 1), y), "", y)
    emis = mul(emis, "", scalar("EmissiveStrength", 1.0, y + 150), "", y + 150)
    MEL.connect_material_property(emis, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(mat)
    return mat


def _instance(folder, tex_folder, name, parent, slot, root, rebuild, made):
    path = f"{folder}/{name}"
    # The maps are imported on every send, so a changed map under the same name updates even when the instance
    # that reads it is kept.
    textures = {}
    for role, info in slot.get("maps", {}).items():
        stem = os.path.splitext(os.path.basename(info["file"]))[0]
        textures[role] = _texture(os.path.join(root, info["file"]), tex_folder, stem, role)
        made.append(textures[role])
    if EAL.does_asset_exist(path) and not rebuild:
        return unreal.load_asset(path), "kept"
    mi = unreal.load_asset(path) if EAL.does_asset_exist(path) else TOOLS.create_asset(
        name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, parent)
    MEL.clear_all_material_instance_parameters(mi)
    known = {str(n) for n in MEL.get_texture_parameter_names(parent)}
    for role, t in textures.items():
        param = {"base_color": "BaseColorMap", "roughness": "RoughnessMap", "metallic": "MetallicMap",
                 "specular": "SpecularMap", "opacity": "OpacityMap", "normal": "NormalMap",
                 "emissive": "EmissiveMap"}[role]
        MEL.set_material_instance_texture_parameter_value(mi, param, t)
        if param not in known:                     # a parent the user gave may lack this script's parameter names
            slot.setdefault("unsupported", []).append(f"the parent material has no {param} parameter: {role} not set")
    maps, values = slot.get("maps", {}), slot.get("values", {})
    if "base_color" not in maps and "base_color" in values:
        MEL.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(*values["base_color"], 1))
    for role, param in (("roughness", "Roughness"), ("metallic", "Metallic"), ("specular", "Specular"),
                        ("opacity", "Opacity")):
        if role not in maps and role in values:
            MEL.set_material_instance_scalar_parameter_value(mi, param, float(values[role]))
    strength = float(values.get("emission_strength", 0.0))
    if strength > 0:
        colour = [1, 1, 1] if "emissive" in maps else values.get("emissive", [1, 1, 1])
        MEL.set_material_instance_vector_parameter_value(mi, "Emissive", unreal.LinearColor(*colour, 1))
        MEL.set_material_instance_scalar_parameter_value(mi, "EmissiveStrength", strength)
    if slot.get("masked") or slot.get("two_sided"):
        ov = mi.get_editor_property("base_property_overrides")
        if slot.get("masked"):
            ov.set_editor_property("override_blend_mode", True)
            ov.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        if slot.get("two_sided"):
            ov.set_editor_property("override_two_sided", True)
            ov.set_editor_property("two_sided", True)
        mi.set_editor_property("base_property_overrides", ov)
    MEL.update_material_instance(mi)
    return mi, "built"


def _norm(name):
    return "".join(c for c in str(name).lower() if c.isalnum())


SCHEMAS = {"marso-blender-to-unreal@1"}
TAG = "MarsoBlenderToUnreal"        # metadata tag on a mesh this script imported


def _legacy_fbx(value):
    """Set Unreal's Interchange FBX switch to value (0 = the legacy importer) and return the earlier value to
    restore, or None when this engine has no such switch."""
    cvar = "Interchange.FeatureFlags.Import.FBX"
    try:
        before = unreal.SystemLibrary.get_console_variable_int_value(cvar)
    except Exception:
        return None
    unreal.SystemLibrary.execute_console_command(None, f"{cvar} {int(value)}")
    return before


def run(manifest_path, destination, nanite=False, rebuild_materials=False, material_folder=None,
        texture_folder=None, parent=None, replace_mesh=False):
    manifest_path = os.path.abspath(manifest_path)
    root = os.path.dirname(manifest_path)
    with open(manifest_path, encoding="utf-8") as fh:
        man = json.load(fh)
    if man.get("schema") not in SCHEMAS:
        raise ValueError("not a manifest written by export_asset.py")
    destination = destination.rstrip("/")
    root_folder = destination.rsplit("/", 1)[0] if destination.count("/") > 2 else destination
    mat_folder = (material_folder or f"{root_folder}/Materials").rstrip("/")
    tex_folder = (texture_folder or f"{root_folder}/Textures").rstrip("/")
    out = {"skipped": [], "save_failed": [], "notes": []}
    try:
        out["engine"] = str(unreal.SystemLibrary.get_engine_version())
    except Exception:
        out["engine"] = None
    made = []

    # Mesh: the legacy FBX importer, so FbxImportUI applies. Restore the switch afterwards.
    existed = EAL.does_asset_exist(f"{destination}/{man['mesh']}")
    out["reimport"] = bool(existed)
    held = {}
    if existed:
        current = unreal.load_asset(f"{destination}/{man['mesh']}")
        if not EAL.get_metadata_tag(current, TAG) and not replace_mesh:
            raise ValueError(f"{destination}/{man['mesh']} is already in the project and was not imported by this "
                             "script: choose another name, or pass --replace-mesh if the user agrees")
        if isinstance(current, unreal.StaticMesh):
            for s in current.get_editor_property("static_materials"):
                m = s.get_editor_property("material_interface")
                held[_norm(s.get_editor_property("material_slot_name"))] = m.get_path_name().split(".")[0] if m else None
        # A re-import reads the options stored on the asset, not the ones passed here.
        try:
            stored = unreal.load_asset(f"{destination}/{man['mesh']}").get_editor_property("asset_import_data")
            stored.set_editor_property("auto_generate_collision", False)
        except Exception:
            out["notes"].append("could not turn off collision generation for the re-import: check for doubled collision")
    before = _legacy_fbx(0)
    out["importer"] = "legacy" if before is not None else "default"
    if before is None:
        out["notes"].append("this engine has no legacy FBX switch: the default importer ran, so check the size, "
                            "the slots and the vertex colours")
    try:
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_mesh", True)
        ui.set_editor_property("import_as_skeletal", False)
        ui.set_editor_property("import_materials", False)
        ui.set_editor_property("import_textures", False)
        ui.set_editor_property("import_animations", False)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        sm_data = ui.get_editor_property("static_mesh_import_data")
        sm_data.set_editor_property("combine_meshes", True)
        sm_data.set_editor_property("import_uniform_scale", 1.0)
        # A mesh that is already in the project keeps the collision it has: generating again on a re-import
        # would add a second shape, and the user may have set its collision by hand.
        sm_data.set_editor_property("auto_generate_collision", not existed)
        sm_data.set_editor_property("generate_lightmap_u_vs", False)
        sm_data.set_editor_property("normal_import_method",
                                    unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        sm_data.set_editor_property("vertex_color_import_option",
                                    unreal.VertexColorImportOption.REPLACE if man.get("has_vertex_colors")
                                    else unreal.VertexColorImportOption.IGNORE)
        meshes = [a for a in _import(os.path.join(root, man["fbx"]), destination, man["mesh"], ui)
                  if isinstance(a, unreal.StaticMesh)]
    finally:
        if before is not None:
            _legacy_fbx(before)
    if not meshes:
        raise RuntimeError("no Static Mesh imported: the FBX may be empty (an object with a selection lock?)")
    sm = meshes[0]
    made.append(sm)

    if not EAL.does_directory_exist(mat_folder):
        EAL.make_directory(mat_folder)
    if parent:
        parent_path = parent
        parent = unreal.load_asset(parent_path) if EAL.does_asset_exist(parent_path) else None
        if parent is None:
            raise ValueError(f"no parent material at {parent_path}")
    else:
        parent = _parent(mat_folder, made)
        made.append(parent)
    mesh_tag = "".join(c if c.isalnum() or c == "_" else "_" for c in man["mesh"]).strip("_")
    if mesh_tag.upper().startswith("SM_"):
        mesh_tag = mesh_tag[3:]

    slots = list(sm.get_editor_property("static_materials"))
    by_name = {_norm(s.get_editor_property("material_slot_name")): i for i, s in enumerate(slots)}
    out["slots"] = []
    for slot in man["slots"]:
        index = by_name.get(_norm(slot["name"]))
        if index is None:
            out["skipped"].append(f"no mesh slot named {slot['name']!r}; slots: "
                                  + ", ".join(str(s.get_editor_property('material_slot_name')) for s in slots))
            continue
        safe = "".join(c if c.isalnum() or c == "_" else "_" for c in slot["name"]).strip("_")
        mi, state = _instance(mat_folder, tex_folder, f"MI_{mesh_tag}_{safe}", parent, slot, root,
                              rebuild_materials, made)
        made.append(mi)
        mi_path = mi.get_path_name().split(".")[0]
        was = held.get(_norm(slot["name"]))
        entry = {"slot": slot["name"], "instance": mi_path, "state": state, "unsupported": slot.get("unsupported", [])}
        if was and was != mi_path and not was.startswith("/Engine/") and not rebuild_materials:
            # the user (or Marso) put another material on this slot since the last send: put it back
            other = unreal.load_asset(was)
            if other is not None:
                sm.set_material(index, other)
                entry["on_mesh"] = was
                out["notes"].append(f"slot {slot['name']!r} keeps the material it had ({was})")
            else:
                sm.set_material(index, mi)
        else:
            sm.set_material(index, mi)
        out["slots"].append(entry)

    # Nanite only when asked. Through the editor subsystem, which rebuilds the mesh: the flag alone, set as a
    # property with no rebuild, builds no Nanite data. A mesh that already has Nanite on keeps it.
    opaque = not any(s.get("translucent") or any("glass" in u for u in s.get("unsupported", []))
                     for s in man["slots"])
    ns = sm.get_editor_property("nanite_settings")
    had_nanite = bool(ns.get_editor_property("enabled"))
    if nanite and not opaque:
        out["notes"].append("Nanite was asked for but a slot is translucent: left off")
    elif had_nanite and not opaque:
        out["notes"].append("the mesh had Nanite on but a slot is now translucent: turned off")
    want = bool((nanite or had_nanite) and opaque)
    ses = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    if want != had_nanite or nanite:
        ns.set_editor_property("enabled", want)
        ses.set_nanite_settings(sm, ns, apply_changes=True)
    nanite_on = bool(ses.get_nanite_settings(sm).get_editor_property("enabled"))
    if want and not nanite_on:
        out["notes"].append("Nanite was asked for but the mesh reports it off")

    # The importer's own collision option can leave a mesh with none: then add one convex shape, so traces and
    # placement checks find the mesh. A mesh that has collision keeps it.
    def shapes():
        return ses.get_simple_collision_count(sm) + ses.get_convex_collision_count(sm)

    if shapes() == 0 and not existed:
        ses.add_simple_collisions(sm, unreal.ScriptCollisionShapeType.NDOP26)
        out["notes"].append("the import made no collision: one convex shape (26-DOP) was added")
    EAL.set_metadata_tag(sm, TAG, man["mesh"])

    box = sm.get_bounding_box()
    size = [round((getattr(box.max, a) - getattr(box.min, a)) / 100.0, 4) for a in ("x", "y", "z")]
    out.update({
        "mesh": sm.get_path_name().split(".")[0],
        "bounds_m": size,
        "blender_dimensions_m": man.get("dimensions_m"),
        "triangles": sm.get_num_triangles(0) if hasattr(sm, "get_num_triangles") else None,
        "nanite_triangles": sm.get_num_nanite_triangles() if hasattr(sm, "get_num_nanite_triangles") else None,
        "nanite_wanted": want,
        "nanite_enabled": nanite_on,
        "collision_shapes": shapes(),
    })
    blender = man.get("dimensions_m")
    if blender and len(blender) == 3:
        a, b = sorted(size), sorted(blender)
        out["size_matches"] = all(abs(x - y) <= 0.01 * max(abs(y), 1e-4) for x, y in zip(a, b))
    seen = set()
    for asset in made:
        p = asset.get_path_name().split(".")[0]
        if p in seen:
            continue
        seen.add(p)
        if not EAL.save_asset(p, only_if_is_dirty=False):
            out["save_failed"].append(p)
    out["textures"] = sorted(p for p in seen if p.startswith(tex_folder + "/"))
    print(json.dumps(out))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(prog="import_unreal.py")
    ap.add_argument("manifest")
    ap.add_argument("destination")
    ap.add_argument("--nanite", action="store_true")
    ap.add_argument("--rebuild-materials", action="store_true")
    ap.add_argument("--material-folder")
    ap.add_argument("--texture-folder")
    ap.add_argument("--parent")
    ap.add_argument("--replace-mesh", action="store_true")
    a = ap.parse_args(sys.argv[1:])
    run(a.manifest, a.destination, nanite=a.nanite, rebuild_materials=a.rebuild_materials,
        material_folder=a.material_folder, texture_folder=a.texture_folder, parent=a.parent,
        replace_mesh=a.replace_mesh)
