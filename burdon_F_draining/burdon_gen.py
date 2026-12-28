"""Generate a vertically mounted, draining helical sibling of the tested F drone."""
import ast
import json
import math
import os
import struct

import FreeCAD as App
import Mesh
import MeshPart
import Part

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()
ROOT = os.path.dirname(HERE)
PATH = os.path.join(HERE, "Burdon.FCStd")
STL = os.path.join(HERE, "burdon (Meshed).stl")
V = App.Vector
BODY_HEIGHT = 80.0
COIL_RADIUS = 28.0
WALL = 1.2
FEED_DROP = 4.0
GROOVE_WIDTH = 10.0
GROOVE_DEPTH = 1.5
GROOVE_CENTRES = (20.0, 40.0, 60.0)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def namespace(source, filename):
    tree = ast.parse(source)
    if tree.body and isinstance(tree.body[-1], ast.If):
        tree.body.pop()
    ns = {"__name__": "draining_reference", "__file__": filename}
    exec(compile(tree, filename, "exec"), ns)
    return ns


def source_document():
    doc = App.openDocument(os.path.join(ROOT, "burdon_F", "Burdon.FCStd"))
    try:
        p = json.loads(doc.Burdon.BuildParameters)
        return p, doc.GeometryGenerator.Text, doc.AcousticGenerator.Text, doc.ReedGeometryGenerator.Text, doc.Reference.Text
    finally:
        App.closeDocument(doc.Name)


def helix_edges(helper, p):
    r = COIL_RADIUS
    b = p["inlet_bend_r"]
    bottom = p["bore_end_d"]/2+WALL
    feed = BODY_HEIGHT-p["bore_end_d"]/2-WALL-FEED_DROP
    tip = BODY_HEIGHT+p["spigot_len"]
    cfg = dict(seat_radius=0.0, inlet_bend=b)
    count = helper["segments_for"](p["channel_len"]-p["spigot_len"], r)
    transition = helper["TRANSITION"]

    def pitch_at(theta):
        return (feed-bottom)/(count+math.tan(transition/4)/math.tan(theta/count/4))*count*2*math.pi/theta

    def raw(theta):
        return helper["coil"](p, cfg, "D", r, theta, count, feed,
                              pitch_at(theta), tip, bottom)

    def edges_at(theta):
        edges, outlet, info = raw(theta)
        feed_top = feed+FEED_DROP
        edges[0] = Part.makeLine(V(0, 0, tip), V(0, 0, feed_top+b))
        centre = V(b, 0, feed_top+b)
        edges[1] = Part.Arc(V(0, 0, feed_top+b),
                            centre+V(-b/math.sqrt(2), 0, -b/math.sqrt(2)),
                            V(b, 0, feed_top)).toShape()
        rho = (r*r-b*b)/(2*r)
        cx, cy = b, rho
        touch = math.atan2(cy, cx)
        span = (touch+math.pi/2) % (2*math.pi)
        arcs = []
        n = max(1, math.ceil(span/(math.pi/4)))
        for i in range(n):
            t0, t1 = i/n, (i+1)/n
            a0, a1 = -math.pi/2+span*t0, -math.pi/2+span*t1
            q = 4/3*math.tan((a1-a0)/4)
            z = lambda t: feed_top-FEED_DROP*t*t*(3-2*t)
            dz = lambda t: -FEED_DROP*6*t*(1-t)/n
            p0 = V(cx+rho*math.cos(a0), cy+rho*math.sin(a0), z(t0))
            p3 = V(cx+rho*math.cos(a1), cy+rho*math.sin(a1), z(t1))
            d0 = V(-rho*math.sin(a0)*q, rho*math.cos(a0)*q, dz(t0)/3)
            d1 = V(-rho*math.sin(a1)*q, rho*math.cos(a1)*q, dz(t1)/3)
            arcs.append(helper["bezier"](p0, p0+d0, p3-d1, p3))
        return edges[:2]+arcs+edges[3:], outlet, info

    guess = (p["channel_len"]-p["spigot_len"])/r
    theta = helper["solve"](lambda t: Part.Wire(edges_at(t)[0]).Length,
                             guess, p["channel_len"])
    edges, outlet, info = edges_at(theta)
    require(pitch_at(theta) >= helper["min_pitch"](p, cfg | {"wall": WALL}, r),
            "Coil pitch cannot maintain the required wall.")
    return edges, outlet, info


def groove_cutters(radius):
    half_width = GROOVE_WIDTH/2
    require(0 < GROOVE_DEPTH < half_width, "Invalid groove dimensions.")
    arc_radius = (half_width**2+GROOVE_DEPTH**2)/(2*GROOVE_DEPTH)
    max_slope = half_width/(arc_radius-GROOVE_DEPTH)
    require(max_slope <= 1, "Groove overhang exceeds 45 degrees.")
    result = []
    for z in GROOVE_CENTRES:
        require(half_width < z < BODY_HEIGHT-half_width,
                "Groove extends beyond the can wall.")
        lower = V(radius, 0, z-half_width)
        upper = V(radius, 0, z+half_width)
        outer_lower = V(radius+1, 0, z-half_width)
        outer_upper = V(radius+1, 0, z+half_width)
        arc = Part.Arc(lower, V(radius-GROOVE_DEPTH, 0, z), upper).toShape()
        wire = Part.Wire([arc, Part.makeLine(upper, outer_upper),
                          Part.makeLine(outer_upper, outer_lower),
                          Part.makeLine(outer_lower, lower)])
        result.append(Part.Face(wire).revolve(V(), V(0, 0, 1), 360))
    return result, math.degrees(math.atan(max_slope))


def check_groove_profile(shape, radius):
    half_width = GROOVE_WIDTH/2
    arc_radius = (half_width**2+GROOVE_DEPTH**2)/(2*GROOVE_DEPTH)
    for z in GROOVE_CENTRES:
        for offset in (-4.0, 0.0, 4.0):
            surface_r = radius-GROOVE_DEPTH+arc_radius-math.sqrt(arc_radius**2-offset**2)
            for angle in (0, math.pi/2, math.pi, 3*math.pi/2):
                direction = V(math.cos(angle), math.sin(angle), 0)
                inside = direction*(surface_r-0.02)+V(0, 0, z+offset)
                outside = direction*(surface_r+0.02)+V(0, 0, z+offset)
                require(shape.isInside(inside, 1e-6, False)
                        and not shape.isInside(outside, 1e-6, False),
                        "Saved groove profile differs from the intended circular section.")


def geometry(doc):
    original = json.loads(doc.ReferenceParameters.Text)
    p = {}
    for key in original:
        value = getattr(doc.VarSet, key)
        p[key] = value.Value if hasattr(value, "Value") else value
    helper = namespace(doc.HelixGenerator.Text, "helix.py")
    folded = namespace(doc.FoldedGenerator.Text, "folded.py")
    edges, outlet, layout = helix_edges(helper, p)
    spine = Part.Wire(edges)
    require(abs(spine.Length-p["channel_len"]) < 1e-4, "Incorrect channel length.")
    outlet_extension = Part.makeLine(outlet, outlet+V(0, 0, -1))
    airway, stations, pieces = helper["sweep"](edges+[outlet_extension], p)
    # The low point of each round section must not rise in the direction of flow.
    bottom = []
    distance = 0.0
    for edge in edges+[outlet_extension]:
        count = max(1, math.ceil(edge.Length/0.1))
        for i in range(count+1):
            u = edge.FirstParameter+(edge.LastParameter-edge.FirstParameter)*i/count
            point, tangent = edge.valueAt(u), edge.tangentAt(u)
            r = helper["radius_at"](distance+edge.Length*i/count, p)
            bottom.append(point.z-r*math.sqrt(max(0.0, 1-tangent.z*tangent.z)))
        distance += edge.Length
    largest_rise = max(b-a for a, b in zip(bottom, bottom[1:]))
    require(largest_rise < 1e-6, f"Airway floor rises locally by {largest_rise:.6f} mm.")
    minimum = math.inf
    for i, a in enumerate(pieces):
        box = a.BoundBox
        box.enlarge(WALL)
        for b in pieces[i+2:]:
            if box.intersect(b.BoundBox):
                minimum = min(minimum, a.distToShape(b)[0])
    require(minimum >= WALL-0.001, f"Helical passages too close: {minimum:.4f} mm.")
    radius = COIL_RADIUS+layout["outlet_bend"]+p["bore_end_d"]/2+WALL+0.5
    require(radius*2 <= 90, "Body exceeds the compact diameter target.")
    body = Part.makeCylinder(radius, BODY_HEIGHT)
    tip = BODY_HEIGHT+p["spigot_len"]
    spigot = Part.makeCylinder(p["socket_bore_r"]-p["fit_clearance"], p["spigot_len"]+1,
                               V(0, 0, BODY_HEIGHT-1))
    body = body.fuse(spigot).removeSplitter()
    sr, rr = p["reed_seat_d"]/2, p["bore_d"]/2
    seat = Part.makeCylinder(sr, p["reed_seat_depth"]+1, V(0, 0, tip-p["reed_seat_depth"]))
    seat = seat.fuse(Part.makeCone(rr, sr, sr-rr,
                                 V(0, 0, tip-p["reed_seat_depth"]-(sr-rr))))
    seat = seat.fuse(Part.makeCone(sr, sr+p["seat_chamfer"], p["seat_chamfer"],
                                  V(0, 0, tip-p["seat_chamfer"])))
    cutter = airway.fuse(seat).removeSplitter()
    part = body.cut(cutter).removeSplitter()
    require(part.isValid() and len(part.Solids) == 1, "Invalid drone body.")
    require(part.common(airway).Volume < 0.001, "The airway is obstructed.")
    grooves, groove_angle = groove_cutters(radius)
    groove_clearance = min(groove.distToShape(cutter)[0] for groove in grooves)
    require(groove_clearance >= WALL-0.001,
            f"Grooves too close to airway: {groove_clearance:.4f} mm.")
    for groove in grooves:
        require(part.common(groove).Volume > 0.01, "Groove does not intersect the can.")
        part = part.cut(groove).removeSplitter()
    require(part.isValid() and len(part.Solids) == 1, "Invalid grooved drone body.")
    lines = [f"L: {round(p['channel_len'])}mm", f"d: {p['bore_d']:.2f} ->",
             f"{p['bore_end_d']:.2f} mm"]
    wrapper = namespace(doc.FoldedWrapper.Text, "folded_wrapper.py")
    label, label_clearance, _, _, _ = wrapper["place_label"](
        folded, lines, dict(Rd=radius, cutter=cutter, outlet=outlet),
        dict(p, start_arc_r=0.0))
    part = part.cut(label).removeSplitter()
    pitch_path = os.path.join(ROOT, "burdon_D", "pitch_labels.py")
    pitch_document = doc.getObject("PitchLabelGenerator")
    if pitch_document:
        pitch_source = pitch_document.Text
    else:
        with open(pitch_path, encoding="utf-8") as handle:
            pitch_source = handle.read()
    pitch = namespace(pitch_source, pitch_path)["load"](doc, "build", pitch_source)
    part = pitch["top_pitch"](part, "F", folded["label_faces"], BODY_HEIGHT,
                              (0, 0), radius, cutter)
    require(part.isValid() and len(part.Solids) == 1, "Invalid engraved body.")
    require(2*(p["socket_bore_r"]-p["fit_clearance"]) <= 58, "Insertion diameter exceeds 58 mm.")
    print("PASS length", spine.Length, "body diameter", 2*radius, "body height", BODY_HEIGHT,
          "pitch", layout["pitch"], "wall", minimum, "largest floor rise", largest_rise,
          "label clearance", label_clearance, "groove clearance", groove_clearance,
          "groove max overhang degrees", groove_angle, flush=True)
    return part, spine, radius


def main():
    action = os.environ.get("F_DRAIN_ACTION", "build")
    require(action in ("build", "check"), "Unknown F_DRAIN_ACTION.")
    if action == "build":
        if os.path.exists(PATH):
            doc = App.openDocument(PATH)
            p = json.loads(doc.ReferenceParameters.Text)
            if not doc.getObject("FoldedWrapper"):
                with open(os.path.join(ROOT, "burdon_F", "burdon_gen.py"), encoding="utf-8") as handle:
                    doc.addObject("App::TextDocument", "FoldedWrapper").Text = handle.read()
        else:
            p, folded, acoustic, reed, reference = source_document()
            with open(os.path.join(ROOT, "burdon DA", "burdon_da_build.py"), encoding="utf-8") as handle:
                helix = handle.read()
            with open(os.path.join(ROOT, "burdon_F", "burdon_gen.py"), encoding="utf-8") as handle:
                wrapper = handle.read()
            doc = App.newDocument("BurdonFDraining")
            for name, value in (("ReferenceParameters", json.dumps(p, sort_keys=True)),
                                ("FoldedGenerator", folded), ("FoldedWrapper", wrapper),
                                ("HelixGenerator", helix), ("AcousticGenerator", acoustic),
                                ("ReedGeometryGenerator", reed), ("Reference", reference),
                                ("ObservationScope", "Embedded hardware observations refer only to the folded F drone, not this helical drone.")):
                doc.addObject("App::TextDocument", name).Text = value
        if not doc.getObject("ObservationScope"):
            doc.addObject("App::TextDocument", "ObservationScope").Text = (
                "Embedded hardware observations refer only to the folded F drone, not this helical drone.")
        generator = doc.getObject("Generator") or doc.addObject("App::TextDocument", "Generator")
        generator.Label = "generator (burdon_gen.py)"
        with open(os.path.join(HERE, "burdon_gen.py"), encoding="utf-8") as handle:
            generator.Text = handle.read()
        doc.getObject("VarSet") or doc.addObject("App::VarSet", "VarSet")
        for key, value in p.items():
            if key not in doc.VarSet.PropertiesList:
                kind = "Integer" if isinstance(value, int) else "Angle" if key.endswith("_deg") else "Length"
                doc.VarSet.addProperty("App::Property"+kind, key, "Geometry")
                setattr(doc.VarSet, key, value)
        doc.getObject("Burdon") or doc.addObject("Part::Feature", "Burdon")
        doc.Burdon.Label = "Draining helical F drone"
        doc.getObject("ChannelSpine") or doc.addObject("Part::Feature", "ChannelSpine")
        doc.getObject("Mesh") or doc.addObject("Mesh::Feature", "Mesh")
    else:
        doc = App.openDocument(PATH)
    try:
        part, spine, radius = geometry(doc)
        if action == "build":
            doc.Burdon.Shape = part
            doc.ChannelSpine.Shape = spine
            doc.ChannelSpine.Visibility = False
            for linear in (0.025, 0.024, 0.0225, 0.02):
                mesh = MeshPart.meshFromShape(Shape=part, LinearDeflection=linear,
                                              AngularDeflection=math.radians(2), Relative=False)
                print("Mesh attempt", linear, mesh.CountFacets, mesh.isSolid(),
                      mesh.hasNonManifolds(), flush=True)
                if mesh.isSolid():
                    break
            require(mesh.isSolid(), "STL mesh is not closed.")
            print("PASS mesh deflection", linear, flush=True)
            mesh.write(STL, "STL")
            doc.Mesh.Mesh = mesh
            doc.Mesh.Visibility = False
            doc.recompute()
            doc.saveAs(PATH)
        require(doc.Burdon.Shape.cut(part).Volume+part.cut(doc.Burdon.Shape).Volume < 0.01,
                "Saved geometry differs.")
        check_groove_profile(doc.Burdon.Shape, radius)
        require(abs(doc.ChannelSpine.Shape.Length-spine.Length) < 1e-4, "Saved centreline differs.")
        mesh = Mesh.Mesh(STL)
        with open(STL, "rb") as handle:
            handle.seek(80)
            facets = struct.unpack("<I", handle.read(4))[0]
        require(os.path.getsize(STL) == 84+50*facets and mesh.isSolid()
                and not mesh.hasNonManifolds(), "STL is not closed binary.")
        require(doc.Mesh.Mesh.isSolid() and doc.Mesh.Mesh.CountFacets == facets,
                "Saved print mesh differs from the STL.")
        require(abs(mesh.Volume-part.Volume)/part.Volume < 0.001, "STL volume mismatch.")
        print("PASS saved document and closed binary STL")
    finally:
        App.closeDocument(doc.Name)


if __name__ == "__main__":
    main()
