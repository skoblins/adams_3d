"""Pack the D, A and upper-D air columns as nested helices around the unchanged reeds."""
import ast
import hashlib
import json
import math
import os

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
ROOT = os.path.dirname(HERE)
PATH = os.path.join(HERE, "BurdonDA.FCStd")
DESIGN = os.path.join(HERE, "design.json")
V = App.Vector
PARTS = {
    "Can": "burdon-DA",
    "SocketBase": "socket-base-DA",
    "SocketWasher": "socket-washer-DA",
    "SocketCap": "socket-cap-DA",
    "SocketSeal": "socket-seal-DA",
    "BagSeal": "bag-seal-DA",
    "ReedSealD": "reed-tail-seal-D",
    "ReedSealA": "reed-tail-seal-A",
    "ReedSealU": "reed-tail-seal-upper-D",
    "Adapter": "reservoir-adapter-DA",
    "AdapterSeal": "adapter-seal-DA",
}
DEFAULTS = dict(inner_radius=17.0, wall=1.2, seat_radius=12.0, inlet_bend=7.0,
                spigot_d=44.0, engagement=50.0, seal_wall=2.0, flange_d=58.0,
                bag_gasket_thickness=2.0, bag_thickness=1.0, adapter_wall=2.4,
                reservoir_clearance=4.0, pitch_margin=1.2,
                adapter_seal_wall=3.0)
# U is the upper D (a fourth above A), voiced by a second unchanged A reed.
VOICES = ("D", "A", "U")
NESTING = ("U", "A", "D")  # innermost to outermost helix
REED = {"D": "D", "A": "A", "U": "A"}
# Seats on an equilateral triangle; each reed is turned so its tongue faces away from the axis.
SEAT_ANGLE = {"D": 270.0, "A": 30.0, "U": 150.0}
# Outward tuning-plug travel beyond each saved reed setting (reed READMEs).
PLUG_TRAVEL = {"D": 6.0, "A": 2.27, "U": 2.27}
# Top-face pitch labels "D", "A" and "D'" sit radially outboard of their seats.
LABEL_ANGLE = SEAT_ANGLE
TRANSITION = math.pi/4
GENERATORS = ("burdon_da_design.py", "burdon_da_build.py", "burdon_da_check.py",
              "burdon_da_export.py")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value):
    return value.Value if hasattr(value, "Value") else value


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def namespace(source, filename):
    tree = ast.parse(source)
    if tree.body and isinstance(tree.body[-1], ast.If):
        tree.body.pop()
    ns = {"__name__": "da_reference_helpers", "__file__": filename}
    exec(compile(tree, filename, "exec"), ns)
    return ns


def sources():
    """Saved source drones, reeds and the standard socket; none of them is modified."""
    result, reeds, hashes = {}, {}, {}
    for voice in VOICES:
        rel = "burdon_D_168Hz/Burdon.FCStd" if voice == "U" else f"burdon_{voice}/Burdon.FCStd"
        path = os.path.join(ROOT, rel)
        hashes[rel] = digest(path)
        doc = App.openDocument(path)
        try:
            if voice in ("A", "U"):
                p = json.loads(doc.Burdon.BuildParameters)
            else:
                ns = namespace(doc.Generator.Text, path)
                p = {key: number(getattr(doc.VarSet, "folded_channel_len"
                                        if key == "channel_len" else key))
                     for key in ns["P"]}
            require(abs(doc.ChannelSpine.Shape.Length-p["channel_len"]) < 1e-4,
                    f"Saved {voice} spine does not match its parameters.")
            result[voice] = p
        finally:
            App.closeDocument(doc.Name)
    for voice in ("D", "A"):
        rel = f"burdon_reed_{voice}/burdon_reed_{voice}.FCStd"
        path = os.path.join(ROOT, rel)
        hashes[rel] = digest(path)
        doc = App.openDocument(path)
        try:
            p = {key: number(getattr(doc.VarSet, key))
                 for key in ("tail_od", "tail_len", "bore_d", "lig_od", "thread_pitch")}
            p["shapes"] = {name: Part.getShape(doc.getObject(name)).copy()
                           for name in ("ReedBody", "Tongue", "Ligature", "Plug")}
            p["reach"] = max(shape.BoundBox.ZMax for shape in p["shapes"].values())
            require(p["tail_od"] == 9.7 and p["tail_len"] == 15 and p["bore_d"] == 8,
                    f"Unexpected existing {voice} reed tail; review the interface.")
            reeds[voice] = p
        finally:
            App.closeDocument(doc.Name)
    rel = "bagpipe_socket/BagPipeSocket.FCStd"
    path = os.path.join(ROOT, rel)
    hashes[rel] = digest(path)
    doc = App.openDocument(path)
    try:
        vs = doc.VarSet
        old = dict(seal_inner_d=number(vs.seal_inner_d), liner_len=number(vs.l_in),
                   radial_interference=number(vs.seal_radial_interference))
    finally:
        App.closeDocument(doc.Name)
    require(old["radial_interference"] == 0, "Standard socket liner is no longer zero-interference.")
    old["insertion"] = result["A"]["spigot_len"]
    require(result["D"]["spigot_len"] == old["insertion"], "Saved drones disagree on socket insertion.")
    result["old_socket"] = old
    return result, reeds, hashes


def references():
    """Source interfaces with the bore profiles and lengths solved in design.json."""
    src, reeds, hashes = sources()
    with open(DESIGN, encoding="utf-8") as handle:
        design = json.load(handle)
    require(design["hashes"] == hashes,
            "Source documents changed since design.json; rerun 'burdon-da.sh design'.")
    refs = {voice: design["voices"][voice] for voice in VOICES}
    refs["baseline_voices"] = design["baseline_voices"]
    refs["previous_voices"] = design["previous_voices"]
    for voice in VOICES:
        for key in ("reed_seat_d", "reed_seat_depth", "spigot_len"):
            require(refs[voice][key] == src[voice][key], f"{voice} design changed the {key} interface.")
    refs["old_socket"] = src["old_socket"]
    reeds = {voice: reeds[REED[voice]] for voice in VOICES}
    return refs, reeds, hashes


def radius_at(s, p):
    inlet = p["reed_seat_depth"]+(p["reed_seat_d"]-p["bore_d"])/2
    t = max(0.0, min(1.0, (s-inlet)/(p["channel_len"]-inlet)))
    return (p["bore_d"]+(p["bore_end_d"]-p["bore_d"])*t)/2


def bezier(p0, p1, p2, p3):
    curve = Part.BezierCurve()
    curve.setPoles([p0, p1, p2, p3])
    return curve.toShape()


def arc_poles(R, a, b, z):
    """Cubic arc poles about the can axis; z gives the four pole heights."""
    q = 4/3*math.tan((b-a)/4)
    p0, p3 = V(R*math.cos(a), R*math.sin(a), 0), V(R*math.cos(b), R*math.sin(b), 0)
    p1, p2 = p0+V(-math.sin(a), math.cos(a), 0)*q*R, p3-V(-math.sin(b), math.cos(b), 0)*q*R
    return [pt+V(0, 0, zz) for pt, zz in zip((p0, p1, p2, p3), z)]


def coil(p, cfg, voice, R, theta, segments, z_feed, pitch, tip, zb):
    """Seat drop, horizontal feed arc, constant-pitch helix and downward bottom outlet.

    Built for a seat at -y heading +x, then turned to the voice's seat angle.
    All coils wind counter-clockwise and descend towards the bottom face."""
    s, b = cfg["seat_radius"], cfg["inlet_bend"]
    require(tip-z_feed-b > p["reed_seat_depth"]+(p["reed_seat_d"]-p["bore_d"])/2+2,
            f"{voice} inlet bend intersects the reed-seat transition.")
    rho = (R*R-b*b-s*s)/(2*(R-s))
    require(rho >= b, f"{voice} feed arc is tighter than the inlet bend.")
    centre = V(b, -s+rho, z_feed)
    a_touch = math.atan2(centre.y, centre.x)
    sweep_feed = (a_touch+math.pi/2) % (2*math.pi)
    mid = -math.pi/2+sweep_feed/2
    edges = [Part.makeLine(V(0, -s, tip), V(0, -s, z_feed+b)),
             Part.Arc(V(0, -s, z_feed+b), V(b-b/math.sqrt(2), -s, z_feed+b-b/math.sqrt(2)),
                      V(b, -s, z_feed)).toShape(),
             Part.Arc(V(b, -s, z_feed), centre+V(rho*math.cos(mid), rho*math.sin(mid), 0),
                      V(R*math.cos(a_touch), R*math.sin(a_touch), z_feed)).toShape()]
    delta = theta/segments
    step = pitch*delta/(2*math.pi)
    qt, qh = math.tan(TRANSITION/4), math.tan(delta/4)
    ramp = step*qt/(2*qh)
    require(abs(z_feed-zb-2*ramp-segments*step) < 1e-7, f"{voice} coil height mismatch.")
    a, z = a_touch, z_feed
    edges.append(bezier(*arc_poles(R, a, a+TRANSITION, (z, z, z-ramp/3, z-ramp))))
    a, z = a+TRANSITION, z-ramp
    for _ in range(segments):
        edges.append(bezier(*arc_poles(R, a, a+delta, (z, z-step/3, z-2*step/3, z-step))))
        a, z = a+delta, z-step
    edges.append(bezier(*arc_poles(R, a, a+TRANSITION, (z, z-2*ramp/3, z-ramp, z-ramp))))
    a, z = a+TRANSITION, z-ramp
    end = V(R*math.cos(a), R*math.sin(a), z)
    tangent = V(-math.sin(a), math.cos(a), 0)
    centre = end-V(0, 0, zb)
    out = centre+tangent*zb
    edges.append(Part.Arc(end, centre+tangent*(zb/math.sqrt(2))+V(0, 0, zb/math.sqrt(2)),
                          out).toShape())
    turn = SEAT_ANGLE[voice]-270
    edges = [e.rotated(V(), V(0, 0, 1), turn) for e in edges]
    out = App.Rotation(V(0, 0, 1), turn).multVec(out)
    return edges, out, dict(radius=R, pitch=pitch, turns=theta/(2*math.pi), feed_z=z_feed,
                            outlet_bend=zb, feed_radius=rho, seat=seat_xy(cfg, voice),
                            outlet=list(out))


def seat_xy(cfg, voice):
    angle = math.radians(SEAT_ANGLE[voice])
    return [cfg["seat_radius"]*math.cos(angle), cfg["seat_radius"]*math.sin(angle)]


def zb_level(cfg, p):
    return p["bore_end_d"]/2+cfg["wall"]


def min_pitch(p, cfg, R):
    pitch = p["bore_end_d"]+cfg["wall"]
    for _ in range(30):
        pitch = (p["bore_end_d"]+cfg["wall"])/math.cos(math.atan(pitch/(2*math.pi*R)))
    return pitch+0.05


def solve(length_of, guess, target):
    x0, x1 = guess, guess*1.02
    f0, f1 = length_of(x0)-target, length_of(x1)-target
    for _ in range(40):
        if abs(f1) < 1e-7:
            return x1
        x0, x1, f0 = x1, x1-f1*(x1-x0)/(f1-f0), f1
        f1 = length_of(x1)-target
    raise ValueError("Coil length did not converge.")


def segments_for(length, R):
    return max(4, round(length/R/(math.pi/4)))


def baseline_plan(refs, cfg):
    """Nest the helices (upper D inside, D outside) and stack their feeds so each outer feed
    passes above the inner coils; the tallest minimum-pitch coil sets the can height."""
    zb = max(zb_level(cfg, refs[v]) for v in VOICES)
    radius, offset, R, drop = {}, {}, cfg["inner_radius"], 0.0
    for inner, outer in zip(NESTING, NESTING[1:]):
        radius[inner] = R
        gap = refs[inner]["bore_end_d"]/2+refs[outer]["bore_end_d"]/2+cfg["wall"]+0.3
        R += gap
    radius[NESTING[-1]] = R
    for inner, outer in reversed(list(zip(NESTING, NESTING[1:]))):
        offset[outer] = drop
        drop += refs[inner]["bore_end_d"]/2+refs[outer]["bore_end_d"]/2+cfg["wall"]+0.3
    offset[NESTING[0]] = drop
    top_voice = refs[NESTING[-1]]
    above = top_voice["bore_end_d"]/2+cfg["wall"]+cfg["engagement"]
    qt = math.tan(TRANSITION/4)
    segments = {v: segments_for(refs[v]["channel_len"]-offset[v]-above, radius[v]) for v in VOICES}

    def feed_at(v, theta, pitch):
        n = segments[v]
        step = pitch*theta/n/(2*math.pi)
        return zb+step*(n+qt/math.tan(theta/n/4))

    def pitch_at(v, theta, z):
        n = segments[v]
        return (z-zb)/(n+qt/math.tan(theta/n/4))*n*2*math.pi/theta

    def length(v, theta, z, pitch):
        tip = z+offset[v]+above
        return Part.Wire(coil(refs[v], cfg, v, radius[v], theta, segments[v], z, pitch,
                              tip, zb)[0]).Length

    floor = {v: min_pitch(refs[v], cfg, radius[v])+cfg["pitch_margin"] for v in VOICES}
    lowest = {}
    for v in VOICES:
        guess = (refs[v]["channel_len"]-offset[v]-above)/radius[v]*0.9
        theta = solve(lambda t: length(v, t, feed_at(v, t, floor[v]), floor[v]),
                      guess, refs[v]["channel_len"])
        lowest[v] = feed_at(v, theta, floor[v])+offset[v]
    z_top = max(lowest.values())
    tip = z_top+above
    result = dict(tip=tip, top=z_top+top_voice["bore_end_d"]/2+cfg["wall"], zb=zb)
    for v in VOICES:
        z = z_top-offset[v]
        guess = (refs[v]["channel_len"]-(tip-z))/radius[v]
        theta = solve(lambda t: length(v, t, z, pitch_at(v, t, z)), guess, refs[v]["channel_len"])
        pitch = pitch_at(v, theta, z)
        require(pitch >= floor[v]-1e-6, v+" coil pitch is below its wall minimum.")
        result[v] = (radius[v], theta, segments[v], z, pitch)
    return result


def previous_plan(refs, cfg):
    """Keep the played upper-D path and its outlet fixed while re-solving D and A."""
    original = baseline_plan(refs["baseline_voices"], cfg)
    result = dict(original)
    result["zb"] = {v: max(original["zb"], zb_level(cfg, refs[v])) for v in VOICES}
    qt = math.tan(TRANSITION/4)
    tip = original["tip"]
    for v in ("D", "A"):
        p = refs[v]
        R, _, _, z, _ = original[v]
        zb = result["zb"][v]
        n = segments_for(p["channel_len"]-(tip-z), R)

        def pitch_at(theta):
            return (z-zb)/(n+qt/math.tan(theta/n/4))*n*2*math.pi/theta

        def length(theta):
            return Part.Wire(coil(p, cfg, v, R, theta, n, z, pitch_at(theta),
                                  tip, zb)[0]).Length

        guess = (p["channel_len"]-(tip-z))/R
        theta = solve(length, guess, p["channel_len"])
        pitch = pitch_at(theta)
        require(pitch >= min_pitch(p, cfg, R)+cfg["pitch_margin"]-1e-6,
                v+" coil pitch is below its wall minimum.")
        result[v] = (R, theta, n, z, pitch)
    return result


def plan(refs, cfg):
    """Keep the previous lower-D path while re-solving the inner two voices."""
    previous = dict(refs["previous_voices"], baseline_voices=refs["baseline_voices"])
    original = previous_plan(previous, cfg)
    result = dict(original)
    result["zb"] = dict(original["zb"])
    qt = math.tan(TRANSITION/4)
    tip = original["tip"]
    for v in ("A", "U"):
        p = refs[v]
        R, _, _, z, _ = original[v]
        # Clear the shifted outlet bends while preserving the lower-D airway.
        if v == "A":
            R -= 0.2
        else:
            R -= 0.5
        zb = result["zb"][v]
        n = segments_for(p["channel_len"]-(tip-z), R)

        def pitch_at(theta):
            return (z-zb)/(n+qt/math.tan(theta/n/4))*n*2*math.pi/theta

        def length(theta):
            return Part.Wire(coil(p, cfg, v, R, theta, n, z, pitch_at(theta),
                                  tip, zb)[0]).Length

        theta = solve(length, (p["channel_len"]-(tip-z))/R, p["channel_len"])
        pitch = pitch_at(theta)
        require(pitch >= min_pitch(p, cfg, R)-1e-6,
                v+" coil pitch is below its wall minimum.")
        result[v] = (R, theta, n, z, pitch)
    return result


def sweep(edges, p):
    pieces, stations = [], []
    distance = 0.0
    frame = V(0, 1, 0)
    transition = p["reed_seat_depth"]+(p["reed_seat_d"]-p["bore_d"])/2
    for edge in edges:
        count = max(2, math.ceil(edge.Length/4))
        offsets = {edge.Length*i/count for i in range(count+1)}
        for s in (p["reed_seat_depth"], transition):
            if distance < s < distance+edge.Length:
                offsets.add(s-distance)
        profiles = []
        for offset in sorted(offsets):
            u = edge.FirstParameter+(edge.LastParameter-edge.FirstParameter)*offset/edge.Length
            centre, tangent = edge.valueAt(u), edge.tangentAt(u)
            frame = frame-tangent*frame.dot(tangent)
            frame.normalize()
            s = distance+offset
            rr = radius_at(s, p)
            profile = Part.Wire(Part.makeCircle(rr))
            profile.Placement = App.Placement(
                centre, App.Rotation(frame, tangent.cross(frame), tangent, "ZXY"))
            profiles.append(profile)
            stations.append((s, centre, tangent, rr))
        piece = Part.Wire([edge]).makePipeShell(profiles, True, False)
        require(piece.isValid() and len(piece.Solids) == 1, "Invalid channel edge sweep.")
        pieces.append(piece)
        distance += edge.Length
    airway = pieces[0].fuse(pieces[1:]).removeSplitter()
    require(airway.isValid() and len(airway.Solids) == 1, "Disconnected swept airway.")
    return airway, stations, pieces


def annulus(outer, inner, height, origin):
    require(outer > inner > 0 and height > 0, "Invalid seal/socket annulus dimensions.")
    return Part.makeCylinder(outer/2, height, origin).cut(
        Part.makeCylinder(inner/2, height+0.002, origin-V(0, 0, 0.001))).removeSplitter()


def engrave(can, layouts, top, band):
    def polygon(points):
        points = [V(x, y, 0) for x, y in points]
        return Part.Face(Part.makePolygon(points+[points[0]]))

    d_outer = polygon([(-2.2, -3.1), (0.8, -3.1), (2.2, -1.7),
                       (2.2, 1.7), (0.8, 3.1), (-2.2, 3.1)])
    d_inner = polygon([(-1.2, -2.1), (0.4, -2.1), (1.2, -1.3),
                       (1.2, 1.3), (0.4, 2.1), (-1.2, 2.1)])
    d_face = d_outer.cut(d_inner)
    a_outer = polygon([(-2.4, -3.1), (0, 3.1), (2.4, -3.1)])
    a_inner = polygon([(-0.7, -0.4), (0, 1.5), (0.7, -0.4)])
    a_bottom = polygon([(-1.05, -3.2), (1.05, -3.2), (0.45, -1.4), (-0.45, -1.4)])
    a_face = a_outer.cut(a_inner).cut(a_bottom)
    prime = polygon([(2.9, 1.7), (3.7, 1.7), (4.2, 3.6), (3.4, 3.6)])
    faces = dict(D=d_face, A=a_face, U=Part.makeCompound([d_face, prime]))
    tools = []
    for voice in VOICES:
        angle = math.radians(LABEL_ANGLE[voice])
        for x, y in ((band*math.cos(angle), band*math.sin(angle)),):
            profile = faces[voice].copy()
            require(profile.isValid(), "Invalid polygonal pitch profile: "+voice)
            profile.translate(V(x, y, top+0.01))
            backing = Part.makeCompound([face.extrude(V(0, 0, -1.21)) for face in profile.Faces])
            require(abs(can.common(backing).Volume-profile.Area*1.2) < 1e-3,
                    "Pitch engraving has insufficient backing: "+voice)
            for face in profile.Faces:
                tool = face.extrude(V(0, 0, -0.41))
                require(tool.isValid(), "Invalid pitch engraving cutter: "+voice)
                tools.append(tool)
    labels = Part.makeCompound(tools)
    result = can.cut(labels).removeSplitter()
    require(result.isValid() and len(result.Solids) == 1, "Invalid engraved can.")
    return result, labels


def socket_shapes(cfg, body_top):
    doc = App.openDocument(os.path.join(ROOT, "bagpipe_socket", "BagPipeSocket.FCStd"))
    try:
        stock = doc.MusetteSocket
        stock.Placement = App.Placement()
        vs = stock.Parameters
        bore = cfg["spigot_d"]+2*cfg["seal_wall"]
        vs.r_in = bore/2-number(vs.eps_loose)
        vs.thickness_solid = 27-vs.r_in.Value
        vs.l_in = cfg["engagement"]
        vs.flange_d = cfg["flange_d"]
        doc.Sketch005.setExpression("Constraints[12]",
                                   "VarSet001.flange_d / 2 - VarSet001.nut_bore_r")
        doc.recompute()
        require(not [o.Name for o in doc.Objects if {"Error", "Invalid"} & set(o.State)],
                "Resized native socket failed to recompute.")
        shapes = {f"Socket{key}": getattr(stock, key).Shape.copy()
                  for key in ("Base", "Washer", "Cap")}
        flange = shapes["SocketBase"].common(
            annulus(cfg["flange_d"], 54.4, cfg["engagement"], V()))
        base_top = flange.optimalBoundingBox(False, False).ZMax
        washer = shapes["SocketWasher"]
        washer.translate(V(0, 0, base_top+cfg["bag_gasket_thickness"]+
                           cfg["bag_thickness"]-washer.optimalBoundingBox(False, False).ZMin))
        cap = shapes["SocketCap"]
        lift = washer.optimalBoundingBox(False, False).ZMax-cap.optimalBoundingBox(False, False).ZMin
        cap.rotate(V(), V(0, 0, 1), 360*lift/number(vs.thread_pitch))
        cap.translate(V(0, 0, lift))
        shapes["BagSeal"] = annulus(cfg["flange_d"], 54.4,
                                   base_top+cfg["bag_gasket_thickness"], V()).cut(
                                       shapes["SocketBase"]).removeSplitter()
        shapes["SocketSeal"] = annulus(bore, cfg["spigot_d"], cfg["engagement"], V())
        for shape in shapes.values():
            shape.translate(V(0, 0, body_top))
        return shapes, dict(thread_d=54.0, thread_pitch=number(vs.thread_pitch),
                            thread_clearance=number(vs.thread_clearance),
                            flange_support_z=base_top+body_top, cap_lift=lift,
                            liner_bore_d=bore)
    finally:
        App.closeDocument(doc.Name)


def adapter_shape(refs, reeds, cfg, top, tip):
    """Old-socket adapter: 3 mm liner bore over the can spigot, reed reservoir, hollow tail."""
    old, w = refs["old_socket"], cfg["adapter_wall"]
    bore = cfg["spigot_d"]+2*cfg["adapter_seal_wall"]
    chamber = bore-2
    reach = max(reeds[v]["reach"]+PLUG_TRAVEL[v] for v in VOICES)
    roof = tip+reach+cfg["reservoir_clearance"]-top
    tail_od = old["seal_inner_d"]
    tail_id = tail_od-4.0  # 2 mm tail wall
    outer = bore/2+w
    cone_in = chamber/2-tail_id/2
    cone_out = outer-tail_od/2
    tail_top = roof+cone_out+old["insertion"]
    profile = [(bore/2, 0), (outer, 0), (outer, roof), (tail_od/2, roof+cone_out),
               (tail_od/2, tail_top), (tail_id/2, tail_top), (tail_id/2, roof+cone_in),
               (chamber/2, roof), (chamber/2, cfg["engagement"]+(bore-chamber)/2),
               (bore/2, cfg["engagement"])]
    points = [V(r, 0, z+top) for r, z in profile]
    face = Part.Face(Part.makePolygon(points+[points[0]]))
    shape = face.revolve(V(), V(0, 0, 1), 360).removeSplitter()
    require(shape.isValid() and len(shape.Solids) == 1, "Invalid reservoir adapter.")
    return shape, dict(bore_d=bore, chamber_d=chamber, roof_z=roof+top, tail_od=tail_od, tail_id=tail_id,
                       tail_start_z=roof+cone_out+top, tail_top_z=tail_top+top,
                       outer_d=2*outer, height=tail_top)


def generate(refs, reeds, cfg):
    pocket = 9.7+2*cfg["seal_wall"]
    require(cfg["seal_wall"] == 2 and cfg["seat_radius"]*math.sqrt(3) >= pocket+cfg["wall"]
            and cfg["seat_radius"]+pocket/2+cfg["wall"] <= cfg["spigot_d"]/2,
            "Require 2 mm seal walls and walled seat pockets on the spigot triangle.")
    require(cfg["adapter_seal_wall"] == 3, "Require a 3 mm adapter seal wall.")
    require(cfg["flange_d"] <= 58 and cfg["spigot_d"]+2*cfg["seal_wall"] < 51,
            "Socket dimensions exceed the retained insertion envelope or thread wall.")
    layout = plan(refs, cfg)
    top, tip = layout["top"], layout["tip"]
    shapes, layouts, stations, pieces = {}, {}, {}, {}
    cutters = []
    for voice in VOICES:
        p, reed = refs[voice], reeds[voice]
        R, theta, n, z_feed, pitch = layout[voice]
        edges, out, info = coil(p, cfg, voice, R, theta, n, z_feed, pitch, tip, layout["zb"][voice])
        spine = Part.Wire(edges)
        require(abs(spine.Length-p["channel_len"]) < 1e-4, f"{voice} length allocation failed.")
        airway, samples, edge_pieces = sweep(edges, p)
        seat = V(*info["seat"], tip)
        pocket = Part.makeCylinder((reed["tail_od"]+2*cfg["seal_wall"])/2,
                                   reed["tail_len"]+0.002, seat-V(0, 0, reed["tail_len"]))
        # Extend the inset cone below its original root, preserving the exposed 45-degree profile.
        transition = Part.makeCone(p["bore_d"]/2-0.001, p["reed_seat_d"]/2,
                                  (p["reed_seat_d"]-p["bore_d"])/2+0.001,
                                  seat-V(0, 0, p["reed_seat_depth"]+
                                         (p["reed_seat_d"]-p["bore_d"])/2+0.001))
        port = Part.makeCylinder(p["bore_end_d"]/2, 2, out+V(0, 0, 0.001), V(0, 0, -1))
        cutter = airway
        for feature, tool in (("pocket", pocket), ("transition", transition), ("outlet", port)):
            previous_volume = cutter.Volume
            cutter = cutter.fuse(tool)
            require(not cutter.isNull(), f"Null {voice} airway after {feature} union.")
            cutter = cutter.removeSplitter()
            require(cutter.isValid() and len(cutter.Solids) == 1,
                    f"Invalid {voice} airway after {feature} union.")
            require(cutter.Volume >= previous_volume-1e-5,
                    f"{voice} {feature} union dropped airway geometry.")
        shapes[f"Spine{voice}"] = spine
        shapes[f"Airway{voice}"] = airway
        shapes[f"Cutter{voice}"] = cutter
        shapes[f"ReedSeal{voice}"] = annulus(reed["tail_od"]+2*cfg["seal_wall"],
                                           reed["tail_od"], reed["tail_len"],
                                           seat-V(0, 0, reed["tail_len"]))
        layouts[voice], stations[voice], pieces[voice] = info, samples, edge_pieces
        cutters.append(cutter)
    reach = max(math.hypot(c.x, c.y)+radius_at(s, refs[v])
                for v in VOICES for s, c, _, _ in stations[v])
    can_radius = math.ceil((reach+cfg["wall"])*10)/10
    outer = Part.makeCylinder(can_radius, top)
    outer = outer.fuse(Part.makeCylinder(cfg["spigot_d"]/2, cfg["engagement"]+0.001,
                                        V(0, 0, top-0.001))).removeSplitter()
    can = outer.cut(Part.makeCompound(cutters)).removeSplitter()
    require(can.isValid() and len(can.Solids) == 1, "Can is not a valid connected solid.")
    shapes["Can"], shapes["Labels"] = engrave(can, layouts, top, (cfg["spigot_d"]/2+can_radius)/2)
    socket, socket_info = socket_shapes(cfg, top)
    shapes.update(socket)
    shapes["Adapter"], adapter_info = adapter_shape(refs, reeds, cfg, top, tip)
    shapes["AdapterSeal"] = annulus(adapter_info["bore_d"], cfg["spigot_d"], cfg["engagement"],
                                    V(0, 0, top))
    return shapes, dict(layouts=layouts, stations=stations, pieces=pieces, body_top=top,
                        tip=tip, socket=socket_info, outer=outer, can_radius=can_radius,
                        adapter=adapter_info)


def add_shape(doc, name, shape, group, visible):
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    obj.Label = PARTS.get(name, name)
    group.addObject(obj)
    obj.Visibility = visible
    return obj


def main():
    refs, reeds, hashes = references()
    cfg = dict(DEFAULTS)
    shapes, info = generate(refs, reeds, cfg)
    from burdon_da_check import validate_geometry
    validate_geometry(shapes, refs, reeds, cfg, info)
    doc = App.newDocument("BurdonDA")
    try:
        doc.Label = "Musette burdon DA"
        vs = doc.addObject("App::VarSet", "VarSet")
        for key, value in cfg.items():
            vs.addProperty("App::PropertyLength", key, "Packaging")
            setattr(vs, key, value)
        for voice in VOICES:
            for key in ("channel_len", "bore_d", "bore_end_d"):
                name = voice+"_"+key
                vs.addProperty("App::PropertyLength", name, "Fixed reference")
                setattr(vs, name, refs[voice][key])
                vs.setEditorMode(name, 1)
        assembly = doc.addObject("App::DocumentObjectGroup", "Assembly")
        tools = doc.addObject("App::DocumentObjectGroup", "ChannelTools")
        for name, shape in shapes.items():
            add_shape(doc, name, shape, assembly if name in PARTS else tools, name in PARTS)
        for name in ("SocketBase", "SocketCap", "SocketWasher"):
            doc.getObject(name).Visibility = False
        text = doc.addObject("App::TextDocument", "Reference")
        text.Text = json.dumps(dict(parameters=refs, hashes=hashes,
                                    layouts=info["layouts"], socket=info["socket"],
                                    can_radius=info["can_radius"], body_top=info["body_top"],
                                    adapter=info["adapter"]), sort_keys=True)
        text = doc.addObject("App::TextDocument", "Design")
        text.Label = "design.json"
        with open(DESIGN, encoding="utf-8") as handle:
            text.Text = handle.read()
        for filename in GENERATORS:
            text = doc.addObject("App::TextDocument", filename[:-3].replace("_", "")+"Generator")
            text.Label = "generator ("+filename+")"
            with open(os.path.join(HERE, filename), encoding="utf-8") as handle:
                text.Text = handle.read()
        doc.recompute()
        from burdon_da_export import export_document
        export_document(doc)
        doc.recompute()
        doc.saveAs(PATH)
    finally:
        App.closeDocument(doc.Name)
    require(all(digest(os.path.join(ROOT, rel)) == value for rel, value in hashes.items()),
            "A source document was modified.")
    from burdon_da_check import check_saved
    check_saved()


if __name__ == "__main__":
    import sys
    sys.path.insert(0, HERE)
    main()
