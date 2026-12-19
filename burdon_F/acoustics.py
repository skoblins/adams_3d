"""Relative pitch and steady laminar resistance proxies for the F prototype."""
import ast
import math


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reed_model(source, parameters, plug_position, plug_cavity_d, chamber_transitions=None):
    tree = ast.parse(source)
    names = {"_A", "_zin", "tongue_props"}
    nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    ns = dict(math=math, P=parameters, plug_position=plug_position,
              plug_cavity_d=plug_cavity_d, chamber_transitions=chamber_transitions)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "reference reed acoustics", "exec"), ns)
    require(names <= ns.keys(), "Reference reed acoustic helpers are missing.")
    return ns


def paired_models(source, reference):
    settings = reference["settings"]
    d = dict(reference["reed"], free_len_nom=settings["d_free_length"],
             lay_tip_gap=settings["d_actual_tip_gap"])
    a = dict(reference["f_reed"], free_len_nom=settings["free_length"],
             lay_tip_gap=settings["actual_tip_gap"])
    # Effective minor bore and 45-degree transitions of the compact CAD chamber.
    cavity = a["thread_d"]-5*math.sqrt(3)/8*a["thread_pitch"]+2*a["thread_offset"]
    transitions = ((a["chamber_d"]-a["bore_d"])/2, (cavity-a["chamber_d"])/2)
    return (reed_model(source, a, settings["plug_position"], cavity, transitions),
            reed_model(source, d, settings["d_plug_position"], 15.0))


# Physical dimensions and reed settings of the F-sharp hardware test.
TESTED_LENGTH = 776.1479052208875
TESTED_BORE = 7.838272699654979
TESTED_OUTLET = 9.580111077356086
TESTED_TONGUE = 0.45
TESTED_TIP_GAP = 1.1
SUCCESSFUL_LENGTH = 832.0515039780024
PROFILE_PERCENT = 30.0
PROFILE_MEAN = (TESTED_BORE+TESTED_OUTLET)/2
PROFILE_INLET = PROFILE_MEAN*(1-PROFILE_PERCENT/200)
PROFILE_OUTLET = PROFILE_MEAN*(1+PROFILE_PERCENT/200)

# Qualitative player reports; exact pitch, uncertainty and playing conditions
# were not supplied. These are observations, not fitted frequency values.
HARDWARE_OBSERVATIONS = (
    dict(channel_len=TESTED_LENGTH, bore_d=TESTED_BORE, bore_end_d=TESTED_OUTLET,
         tongue_t=TESTED_TONGUE, tip_gap=TESTED_TIP_GAP,
         reported_pitch="F#", source="plays ideally F#"),
    dict(channel_len=832.0515039780024, bore_d=TESTED_BORE, bore_end_d=TESTED_OUTLET,
         tongue_t=TESTED_TONGUE, tip_gap=TESTED_TIP_GAP,
         reported_pitch="F", source="perfect result"),
    dict(channel_len=859.5497011956314, bore_d=PROFILE_INLET, bore_end_d=PROFILE_OUTLET,
         tongue_t=TESTED_TONGUE, tip_gap=TESTED_TIP_GAP,
         reported_pitch=None, source="this drone with the reed F plays very well"),
)


def hardware_observation(candidate, model):
    p = model["P"]
    for observation in HARDWARE_OBSERVATIONS:
        if (all(abs(candidate[key]-observation[key]) < 1e-6
                for key in ("channel_len", "bore_d", "bore_end_d"))
                and abs(p["tongue_t"]-observation["tongue_t"]) < 1e-6
                and abs(p["lay_tip_gap"]-observation["tip_gap"]) < 1e-6):
            return dict(observation)
    return None


def playing_model(model):
    return dict(model, P=dict(model["P"], tongue_t=TESTED_TONGUE,
                              lay_tip_gap=TESTED_TIP_GAP))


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
    x = model["plug_position"] if plug_position is None else plug_position
    C, fr, _ = model["tongue_props"](L, rp["tongue_t"], rp)
    require(f > 0 and abs(f-fr) > 1e-6, "Frequency at reed resonance pole.")
    k = 2*math.pi*f/rp["c"]
    win = (rp["window_z0"]+rp["window_z1"])/2
    cavity = model["plug_cavity_d"]
    Z = zin(None, area(cavity), x/1000, k, rp) if x > 0 else None
    downstream = impedance(f, p, model, segments)
    inlet_run, plug_run = model["chamber_transitions"] or (0, 0)
    chamber = rp["chamber_d"]
    require(0 <= inlet_run < win and 0 <= plug_run < rp["table_end"]-win,
            "Reed chamber transitions overlap its window.")
    if model["chamber_transitions"] is not None:
        count = segments//16
        for i in range(count):
            u = (i+0.5)/count
            Z = zin(Z, area(cavity+(chamber-cavity)*u), plug_run/count/1000, k, rp)
            downstream = zin(downstream, area(rp["bore_d"]+(chamber-rp["bore_d"])*u),
                             inlet_run/count/1000, k, rp)
    Z = zin(Z, area(chamber), (rp["table_end"]-win-plug_run)/1000, k, rp)
    downstream = zin(downstream, area(chamber), (win-inlet_run)/1000, k, rp)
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
    require(abs(reference["channel_len"]-876.09593) < 1e-6, "Expected the fixed D reference.")
    model = playing_model(model)
    successful = dict(reference, bore_d=TESTED_BORE, bore_end_d=TESTED_OUTLET,
                      channel_len=SUCCESSFUL_LENGTH)
    target = fundamental(successful, model)
    p = dict(reference, bore_d=PROFILE_INLET, bore_end_d=PROFILE_OUTLET,
             channel_len=SUCCESSFUL_LENGTH)
    fn = lambda length: residual(target, dict(p, channel_len=length), model)
    p["channel_len"] = bisect(fn, SUCCESSFUL_LENGTH*0.8, SUCCESSFUL_LENGTH*1.2)
    require(abs(fn(p["channel_len"])) < 1e-12, "Length solve found an impedance pole.")
    info = verify(reference, p, model, reference_model)
    return p, info


def verify(reference, candidate, model, reference_model=None):
    reference_model = model if reference_model is None else reference_model
    model = playing_model(model)
    successful = dict(candidate, bore_d=TESTED_BORE, bore_end_d=TESTED_OUTLET,
                      channel_len=SUCCESSFUL_LENGTH)
    fd = fundamental(reference, reference_model)
    fa = fundamental(candidate, model)
    successful_f = fundamental(successful, model)
    refined_successful = fundamental(successful, model, 4096)
    refined_a = fundamental(candidate, model, 4096)
    error = 1200*math.log2(fa/successful_f)
    refinement = 1200*math.log2((refined_a/refined_successful)/(fa/successful_f))
    d_resistance = resistance(reference, reference_model["P"])
    f_resistance = resistance(candidate, model["P"])
    ratio = f_resistance/d_resistance
    require(abs(candidate["bore_d"]-PROFILE_INLET) < 1e-9
            and abs(candidate["bore_end_d"]-PROFILE_OUTLET) < 1e-9,
            "Main bore differs from the requested 30% profile.")
    require(abs(error) < 0.1 and abs(refinement) < 0.1,
            "Pitch match or refinement exceeds 0.1 cent.")
    rp, drp = model["P"], reference_model["P"]
    C, fr, closing = model["tongue_props"](rp["free_len_nom"], rp["tongue_t"], rp)
    _, dfr, dclosing = reference_model["tongue_props"](
        drp["free_len_nom"], drp["tongue_t"], drp)
    return dict(reference_model_hz=fd, f_model_hz=fa, frequency_ratio=fa/fd,
                successful_model_hz=successful_f, shift_from_successful_cents=error,
                profile_percent=PROFILE_PERCENT, profile_mean_mm=PROFILE_MEAN,
                hardware_observation=hardware_observation(candidate, model),
                error_cents=error, refinement_cents=refinement,
                reference_resistance_proxy_mm_minus3=d_resistance,
                f_resistance_proxy_mm_minus3=f_resistance, resistance_ratio=ratio,
                reference_reed_resonance_hz=dfr, reed_resonance_hz=fr,
                reference_closing_pressure_cmH2O=dclosing/98.0665,
                closing_pressure_cmH2O=closing/98.0665,
                closing_pressure_ratio=closing/dclosing, reed_compliance=C)
