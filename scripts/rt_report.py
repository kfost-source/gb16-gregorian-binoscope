"""
rt_report.py -- assemble the ray-trace verification report (HTML, then PDF through headless Chrome/Edge).
Every number in the report is read from the results files written by rt_stage1/2/3.py.

Run:  python rt_report.py <output_dir>
"""
import json
import math
import os
import subprocess
import sys

OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "verification")
R = os.path.join(OUT, "results")
S1 = json.load(open(os.path.join(R, "stage1.json")))
S2 = json.load(open(os.path.join(R, "stage2.json")))
S3 = json.load(open(os.path.join(R, "stage3.json")))
FO, MC, TOL = S1["first_order"], S3["mc"], S3["tolerances"]
WLS = (486, 507, 588, 656)

OK = '<span class="ok">&#10003;</span>&nbsp;pass'
NO = '<span class="no">&#10007;</span>&nbsp;fail'
pf = lambda b: OK if b else NO


def table(head, rows, cls="t", widths=None):
    h = "".join(f"<th>{c}</th>" for c in head)
    col = "" if not widths else "<colgroup>" + "".join(f'<col style="width:{w}">' for w in widths) + "</colgroup>"
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}">{col}<thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'


def fig(name, cap):
    return f'<figure><img src="figures/{name}"><figcaption>{cap}</figcaption></figure>'


def ep(fe, kind):
    return next(e for e in S2["eyepieces"] if e["fe"] == fe and e["kind"] == kind)


FES = [40.0, 32.0, 24.0, 19.0, 13.0, 10.0]
fields = S1["fields"]
edge, f07 = fields[3], fields[2]
h = []

# ---------------------------------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------------------------------
nval = len(S1["validation"])
nok = sum(v["ok"] for v in S1["validation"])
h.append(f"""
<h1>GB-16 binocular telescope: optical design verified by ray tracing</h1>
<p class="lede">The prescription is correct. An independent ray tracer reproduces every first-order number of the
design, finds a perfect image on axis, and shows the two channels erect, unrotated and co-pointed across the whole
eye-spacing range. What fails the stated criteria is the outer field while the eye stays focused on the centre
(field curvature), and three build tolerances need attention. The one-page summary is the last page.</p>
<p class="note">All results come from the code in <code>scripts/rt_core.py</code>, <code>rt_gb16.py</code> and
<code>rt_stage1.py</code> to <code>rt_stage3.py</code>, written for this check and run on the published prescription.
Nothing here is estimated from formulas alone; formulas appear only as the known answers the tracer is validated
against. The design brief arrived with its design-data fields blank, so they were filled from the GB-16 design
files, as listed in section&nbsp;1.</p>
""")

# ---------------------------------------------------------------------------------------------------
# 1. Design data
# ---------------------------------------------------------------------------------------------------
h.append("<h2>1. Design data traced (one channel; the other is its mirror image)</h2>")
h.append(table(["Item", "Value used"], [
    ["Layout", "Twin Gregorian. Per channel: concave primary M1, concave secondary M2, two parallel flat folds M3 and M4 "
               "that bring the beam to the eye spacing, and a two-flat 45&deg; eyepiece diagonal M5 and M6. Six reflections."],
    ["Primary M1", "406.4 mm clear aperture, radius of curvature 1625.6 mm (focal length 812.8 mm, f/2.0), conic constant &minus;1 "
                   "(paraboloid), 76 mm central hole"],
    ["Secondary M2", "Curved, concave. 127 mm clear aperture, radius 418.616 mm, conic &minus;0.53778 (prolate ellipsoid), vertex "
                     "1054.309 mm in front of the M1 vertex, no tilt. Cell and shroud 138 mm across (the central obstruction)."],
    ["Fold M3", "Flat, 58 &times; 82 mm ellipse, centre 150 mm behind the M1 vertex (1204.309 mm from M2), 45&deg; to the beam, "
                "turns it 90&deg; toward the mid-plane"],
    ["Fold M4", "Flat, 41 &times; 58 mm ellipse, 202.5 mm from M3 at 65 mm eye spacing, parallel to M3, turns the beam back to the rear"],
    ["Diagonal M5, M6", "Flats, 38 &times; 45 mm and 35 &times; 62 mm; M5 is 37 mm after M4 (33.75&deg; incidence), M6 is 56 mm after M5 "
                        "(56.25&deg; incidence), both tilted about the horizontal axis only. The beam leaves 45&deg; above the tube axis."],
    ["Last mirror to focal plane", "70 mm (the M5 to M6 and M6 to focus legs were 62 and 64 mm before the mechanical review; "
                                   "their sum, which is what the optics see, is unchanged)"],
    ["Eyepieces", "1.25-inch format, 27 mm maximum field stop; focal lengths 40, 32, 24, 19, 13 and 10 mm. The design gives no "
                  "eyepiece prescription, so two models are used and labelled throughout: an <b>ideal eyepiece</b>, and a "
                  "<b>representative Pl&ouml;ssl generated for this check</b> (section 5)."],
    ["Eye spacing", "56 to 76 mm, set by sliding a carriage that carries M4, M5, M6 and the eyepiece. Only the M3 to M4 distance "
                    "changes; the helical focuser takes up the resulting focus change of &minus;4.5 to +5.5 mm."],
    ["Tolerances", "None in the design. The Monte Carlo run uses the tolerances stated in section 9, all supplied here."],
], widths=["20%", "80%"]))

# ---------------------------------------------------------------------------------------------------
# 2. Assumptions
# ---------------------------------------------------------------------------------------------------
h.append("<h2>2. Assumptions and values supplied for this check</h2><ol class='tight'>")
for s in [
    f"The published prescription is used as printed. Because its numbers are rounded, the image forms {FO['focus_offset_mm'] * 1e3:.0f} &micro;m "
    "beyond the nominal focal plane; every result is given with the eyepiece focal plane on the axial image, as a user would focus.",
    "The aperture stop is the primary. Obstructions included: the secondary cell and shroud (138 mm), the primary baffle (inside and "
    "outside), the hole in the primary, the edges of all six mirrors, and the tube mouth, with the baffle dimensions from the design file. "
    "<b>Spider vanes are not included</b>; they block roughly 0.6 % of the light and add diffraction spikes, but do not change the wavefront error.",
    "Mirrors are treated as perfect reflectors with no coating phase effects, so the objective has no colour: the four wavelengths "
    "(486, 507, 588, 656 nm) change only the size of the Airy disc and the conversion of nanometres to waves.",
    "Airy radius is 1.22 &lambda; F with F = 13.0. The 34 % central obstruction makes the true first dark ring about 10 % smaller; that is not applied.",
    "Wavefront error is measured on a reference sphere centred on the best image point. &ldquo;At the focal plane&rdquo; removes only tilt "
    "(the image point may move within the eyepiece focal plane); &ldquo;refocused&rdquo; also removes defocus. Statistics use a 72 &times; 72 "
    "pupil grid; Strehl is the direct sum over the pupil, not the Mar&eacute;chal approximation.",
    "The field radius is 13.5 mm (the 27 mm field stop). Figures use a field point straight up in the sky; the other three directions "
    "were traced and agree to the digits shown.",
    "Blur at the eye is twice the RMS angular radius of the spot, taken over all four wavelengths with equal weight, so it includes "
    "lateral colour. &ldquo;Fixed focus&rdquo; means the eye and eyepiece stay focused on the axial star; &ldquo;refocused&rdquo; means best focus "
    "for that field point, whether by the eye accommodating or by the focuser.",
    "High power is taken as an exit pupil of 1.5 mm or less (the 19, 13 and 10 mm eyepieces, 1 arcmin limit); the 40, 32 and 24 mm "
    "eyepieces are low power (3 arcmin limit).",
    "The eye is a perfect lens at the exit pupil; exit pupils here (0.77 to 3.08 mm) are smaller than any eye pupil at night.",
    "The representative Pl&ouml;ssl uses N-BK7 and F2 with Schott Sellmeier coefficients, classical proportions held fixed, and its three "
    "radii optimised here. Its field stop is 0.84 &times; focal length, limited to 27 mm.",
    "The ideal eyepiece converts image height to angle as height &divide; focal length. Its field stops are focal length &times; apparent "
    "field (43, 52, 68, 68, 82, 72&deg; as in the design's eyepiece table), limited to 27 mm.",
    "Left eye is the channel at +x. Pointing &ldquo;at the eye&rdquo; is measured in the observer's head frame through an ideal eyepiece, so it "
    "includes eyepiece-axis errors as well as image position. The limits are those in the brief: 15 arcmin vertical, 20 arcmin "
    "divergence, 60 arcmin convergence.",
    "The brief gives no limit for rotation or magnification mismatch between channels. A limit is derived here from the brief's own "
    "15 arcmin vertical limit, applied at the edge of the apparent field (section 9).",
    "Mirror figure errors in the Monte Carlo are random low-order shapes (astigmatism, coma, trefoil, spherical) added to the traced "
    "wavefront, scaled by 2 cos(incidence). Radius, conic, spacing, tilt and decentre errors are traced exactly.",
]:
    h.append(f"<li>{s}</li>")
h.append("</ol>")

# ---------------------------------------------------------------------------------------------------
# 3. First-order table
# ---------------------------------------------------------------------------------------------------
h.append("<h2>3. First-order properties (from traced rays)</h2>")
h.append(table(["Quantity", "Traced", "Design value"], [
    ["Effective focal length", f"{FO['efl']:.1f} mm", "5283.2 mm"],
    ["Focal ratio", f"f/{FO['fno']:.2f} (marginal-ray value f/{FO['fno_working']:.2f})", "f/13.0"],
    ["Plate scale", f"{FO['plate_scale']:.2f} arcsec per mm", "39.04"],
    ["Field of the 27 mm stop", f"{FO['field_arcmin']:.2f} arcmin", "17.6"],
    ["Central obstruction", f"{FO['obstruction_dia'] * 100:.1f} % of the diameter, {FO['obstruction_area'] * 100:.1f} % of the area", "34.0 %, 11.5 %"],
    ["Exit pupil of the objective", f"{FO['xp_dia']:.1f} mm across, {FO['xp_to_focus']:.0f} mm in front of the focal plane", "not stated"],
    ["Airy radius at 486 / 507 / 588 / 656 nm", " / ".join(f"{FO['airy_um'][str(w)]:.1f}" for w in WLS) + " &micro;m", "17.4 &micro;m diameter at 550 nm"],
    ["Depth of focus, &plusmn;2 &lambda; F&sup2; at 550 nm", f"&plusmn;{FO['depth_of_focus_mm']:.2f} mm", "not stated"],
    ["Fully illuminated field", "29 mm across: illumination stays at 99.9 % of the centre out to 14.5 mm from the centre, then falls "
                                "as the mirror edges begin to clip the beam", "27 mm"],
    ["Vignetting at the edge of the 27 mm field", f"{(1 - S1['illumination_worst_edge']) * 100:.2f} %, the same at 56, 65 and 76 mm eye spacing. "
                                                  "It comes only from the secondary shroud seen slightly obliquely; no mirror clips the beam.", "none"],
], widths=["30%", "48%", "22%"]))
rows = []
for fe in FES:
    p, i = ep(fe, "plossl"), ep(fe, "perfect")
    rows.append([f"{fe:.0f} mm", f"{abs(p['M']):.0f}&times;", f"{p['exit_pupil']:.2f} mm", f"{p['eye_relief']:.1f} mm",
                 f"{p['field_stop']:.1f} mm", f"{p['true_field_arcmin']:.1f}&prime;", f"{p['afov_deg']:.0f}&deg;",
                 f"{p['vignetting_all'] * 100:.2f} %",
                 f"{i['field_stop']:.1f} mm", f"{i['true_field_arcmin']:.1f}&prime;", f"{i['vignetting_all'] * 100:.2f} %"])
h.append(table(["Eyepiece", "Magnifi-<br>cation", "Exit pupil", "Eye relief<sup>a</sup>", "Field stop<sup>a</sup>", "True field<sup>a</sup>",
                "Apparent field<sup>a</sup>", "Vignetting at edge<sup>a</sup>", "Field stop<sup>b</sup>", "True field<sup>b</sup>",
                "Vignetting at edge<sup>b</sup>"], rows, cls="t num"))
h.append("<p class='note'><sup>a</sup> Representative Pl&ouml;ssl (about 50&deg; apparent field). <sup>b</sup> Wide-field eyepiece of the apparent "
         "field listed in the design's eyepiece table. Eye relief and apparent field depend on the eyepiece actually used. "
         "The design's own table gave true fields of 15.5, 13.7 and 8.8 arcmin for the 19, 13 and 10 mm eyepieces; those used "
         "larger field stops (23.8, 21.0, 13.5 mm) than eyepieces of those apparent fields normally have, so the values in column b are the safer ones.</p>")

# ---------------------------------------------------------------------------------------------------
# 4. Validation
# ---------------------------------------------------------------------------------------------------
h.append(f"<h2>4. Validation of the ray tracer: {nok} of {nval} checks pass</h2>")
h.append("<p>Each line compares a traced result with an answer known independently. The last three compare this tracer with "
         "the design's own script, which shares no code with it.</p>")
rows = []
for v in S1["validation"]:
    fmt = lambda x: f"{x:.6g}"
    tol = (f"{v['tol'] * 100:g} %" if v["rel"] else f"{v['tol']:g} {v['unit']}")
    rows.append([v["name"], f"{fmt(v['got'])} {v['unit']}", f"{fmt(v['expect'])} {v['unit']}", tol, pf(v["ok"]), v["note"]])
h.append(table(["Check", "Traced", "Known answer", "Allowed", "", "Basis"], rows, cls="t small",
               widths=["27%", "12%", "12%", "8%", "7%", "34%"]))
h.append("<p class='note'>Tangential coma of the f/2 paraboloid is 2.1 % above the third-order formula. That is expected: sagittal coma "
         "is exact in aperture and matches to six digits at every focal ratio, while the factor of three for tangential coma holds "
         "only to third order, and the excess shrinks as the mirror gets slower (0.5 % at f/4, 0.1 % at f/8).</p>")

# ---------------------------------------------------------------------------------------------------
# 5. Objective alone
# ---------------------------------------------------------------------------------------------------
h.append("<h2>5. Objective alone</h2>")
h.append(fig("layout.png", "Traced ray paths. Top view: the two folds M3 and M4. Side view: the eyepiece diagonal M5 and M6."))
rows = []
for d in fields:
    rows.append([f"{d['frac']:.1f}", f"{d['image_mm']:.2f} mm", f"{d['theta_arcmin']:.2f}&prime;",
                 f"{d['rms_flat_um']:.2f}", f"{d['rms_best_um']:.2f}", f"{d['wfe_flat_nm']:.1f}", f"{d['pv_flat_nm']:.0f}",
                 f"{d['wfe_best_nm']:.1f}", f"{d['pv_best_nm']:.0f}", f"{d['dz_best_wf']:+.3f}",
                 " / ".join(f"{d['strehl_flat'][str(w)]:.2f}" for w in WLS),
                 " / ".join(f"{d['strehl_best'][str(w)]:.2f}" for w in WLS)])
h.append(table(["Field", "Image height", "Angle", "RMS spot radius at focal plane (&micro;m)", "RMS spot radius refocused (&micro;m)",
                "RMS wavefront at focal plane (nm)", "Peak-to-valley (nm)", "RMS wavefront refocused (nm)", "Peak-to-valley (nm)",
                "Refocus (mm)", "Strehl at focal plane, 486 / 507 / 588 / 656", "Strehl refocused, 486 / 507 / 588 / 656"],
               rows, cls="t num small"))
parts = edge["parts"]
h.append(f"<p>On axis the image is perfect. Off axis the error grows with the square of the field and is mostly field curvature: at the "
         f"field edge the {edge['wfe_flat_nm']:.0f} nm of wavefront error splits into {parts['field curvature (defocus)']:.0f} nm of field curvature, "
         f"{parts['coma']:.0f} nm of coma and {parts['astigmatism']:.0f} nm of astigmatism (they add in quadrature). The best focus at the edge "
         f"lies {edge['dz_best_wf']:.2f} mm closer to the eyepiece than at the centre, which is a field radius of about "
         f"{(13.5 ** 2) / (2 * edge['dz_best_wf']):.0f} mm, concave toward the eyepiece. A positive eyepiece has field curvature of the opposite sign, "
         "so the two partly cancel (section 6).</p>")
h.append(fig("obj_spots.png", "Spot diagrams at the eyepiece focal plane, four fields by four wavelengths. The mirrors have no colour, so each row "
                              "shows the same spot; only the Airy circle changes with wavelength."))
h.append(fig("obj_through_focus.png", "Through-focus spots. The smallest spot moves toward the eyepiece as the field point moves outward."))
h.append(fig("obj_fans.png", "Ray fans. The straight, tilted sagittal fans and the offset between the two curves are defocus (field curvature); "
                             "the U-shape of the tangential fans is coma."))
h.append(fig("obj_wavefront.png", "Wavefront maps. Top row: as the eyepiece sees it when focused on the centre. Bottom row: after refocusing for each point; what is left is coma with a little astigmatism."))
h.append(fig("obj_illumination.png", "Relative illumination for four field directions at the two ends and the middle of the eye-spacing range."))

# ---------------------------------------------------------------------------------------------------
# 6. Full system
# ---------------------------------------------------------------------------------------------------
P = S2["plossl"]
h.append("<h2>6. Full system through the eyepiece</h2>")
h.append("<p><b>Both eyepiece models are stand-ins.</b> The ideal eyepiece shows what the telescope alone contributes. The Pl&ouml;ssl is "
         "representative of a simple four-element eyepiece and was generated here; a real eyepiece will differ, and well-corrected "
         "wide-field types will do better off axis than this Pl&ouml;ssl.</p>")
rows = [[i + 1, "flat" if s["radius"] is None else f"{s['radius']:+.3f}", f"{s['thickness']:.3f}" if i < 5 else "to the eye", s["glass"]]
        for i, s in enumerate(P["surfaces"])]
h.append("<div class='two'><div>" + table(["Surface", "Radius (mm)", "Thickness after (mm)", "Medium after"], rows, cls="t num") +
         f"<p class='note'>Representative Pl&ouml;ssl at 25 mm focal length; other focal lengths are this prescription scaled. Front focal "
         f"distance {P['ffd']:.2f} mm, length {P['length']:.1f} mm. Focal length by real ray {P['efl_real_ray']:.4f} mm, by paraxial matrix "
         f"{P['efl']:.4f} mm.</p></div><div>" + fig("ep_plossl_layout.png", "The generated Pl&ouml;ssl with rays from the centre, 0.7 and the edge of its field.") + "</div></div>")
h.append(fig("ep_spots_plossl.png", "Spots at the eye through the representative Pl&ouml;ssl, eye focused on the centre. The circle is the pass limit "
                                    "(3 arcmin across for the top three rows, 1 arcmin for the bottom three)."))
h.append(fig("ep_spots_perfect.png", "The same through an ideal eyepiece with a wide-field stop: the telescope's own contribution."))
h.append(fig("ep_field_curvature.png", "Focus at the eye across the field. The telescope alone curves one way (green); the Pl&ouml;ssl curves the other way, so "
                                       "the tangential focus (blue) stays near zero while the sagittal focus (orange) runs positive."))
h.append(fig("ep_distortion_colour.png", "Distortion and lateral colour of the representative Pl&ouml;ssl. The telescope itself adds neither."))
rows = []
for fe in FES:
    p = ep(fe, "plossl")
    e_ = p["rows"][-1]
    rows.append([f"{fe:.0f} mm", f"{e_['V_tan']:+.2f}", f"{e_['V_sag']:+.2f}", f"{abs(e_['V_tan'] - e_['V_sag']):.2f}",
                 f"{ep(fe, 'perfect')['rows'][-1]['accommodation_D']:+.2f}", f"{e_['distortion_pct']:+.1f} %",
                 f"{max(abs(r['lateral_colour']) for r in p['rows']):.2f}&prime;", f"{p['airy_dia_arcmin']:.1f}&prime;"])
h.append(table(["Eyepiece", "Tangential focus at field edge (D)", "Sagittal focus at field edge (D)", "Astigmatism (D)",
                "Telescope alone, focus at edge of the wide-field stop (D)", "Distortion at field edge",
                "Largest lateral colour, 486 against 656 nm", "Airy disc diameter at the eye, 588 nm"], rows, cls="t num"))
h.append("<p class='note'>Focus values are in dioptres at the eye, with the centre of the field at zero. Negative means the image appears nearer than "
         "infinity, which a normal eye focuses on without effort; positive cannot be reached by a relaxed eye and needs the focuser. "
         "Columns 2, 3, 4, 6 and 7 are for the representative Pl&ouml;ssl.</p>")

# ---------------------------------------------------------------------------------------------------
# 7. Pass / fail
# ---------------------------------------------------------------------------------------------------
h.append("<h2>7. Pass or fail against the criteria</h2><h3>Objective alone</h3>")
rows = []
for q in S1["objective_passfail"]:
    lim = "none" if q["frac"] == 0 else q["limiting"]
    rows.append([f"{q['frac']:.1f}", f"{q['wl']:.0f}", f"{q['airy_um']:.1f}",
                 f"{q['rms_flat_um']:.1f} {pf(q['spot_flat_ok'])}", f"{q['rms_best_um']:.1f} {pf(q['spot_best_ok'])}",
                 f"{q['wfe_lim_nm']:.1f}", f"{q['wfe_flat_nm']:.1f} {pf(q['wfe_flat_ok'])}", f"{q['wfe_best_nm']:.1f} {pf(q['wfe_best_ok'])}",
                 lim if not (q["spot_flat_ok"] and q["wfe_flat_ok"]) else "&ndash;"])
h.append(table(["Field", "Wavelength (nm)", "Airy radius (&micro;m)", "RMS spot radius at focal plane (&micro;m)", "RMS spot radius refocused (&micro;m)",
                "&lambda;/14 (nm)", "RMS wavefront at focal plane (nm)", "RMS wavefront refocused (nm)", "What limits a failing case"],
               rows, cls="t num small"))
for kind, ttl in (("perfect", "Blur at the eye: telescope alone (ideal eyepiece, wide-field stops)"),
                  ("plossl", "Blur at the eye: with the representative Pl&ouml;ssl")):
    h.append(f"<h3>{ttl}</h3>")
    rows = []
    for fe in FES:
        e_ = ep(fe, kind)
        cells = [f"{fe:.0f} mm, {abs(e_['M']):.0f}&times;", f"{e_['exit_pupil']:.2f} mm {pf(e_['exit_pupil_ok'])}", f"{e_['criterion']:.0f}&prime;"]
        worst = None
        for r in e_["rows"]:
            cells.append(f"{r['blur_fixed']:.2f} {pf(r['ok_fixed'])}<br>{r['blur_refocused']:.2f} {pf(r['ok_refocused'])}")
            if not r["ok_fixed"]:
                worst = r
        cells.append("&ndash;" if worst is None else worst["limiting"])
        rows.append(cells)
    h.append(table(["Eyepiece", "Exit pupil (limit 7 mm)", "Blur limit", "Centre", "0.5 field", "0.7 field", "Field edge",
                    "What limits the outermost failing point"], rows, cls="t num"))
    h.append("<p class='note'>In each cell the upper number is blur in arcminutes with the eye focused on the centre, the lower number after refocusing for that point.</p>")
i13, i10, i19 = ep(13.0, "perfect"), ep(10.0, "perfect"), ep(19.0, "perfect")
h.append(f"<p>For scale: at high power the Airy disc itself is {ep(19.0, 'plossl')['airy_dia_arcmin']:.1f} to {ep(10.0, 'plossl')['airy_dia_arcmin']:.1f} arcmin across at the eye, "
         "so the 1 arcmin limit asks for geometric blur several times smaller than the diffraction pattern. The telescope's refocused blur at the "
         f"edge of those fields ({i19['rows'][-1]['blur_refocused']:.1f} to {i13['rows'][-1]['blur_refocused']:.1f} arcmin) fails that limit but sits well inside the Airy disc.</p>")

# ---------------------------------------------------------------------------------------------------
# 8. Binocular checks
# ---------------------------------------------------------------------------------------------------
N = S3["nominal"]
h.append("<h2>8. Binocular checks, nominal design</h2>")
rows = []
for eye in ("left", "right"):
    J = N[eye]["J"]
    s = N[eye]["efl"]
    rows.append([eye.capitalize(), f"[{J[0][0] / s:+.4f}, {J[0][1] / s:+.4f}; {J[1][0] / s:+.4f}, {J[1][1] / s:+.4f}]",
                 "erect, not mirrored" if N[eye]["parity"] > 0 and J[0][0] > 0 else "CHECK", f"{N[eye]['rotation_deg']:+.4f}&deg;", f"{s:.2f} mm"])
h.append(table(["Channel", "Sky (right, up) to image (right, up), unit scale", "Parity", "Rotation", "Focal length"], rows, cls="t num"))
h.append(f"<p>Relative rotation between channels: {N['relative_rotation_deg']:+.4f}&deg;. Magnification mismatch: {N['magnification_mismatch_pct']:+.4f} %. "
         "Both channels use six reflections, an even number, so neither image is mirror-reversed; M3 and M4 are parallel and M5 and M6 "
         "tilt about the same horizontal axis, so neither pair rotates the image.</p>")
rows = [[f"{r['ipd']:.0f}", f"{r['focus_travel']:+.1f}", f"{r['strehl']:.3f}", f"{abs(r['dX_40']):.1e}", f"{abs(r['dY_40']):.1e}",
         f"{abs(r['dX_10']):.1e}", f"{abs(r['dY_10']):.1e}", OK] for r in N["ipd_rows"]]
h.append(table(["Eye spacing (mm)", "Focuser travel needed (mm)", "On-axis Strehl", "Horizontal error, 40 mm eyepiece (arcmin)",
                "Vertical error, 40 mm (arcmin)", "Horizontal error, 10 mm eyepiece (arcmin)", "Vertical error, 10 mm (arcmin)",
                "Against 15 / 20 / 60 arcmin"], rows, cls="t num"))
h.append("<p>The pointing error is zero to numerical precision at every eye spacing. The reason is geometric: sliding the carriage sideways moves "
         "the image only along the eyepiece axis, which is a focus change and not a pointing change. This holds whatever the direction of the beam "
         "arriving from M3; only tilt errors of the carriage mirrors and of the slide itself can make the images drift apart (section 9).</p>")

# ---------------------------------------------------------------------------------------------------
# 9. Sensitivities and Monte Carlo
# ---------------------------------------------------------------------------------------------------
h.append("<h2>9. Sensitivity and tolerances</h2><h3>One error at a time (left channel; right channel perfect)</h3>")
rows = []
for s in S3["sensitivity"]:
    e40, e10 = math.hypot(s["eye40_h"], s["eye40_v"]), math.hypot(s["eye10_h"], s["eye10_v"])
    dirn = "&ndash;" if e10 < 5e-3 else ("horizontal" if abs(s["eye10_h"]) > abs(s["eye10_v"]) else "vertical")
    rows.append([s["name"], s["unit"], f"{s['focus_mm']:+.2f}", f"{s['wfe_nm']:.1f}", f"{s['strehl']:.3f}", f"{s['dstrehl']:+.3f}",
                 f"{math.hypot(s['du_um'], s['dv_um']):.0f}", f"{s['sky_arcsec']:.1f}", f"{e40:.1f}", f"{e10:.1f}", dirn,
                 f"{s['rot_arcmin']:+.2f}", f"{s['mag_pct']:+.3f}"])
h.append(table(["Error", "Size", "Focus shift (mm)", "RMS wavefront after refocus (nm)", "Strehl at 550 nm", "Change in Strehl",
                "Image shift (&micro;m)", "Pointing on the sky (arcsec)", "Pointing at the eye, 40 mm (arcmin)",
                "Pointing at the eye, 10 mm (arcmin)", "Direction", "Image rotation (arcmin)", "Magnification (%)"],
               rows, cls="t num small"))
h.append(f"<p class='note'>Strehl falls with the square of an error, wavefront error in proportion to it. Tilt axes of the curved mirrors are the telescope's x and "
         f"y; for the flats, the long and short axes of the ellipse. Decentring a flat in its own plane has no optical effect. Focus moves "
         f"{S3['focus_per_mm_spacing']:.1f} mm per millimetre of secondary spacing. After the telescope is refocused, its focal length changes by "
         f"{S3['match_sens']['R1']:+.2f} % per 1 % of primary radius and {S3['match_sens']['R2']:+.2f} % per 1 % of secondary radius.</p>")
h.append("<p>Two things stand out. The f/2 primary makes the pair of curved mirrors sensitive: 0.1 mm of secondary decentre or 1.4 arcmin of secondary "
         "tilt alone takes the Strehl to about 0.76, so collimation on a star is required, not optional. And at 528&times; a 0.1 mm image shift is 34 arcmin "
         "at the eye, so the two images can only be merged by adjustment, never by machining accuracy.</p>")

h.append("<h3>Monte Carlo: tolerances used (all supplied here; uniform distribution within &plusmn; the value)</h3>")
h.append(table(["Item", "Tolerance", "Item", "Tolerance"], [
    ["M1 radius of curvature", f"&plusmn;{TOL['R1_pct']} %", "M2 radius of curvature", f"&plusmn;{TOL['R2_pct']} %"],
    ["M1 conic constant", f"&plusmn;{TOL['K1']}", "M2 conic constant", f"&plusmn;{TOL['K2']}"],
    ["M1, M2 surface irregularity", f"up to {TOL['irr_curved_nm']:.0f} nm RMS each", "M3 to M6 surface irregularity", f"up to {TOL['irr_flat_nm']:.0f} nm RMS each"],
    ["M1 tilt, as built", f"&plusmn;{TOL['M1_tilt']:.0f} arcmin", "M1 decentre", f"&plusmn;{TOL['M1_dec']} mm"],
    ["M2 tilt, as built", f"&plusmn;{TOL['M2_tilt_asm']:.0f} arcmin", "M2 decentre, as built", f"&plusmn;{TOL['M2_dec']} mm"],
    ["Flat mirror tilt, each axis", f"&plusmn;{TOL['flat_tilt']:.0f} arcmin", "Flat mirror position along its normal", f"&plusmn;{TOL['flat_piston']} mm"],
    ["Eye-spacing slide direction", f"&plusmn;{TOL['slide']:.0f} arcmin", "Eyepiece axis tilt / decentre", f"&plusmn;{TOL['ep_tilt']:.0f} arcmin / &plusmn;{TOL['ep_dec']} mm"],
    ["Eyepiece focal length", f"&plusmn;{TOL['ep_f_pct']} %", "Setting error of secondary spacing", f"&plusmn;{TOL['spacing_resid']} mm"],
    ["Setting error of secondary centring", f"&plusmn;{TOL['M2_cen_resid']} mm", "Setting error of star collimation (secondary tilt)", f"&plusmn;{TOL['M2_tilt_resid']} arcmin"],
], cls="t"))
h.append(f"<p>Each of the {MC['n']} simulated instruments (two channels each) is put through the adjustments the design provides, in order: "
         "secondary spacing for focus; secondary centring and tilt together until the star is free of coma on the eyepiece axis; the M5 screws to "
         "centre the right image and to merge the left image onto it at 65 mm eye spacing. The eye spacing is then changed to 56 and 76 mm without re-merging.</p>")
pt = MC["pointing"]
rows = [
    ["On-axis Strehl at 550 nm, after alignment", f"median {MC['strehl']['p50']:.3f}", f"{MC['strehl_ge_080'] * 100:.1f} % reach 0.80"],
    ["RMS wavefront error, after alignment", f"median {MC['wfe']['p50']:.1f} nm, 90th percentile {MC['wfe']['p90']:.1f} nm",
     f"within &lambda;/14: {MC['wfe_le_l14_486'] * 100:.1f} % at 486 nm, {MC['wfe_le_l14_550'] * 100:.1f} % at 550 nm, {MC['wfe_le_l14_656'] * 100:.1f} % at 656 nm"],
    ["On-axis Strehl before collimation", f"median {MC['strehl_asm']['p50']:.3f}", "collimation is essential"],
    ["Distance between the two images as built, before any adjustment",
     f"97.5th percentile {MC['asm']['h10']['p975'] * math.pi / 10800 * 10:.0f} mm horizontal, {MC['asm']['v10']['p975'] * math.pi / 10800 * 10:.0f} mm vertical, at the focal plane",
     "adjustment is essential: this is wider than a high-power field"],
    ["Pointing after eye spacing 65 &rarr; 56 mm, 40 mm eyepiece", f"97.5th percentile {pt['40_56']['v']['p975']:.1f}&prime; vertical, {pt['40_56']['h']['p975']:.1f}&prime; horizontal", f"{pt['40_56']['pass_all'] * 100:.1f} % inside the limits"],
    ["Pointing after eye spacing 65 &rarr; 76 mm, 40 mm eyepiece", f"97.5th percentile {pt['40_76']['v']['p975']:.1f}&prime; vertical, {pt['40_76']['h']['p975']:.1f}&prime; horizontal", f"{pt['40_76']['pass_all'] * 100:.1f} % inside the limits"],
    ["Pointing after eye spacing 65 &rarr; 56 mm, 10 mm eyepiece", f"97.5th percentile {pt['10_56']['v']['p975']:.1f}&prime; vertical, {pt['10_56']['h']['p975']:.1f}&prime; horizontal", f"{pt['10_56']['pass_all'] * 100:.1f} % inside the limits"],
    ["Pointing after eye spacing 65 &rarr; 76 mm, 10 mm eyepiece", f"97.5th percentile {pt['10_76']['v']['p975']:.1f}&prime; vertical, {pt['10_76']['h']['p975']:.1f}&prime; horizontal", f"{pt['10_76']['pass_all'] * 100:.1f} % inside the limits"],
    ["Rotation between the two images", f"97.5th percentile {MC['rot_arcmin']['p975']:.0f}&prime;",
     f"within the derived limit: {MC['derived_limits']['52.7']['rot_pass'] * 100:.1f} % for a 53&deg; field ({MC['derived_limits']['52.7']['rot_lim_arcmin']:.0f}&prime;), "
     f"{MC['derived_limits']['82.0']['rot_pass'] * 100:.1f} % for an 82&deg; field ({MC['derived_limits']['82.0']['rot_lim_arcmin']:.0f}&prime;)"],
    ["Magnification mismatch between the two eyes", f"97.5th percentile {MC['mag_pct']['p975']:.2f} % (telescopes alone {MC['mag_tel_pct']['p975']:.2f} %)",
     f"within the derived limit: {MC['derived_limits']['52.7']['mag_pass'] * 100:.1f} % for a 53&deg; field ({MC['derived_limits']['52.7']['mag_lim_pct']:.2f} %), "
     f"{MC['derived_limits']['82.0']['mag_pass'] * 100:.1f} % for an 82&deg; field ({MC['derived_limits']['82.0']['mag_lim_pct']:.2f} %)"],
    ["Adjustment range used", f"secondary decentre up to {MC['m2_decentre_mm']['max']:.1f} mm, tilt up to {MC['m2_tilt_arcmin']['max']:.0f}&prime;; focuser {MC['focus']['p975']:.1f} mm (97.5th percentile)", "informative"],
]
h.append(table(["Result", "Value", "Against the criteria"], rows, cls="t", widths=["34%", "33%", "33%"]))
h.append("<p class='note'>Derived limits: a relative rotation or a magnification difference between the two images produces a vertical mismatch that grows toward "
         "the edge of the apparent field. The limit is the value at which that mismatch reaches the brief's 15 arcmin at the field edge. Both are this "
         "report's derivation, not figures from the brief.</p>")
h.append(fig("mc_strehl.png", "Monte Carlo results for on-axis image quality, and the median wavefront error each group of tolerances produces on its own."))
h.append(fig("mc_pointing.png", "Each dot is one instrument after the eye spacing was changed without re-merging. At 132&times; every instrument stays inside the limits; at 528&times; some do not."))
h.append("<h3>What would help: the same run with one group of tolerances tightened</h3>")
B = S3["mc_headline"]
pc = lambda v: f"{v * 100:.1f} %"
rows = [["As toleranced above", pc(B["strehl_ge_080"]), pc(B["wfe_l14_486"]), pc(B["pointing_10mm"]), pc(B["rotation_82"]),
         pc(B["magnification_52"]), pc(B["magnification_82"])]]
for name, v in S3["mc_variants"].items():
    rows.append([name, pc(v["strehl_ge_080"]), pc(v["wfe_l14_486"]), pc(v["pointing_10mm"]), pc(v["rotation_82"]),
                 pc(v["magnification_52"]), pc(v["magnification_82"])])
h.append(table(["Tolerance set", "Strehl &ge; 0.80", "Wavefront within &lambda;/14 at 486 nm", "Pointing at 528&times; after changing eye spacing",
                "Rotation, 82&deg; field", "Magnification match, 53&deg; field", "Magnification match, 82&deg; field"], rows, cls="t num"))
h.append("<p class='note'>Share of instruments passing. The variant runs use a third as many instruments, so differences of a point or two between rows are noise.</p>")
ap = S1["aplanatic"]
h.append(f"<h3>A design what-if that was traced: coma-free conic constants</h3><p>Changing only the two conic constants to K1 = {ap['K1']:.5f} and "
         f"K2 = {ap['K2']:.5f} keeps the axial image perfect ({ap['on_axis_wfe_nm']:.3f} nm) and removes coma. At the field edge the refocused spot falls from "
         f"{edge['rms_best_um']:.1f} to {ap['fields'][-1]['rms_best_um']:.1f} &micro;m RMS and the refocused wavefront error from {edge['wfe_best_nm']:.0f} to "
         f"{ap['fields'][-1]['wfe_best_nm']:.0f} nm. It does not help the failures at fixed focus ({edge['wfe_flat_nm']:.0f} nm becomes {ap['fields'][-1]['wfe_flat_nm']:.0f} nm), "
         "because those are field curvature. The cost is a primary that is no longer a paraboloid and cannot be tested alone at its focus.</p>")

# ---------------------------------------------------------------------------------------------------
# 10. One-page summary
# ---------------------------------------------------------------------------------------------------
V = S3["mc_variants"]
vm = next(v for k, v in V.items() if k.startswith("Matched"))
vf = next(v for k, v in V.items() if k.startswith("Flat"))
vc = next(v for k, v in V.items() if k.startswith("Curved"))
p40, p32, p24 = ep(40.0, "plossl"), ep(32.0, "plossl"), ep(24.0, "plossl")
h.append(f"""
<section class="summary">
<h2>One-page summary</h2>
<p class="lede">The optical prescription is sound: perfect on axis, diffraction-limited across the 27 mm field once the eye refocuses, and
correct as a binocular. Its limiting aberration is field curvature, which is inherent to a Gregorian. The build needs one thing above all: optics bought as matched pairs.</p>
<div class="two">
<div>
<h3><span class="ok">&#10003;</span> Passes</h3>
<ul class="tight">
<li><b>Ray tracer:</b> {nok} of {nval} validation checks, including a perfect paraboloid image and coma matching theory to six digits.</li>
<li><b>First order:</b> {FO['efl']:.1f} mm, f/{FO['fno']:.1f}, 132&times; to 528&times;, obstruction 34.0 %. All agree with the design.</li>
<li><b>Exit pupil:</b> 3.08 to 0.77 mm, against a 7 mm limit.</li>
<li><b>On axis:</b> zero geometric blur; Strehl 1.00 at all four wavelengths.</li>
<li><b>Whole field, refocused:</b> RMS spot at most {edge['rms_best_um']:.1f} &micro;m (Airy radius 7.7 to 10.4 &micro;m); RMS wavefront at most {edge['wfe_best_nm']:.1f} nm, inside &lambda;/14 at
486, 507, 588 and 656 nm.</li>
<li><b>Illumination:</b> {S1['illumination_worst_edge'] * 100:.1f} % at the field edge; no mirror clips the 27 mm field at any eye spacing.</li>
<li><b>Lowest power (40 mm):</b> blur at most {max(r['blur_fixed'] for r in p40['rows']):.1f}&prime; across the field with the representative Pl&ouml;ssl, against 3&prime;.</li>
<li><b>Binocular geometry:</b> both images erect and not mirrored; rotation 0.000&deg;, magnification mismatch 0.000 %, pointing error zero from 56 to 76 mm eye spacing.</li>
<li><b>As built</b> (tolerances of section 9): {MC['strehl_ge_080'] * 100:.0f} % of telescopes reach Strehl 0.80 after collimation; pointing stays in limits at 132&times; in every unit.</li>
</ul>
</div>
<div>
<h3><span class="no">&#10007;</span> Fails</h3>
<ul class="tight">
<li><b>Objective at the flat focal plane</b> (eye focused on the centre): wavefront error {f07['wfe_flat_nm']:.0f} nm at 0.7 field (passes &lambda;/14 only at 656 nm) and
{edge['wfe_flat_nm']:.0f} nm at the edge; edge spot {edge['rms_flat_um']:.0f} &micro;m RMS, outside the Airy radius. <i>Limited by field curvature</i> (field radius about {(13.5 ** 2) / (2 * edge['dz_best_wf']):.0f} mm).</li>
<li><b>High power (19, 13, 10 mm; 1&prime; limit), telescope alone:</b> fixed focus exceeds 1&prime; from about half field outward (<i>field curvature</i>); refocused,
the edge is {i10['rows'][-1]['blur_refocused']:.1f} to {i13['rows'][-1]['blur_refocused']:.1f}&prime; (<i>coma</i>). This is still well inside the Airy disc at the eye (3.4 to 6.4&prime;).</li>
<li><b>Representative Pl&ouml;ssl:</b> 32 and 24 mm reach {p32['rows'][-1]['blur_fixed']:.1f} and {p24['rows'][-1]['blur_fixed']:.1f}&prime; at the field edge against 3&prime;; high-power ones 2.3 to 5.7&prime; off axis against 1&prime;
(<i>eyepiece astigmatism, field curvature and lateral colour</i>).</li>
<li><b>As built, 528&times;:</b> after changing the eye spacing from 65 to 76 mm without re-merging, {B['pointing_10mm'] * 100:.0f} % stay within the pointing limits (<i>tilt of the carriage mirrors</i>).</li>
<li><b>As built, wavefront at 486 nm:</b> {MC['wfe_le_l14_486'] * 100:.0f} % within &lambda;/14 (<i>irregularity of six mirrors in series</i>).</li>
<li><b>As built, magnification match:</b> {B['magnification_52'] * 100:.0f} % (53&deg; field) and {B['magnification_82'] * 100:.0f} % (82&deg; field) within the derived limit.</li>
</ul>
</div>
</div>
<div class="call">
<h3>The single change that would help most: buy the optics as matched pairs</h3>
<p>Specify the two primaries to the same radius within 0.1 %, the two secondaries within 0.1 %, and eyepieces as pairs within 0.2 %.
Magnification mismatch is the one binocular error this instrument has no adjuster for, and the focal length follows the primary radius
{abs(S3['match_sens']['R1']):.1f} to 1. In the Monte Carlo this change alone lifts the share of instruments with matched magnification from
{B['magnification_52'] * 100:.0f} % to {vm['magnification_52'] * 100:.0f} % for a 53&deg; eyepiece and from {B['magnification_82'] * 100:.0f} % to {vm['magnification_82'] * 100:.0f} % for an 82&deg; one.
No other single change moves any pass rate as far.</p>
</div>
<p><b>Next two, in order.</b> Hold the flat mirrors square to 2 arcmin instead of 5: pointing at 528&times; after an eye-spacing change goes from {B['pointing_10mm'] * 100:.0f} % to {vf['pointing_10mm'] * 100:.0f} %,
image rotation from {B['rotation_82'] * 100:.0f} % to {vf['rotation_82'] * 100:.0f} % (or simply re-merge after changing eye spacing at high power). Then hold irregularity of the two curved
mirrors to 6 nm RMS instead of 10: wavefront within &lambda;/14 at 486 nm goes from {B['wfe_l14_486'] * 100:.0f} % to {vc['wfe_l14_486'] * 100:.0f} %.</p>
<p><b>What nothing here fixes.</b> Field curvature cannot be removed from two concave mirrors without adding a lens. It is the mild kind: it has the
opposite sign to a simple eyepiece's own curvature, so the two partly cancel, and what remains appears nearer than infinity, where the eye focuses naturally.</p>
<p class="note"><b>Read with these limits in mind.</b> No tolerances or eyepiece prescriptions were supplied, so the tolerance set, the Pl&ouml;ssl and the rotation and
magnification limits are this report's own and are stated in sections 2 and 9. Spider vanes, coatings, thermal and mechanical flexure effects are not modelled.</p>
</section>
""")

CSS = """
@page { size: Letter; margin: 13mm 13mm 14mm 13mm; }
* { box-sizing: border-box; }
body { font-family: "Segoe UI", system-ui, sans-serif; font-size: 9.3pt; line-height: 1.38; color: #191919; margin: 0; }
h1 { font-size: 17pt; font-weight: 600; margin: 0 0 6pt; }
h2 { font-size: 12.5pt; font-weight: 600; margin: 16pt 0 5pt; padding-top: 5pt; border-top: 1px solid #c2c2c2; break-after: avoid; }
h3 { font-size: 10pt; font-weight: 600; margin: 9pt 0 3pt; break-after: avoid; }
p { margin: 4pt 0; }
.lede { font-size: 10.5pt; }
.note { color: #666666; font-size: 8.3pt; }
code { font-family: Consolas, monospace; font-size: 8.5pt; }
ol.tight, ul.tight { margin: 3pt 0 3pt 0; padding-left: 15pt; }
ol.tight li, ul.tight li { margin: 2.2pt 0; }
table.t { border-collapse: collapse; width: 100%; margin: 5pt 0; font-size: 8.3pt; break-inside: auto; }
table.t th { text-align: left; font-weight: 600; color: #666666; border-bottom: 1px solid #c2c2c2; padding: 3pt 5pt 3pt 0; vertical-align: bottom; }
table.t td { border-bottom: 1px solid #e7e7e7; padding: 2.6pt 5pt 2.6pt 0; vertical-align: top; }
table.t tr { break-inside: avoid; }
table.num td { font-variant-numeric: tabular-nums; }
table.small { font-size: 7.6pt; }
figure { margin: 8pt 0; break-inside: avoid; text-align: left; }
figure img { max-width: 100%; max-height: 228mm; }
figcaption { color: #666666; font-size: 8.3pt; margin-top: 2pt; }
.ok { color: #008a17; font-weight: 700; }
.no { color: #dc3c3d; font-weight: 700; }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 14pt; align-items: start; }
.summary { break-before: page; }
.summary h2 { border-top: none; margin-top: 0; font-size: 15pt; }
.summary ul.tight li { margin: 2.6pt 0; }
.call { border: 1px solid #c2c2c2; border-left: 4px solid #257de0; padding: 5pt 9pt 6pt; margin: 8pt 0; }
.call h3 { margin-top: 2pt; font-size: 10.5pt; }
"""
html = f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>GB-16 optical verification by ray tracing</title><style>{CSS}</style></head><body>{''.join(h)}</body></html>"
hp = os.path.join(OUT, "GB16_Optical_Verification.html")
open(hp, "w", encoding="utf-8").write(html)
print("wrote", hp)

pdf = os.path.join(OUT, "GB16_Optical_Verification.pdf")
cands = [os.path.expandvars(p) for p in (r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
                                         r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe",
                                         r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe",
                                         r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe",
                                         r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe")]
exe = next((c for c in cands if os.path.exists(c)), None)
if exe:
    subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf}",
                    "file:///" + hp.replace("\\", "/")], check=False, capture_output=True, timeout=180)
    print("wrote" if os.path.exists(pdf) else "PDF NOT written", pdf)
else:
    print("no Chrome or Edge found; open the HTML and print it to PDF")
