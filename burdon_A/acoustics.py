"""Relative pitch and steady laminar resistance proxies for the A prototype."""
import ast
import math


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reed_model(source, parameters):
    tree = ast.parse(source)
    names = {"_A", "_zin", "tongue_props", "tuning_ranges"}
    nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    ns = {"math": math, "P": parameters}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "reference reed acoustics", "exec"), ns)
    require(names <= ns.keys(), "Reference reed acoustic helpers are missing.")
    return ns


def taper_integral(length, first, last, power):
    require(length >= 0 and first > 0 and last > 0, "Invalid channel integral dimensions.")
    if abs(first-last) < 1e-10:
        return length/first**power
    return length*(first**(1-power)-last**(1-power))/((power-1)*(last-first))


def resistance(p, rp):
    transition = (p["reed_seat_d"]-p["bore_d"])/2
    main = p["channel_len"]-p["reed_seat_depth"]-transition
    require(transition > 0 and main > 0, "Invalid seat transition/channel length.")
    return (p["reed_seat_depth"]/rp["bore_d"]**4
            +taper_integral(transition, p["reed_seat_d"], p["bore_d"], 4)
            +taper_integral(main, p["bore_d"], p["bore_end_d"], 4))


def impedance(f, p, model, segments):
    rp, area, zin = model["P"], model["_A"], model["_zin"]
    k = 2*math.pi*f/rp["c"]
    first, last = p["bore_d"], p["bore_end_d"]
    transition = (p["reed_seat_d"]-first)/2
    main = p["channel_len"]-p["reed_seat_depth"]-transition
    require(main > 0 and transition > 0, "Invalid channel dimensions.")
    Z = 1j*rp["rho"]*rp["c"]/area(last)*k*0.82*last/2000
    for i in reversed(range(segments)):
        Z = zin(Z, area(first+(last-first)*(i+0.5)/segments), main/segments/1000, k, rp)
    for i in reversed(range(segments//16)):
        count = segments//16
        diameter = p["reed_seat_d"]+(first-p["reed_seat_d"])*(i+0.5)/count
        Z = zin(Z, area(diameter), transition/count/1000, k, rp)
    return zin(Z, area(rp["bore_d"]), p["reed_seat_depth"]/1000, k, rp)


def residual(f, p, model, segments=1024, free_length=None, plug_position=None):
    rp, area, zin = model["P"], model["_A"], model["_zin"]
    L = rp["free_len_nom"] if free_length is None else free_length
    x = sum(model["tuning_ranges"](rp)[0])/2 if plug_position is None else plug_position
    C, fr, _ = model["tongue_props"](L, rp["tongue_t"], rp)
    require(f > 0 and abs(f-fr) > 1e-6, "Frequency at reed resonance pole.")
    k = 2*math.pi*f/rp["c"]
    win = (rp["window_z0"]+rp["window_z1"])/2
    Z = zin(None, area(15), x/1000, k, rp) if x > 0 else None
    Z = zin(Z, area(rp["chamber_d"]), (rp["table_end"]-win)/1000, k, rp)
    downstream = zin(impedance(f, p, model, segments), area(rp["chamber_d"]), win/1000, k, rp)
    return (1/Z+1/downstream+1j*2*math.pi*f*C/(1-(f/fr)**2)).imag


def bisect(fn, lo, hi):
    a, b = fn(lo), fn(hi)
    require(math.isfinite(a) and math.isfinite(b) and a*b < 0, "No finite bracketed root.")
    for _ in range(42):
        mid = (lo+hi)/2
        value = fn(mid)
        require(math.isfinite(value), "Non-finite root residual.")
        if a*value <= 0:
            hi = mid
        else:
            lo, a = mid, value
    return (lo+hi)/2


def fundamental(p, model, segments=1024, free_length=None, plug_position=None):
    rp = model["P"]
    L = rp["free_len_nom"] if free_length is None else free_length
    require(L > 0 and segments >= 16 and segments % 16 == 0, "Invalid reed length or segment count.")
    _, fr, _ = model["tongue_props"](L, rp["tongue_t"], rp)
    fn = lambda f: residual(f, p, model, segments, free_length, plug_position)
    # Check roots below the reed pole, rejecting impedance poles by their residual.
    for i in range(10, math.floor(fr*0.99)):
        if fn(i)*fn(i+1) < 0:
            root = bisect(fn, i, i+1)
            if abs(fn(root)) < 1e-12:
                return root
    raise ValueError("No finite fundamental below the reed resonance.")


def solve(reference, model, reference_model=None):
    reference_model = model if reference_model is None else reference_model
    require(abs(reference["channel_len"]-876.09593) < 1e-6, "Expected the fixed D reference.")
    fd = fundamental(reference, reference_model)
    target = fd*1.5
    rd = resistance(reference, reference_model["P"])

    def candidate(scale):
        p = dict(reference, bore_d=reference["bore_d"]*scale,
                 bore_end_d=reference["bore_end_d"]*scale)
        transition = (p["reed_seat_d"]-p["bore_d"])/2
        fixed_resistance = (p["reed_seat_depth"]/model["P"]["bore_d"]**4
                            +taper_integral(transition, p["reed_seat_d"], p["bore_d"], 4))
        main = (rd-fixed_resistance)/taper_integral(1, p["bore_d"], p["bore_end_d"], 4)
        require(main > 0, "No positive channel length at the requested resistance.")
        p["channel_len"] = p["reed_seat_depth"]+transition+main
        return p

    fn = lambda s: residual(target, candidate(s), model)
    intervals = [(0.6+i/100, 0.6+(i+1)/100) for i in range(40)]
    roots = [bisect(fn, lo, hi) for lo, hi in intervals if fn(lo)*fn(hi) < 0]
    roots = [root for root in roots if abs(fn(root)) < 1e-12]
    require(len(roots) == 1, "Ambiguous A diameter scale resonance.")
    scale = roots[0]
    p = candidate(scale)
    info = verify(reference, p, model, reference_model)
    info["diameter_scale"] = scale
    return p, info


def verify(reference, candidate, model, reference_model=None):
    reference_model = model if reference_model is None else reference_model
    fd = fundamental(reference, reference_model)
    fa = fundamental(candidate, model)
    refined_d = fundamental(reference, reference_model, 4096)
    refined_a = fundamental(candidate, model, 4096)
    error = 1200*math.log2(fa/fd/1.5)
    refinement = 1200*math.log2((refined_a/refined_d)/(fa/fd))
    d_resistance = resistance(reference, reference_model["P"])
    a_resistance = resistance(candidate, model["P"])
    ratio = a_resistance/d_resistance
    require(abs(error) < 0.1 and abs(refinement) < 0.1, "A/D pitch ratio or refinement exceeds 0.1 cent.")
    require(abs(ratio-1) < 0.001, "Steady resistance proxy differs by more than 0.1%.")
    rp, drp = model["P"], reference_model["P"]
    C, fr, closing = model["tongue_props"](rp["free_len_nom"], rp["tongue_t"], rp)
    _, dfr, dclosing = reference_model["tongue_props"](
        drp["free_len_nom"], drp["tongue_t"], drp)
    return dict(reference_model_hz=fd, a_model_hz=fa, frequency_ratio=fa/fd,
                error_cents=error, refinement_cents=refinement,
                reference_resistance_proxy_mm_minus3=d_resistance,
                a_resistance_proxy_mm_minus3=a_resistance, resistance_ratio=ratio,
                reference_reed_resonance_hz=dfr, reed_resonance_hz=fr,
                reference_closing_pressure_cmH2O=dclosing/98.0665,
                closing_pressure_cmH2O=closing/98.0665,
                closing_pressure_ratio=closing/dclosing, reed_compliance=C)
