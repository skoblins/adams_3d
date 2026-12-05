"""D3 and G3/A3 musette burdon with an internal D spiral and interchangeable wax-tuned outlet tubes.

The one-piece head is a circular cylinder with a 40 mm round socket spigot. The D spiral rises
through a tangent-matched curved turn into a vertical top-face outlet; its pipe has a matching inlet
window through the plug wall. The G/A channel runs directly to its own top-face outlet. The twin reed uses 0.6 mm nominal tongues (D 9 x 38 mm, G/A 6.5 x 33 mm) and 1.2 mm lay-tip gaps;
all other reed, ligature and socket geometry is retained. Outlet lengths
use the current acoustic model and require physical tuning.
"""
import math
import FreeCAD as App
import Part

V = App.Vector
SLIDE_CLEARANCE = 0.2
TUBE_WALL = 0.9
NOTE = lambda m: 440.0 * 2 ** ((m - 69) / 12)
D3_HZ, G3_HZ, A3_HZ = NOTE(50), NOTE(55), NOTE(57)
RHO, E_PETG, RHO_PETG = 1.2, 1.9e9, 1270.0
_AREA_CACHE = {}

P = dict(
    R=32.8, H=13.0, wall=1.2, wall_out=2.0, top_chamfer=0.4, bottom_fillet=2.0,
    hex_vertex_angle_deg=114.0, seat_chamfer=0.1,
    spigot_r=14.05, spigot_len=40.0, tip_chamfer=0.8, seat_depth=10.0, socket_bore_d=28.4,
    c=347.0, model_offset_cents=-358.3704060406013,
    outlet_insert=8.0, outlet_z=5.0, D_turn_run=7.0,
    D3_pipe_stem=0.01, G3_pipe_stem=10.2, spiral_taper_min=1.0,
    spiral=dict(r_inner=9.4, r_outer=24.0, turns=1.4, z=5.2),
    D=dict(d=8.0, tube_od=8.0 + 2 * TUBE_WALL,
           cav=8.0 + 2 * TUBE_WALL + 2 * SLIDE_CLEARANCE,
           seat_d=10.0, nipple_od=9.6,
           tongue=dict(w=9.0, t=0.7, wl=4.5, h0=1.2, total=38.0, table_total=40.0, L_nom=28.0, L_min=22.0, L_max=34.0,
                       variants=(0.6, 0.8, 0.9, 1.0)),
           window=(24.5, 42.5)),
    G=dict(d=6.0, tube_od=6.0 + 2 * TUBE_WALL,
           cav=6.0 + 2 * TUBE_WALL + 2 * SLIDE_CLEARANCE,
           seat_d=8.0, nipple_od=7.6,
           tongue=dict(w=6.5, t=0.7, wl=3.5, h0=1.2, total=33.0, table_total=33.0, L_nom=22.0, L_min=17.0, L_max=27.0,
                       variants=(0.6, 0.7, 0.8)),
           window=(13.5, 27.5)),
    reed=dict(body_r=11.5, shoulder_r=13.5, shoulder_len=3.0, table=dict(D=9.0, G=7.8), z_end=47.5, cap=2.0,
              septum=(-0.9, 0.3), chamber_r=10.3, chamber_x=(7.2, -6.0),
              z_ch=dict(D=(1.0, 44.0), G=(1.0, 29.5)),
              roof_deg=45.0, relief_deg=45.0, bore_end=1.0,
              nipple_len=10.0, lig_od=26.2, lig_h=6.0, lig_preload=0.15, lig_gap=16.8),
    seats=dict(D=(5.2, 0.0), G=(-5.2, 0.0)),
)

def _A(d):
    return math.pi * (d / 2000) ** 2

def _zin(ZL, S, l, k, c):
    Zc = RHO * c / S
    t = math.tan(k * l)
    if ZL is None:
        return -1j * Zc / t
    return Zc * (ZL + 1j * Zc * t) / (Zc + 1j * ZL * t)

def tongue_props(L, t, T):
    w = T['w'] * 1e-3
    I = w * (t * 1e-3) ** 3 / 12
    C = (T['wl'] * 1e-3) ** 2 * (L * 1e-3) ** 5 / (20 * E_PETG * I)
    fr = 0.5596 * math.sqrt(E_PETG * I / (RHO_PETG * w * t * 1e-3)) / (L * 1e-3) ** 2
    pc = 8 * E_PETG * I * T['h0'] * 1e-3 / (T['wl'] * 1e-3 * (L * 1e-3) ** 4)
    return C, fr, pc

def freq(closed, opened, d_out, C, fr, c):
    def resid(f):
        k = 2 * math.pi * f / c
        Z = None
        for d, l in reversed(closed):
            Z = _zin(Z, _A(d), l / 1000, k, c)
        Z2 = 1j * RHO * c / _A(d_out) * k * 0.82 * d_out / 2000
        for d, l in reversed(opened):
            Z2 = _zin(Z2, _A(d), l / 1000, k, c)
        return (1 / Z + 1 / Z2 + 1j * 2 * math.pi * f * C / (1 - (f / fr) ** 2)).imag
    f, prev = 40.0, resid(40.0)
    while f < 300:
        f2 = f + 0.1
        r = resid(f2)
        if (r < 0) != (prev < 0) and abs(r) < 1e3:
            a, b = f, f2
            for _ in range(60):
                m = (a + b) / 2
                a, b = (m, b) if (resid(m) < 0) == (resid(a) < 0) else (a, m)
            return (a + b) / 2
        f, prev = f2, r

def cents(f, ref):
    return 1200 * math.log2(f / ref)

def bisect(fn, a, b, target):
    fa, fb = fn(a), fn(b)
    if not min(fa, fb) <= target <= max(fa, fb):
        raise ValueError('Tuning target %.6f is outside endpoint frequencies %.6f, %.6f' % (target, fa, fb))
    for _ in range(60):
        m = (a + b) / 2
        fm = fn(m)
        if (fm > target) == (fa > target):
            a, fa = m, fm
        else:
            b = m
    return (a + b) / 2

def reed_chambers(P):
    """Cross-section areas of the two reed chambers (mm2)."""
    Rd = P['reed']
    key = (Rd['chamber_r'], Rd['septum'], Rd['chamber_x'])
    if key in _AREA_CACHE:
        return _AREA_CACHE[key]
    disc = Part.Face(Part.Wire(Part.makeCircle(Rd['chamber_r'])))
    xs0, xs1 = Rd['septum']
    bD = Part.makeBox(Rd['chamber_x'][0] - xs1, 20, 1, V(xs1, -10, -0.5))
    bG = Part.makeBox(xs0 - Rd['chamber_x'][1], 20, 1, V(Rd['chamber_x'][1], -10, -0.5))
    _AREA_CACHE[key] = dict(D=disc.common(bD).Area, G=disc.common(bG).Area)
    return _AREA_CACHE[key]

def chamber_span(v, P):
    """x range of a voice's reed chamber (the septum separates the two)."""
    Rd = P['reed']
    return (Rd['septum'][1], Rd['chamber_x'][0]) if v == 'D' else (Rd['chamber_x'][1], Rd['septum'][0])

def roof_levels(v, P):
    """(ridge z, z where the gable roof starts) of a chamber; the roof walls lean roof_deg from vertical."""
    Rd = P['reed']
    xa, xb = chamber_span(v, P)
    z_ridge = Rd['z_ch'][v][0]
    return z_ridge, z_ridge + (xb - xa) / 2 / math.tan(math.radians(Rd['roof_deg']))

def twin_reed(P):
    Rd, D, G = P['reed'], P['D'], P['G']
    rb, rs, zs = Rd['body_r'], Rd['shoulder_r'], Rd['shoulder_len']
    z1 = zs + (rs - rb)                       # end of shoulder cone = D tongue root step
    zcap = Rd['z_end'] - Rd['cap']            # G tongue root step
    outer = Part.makeCylinder(rs, zs).fuse(Part.makeCone(rs, rb, rs - rb, V(0, 0, zs)))
    outer = outer.fuse(Part.makeCylinder(rb, Rd['z_end'] - z1, V(0, 0, z1)))
    outer = outer.makeChamfer(0.5, [e for e in outer.Edges if abs(e.BoundBox.ZMin - Rd['z_end']) < 1e-6])
    for v in 'DG':
        x, y = P['seats'][v]
        n = Part.makeCylinder(P[v]['nipple_od'] / 2, Rd['nipple_len'] + 0.5, V(x, y, -Rd['nipple_len']))
        n = n.makeChamfer(0.3, [e for e in n.Edges if abs(e.BoundBox.ZMax + Rd['nipple_len']) < 1e-6])
        outer = outer.fuse(n)
    # chambers
    cav = []
    for v in 'DG':
        xa, xb = chamber_span(v, P)
        zc0, zc1 = Rd['z_ch'][v]
        z_ridge, z_roof = roof_levels(v, P)
        # chamber = prism with a gable roof, cut to the round chamber wall; the roof walls lean roof_deg from vertical
        prof = Part.makePolygon([V(xa, 0, zc1), V(xb, 0, zc1), V(xb, 0, z_roof), V((xa + xb) / 2, 0, z_ridge),
                                 V(xa, 0, z_roof), V(xa, 0, zc1)])
        wedge = Part.Face(prof).extrude(V(0, 2 * Rd['chamber_r'] + 2, 0))
        wedge.translate(V(0, -Rd['chamber_r'] - 1, 0))
        cav.append(wedge.common(Part.makeCylinder(Rd['chamber_r'], zc1 - z_ridge + 2, V(0, 0, z_ridge - 1))))
        x, y = P['seats'][v]
        rb_ = P[v]['d'] / 2
        bore = Part.makeCylinder(rb_, Rd['nipple_len'] + 0.5 + Rd['bore_end'], V(x, y, -Rd['nipple_len'] - 0.5))
        bore = bore.fuse(Part.makeCone(rb_, 0, rb_, V(x, y, Rd['bore_end'])))      # 45 deg cone: no flat ceiling over the bore
        if v == 'D':
            # keep one wall thickness between the bore pocket and the relief slope of the D table end
            k = 1 / math.tan(math.radians(Rd['relief_deg']))
            zl = lambda xx: z1 - P['wall'] * math.sqrt(1 + k * k) - k * (xx - Rd['table']['D'])
            tri = Part.Face(Part.makePolygon([V(-30, 0, zl(-30)), V(40, 0, zl(40)), V(-30, 0, -40), V(-30, 0, zl(-30))]))
            tri = tri.extrude(V(0, 20, 0)); tri.translate(V(0, -10, 0))
            bore = bore.common(tri)
        cav.append(bore)
    inner = cav[0].fuse(cav[1:])
    body = outer.cut(inner)

    # tables with lay curves
    def table_cut(sign, zr, ztip, zlay, h0, ov, dt):
        """sign=+1: D on +x, root at low z.  sign=-1: G on -x, root at high z.
        The end that faces the shoulder falls away at relief_deg from vertical (no flat ledge in the print)."""
        k = 1 / math.tan(math.radians(Rd['relief_deg']))          # z drop per mm of x
        pts = []
        n = 24
        if sign > 0:
            pts = [(dt, zr), (dt, zlay)]
            for i in range(1, n + 1):
                z = zlay + (ztip - zlay) * i / n
                u = (z - zlay) / (ztip - zlay)
                pts.append((dt - h0 * (2 * u + u * u) / 3, z))
            pts += [(dt - h0, ztip + ov), (rs + 1, ztip + ov), (rs + 1, zr - k * (rs + 1 - dt))]
        else:
            pts = [(dt, zr), (dt, zlay)]
            for i in range(1, n + 1):
                z = zlay - (zlay - ztip) * i / n
                u = (zlay - z) / (zlay - ztip)
                pts.append((dt - h0 * (2 * u + u * u) / 3, z))
            pts += [(dt - h0, ztip - ov), (rs + 1, ztip - ov - k * (rs + 1 - (dt - h0))), (rs + 1, zr)]
        poly = Part.makePolygon([V(sign * px, 0, pz) for px, pz in pts] + [V(sign * pts[0][0], 0, pts[0][1])])
        sol = Part.Face(poly).extrude(V(0, 2 * rs + 2, 0))
        sol.translate(V(0, -rs - 1, 0))
        return sol
    TD, TG = D['tongue'], G['tongue']
    zD_tip = z1 + TD['table_total']
    zG_tip = zcap - TG['table_total']
    zD_lay = zD_tip - TD['L_min']
    zG_lay = zG_tip + TG['L_min']
    tD = table_cut(+1, z1, zD_tip, zD_lay, TD['h0'], 1.0, Rd['table']['D'])
    tG = table_cut(-1, zcap, zG_tip, zG_lay, TG['h0'], 1.0, Rd['table']['G'])
    walls = dict(D=tD.distToShape(inner)[0], G=tG.distToShape(inner)[0])
    body = body.cut(tD).cut(tG)
    # windows
    for v, sign in (('D', 1), ('G', -1)):
        ww = P[v]['tongue']['wl']
        za, zb = P[v]['window']
        x0 = 2.0 if sign > 0 else -rs - 1
        slot = Part.makeBox(rs - 1, ww, zb - za - ww, V(x0, -ww / 2, za + ww / 2))
        for zc in (za + ww / 2, zb - ww / 2):
            slot = slot.fuse(Part.makeCylinder(ww / 2, rs - 1, V(x0, 0, zc), V(1, 0, 0)))
        body = body.cut(slot)
    body = body.removeSplitter()
    geo = dict(z1=z1, zcap=zcap, zD_tip=zD_tip, zG_tip=zG_tip, zD_lay=zD_lay, zG_lay=zG_lay, table_walls=walls,
               chamber_area=reed_chambers(P))
    return body, geo

def tongue(T, t):
    L, w = T['total'], T['w']
    b = Part.makeBox(w, L, t, V(-w / 2, 0, 0))
    tip = [e for e in b.Edges if abs(e.BoundBox.ZMax - e.BoundBox.ZMin - t) < 1e-6 and abs(e.BoundBox.YMin - L) < 1e-6]
    return b.makeFillet(min(1.5, w / 3), tip)

def ligature(P, v):
    Rd = P['reed']
    ri, ro, h = Rd['body_r'], Rd['lig_od'] / 2, Rd['lig_h']
    ring = Part.makeCylinder(ro, h).cut(Part.makeCylinder(ri, h))
    xpad = Rd['table'][v] + P[v]['tongue']['t'] - Rd['lig_preload']
    pad = Part.makeCylinder(ri, h).common(Part.makeBox(ri, 2 * ri, h, V(xpad, -ri, 0)))
    ring = ring.fuse(pad)
    g = Rd['lig_gap']
    ring = ring.cut(Part.makeBox(ro, g, h, V(-ro - 0.1, -g / 2, 0))).removeSplitter()
    if v == 'G':
        ring.rotate(V(0, 0, 0), V(0, 0, 1), 180)
    return ring

def _cylinder_between(a, b, radius):
    delta = b - a
    if delta.Length <= 1e-9:
        raise ValueError("Airway segment has zero length")
    return Part.makeCylinder(radius, delta.Length, a, delta.normalize())


def spiral_points(P, count=500):
    coil = P["spiral"]
    theta_max = coil["turns"] * 2 * math.pi
    radial_step = (coil["r_outer"] - coil["r_inner"]) / theta_max
    return [
        V((coil["r_inner"] + radial_step * theta) * math.cos(theta),
          (coil["r_inner"] + radial_step * theta) * math.sin(theta), coil["z"])
        for i in range(count + 1)
        for theta in (theta_max * i / count,)
    ]


def _d_turn_poles(P, start, tangent):
    # Retain the established D channel turn direction while changing only the body shell.
    phase = math.radians(P.get("hex_vertex_angle_deg", 114.0) + 30.0)
    normals = [V(math.cos(phase + i * math.pi / 3),
                  math.sin(phase + i * math.pi / 3), 0) for i in range(6)]
    normal = max(normals, key=lambda n: start.x * n.x + start.y * n.y)
    edge = V(-normal.y, normal.x, 0)
    if tangent.dot(edge) < 0:
        edge = edge * -1
    run = P["D_turn_run"]
    rise = P["H"] - P["spiral"]["z"]
    end = start + edge * run + V(0, 0, rise)
    handle = 0.5522847498
    return [start, start + tangent * (handle * run),
            end - V(0, 0, handle * rise), end], end


def spiral_wire_and_channel(P):
    points = spiral_points(P)
    curve = Part.BSplineCurve()
    curve.interpolate(points)
    coil_wire = Part.Wire([curve.toShape()])
    tangent = curve.tangent(curve.LastParameter)[0]
    poles, end = _d_turn_poles(P, points[-1], tangent)
    turn_curve = Part.BezierCurve()
    turn_curve.setPoles(poles)
    turn_wire = Part.Wire([turn_curve.toShape()])

    start_tangent = curve.tangent(curve.FirstParameter)[0]
    coil_profile = Part.Wire(
        Part.makeCircle(P["D"]["d"] / 2, points[0], start_tangent))
    coil = coil_wire.makePipeShell([coil_profile], True, True)
    turn_profile = Part.Wire(
        Part.makeCircle(P["D"]["d"] / 2, points[-1], tangent))
    transition = turn_wire.makePipeShell([turn_profile], True, True)
    channel = coil.fuse(transition)
    wire = Part.Wire([curve.toShape(), turn_curve.toShape()])
    points.append(end)
    return wire, channel, points, transition


def voice_frequency(v, extension, spiral_length=0.0, tail=(), outlet_bore=None):
    Vv = P[v]
    T = Vv["tongue"]
    area = reed_chambers(P)[v]
    dc = 2 * math.sqrt(area / math.pi)
    zw = sum(Vv["window"]) / 2
    z1 = P["reed"]["z_ch"][v][1]
    z0 = sum(roof_levels(v, P)) / 2
    if v == "D":
        z_seat = -P["spigot_len"] + P["seat_depth"]
        z_precoil = -20.0
        inlet = math.hypot(P["spiral"]["r_inner"] - P["seats"]["D"][0], z_precoil - z_seat)
        inlet += P["spiral"]["z"] - z_precoil
        path = inlet + spiral_length
    else:
        inlet = math.hypot(P["seats"]["G"][0], P["spigot_len"] - P["seat_depth"])
        path = inlet + P["outlet_z"] + P["outlet_insert"]
    closed = [(dc, z1 - zw)]
    opened = [(dc, zw - z0), (Vv["d"], z0 + P["reed"]["nipple_len"]), (Vv["d"], path)]
    if extension > 0:
        opened.append((Vv["d"], extension))
    opened.extend(tail)
    C, fr, _ = tongue_props(T["L_nom"], T["t"], T)
    f = freq(closed, opened, outlet_bore or Vv["d"], C, fr, P["c"])
    return f * 2 ** (P["model_offset_cents"] / 1200)


def planar_outlet(note, P, body_path, transition, d_point):
    """Compact planar spiral, open tip, and single wax tuning hole."""
    voice = note[0]
    throat = P[voice]["d"]
    Z = V(0,0,1)
    rail = 7.0
    stem = P["D3_pipe_stem"] if note == "D3" else P["G3_pipe_stem"]
    # Aim the two coils away from each other in the assembled instrument.
    heading = math.radians(125 if note == "D3" else 305)
    X = V(math.cos(heading), math.sin(heading), 0)
    Y = Z.cross(X)
    p = V(d_point.x, d_point.y, P["H"]) if voice == "D" else V(0,0,P["H"])

    def layout(b, turns):
        end_angle = math.tau * turns
        # A smooth 1.65 mm relief at the first return protects the inlet elbow;
        # all later windings have only 11.6 mm radial pitch.
        def radial(a):
            u = max(0., min(1., (a-3.1)/3.0))
            return (5.81 + 11.6*a/math.tau + 1.65*u**3*(10+u*(-15+6*u)),
                    11.6/math.tau + 1.65*30*u*u*(1-u)**2/3)

        land = b/2 + 1.0
        outer = land
        r0, pitch = 5.81, 11.6
        elbow = 5.55
        taper = max(P["spiral_taper_min"], (b-throat)/2)
        k = pitch / (2*math.pi)
        # Rotate the Archimedean spiral so its inlet tangent is exactly +X.
        rot = -math.atan2(r0,k)
        c, s = math.cos(rot), math.sin(rot)
        begin = p + X*elbow + Z*(stem+taper+elbow)
        spiral = []
        for i in range(129):
            a = i*end_angle/128
            r,_ = radial(a)
            u, v = r*math.cos(a)-r0, r*math.sin(a)
            spiral.append(begin + X*(c*u-s*v) + Y*(s*u+c*v))
        def tandem(a):
            r,k = radial(a)
            return (X*(c*(k*math.cos(a)-r*math.sin(a))-s*(k*math.sin(a)+r*math.cos(a)))+
                    Y*(s*(k*math.cos(a)-r*math.sin(a))+c*(k*math.sin(a)+r*math.cos(a))))
        curve = Part.BSplineCurve()
        curve.interpolate(Points=spiral, Parameters=[i*end_angle/128 for i in range(129)],
                          InitialTangent=tandem(0), FinalTangent=tandem(end_angle), Scale=False)
        edge = curve.toShape()
        return taper, elbow, outer, land, edge

    b = 8.0
    def estimate(turns):
        taper, elbow, _, _, edge = layout(b, turns)
        flare = [(throat+(b-throat)*(i+0.5)/8, taper/8) for i in range(8)]
        return voice_frequency(voice, stem, body_path,
            flare + [(b, elbow*math.pi/2+edge.Length+rail)], b)
    # D is already flat at the shortest full turn; more turns make it flatter.
    # G is lengthened to the nominal covered-hole target if possible.
    turns = 1.0 if note == "D3" else bisect(estimate, 1.0, 2.0, G3_HZ)
    taper, elbow, outer, land, edge = layout(b, turns)
    q = p+Z*(stem+taper)
    start = edge.valueAt(edge.FirstParameter)
    end = edge.valueAt(edge.LastParameter)
    tangent = edge.tangentAt(edge.LastParameter)
    tip = end+tangent*rail
    seat = p-Z*P["outlet_insert"]
    collar_r = P[voice]["tube_od"]/2+1.5
    # Matched frames and circular profiles at each joint. Build the hollow shell
    # directly, so the 360-degree bore has no boolean seams between its sections.
    elbow_profiles = []
    for i in range(25):
        a = i*math.pi/48
        elbow_profiles.append((q+X*(elbow*(1-math.cos(a)))+Z*(elbow*math.sin(a)),
                               (Z*math.cos(a)+X*math.sin(a)), Z*math.sin(a)-X*math.cos(a)))
    coil_profiles = [(edge.valueAt(edge.FirstParameter+(edge.LastParameter-edge.FirstParameter)*i/96),
                      edge.tangentAt(edge.FirstParameter+(edge.LastParameter-edge.FirstParameter)*i/96),Z)
                     for i in range(97)]
    def circle(profile, radius):
        center, axis, radial = profile
        wire = Part.Wire(Part.makeCircle(radius))
        wire.Placement = App.Placement(center, App.Rotation(radial,axis.cross(radial),axis,"ZXY"))
        return wire
    def section(center):
        return center,Z,-X
    def side(profiles, radii):
        wires = [circle(pr,r) for pr,r in zip(profiles,radii)]
        if profiles is coil_profiles:
            loft = Part.Wire([edge]).makePipeShell(wires[:1],True,True)
        else:
            loft = Part.makeLoft(wires, True, len(wires)==2, False, 3)
        faces = [f for f in loft.Faces if not isinstance(f.Surface, Part.Plane)]
        return faces
    def ring(profile, r1, r2):
        return Part.Face(circle(profile,r1)).cut(Part.Face(circle(profile,r2))).Faces[0]
    plug_r = P[voice]["tube_od"]/2
    segments = (
        ([section(p),section(p+stem*Z)], [collar_r,collar_r], [throat/2,throat/2]),
        ([section(p+stem*Z),elbow_profiles[0]], [collar_r,outer], [throat/2,b/2]),
        (elbow_profiles,[outer]*25,[b/2]*25),
        (coil_profiles,[outer]*97,[b/2]*97),
        ([coil_profiles[-1],(tip,tangent,Z)], [land,land], [b/2,b/2]),
    )
    faces=[]
    for profiles,outside,inside in segments:
        faces.extend(side(profiles,outside))
        ins=side(profiles,inside)
        for f in ins:
            f.reverse()
        faces.extend(ins)
    elbow_edge=Part.Arc(elbow_profiles[0][0],elbow_profiles[12][0],elbow_profiles[-1][0]).toShape()
    # Measure nonlocal centerline clearance, including the inlet elbow and tip.
    def sub(lo, hi):
        return edge.Curve.toShape(lo, hi)
    portions = [sub(i*edge.LastParameter/40, (i+1)*edge.LastParameter/40)
                for i in range(40)]
    return_line = Part.makeLine(end, tip)
    separation = [elbow_edge.distToShape(sub(1.5*math.pi, edge.LastParameter))[0] - 10]
    excluded = math.ceil(4.5*40/edge.LastParameter)
    for i, portion in enumerate(portions):
        for j in range(i+excluded+1, 40):
            separation.append(portion.distToShape(portions[j])[0] - 10)
        if i < 40-excluded-1:
            separation.append(portion.distToShape(return_line)[0] - 10)
    spacing = min(separation)
    assert spacing >= 1.0, (note, spacing)
    plug=Part.makeCylinder(plug_r,P["outlet_insert"],seat).cut(
         Part.makeCylinder(throat/2,P["outlet_insert"]+0.2,seat-Z*0.1))
    if voice=="D":
        plug=plug.cut(transition)
        assert plug.common(transition).Volume<1e-6
    faces.extend(f for f in plug.Faces if not (abs(f.BoundBox.ZMin-p.z)<1e-6 and abs(f.BoundBox.ZMax-p.z)<1e-6))
    shoulder=ring(section(p),collar_r,plug_r)
    shoulder.reverse()
    faces.extend([shoulder, ring((tip,tangent,Z),land,b/2)])
    shell=Part.Shell(faces)
    assert shell.isClosed(),note
    tube=Part.makeSolid(shell)
    if tube.Volume<0:
        tube.reverse()
    assert not tube.isInside(end+tangent,1e-5,False),note
    # Cut from the bore center towards +Z only, avoiding the opposite wall.
    hole_center = tip - tangent * 5.0
    cutter = Part.makeCylinder(1.5, 6.0, hole_center, Z)
    tube = tube.cut(cutter)
    assert tube.isValid() and len(tube.Solids) == 1, note
    assert not tube.isInside(hole_center + Z*4.5, 1e-5, False)
    assert tube.isInside(hole_center - Z*4.5, 1e-5, False)
    for point,axis,normal in coil_profiles[2:-2:3]:
        for i in range(8):
            ang=i*math.tau/8
            n=normal*math.cos(ang)+axis.cross(normal)*math.sin(ang)
            assert not tube.isInside(point+n*(b/2-0.15),1e-5,False)
            assert tube.isInside(point+n*(b/2+0.94),1e-5,False)
    r0,k=5.81,11.6/(2*math.pi)
    bend_r=min(elbow,(r0*r0+k*k)**1.5/(r0*r0+2*k*k))
    assert bend_r > outer+0.5, (note,bend_r,outer)
    fixed=stem+taper+elbow*math.pi/2+edge.Length+rail
    return tube, None, dict(fixed=fixed, bore=b, coil_length=edge.Length,
        turn_degrees=360*turns, bend_radius=bend_r, axis=tuple(tangent),
        bed_z=start.z+outer, coil_z=start.z, near_turn_air_gap=spacing,
        hole_center=tuple(hole_center), hole_axis=tuple(Z),
        hole_diameter=3., hole_tip_distance=5.,
        coil_envelope=2*(r0+11.6*turns+1.65+outer),
        pitch=[estimate(turns)]*3)


def tuning_outlet(note, P, body_path, transition, d_point):
    if note != "A3":
        return planar_outlet(note, P, body_path, transition, d_point)
    # Preserve the A3 model target with no sleeve by solving its actual open path.
    bore = P["G"]["d"]
    fixed = bisect(lambda length: voice_frequency("G", length, body_path, []),
                   0.0, 400.0, A3_HZ)
    p = V(0,0,P["H"])
    zdir = V(0,0,1)
    tip = p + zdir*fixed
    seat = p-zdir*P["outlet_insert"]
    outer = Part.makeCylinder(P["G"]["tube_od"]/2, P["outlet_insert"]+0.08, seat)
    outer = outer.fuse(Part.makeCylinder(P["G"]["tube_od"]/2+1.5, 0.8, p))
    outer = outer.fuse(Part.makeCylinder(bore/2+1.2, fixed, p))
    bore_cut = Part.makeCylinder(bore/2, fixed+P["outlet_insert"]+0.16, seat-zdir*0.08)
    tube = outer.cut(bore_cut)
    hole_center = tip-zdir*5.
    tube = tube.cut(Part.makeCylinder(1.5, 6., hole_center, V(1,0,0)))
    assert fixed - 5.0 - 1.5 > 0.8, "hole must stay above collar and seal"
    assert tube.isValid() and len(tube.Solids)==1
    assert not tube.isInside(hole_center+V(3.6,0,0),1e-5,False)
    assert tube.isInside(hole_center-V(3.6,0,0),1e-5,False)
    f = voice_frequency("G", fixed, body_path, [])
    return tube, None, dict(fixed=fixed, bore=bore, coil_length=0,
        turn_degrees=0, hole_center=tuple(hole_center), hole_axis=(1.,0.,0.),
        hole_diameter=3., hole_tip_distance=5., pitch=[f]*3)


def d_counterbore_roof(P, port):
    """Keep the printable blind tip below the unchanged D plug/window."""
    radius = P["D"]["cav"] / 2
    floor = P["spiral"]["z"] - P["D"]["d"] / 2
    crown_h = 0.3
    floor_top = floor + crown_h
    crown_r = radius - (port.z - floor - crown_h)
    blend = 0.45
    if not (0 < crown_r <= 1.65 and port.z > floor_top and blend < radius):
        raise ValueError("D counterbore roof must leave a printable small crown")

    # A circular fillet starts tangent to the port wall and meets the lower
    # straight taper tangentially; this removes the abrupt airflow-facing rim.
    def tangent_error(angle):
        r_end = radius - blend * (1 - math.cos(angle))
        z_end = port.z - blend * math.sin(angle)
        return (r_end - crown_r) - math.tan(angle) * (z_end - floor_top)

    lo, hi = math.radians(1), math.radians(89)
    flo, fhi = tangent_error(lo), tangent_error(hi)
    if flo * fhi > 0:
        raise ValueError("Cannot match the D counterbore blend to its taper")
    for _ in range(60):
        mid = (lo + hi) / 2
        fm = tangent_error(mid)
        if flo * fm <= 0:
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
    angle = (lo + hi) / 2

    p0 = V(radius, 0, port.z)
    p1 = V(radius - blend * (1 - math.cos(angle)), 0,
           port.z - blend * math.sin(angle))
    pm = V(radius - blend * (1 - math.cos(angle / 2)), 0,
           port.z - blend * math.sin(angle / 2))
    base = V(crown_r, 0, floor_top)
    bottom = V(0, 0, floor)
    top = V(0, 0, port.z)
    arc = Part.Arc(p1, pm, p0).toShape()
    profile = Part.Wire((Part.makeLine(bottom, base),
                         Part.makeLine(base, p1), arc,
                         Part.makeLine(p0, top),
                         Part.makeLine(top, bottom)))
    roof = Part.Face(profile).revolve(V(0, 0, 0), V(0, 0, 1), 360)
    roof.translate(V(port.x, port.y, 0))
    return roof.removeSplitter()


def _bezier_edge(poles):
    curve = Part.BezierCurve()
    curve.setPoles(poles)
    return curve.toShape()


def _rising_bore(start, end, radius, tail=()):
    """Sweep a circular bore, vertical and centre-matched at both ends."""
    dz = end.z - start.z
    up = V(0, 0, 1)
    if dz <= 0:
        raise ValueError("Airway transition must rise")
    edge = _bezier_edge([start, start + up * (dz / 3),
                         end - up * (dz / 3), end])
    profile = Part.Wire(Part.makeCircle(radius, start, up))
    # Corrected Frenet transport avoids frame flips at the S-bend inflection.
    return Part.Wire([edge, *tail]).makePipeShell([profile], True, False)


def _ga_outlet(P):
    """Smooth circular expansion below the full-depth G/A plug clearance."""
    r, R = P["G"]["d"] / 2, P["G"]["cav"] / 2
    z1 = P["outlet_z"]
    z0 = z1 - 3.0
    z2 = P["H"] + 1
    a, b = V(r, 0, z0), V(R, 0, z1)
    c, d = V(R, 0, z2), V(0, 0, z2)
    e = V(0, 0, z0)
    ramp = _bezier_edge([a, a + V(0, 0, 1), b - V(0, 0, 1), b])
    profile = Part.Wire([ramp, Part.makeLine(b, c), Part.makeLine(c, d),
                         Part.makeLine(d, e), Part.makeLine(e, a)])
    return Part.Face(profile).revolve(V(0, 0, 0), V(0, 0, 1), 360)


def body_shape(P, spiral_channel, spiral_points_, spiral_wire):
    # Circular face-down head; R is the outside radius.
    R, H = P["R"], P["H"]
    body = Part.makeCylinder(R, H, V(0, 0, 0))
    body = body.makeFillet(P["bottom_fillet"], [e for e in body.Edges if abs(e.BoundBox.ZMax) < 1e-6 and e.Length > 1])
    body = body.makeChamfer(P["top_chamfer"], [e for e in body.Edges if abs(e.BoundBox.ZMin - H) < 1e-6 and e.Length > 1])
    spigot = Part.makeCylinder(P["spigot_r"], P["spigot_len"] + 1, V(0, 0, -P["spigot_len"]))
    spigot = spigot.makeChamfer(P["tip_chamfer"], [e for e in spigot.Edges if abs(e.BoundBox.ZMax + P["spigot_len"]) < 1e-6])
    body = body.fuse(spigot)
    cuts = []
    for v in ("D", "G"):
        sx, sy = P["seats"][v]; Vv = P[v]; r, rs = Vv["d"] / 2, Vv["seat_d"] / 2
        seat_z = -P["spigot_len"] + P["seat_depth"]; c = P["seat_chamfer"]
        cuts.extend((Part.makeCylinder(rs, P["seat_depth"] + 1, V(sx, sy, -P["spigot_len"] - 1)), Part.makeCone(rs + c, rs, c, V(sx, sy, -P["spigot_len"])), Part.makeCone(rs, r, rs - r, V(sx, sy, seat_z))))
    # Start on the circular ends of the reed-seat tapers, not partway
    # through them. Butt-joining oblique cylinders here or at the risers
    # exposes semicircular planar caps to the flow.
    def seat_end(voice):
        x, y = P["seats"][voice]
        v = P[voice]
        return V(x, y, -P["spigot_len"] + P["seat_depth"] +
                 (v["seat_d"] - v["d"]) / 2)

    up = V(0, 0, 1)
    d_start = spiral_points_[0]
    coil_edge = spiral_wire.Edges[0]
    d_tangent = coil_edge.tangentAt(coil_edge.FirstParameter)
    # Compact elbow: keep the outer side of the swept bore inside
    # the spigot/head corner, while meeting the existing coil tangentially.
    bend_start = d_start - d_tangent * 4.21 - V(1.20, 0, 4.86)
    elbow = _bezier_edge([bend_start, bend_start + up * 1.82,
                          d_start - d_tangent * 3.97 + V(-0.31, 0, -1.60),
                          d_start - d_tangent * 2.82 + V(0.11, 0, -0.97),
                          d_start - d_tangent * 1.91, d_start])
    d_input = _rising_bore(seat_end("D"), bend_start, P["D"]["d"] / 2, (elbow,))
    d_end=spiral_points_[-1];d_outlet_point=V(d_end.x,d_end.y,P["outlet_z"])
    d_outlet=_cylinder_between(d_end,d_outlet_point,P["D"]["d"]/2)
    d_port=Part.makeCylinder(P["D"]["cav"]/2,H-P["outlet_z"]+1,d_outlet_point)
    d_port=d_port.fuse(d_counterbore_roof(P, d_outlet_point)).removeSplitter()
    d_cut = d_input.fuse(spiral_channel).fuse(d_outlet).fuse(d_port).fuse(cuts[0]).fuse(cuts[1]).fuse(cuts[2]).removeSplitter()
    g_body_point = V(0, 0, 0)
    g_input = _rising_bore(seat_end("G"), g_body_point, P["G"]["d"] / 2)
    g_riser = Part.makeCylinder(P["G"]["d"]/2, P["outlet_z"] - 3.0, g_body_point)
    g_cut = g_input.fuse(g_riser).fuse(_ga_outlet(P)).fuse(cuts[3]).fuse(cuts[4]).fuse(cuts[5]).removeSplitter()
    if any(not cut.isValid() or len(cut.Solids) != 1 for cut in (d_cut, g_cut)):
        raise ValueError("Both airways must form connected, valid cutters")
    return body.cut(d_cut.fuse(g_cut)).removeSplitter(),d_cut,g_cut


def mark_pitch(body, P, pipes, airways):
    doc = App.ActiveDocument
    if doc is None or doc.getObject("PitchLabelGenerator") is None or doc.getObject("PitchFontGenerator") is None:
        raise ValueError("The musette document must contain the embedded pitch and font generators.")
    pitch = {"__name__": "pitch_label_library"}
    exec(compile(doc.PitchLabelGenerator.Text, "embedded pitch_labels.py", "exec"), pitch)
    font = dict(App=App, Part=Part)
    exec(compile(doc.PitchFontGenerator.Text, "embedded pitch font", "exec"), font)
    return pitch["top_pitch"](body, "D G/A", font["label_faces"], P["H"], (0, 0), P["R"],
                              Part.makeCompound(list(pipes.values())+list(airways.values())))


def build(P, with_pitch=True):
    wire, spiral_channel, points, transition_channel = spiral_wire_and_channel(P)
    spiral_length = wire.Length
    body, d_cut, g_cut = body_shape(P, spiral_channel, points, wire)
    outlets = {note: tuning_outlet(note, P, spiral_length, transition_channel, points[-1])
               for note in ("D3", "A3", "G3")}
    pipes = {note: items[0] for note, items in outlets.items()}
    if with_pitch:
        body = mark_pitch(body, P, pipes, dict(D=d_cut, G=g_cut))
    outlet_specs = {note: items[2] for note, items in outlets.items()}
    tuning = {note + "_extension": spec["fixed"] for note, spec in outlet_specs.items()}
    reed, reed_geo = twin_reed(P)
    tongues = {(v, t): tongue(P[v]["tongue"], t)
               for v in "DG" for t in P[v]["tongue"]["variants"]}
    ligatures = {v: ligature(P, v) for v in "DG"}
    pitch_checks = {note: spec["pitch"][1] for note, spec in outlet_specs.items()}
    radial_pitch = (P["spiral"]["r_outer"] - P["spiral"]["r_inner"]) / P["spiral"]["turns"]
    clearance = dict(
        passage_overlap=d_cut.common(g_cut).Volume,
        passage_wall=d_cut.distToShape(g_cut)[0],
        coil_to_G_wall=spiral_channel.distToShape(g_cut)[0],
        turn_wall=radial_pitch - P["D"]["d"],
        port_wall=P["R"]-math.hypot(points[-1].x, points[-1].y)-P["D"]["cav"]/2-P["top_chamfer"],
        floor_wall=P["spiral"]["z"] - P["D"]["d"] / 2,
    )
    valid = dict(body=body.isValid(), spiral=spiral_channel.isValid(),
                 reed=reed.isValid(),
                 **{"pipe_" + k: s.isValid() for k, s in pipes.items()})
    solids = dict(body=len(body.Solids), spiral=len(spiral_channel.Solids),
                  reed=len(reed.Solids),
                  **{"pipe_" + k: len(s.Solids) for k, s in pipes.items()})
    pipe_interference = {k: body.common(s).Volume for k, s in pipes.items()}
    reed_acoustics = {
        v: dict(zip(("Veq_cm3", "reed_fr_Hz", "p_close_cmH2O"),
                    (lambda C, fr, pc: (round(C * RHO * P["c"] ** 2 * 1e6, 2),
                                        round(fr), round(pc / 98.1, 1)))(
                                            *tongue_props(P[v]["tongue"]["L_nom"],
                                                          P[v]["tongue"]["t"], P[v]["tongue"]))))
        for v in "DG"
    }
    return dict(
        body=body, airways=dict(D=d_cut, G=g_cut), pipes=pipes, reed=reed, reed_geo=reed_geo, tongues=tongues,
        ligatures=ligatures, spiral=spiral_channel, spiral_wire=wire, P=P,
        info=dict(tuning=tuning, outlet_specs=outlet_specs, pitches=pitch_checks, coil_length=spiral_length,
                  clearance=clearance, valid=valid, solids=solids,
                  reed_acoustics=reed_acoustics, pipe_interference=pipe_interference),
    )


if __name__ == '__main__':
    _res = build(P)
    for _key, _value in _res['info'].items():
        print(_key, _value)
