# Liquid Dumping - the pad's concrete material (procedural, baked to the game texture by export_i3d.py).
# Cement paste with mottling and sand, aggregate stones and air pits, broom finish, wandering slab cracks with
# chipped shoulders and hairlines, grime and dried water lines, tyre tracks and oil in the lane, damp sewage
# staining around the manholes, a mossy weathered border. Coordinates = the pad object's (pad spans x -3..3,
# y -5..2, holes and lane as in stage3_pad_manholes.py). User-approved look: concrete_v3 preview, 2026-12-11.
# Used by stage3_pad_manholes.py (exec'd into its namespace: needs bpy).
import bpy


def concrete_material(HOLES, TIP_Y, name="pad_concrete_cracked"):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; L = nt.links.new
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    P = tc.outputs["Object"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); L(P, sep.inputs[0])
    X, Y = sep.outputs["X"], sep.outputs["Y"]

    def node(t, **kw):
        n = nt.nodes.new(t)
        for k, v in kw.items(): setattr(n, k, v)
        return n

    def inp(n, i, v):
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        elif isinstance(v, tuple): n.inputs[i].default_value = v
        else: L(v, n.inputs[i])

    def M(op, a, b_=None, c=None, clamp=False):
        n = node("ShaderNodeMath", operation=op); n.use_clamp = clamp
        inp(n, 0, a)
        if b_ is not None: inp(n, 1, b_)
        if c is not None: inp(n, 2, c)
        return n.outputs[0]

    def V(op, a, b_):
        n = node("ShaderNodeVectorMath", operation=op); inp(n, 0, a); inp(n, 1, b_)
        return n.outputs["Value"] if op in ("DISTANCE", "LENGTH", "DOT_PRODUCT") else n.outputs["Vector"]

    def noise(vec, scale, detail=6.0, rough=0.5, dist=0.0, out="Fac"):
        n = node("ShaderNodeTexNoise"); L(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough; n.inputs["Distortion"].default_value = dist
        return n.outputs[out]

    def vor(vec, scale, feature="F1", out="Distance", rand=1.0):
        n = node("ShaderNodeTexVoronoi", feature=feature); L(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale; n.inputs["Randomness"].default_value = rand
        return n.outputs[out]

    def ramp(src, a, b_, v0=0.0, v1=1.0):     # smooth step from v0 (at a) to v1 (at b_), scalar
        r = node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); L(src, r.inputs["Value"])
        r.inputs["From Min"].default_value = a; r.inputs["From Max"].default_value = b_
        r.inputs["To Min"].default_value = v0; r.inputs["To Max"].default_value = v1
        return r.outputs["Result"]

    def mix(fac, a, b_):                      # colour mix
        n = node("ShaderNodeMix", data_type="RGBA"); inp(n, "Factor", fac)
        if isinstance(a, tuple): n.inputs[6].default_value = a
        else: L(a, n.inputs[6])
        if isinstance(b_, tuple): n.inputs[7].default_value = b_
        else: L(b_, n.inputs[7])
        return n.outputs[2]

    def mixf(fac, a, b_):                     # scalar mix
        n = node("ShaderNodeMix", data_type="FLOAT"); inp(n, "Factor", fac); inp(n, 2, a); inp(n, 3, b_)
        return n.outputs[0]

    # warped coordinates so cracks wander instead of following straight Voronoi edges
    warp = noise(P, 1.6, 4, 0.5, 0, "Color")
    warp_hf = noise(P, 9.0, 4, 0.6, 0, "Color")
    Pw = V("ADD", P, V("MULTIPLY", V("SUBTRACT", warp, (0.5, 0.5, 0.5)), (0.22, 0.22, 0.0)))
    Pw = V("ADD", Pw, V("MULTIPLY", V("SUBTRACT", warp_hf, (0.5, 0.5, 0.5)), (0.03, 0.03, 0.0)))
    warp2 = noise(P, 7.0, 3, 0.5, 0, "Color")
    Pw2 = V("ADD", P, V("MULTIPLY", V("SUBTRACT", warp2, (0.5, 0.5, 0.5)), (0.03, 0.03, 0.0)))

    # ---- base cement paste: large mottling + medium clouds + fine sand ----
    macro = noise(P, 0.7, 3)
    mid = noise(P, 3.5, 8, 0.6)
    sand = noise(P, 380.0, 2, 0.5)
    tone = M("ADD", M("MULTIPLY", macro, 0.55), M("MULTIPLY", mid, 0.45))
    col = mix(ramp(tone, 0.3, 0.72), (0.085, 0.081, 0.074, 1), (0.175, 0.167, 0.152, 1))
    col = mix(M("MULTIPLY", ramp(sand, 0.35, 0.65), 0.25), col, (0.26, 0.25, 0.235, 1))

    # ---- aggregate: small stones of different colours showing through the worn surface ----
    cell_d = vor(P, 85.0, "F1", "Distance")
    cell_c = vor(P, 85.0, "F1", "Color")
    cs = node("ShaderNodeSeparateColor"); L(cell_c, cs.inputs[0])
    rnd = cs.outputs[0]; rnd2 = cs.outputs[1]
    stone_body = ramp(cell_d, 0.40, 0.26)                       # inside a stone
    wear_show = ramp(noise(P, 2.2, 4), 0.3, 0.7, 0.5, 1.0)     # more stones show where it's worn
    light_st = M("MULTIPLY", M("MULTIPLY", stone_body, ramp(rnd, 0.70, 0.78)), wear_show)
    dark_st = M("MULTIPLY", M("MULTIPLY", stone_body, ramp(rnd, 0.22, 0.14)), wear_show)
    col = mix(M("MULTIPLY", light_st, 0.8), col, mix(ramp(rnd2, 0.3, 0.7), (0.30, 0.285, 0.26, 1), (0.25, 0.22, 0.19, 1)))
    col = mix(M("MULTIPLY", dark_st, 0.85), col, (0.04, 0.038, 0.036, 1))

    # ---- pits / air holes ----
    pit_d = vor(P, 30.0, "F1", "Distance")
    pits = M("MULTIPLY", ramp(pit_d, 0.15, 0.07), ramp(noise(P, 9.0, 2), 0.42, 0.55))
    col = mix(M("MULTIPLY", pits, 0.85), col, (0.03, 0.028, 0.025, 1))

    # ---- broom finish: fine lines running along Y (across the lane, for grip) ----
    bv = V("MULTIPLY", P, (95.0, 2.5, 1.0))
    broom = noise(bv, 1.0, 3, 0.55)

    # ---- cracks: main slab cracks (wandering, varying width, gated) + hairlines ----
    big = vor(Pw, 0.42, "DISTANCE_TO_EDGE")
    width = M("ADD", 0.0015, M("MULTIPLY", noise(P, 3.0, 3), 0.0045))
    gate = ramp(noise(Pw, 0.6, 3), 0.47, 0.52)
    crack_big = M("MULTIPLY", ramp(M("DIVIDE", big, width), 1.0, 0.45), gate)
    # broken, chipped shoulders along the main cracks
    spall = M("MULTIPLY", M("MULTIPLY", ramp(M("DIVIDE", big, width), 7.0, 1.5), gate),
              ramp(noise(P, 16.0, 5, 0.6), 0.42, 0.58))
    hair = vor(Pw2, 1.7, "DISTANCE_TO_EDGE")
    crack_hair = M("MULTIPLY", ramp(hair, 0.0028, 0.0010), ramp(noise(Pw2, 1.3, 3), 0.52, 0.58))
    cracks = M("MAXIMUM", crack_big, M("MULTIPLY", crack_hair, 0.85))
    col = mix(M("MULTIPLY", spall, 0.6), col, (0.2, 0.192, 0.175, 1))    # fresh broken concrete
    # dirt and moss packed into the cracks
    col = mix(cracks, col, mix(ramp(noise(P, 5.0, 4), 0.45, 0.6), (0.01, 0.009, 0.008, 1), (0.025, 0.035, 0.01, 1)))
    # weathering: dirt clouds, fine dirt, dried water tide lines
    grime = ramp(noise(P, 1.2, 8, 0.65), 0.42, 0.75)
    col = mix(M("MULTIPLY", grime, 0.55), col, (0.05, 0.046, 0.039, 1))
    fine_dirt = ramp(noise(P, 14.0, 6, 0.6), 0.5, 0.75)
    col = mix(M("MULTIPLY", fine_dirt, 0.3), col, (0.06, 0.055, 0.047, 1))
    tn = noise(P, 1.8, 5, 0.55)
    tide = M("SUBTRACT", ramp(tn, 0.47, 0.5), ramp(tn, 0.5, 0.53))
    col = mix(M("MULTIPLY", tide, 0.35), col, (0.06, 0.055, 0.045, 1))

    # ---- lane: rubber grime + polish in the wheel paths, oil drips ----
    tr1 = M("ABSOLUTE", M("SUBTRACT", Y, TIP_Y - 0.9)); tr2 = M("ABSOLUTE", M("SUBTRACT", Y, TIP_Y + 0.9))
    tracks = M("MAXIMUM", ramp(tr1, 0.38, 0.12), ramp(tr2, 0.38, 0.12))
    streak = ramp(noise(V("MULTIPLY", P, (0.3, 6.0, 1.0)), 2.5, 6), 0.3, 0.7, 0.35, 1.0)
    tracks = M("MULTIPLY", tracks, streak)
    col = mix(M("MULTIPLY", tracks, 0.55), col, (0.055, 0.052, 0.048, 1))
    lane = ramp(M("ABSOLUTE", M("SUBTRACT", Y, TIP_Y)), 1.6, 1.2)
    oil = M("MULTIPLY", ramp(noise(P, 1.1, 6, 0.6), 0.62, 0.70), lane)
    oil_drip = M("MULTIPLY", ramp(vor(P, 6.0, "F1", "Distance"), 0.16, 0.08), ramp(noise(P, 3.0, 2), 0.6, 0.66))
    oil = M("MAXIMUM", oil, M("MULTIPLY", oil_drip, lane))
    col = mix(M("MULTIPLY", oil, 0.8), col, (0.03, 0.027, 0.022, 1))

    # ---- sewage splash and damp around the manholes ----
    damp = None
    for hx, hy in HOLES:
        d = V("DISTANCE", P, (hx, hy, 0.0))
        dd = ramp(d, 1.15, 0.62)
        damp = dd if damp is None else M("MAXIMUM", damp, dd)
    damp = M("MULTIPLY", damp, ramp(noise(P, 2.4, 6, 0.6), 0.3, 0.6, 0.35, 1.0))
    col = mix(M("MULTIPLY", damp, 0.75), col, (0.05, 0.045, 0.026, 1))
    # splash/drips between the lane and the holes (where the liquid misses)
    splash_zone = M("MULTIPLY", ramp(Y, -2.3, -1.6), ramp(Y, -0.6, -1.0))
    splash = M("MULTIPLY", splash_zone, ramp(noise(P, 4.0, 8, 0.65), 0.56, 0.64))
    col = mix(M("MULTIPLY", splash, 0.7), col, (0.06, 0.048, 0.022, 1))

    # ---- weathered border: darker, mossy, rough ----
    ex = M("SUBTRACT", 3.0, M("ABSOLUTE", X))
    ey = M("MINIMUM", M("SUBTRACT", Y, -5.0), M("SUBTRACT", 2.0, Y))
    edge = ramp(M("MINIMUM", ex, ey), 0.45, 0.0)
    moss = M("MULTIPLY", edge, ramp(noise(P, 3.0, 6, 0.6), 0.45, 0.6))
    col = mix(M("MULTIPLY", edge, 0.35), col, (0.07, 0.066, 0.058, 1))
    col = mix(M("MULTIPLY", moss, 0.7), col, (0.045, 0.06, 0.018, 1))
    # a few moss/lichen spots on the open pad away from the lane
    spots = M("MULTIPLY", M("MULTIPLY", ramp(noise(P, 1.6, 6), 0.66, 0.72), M("SUBTRACT", 1.0, lane)), 0.6)
    col = mix(spots, col, (0.05, 0.065, 0.02, 1))
    L(col, b.inputs["Base Color"])

    # ---- roughness ----
    rough = M("SUBTRACT", 0.9, M("MULTIPLY", tracks, 0.22))
    rough = mixf(M("MULTIPLY", oil, 0.8), rough, 0.42)
    rough = mixf(M("MULTIPLY", damp, 0.6), rough, 0.45)
    L(rough, b.inputs["Roughness"])

    # ---- height -> bump ----
    h = M("MULTIPLY", sand, 0.12)
    h = M("ADD", h, M("MULTIPLY", broom, 0.10))
    h = M("ADD", h, M("MULTIPLY", M("ADD", light_st, dark_st), 0.18))
    h = M("SUBTRACT", h, M("MULTIPLY", pits, 0.8))
    h = M("SUBTRACT", h, M("MULTIPLY", spall, 0.7))
    h = M("SUBTRACT", h, M("MULTIPLY", cracks, 2.0))
    h = M("ADD", h, M("MULTIPLY", mid, 0.25))
    bump = node("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.75
    bump.inputs["Distance"].default_value = 0.004
    L(h, bump.inputs["Height"]); L(bump.outputs["Normal"], b.inputs["Normal"])
    return m
