"""Build and check the inline reservoir for the saved F drone and reed."""
import math
import os
import struct
from pathlib import Path

import FreeCAD as App
import Mesh
import MeshPart
import Part

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PATH = HERE / "BurdonFReservoir.FCStd"
V = App.Vector
Z = V(0, 0, 1)
TOL = 1e-6
INLET_R = 5.0
CHAMBER_R = 13.5
WALL = 2.5
STOP_H = 1.5
TIP_GAP = 2.0
ORIFICE_DIAMETERS = (3, 4, 5, 6)
INSERT_GRIP_R = 7.0
INSERT_GRIP_H = 2.4
DETENT_R = INLET_R + 0.4


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def load_source(relative_path, read):
    doc = App.openDocument(str(ROOT / relative_path))
    try:
        return read(doc)
    finally:
        App.closeDocument(doc.Name)


def section(radius, z):
    return Part.Face(Part.Wire(Part.makeCircle(radius, V(0, 0, z))))


def revolve(profile):
    vertices = [V(radius, 0, z) for radius, z in profile]
    return Part.Face(Part.makePolygon(vertices + vertices[:1])).revolve(V(), Z, 360)


def source_drone(doc):
    p = doc.VarSet
    shape = doc.Burdon.Shape.copy()
    length = p.spigot_len.Value
    r = p.socket_bore_r.Value - p.fit_clearance.Value
    tip = shape.optimalBoundingBox().ZMax
    spigot = shape.common(Part.makeBox(250, 250, length, V(-125, -125, tip-length)))
    bb = spigot.optimalBoundingBox()
    require(abs(bb.XLength-2*r) < TOL and abs(bb.YLength-2*r) < TOL,
            "Saved F spigot does not match the nominal plug diameter.")
    shape.translate(V(-bb.Center.x, -bb.Center.y, -tip))
    return shape, length, r


def source_reed(doc):
    p = doc.VarSet
    shapes = {obj.Name: Part.getShape(obj).copy() for obj in doc.Assembled.Group}
    plug = shapes["Plug"]
    plug_in = plug.copy()
    plug_out = plug.copy()
    plug_in.translate(Z*(p.PlugTravelIn.Value-p.PlugFaceDistance.Value))
    plug_out.translate(Z*(p.PlugTravelOut.Value-p.PlugFaceDistance.Value))
    return shapes, plug_in, plug_out, p.lig_od.Value/2


def source_socket(doc):
    p = doc.VarSet
    return (doc.Body.Shape.copy(), doc.StandardSealLiner.Shape.copy(),
            p.l_in.Value, p.r_in.Value + p.eps_loose.Value + p.seal_bore_growth.Value,
            p.seal_inner_d.Value/2, p.seal_bevel.Value)


def inlet_inserts(shell, bag_socket, bag_liner, seat, plug_r):
    require(INSERT_GRIP_R < plug_r, "The insert grip exceeds the bag plug envelope.")
    parts = []
    for diameter in ORIFICE_DIAMETERS:
        r = diameter/2
        insert = revolve([
            (3.2, -INSERT_GRIP_H), (INSERT_GRIP_R, -INSERT_GRIP_H), (INSERT_GRIP_R, 0),
            (INLET_R, 0), (INLET_R, 3.8), (DETENT_R, 4.2), (DETENT_R, 5.0),
            (INLET_R, 5.4), (INLET_R, 6.6), (INLET_R-0.4, 7.0),
            (4.0, 7.0), (4.0, 2+4-r), (r, 2), (r, -INSERT_GRIP_H+3.2-r),
        ])
        label = f"f-reservoir-orifice-{diameter}mm"
        require(shell.common(insert).Volume < TOL, f"{label} cannot seat in the inlet.")
        for offset in (-1.2, 1.2):
            displaced = insert.copy()
            displaced.translate(Z*offset)
            require(shell.common(displaced).Volume > 1,
                    f"{label} does not engage its retaining groove.")

        # A continuous opening and full annular contact leave no nominal bypass around the jet.
        opening = Part.makeCylinder(r-0.01, 7+INSERT_GRIP_H, Z*-INSERT_GRIP_H)
        annulus = insert.common(section(INLET_R, 1)).Area
        require(insert.common(opening).Volume < TOL and
                abs(annulus-math.pi*(INLET_R**2-r**2)) < TOL,
                f"{label} has an obstructed or incorrectly sized metering hole.")

        in_bag = insert.copy()
        in_bag.rotate(V(), V(1, 0, 0), 180)
        in_bag.translate(Z*seat)
        require(bag_socket.common(in_bag).Volume < TOL and bag_liner.common(in_bag).Volume < TOL,
                f"{label} interferes with the bag socket or its liner.")
        printable = insert.copy()
        printable.translate(Z*INSERT_GRIP_H)
        parts.append((f"Orifice{diameter}", label, printable, insert))
    print("PASS 3, 4, 5 and 6 mm orifices: open bores, seated detents and bag socket clearance",
          flush=True)
    return parts


def make_design():
    drone, seat, plug_r = load_source("burdon_F/Burdon.FCStd", source_drone)
    reed, plug_in, plug_out, reed_r = load_source("burdon_reed_F/burdon_reed_F.FCStd", source_reed)
    bag_socket, bag_liner, bag_depth, socket_r, liner_r, bevel = load_source(
        "bagpipe_socket/BagPipeSocket.FCStd", source_socket)
    throat_r = plug_r + 0.15
    outer_r = CHAMBER_R + WALL
    require(seat <= bag_depth and plug_r < socket_r < outer_r and
            reed_r < liner_r <= plug_r and plug_r < throat_r < socket_r and
            0 < INLET_R < plug_r - WALL and 0 < bevel < socket_r-liner_r,
            "Incompatible standard socket dimensions.")
    reach = max(shape.optimalBoundingBox().ZMax for shape in (*reed.values(), plug_in, plug_out))
    # Keep the farthest plug face above the inlet flare, with the full chamber diameter around it.
    flare_top = seat + CHAMBER_R - INLET_R
    reed_face = math.ceil(flare_top + TIP_GAP + reach)
    top = reed_face + seat
    stop_start = reed_face - STOP_H
    taper_start = stop_start - (CHAMBER_R-throat_r)
    require(taper_start > flare_top, "There is no room for the reservoir between its transitions.")

    shell = revolve([
        (INLET_R, 0), (plug_r-0.8, 0), (plug_r, 0.8), (plug_r, seat),
        (outer_r, seat+outer_r-plug_r), (outer_r, top), (socket_r, top),
        (socket_r, reed_face), (throat_r, reed_face), (throat_r, stop_start),
        (CHAMBER_R, taper_start), (CHAMBER_R, flare_top), (INLET_R, seat),
        (INLET_R, 5.6), (DETENT_R, 5.2), (DETENT_R, 4.0), (INLET_R, 3.6),
    ])
    liner = revolve([
        (liner_r, 0), (socket_r, 0), (socket_r, seat),
        (liner_r+bevel, seat), (liner_r, seat-bevel),
    ])
    installed_liner = liner.copy()
    installed_liner.translate(Z*reed_face)

    # The drone points up in use; the saved drone spigot and reed point down in this assembly.
    drone.rotate(V(), V(1, 0, 0), 180)
    drone.translate(Z*reed_face)
    for shape in (*reed.values(), plug_in, plug_out):
        shape.rotate(V(), V(1, 0, 0), 180)
        shape.translate(Z*reed_face)

    require(shell.common(drone).Volume < TOL, "Reservoir contacts the F drone.")
    require(shell.common(installed_liner).Volume < TOL, "Socket liner enters the rigid wall.")
    swept_reed = Part.makeCylinder(reed_r, top-flare_top+1, Z*flare_top)
    require(shell.common(swept_reed).Volume < TOL,
            "Reed envelope cannot pass through the reservoir.")
    require(installed_liner.common(swept_reed).Volume < TOL, "Reed cannot pass through the liner.")
    for shape in (*reed.values(), plug_in, plug_out):
        require(shell.common(shape).Volume < TOL and installed_liner.common(shape).Volume < TOL,
                "F reed assembly contacts the reservoir, including at the tuning limits.")
    tip_clearance = reed_face-reach-flare_top
    require(tip_clearance >= TIP_GAP, "Insufficient clearance beyond the F tuning plug.")

    # Check the measured male profile in the saved rigid bag socket and its TPU liner.
    male = shell.common(Part.makeCylinder(outer_r+1, seat))
    bb = male.optimalBoundingBox()
    require(abs(bb.XLength-2*plug_r) < TOL and bb.XLength <= 58+TOL,
            "Unexpected bag insertion diameter.")
    male.rotate(V(), V(1, 0, 0), 180)
    male.translate(Z*seat)
    require(bag_socket.common(male).Volume < TOL, "Reservoir plug hits the rigid bag socket.")
    require(0 <= plug_r-liner_r <= 0.10 and bag_liner.common(male).Volume > TOL,
            "Unexpected TPU fit in the standard bag socket.")

    for r, z in ((INLET_R, 1), (INLET_R, seat+1), (CHAMBER_R, (flare_top+taper_start)/2),
                 (throat_r, stop_start+STOP_H/2), (liner_r, top-2)):
        probe = section(r-0.01, z)
        require(shell.common(probe).Area < TOL and installed_liner.common(probe).Area < TOL,
                f"Airway obstructed at z={z:g} mm.")

    cavity = revolve([
        (0, seat), (INLET_R, seat), (CHAMBER_R, flare_top),
        (CHAMBER_R, taper_start), (throat_r, stop_start),
        (throat_r, reed_face), (0, reed_face),
    ])
    # Clip and tongue deliberately overlap at the pad; subtract the occupied union only once.
    occupied = cavity.common(
        reed["ReedBody"].fuse([reed["Ligature"], reed["Tongue"], reed["Plug"]]))
    params = dict(PlugDiameter=2*plug_r, PlugLength=seat, LinerSeatDiameter=2*socket_r,
                  LinerFreeDiameter=2*liner_r, InletDiameter=2*INLET_R,
                  ChamberDiameter=2*CHAMBER_R, OuterDiameter=2*outer_r,
                  AddedHeight=top-seat, MaximumReedReach=reach, TipClearance=tip_clearance)
    print(f"PASS fit and open air path: {top-seat:g} mm added height, "
          f"{tip_clearance:.2f} mm axial clearance beyond the longest reed, "
          f"{(cavity.Volume-occupied.Volume)/1000:.1f} mL plenum at nominal reed setting",
          flush=True)
    parts = [("Body", "f-reservoir-body", shell, shell),
             ("Liner", "f-reservoir-liner", liner, installed_liner)]
    parts.extend(inlet_inserts(shell, bag_socket, bag_liner, seat, plug_r))
    return parts, drone, reed, params


def mesh_check(mesh, shape, label):
    require(mesh.isSolid() and not mesh.hasNonManifolds() and not mesh.getSelfIntersections(),
            f"{label} is not a closed manifold mesh.")
    require(abs(mesh.BoundBox.ZMin) < TOL and
            abs(mesh.Volume-shape.Volume)/shape.Volume < 0.001,
            f"{label} does not match the bed-oriented solid.")


def feature(doc, kind, name, label, group=None):
    obj = doc.addObject(kind, name)
    obj.Label = label
    if group is not None:
        group.addObject(obj)
    return obj


def main():
    action = os.environ.get("RESERVOIR_ACTION", "build")
    require(action in ("build", "check"), f"Unknown RESERVOIR_ACTION: {action}")
    parts, drone, reed, params = make_design()
    for name, _, shape, _ in parts:
        require(shape.isValid() and len(shape.Solids) == 1, f"Invalid {name} solid.")
    doc = App.newDocument("BurdonFReservoir") if action == "build" else App.openDocument(str(PATH))
    try:
        if action == "build":
            doc.Label = "F Burdon inline reservoir"
            vs = feature(doc, "App::VarSet", "Parameters", "Dimensions (generator snapshot)")
            for name, value in params.items():
                vs.addProperty("App::PropertyLength", name, "Geometry")
                setattr(vs, name, value)
                vs.setEditorMode(name, 1)
            references = feature(doc, "App::DocumentObjectGroup", "References",
                                 "F drone and reed (fit reference)")
            for name, shape in {"FDrone": drone, **reed}.items():
                ref = feature(doc, "Part::Feature", name, name, references)
                ref.Shape = shape
                ref.Visibility = False
            assembly = feature(doc, "App::DocumentObjectGroup", "Assembly", "Reservoir, assembled")
            options = feature(doc, "App::DocumentObjectGroup", "Orifices",
                              "Optional inlet inserts (show only one)", assembly)
            printed = feature(doc, "App::DocumentObjectGroup", "Print", "Print meshes (each part on bed)")
            for name, label, shape, installed in parts:
                is_orifice = name.startswith("Orifice")
                obj = feature(doc, "Part::Feature", name, label, options if is_orifice else assembly)
                obj.Shape = installed
                obj.Visibility = not is_orifice
                mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.025,
                                              AngularDeflection=math.radians(2), Relative=False)
                mesh_check(mesh, shape, label)
                mesh.write(str(HERE / f"{label} (Meshed).stl"), "STL")
                obj = feature(doc, "Mesh::Feature", name+"Mesh", label+" (Meshed)", printed)
                obj.Mesh = mesh
                obj.Visibility = False
            generator = feature(doc, "App::TextDocument", "Generator", "generator (reservoir.py)")
            generator.Text = Path(__file__).read_text(encoding="utf-8")
            doc.recompute()
            doc.saveAs(str(PATH))
        else:
            require(doc.Generator.Text == Path(__file__).read_text(encoding="utf-8"),
                    "Embedded reservoir generator is stale; rebuild.")
            for name, value in params.items():
                require(abs(getattr(doc.Parameters, name).Value-value) < TOL,
                        f"Saved dimension {name} is stale.")
            for name, label, shape, expected in parts:
                saved = doc.getObject(name).Shape
                require(saved.cut(expected).Volume + expected.cut(saved).Volume < TOL,
                        f"Saved {name} geometry is stale.")
                path = HERE / f"{label} (Meshed).stl"
                with path.open("rb") as handle:
                    handle.seek(80)
                    facets = struct.unpack("<I", handle.read(4))[0]
                mesh = Mesh.Mesh(str(path))
                require(path.stat().st_size == 84+50*facets and mesh.CountFacets == facets,
                        f"{path.name} is not a matching binary STL.")
                mesh_check(mesh, shape, label)
                mesh_check(doc.getObject(name+"Mesh").Mesh, shape, label)
            print(f"PASS saved reservoir and all {len(parts)} print-ready STLs", flush=True)
    finally:
        App.closeDocument(doc.Name)


if __name__ == "__main__":
    main()
