"""
gb16_fasteners.py -- threaded fasteners as they are bought, with the holes they need.

Every screw is built from the dimensions of its standard (head diameter and height, socket, washer), is named by its
full designation (for example "ISO 4762 - M6 x 20 - A2-70"), and cuts its own holes: a clearance hole to ISO 273 in
every part it passes through, and a tap-drill hole (or the hole for a wire thread insert) in the part it screws into.
A screw therefore overlaps the part it is threaded into only by its thread, and overlaps nothing else: the
interference check of the assembly has no exemption for fasteners.

audit() then measures every screw in the finished model: head seated, shank free in its clearance holes, length of
thread engaged, standard length, nothing else touched.
"""
import math

import Part
from gb16_lib import V, vec, unit, cyl, tube, cone, hexprism, lathe, frame, place, line_in, mirror_x, density

PITCH = {2: 0.4, 2.5: 0.45, 3: 0.5, 4: 0.7, 5: 0.8, 6: 1.0, 8: 1.25, 10: 1.5, 12: 1.75, 16: 2.0, 20: 2.5}
TAP = {2: 1.6, 2.5: 2.05, 3: 2.5, 4: 3.3, 5: 4.2, 6: 5.0, 8: 6.8, 10: 8.5, 12: 10.2, 16: 14.0, 20: 17.5}
CLEAR = {2: 2.4, 2.5: 2.9, 3: 3.4, 4: 4.5, 5: 5.5, 6: 6.6, 8: 9.0, 10: 11.0, 12: 13.5, 16: 17.5, 20: 22.0}       # ISO 273, medium
CLEAR_FINE = {2: 2.2, 2.5: 2.7, 3: 3.2, 4: 4.3, 5: 5.3, 6: 6.4, 8: 8.4, 10: 10.5, 12: 13.0, 16: 17.0, 20: 21.0}  # ISO 273, fine
INSERT_DRILL = {3: 3.2, 4: 4.2, 5: 5.2, 6: 6.3, 8: 8.4, 10: 10.5, 12: 12.5}                                      # DIN 8140 wire thread insert
CBORE = {2: 4.4, 2.5: 5.0, 3: 6.5, 4: 8.0, 5: 10.0, 6: 11.0, 8: 15.0, 10: 18.0, 12: 20.0}                        # DIN 974-1 for ISO 4762
# head diameter, head height, hexagon socket size
HEAD = {
    "ISO 4762": {2: (3.8, 2.0, 1.5), 2.5: (4.5, 2.5, 2.0), 3: (5.5, 3.0, 2.5), 4: (7.0, 4.0, 3.0), 5: (8.5, 5.0, 4.0), 6: (10.0, 6.0, 5.0),
                 8: (13.0, 8.0, 6.0), 10: (16.0, 10.0, 8.0), 12: (18.0, 12.0, 10.0)},
    "ISO 7380-1": {3: (5.7, 1.65, 2.0), 4: (7.6, 2.2, 2.5), 5: (9.5, 2.75, 3.0), 6: (10.5, 3.3, 4.0), 8: (14.0, 4.4, 5.0), 10: (17.5, 5.5, 6.0)},
    "ISO 10642": {2.5: (5.6, 1.55, 1.5), 3: (6.72, 1.86, 2.0), 4: (8.96, 2.48, 2.5), 5: (11.2, 3.1, 3.0), 6: (13.44, 3.72, 4.0), 8: (17.92, 4.96, 5.0)},
    "ISO 7379": {3: (5.5, 3.0, 2.5), 4: (10.0, 4.5, 3.0), 5: (10.0, 4.5, 3.0), 6: (13.0, 5.5, 4.0), 8: (16.0, 7.0, 5.0)},            # shoulder screws, by thread
}
SHOULDER = {3: 4.0, 4: 5.0, 5: 6.0, 6: 8.0, 8: 10.0}         # ISO 7379 shoulder diameter (f9) for each thread; M3 / 4 mm: rev J fitted rail screw (custom, P3-STR-21)
SOCKET_SET = {2: 0.9, 2.5: 1.3, 3: 1.5, 4: 2.0, 5: 2.5, 6: 3.0, 8: 4.0, 10: 5.0, 12: 6.0}
DOG = {3: 2.0, 4: 2.5, 5: 3.5, 6: 4.0, 8: 5.5}             # ISO 4028 dog point diameter
NUT = {"ISO 4032": {2: (4.0, 1.6), 2.5: (5.0, 2.0), 3: (5.5, 2.4), 4: (7.0, 3.2), 5: (8.0, 4.7), 6: (10.0, 5.2), 8: (13.0, 6.8), 10: (16.0, 8.4),
                    12: (18.0, 10.8), 16: (24.0, 14.8), 20: (30.0, 18.0), 24: (36.0, 21.5)},
       "ISO 4035": {2: (4.0, 1.2), 2.5: (5.0, 1.6), 3: (5.5, 1.8), 4: (7.0, 2.2), 5: (8.0, 2.7), 6: (10.0, 3.2), 8: (13.0, 4.0), 10: (16.0, 5.0),
                    12: (18.0, 6.0), 16: (24.0, 8.0), 20: (30.0, 10.0), 24: (36.0, 12.0)}}
WASHER = {"ISO 7089": {2: (2.2, 5.0, 0.3), 2.5: (2.7, 6.0, 0.5), 3: (3.2, 7.0, 0.5), 4: (4.3, 9.0, 0.8), 5: (5.3, 10.0, 1.0), 6: (6.4, 12.0, 1.6),
                       8: (8.4, 16.0, 1.6), 10: (10.5, 20.0, 2.0), 12: (13.0, 24.0, 2.5), 20: (21.0, 37.0, 3.0)},
          "ISO 7092": {2.5: (2.7, 5.0, 0.5), 3: (3.2, 6.0, 0.5), 4: (4.3, 8.0, 0.5), 5: (5.3, 9.0, 1.0), 6: (6.4, 11.0, 1.6), 8: (8.4, 15.0, 1.6),
                       10: (10.5, 18.0, 1.6), 12: (13.0, 20.0, 2.0)},
          "ISO 7093-1": {3: (3.2, 9.0, 0.8), 4: (4.3, 12.0, 1.0), 5: (5.3, 15.0, 1.0), 6: (6.4, 18.0, 1.6), 8: (8.4, 24.0, 2.0), 10: (10.5, 30.0, 2.5)}}
LENGTHS = (3, 4, 5, 6, 8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80, 90, 100, 110, 120)
FULL_THREAD = {2: 16, 2.5: 20, 3: 20, 4: 25, 5: 25, 6: 30, 8: 35, 10: 40, 12: 50}        # ISO 4762: threaded to the head up to this length
TORQUE = {2: 0.2, 2.5: 0.4, 3: 0.8, 4: 1.9, 5: 3.8, 6: 6.0, 8: 15.0, 10: 30.0, 12: 50.0}   # N.m, A2-70 or 8.8 into aluminium or inserts, oiled
ENGAGE = dict(alu=1.5, steel=0.9, stainless=0.9, brass=1.0, bronze=1.0, delrin=2.0, abs=2.0, insert=1.0)
TITLE = {"ISO 4762": "socket head cap screw", "ISO 7380-1": "button head screw", "ISO 10642": "countersunk screw",
         "ISO 7379": "shoulder screw", "ISO 4026": "set screw, flat point", "ISO 4027": "set screw, cone point",
         "ISO 4028": "set screw, dog point", "ISO 4029": "set screw, cup point", "ISO 4032": "hexagon nut", "ISO 4035": "thin hexagon nut",
         "ISO 7089": "washer", "ISO 7092": "washer, small series", "ISO 8734": "dowel pin, hardened", "DIN 8140": "wire thread insert"}


def msize(d):
    return f"M{d:g}"


class Fasteners:
    def __init__(self, A):
        self.A = A
        self.rows = []

    # ---- shapes, built with the seat at the origin and the shank along +z ----
    @staticmethod
    def _head_shape(std, d, L, shoulder_len=0.0):
        dk, k, s = HEAD[std][d]
        if std == "ISO 10642":
            head = cone((0, 0, 0), (0, 0, k), dk / 2, d / 2)
            sock = hexprism((0, 0, -0.01), (0, 0, 0.55 * k), s)
            return head.cut(sock).fuse(cyl((0, 0, k), (0, 0, L), d / 2)), head
        if std == "ISO 7380-1":
            head = lathe([(0, -k), (0.55 * dk / 2, -k), (dk / 2, -0.35 * k), (dk / 2, 0), (0, 0)], r=[0, 0.35 * k, 0.25 * k, 0, 0])
        else:
            head = cyl((0, 0, -k), (0, 0, 0), dk / 2)
        head = head.cut(hexprism((0, 0, -k - 0.01), (0, 0, -0.45 * k), s))
        if std == "ISO 7379":
            body = cyl((0, 0, 0), (0, 0, shoulder_len), SHOULDER[d] / 2).fuse(cyl((0, 0, shoulder_len), (0, 0, shoulder_len + L), d / 2))
        else:
            body = cyl((0, 0, 0), (0, 0, L), d / 2)
        return head.fuse(body), head

    def _mat(self, grade):
        return "stainless" if grade.startswith("A") else "steel"

    def _row(self, **kw):
        self.rows.append(kw)
        return kw

    # ---- screws ----
    def screw(self, name, group, at, direction, d, L, std="ISO 4762", through=(), into=None, washer=None, sink=0.0, insert=False,
              blind=True, fine=False, grade="A2-70", note="", clamp=True, shoulder=0.0, hole=None, bottom=None, back=0.05, gap=0.02,
              predrilled=None):
        """A screw whose head (or washer) seats on the first part of 'through' at the point 'at' and whose shank runs
        along 'direction' through the parts 'through' into the tapped part 'into'.
        sink > 0: the head sits in a counterbore of that depth ('at' stays on the outer surface).
        insert: the thread in 'into' is a wire thread insert.  blind: the tapped hole ends just past the screw.
        shoulder: length of the shoulder of an ISO 7379 screw (L is then the thread length)."""
        A = self.A
        n = unit(direction)
        at = vec(at)
        dk, k, s = HEAD[std][d]
        csk = std == "ISO 10642"
        wt = 0.0
        if washer:
            wi, wo, wt = WASHER[washer][d]
        seat = at + n * sink - n * wt if not csk else at        # underside of the head (top of the head for countersunk)
        if L is None:                                           # shortest standard length that gives the thread it needs
            hp = A.get(into)
            sg = [s_ for s_ in line_in(hp.shape, self._to(into, group, seat), self._to(into, group, seat + n * 200.0)) if s_[1] > 0.05]
            if not sg:
                raise ValueError(f"{name}: the screw axis does not reach {into}")
            want = (ENGAGE["insert"] if insert else ENGAGE.get(hp.mat.replace("_black", ""), 1.5)) * d
            L = next(l_ for l_ in LENGTHS if l_ >= max(sg[0][0], 0.0) + want - 0.25)
        Lsh = shoulder + L
        tip = seat + n * Lsh
        shape, head = self._head_shape(std, d, L, shoulder)
        M = frame(seat, n)
        shape, head = place(shape, M), place(head, M)
        through = list(through)
        dc = hole or (CLEAR_FINE if fine else CLEAR)[d]
        # where the thread starts and how much of it is engaged (measured on the uncut part)
        grip, eng, breaks = Lsh, 0.0, False
        if into and predrilled:                 # the tapped hole is already there (cut for the mirror twin of this screw): (grip, engaged)
            grip, eng = predrilled
        elif into:
            segs = line_in(A.get(into).shape, self._to(into, group, seat), self._to(into, group, tip + n * 60.0))
            segs = [sg for sg in segs if sg[1] > 0.05]
            if not segs:
                raise ValueError(f"{name}: the screw axis does not reach {into}")
            grip = max(segs[0][0], 0.0)
            eng = min(segs[0][1], Lsh) - grip
            if std == "ISO 7379" and shoulder > grip:      # rev J: a fitted shank that runs on into the tapped part (reamed hole, thread below it)
                A.cut(into, cyl(seat + n * (grip - 0.01), seat + n * shoulder, (hole or SHOULDER[d] + 0.04) / 2), group)
                eng = min(segs[0][1], Lsh) - shoulder
                grip = shoulder
            extra = bottom if bottom is not None else max(1.5, 3 * PITCH[d])
            if insert:
                li = round(1.5 * d, 1)
                dh = INSERT_DRILL[d]
                p0 = seat + n * grip
                A.add(f"Ins_{name}", tube(p0, p0 + n * li, dh / 2, d / 2), group, "stainless", "fastener",
                      std=f"DIN 8140 - M{d:g} x {li:g} (1.5 d) wire thread insert")
                eng_i = min(eng, li)
                depth = max(Lsh - grip + extra, li + 1.0)
                A.cut(into, cyl(p0 - n * 0.01, p0 + n * depth, dh / 2), group)
                A.joint("pressed", f"Ins_{name}", into, "wire thread insert in its tapped hole")
                eng = eng_i
            else:
                dh = TAP[d]
                depth = Lsh - grip + extra if blind else segs[0][1] - grip + 1.0
                if grip + depth >= segs[0][1] - 0.3:
                    depth = segs[0][1] - grip + 1.0
                    breaks = True
                A.cut(into, cyl(seat + n * (grip - 0.01), seat + n * (grip + depth), dh / 2), group)
        # clearance holes, counterbore or countersink
        for i, t in enumerate(through):
            if std == "ISO 7379" and shoulder > 0:
                A.cut(t, cyl(seat - n * 0.05, seat + n * (shoulder + 0.05), (hole or SHOULDER[d] + 0.04) / 2), group)
            else:
                A.cut(t, cyl(at - n * 0.05, tip + n * 0.05, dc / 2), group)
            if i == 0 and sink > 0:
                A.cut(t, cyl(at - n * back, at + n * sink, CBORE[d] / 2), group)
            if i == 0 and csk:
                A.cut(t, cone(at - n * 0.05, at + n * k, dk / 2 + 0.05, d / 2), group)
        if not through and sink > 0 and into:
            A.cut(into, cyl(at - n * 0.05, at + n * sink, CBORE[d] / 2), group)
        desig = f"{std} - M{d:g} x {L:g} - {grade}" if std != "ISO 7379" else f"ISO 7379 - {SHOULDER[d]:g} x {shoulder:g} - M{d:g} - 12.9"
        p = A.add(name, shape, group, self._mat(grade if std != "ISO 7379" else "12.9"), "fastener", std=desig, note=note)
        p.meta = dict(type="screw", std=std, d=d, L=L, Lsh=Lsh, seat=seat, tip=tip, n=n, head=head, through=through, into=into,
                      insert=insert, grip=grip, eng=eng, washer=None, clamp=clamp, breaks=breaks, sink=sink, csk=csk, shoulder=shoulder)
        if washer:
            w = A.add(f"Wsh_{name}", tube(at + n * (sink - wt), at + n * sink, wo / 2, wi / 2), group, self._mat(grade), "fastener",
                      std=f"{washer} - {d:g} - {'A2' if grade.startswith('A') else '200 HV'}")
            p.meta["washer"] = w.name
            A.joint("clamped", w.name, name, "under the screw head")
        chain = through + ([into] if into else [])
        for a_, b_ in zip(chain, chain[1:]):
            A.joint("screwed" if clamp else "spring", a_, b_, desig, gap=gap if clamp else 60.0)
        if chain:
            A.joint("screwed" if clamp else "spring", name, chain[0], "head seat", gap=0.02 if clamp else 60.0)
            A.joint("thread", name, chain[-1], desig, gap=0.02)
        self._row(name=name, group=group, designation=desig, title=TITLE[std], d=d, L=L, through=", ".join(through), into=into or "",
                  thread="wire thread insert" if insert else ("tapped" + (" through" if breaks else " blind") if into else ""),
                  clear=dc if through else "", drill=(INSERT_DRILL[d] if insert else TAP[d]) if into else "", grip=round(grip, 2),
                  engaged=round(eng, 2), washer=washer or "", torque=TORQUE.get(d, "") if clamp else "", note=note)
        return p

    def _to(self, host, group, pt):
        """A point of a part of 'group', expressed where the host is defined: a one-of-a-kind screw on the -x side
        that goes into a left-hand part meets the mirror image of that part."""
        hg = self.A.get(host).group
        if (group == "fixed" and hg == "fixedL" and pt.x < 0) or (group == "carR" and hg in ("car", "foc")):
            return V(-pt.x, pt.y, pt.z)
        return pt

    def setscrew(self, name, group, tip, direction, d, L, into, std="ISO 4026", grade="A2-70", note="", bears_on=None, locknut=False):
        """Set screw threaded through 'into'; 'tip' is its point, the body lies behind it along -direction."""
        A = self.A
        n = unit(direction)
        tip = vec(tip)
        back = tip - n * L
        if std == "ISO 4028":                                   # dog point: a plain pin half a diameter long
            body = cyl(back, tip - n * (0.5 * d), d / 2).fuse(cyl(tip - n * (0.5 * d), tip, DOG[d] / 2))
        else:
            body = cyl(back, tip, d / 2)
        body = body.cut(hexprism(back - n * 0.01, back + n * min(0.6 * d, 0.5 * L), SOCKET_SET[d]))
        segs = line_in(A.get(into).shape, tip - n * 80.0, tip + n * 5.0)
        if not segs:
            raise ValueError(f"{name}: the set screw axis does not pass through {into}")
        # the tapped hole runs through the host along the screw axis
        a0 = segs[0][0] - 80.0
        a1 = segs[-1][1] - 80.0
        A.cut(into, cyl(tip + n * (a0 - 0.5), tip + n * (a1 + 0.5), TAP[d] / 2), group)
        eng = max(0.0, min(a1, -0.5 * d if std == "ISO 4028" else 0.0) - max(a0, -L))     # the dog point carries no thread
        desig = f"{std} - M{d:g} x {L:g} - {'45H' if not grade.startswith('A') else grade}"
        p = A.add(name, body, group, self._mat(grade), "fastener", std=desig, note=note)
        p.meta = dict(type="setscrew", std=std, d=d, L=L, Lsh=L, seat=back, tip=tip, n=n, head=None, through=[], into=into, insert=False,
                      grip=0.0, eng=eng, washer=None, clamp=False, breaks=True, sink=0.0, csk=False, shoulder=0.0)
        A.joint("thread", name, into, desig)
        if bears_on:
            A.joint("seated", name, bears_on, "point of the set screw", gap=0.05)
        self._row(name=name, group=group, designation=desig, title=TITLE[std], d=d, L=L, through="", into=into, thread="tapped through",
                  clear="", drill=TAP[d], grip=0.0, engaged=round(eng, 2), washer="", torque="", note=note)
        if locknut:
            m, h = NUT["ISO 4035"][d]
            seg0 = tip + n * a0
            self.nut(f"Nut_{name}", group, seg0, n * -1.0, d, std="ISO 4035", on=name, against=into, grade=grade)
        return p

    def nut(self, name, group, at, direction, d, std="ISO 4032", on=None, against=None, grade="A2-70", washer=None, note=""):
        """Nut whose bearing face is at 'at'; it extends along 'direction' (away from the part it bears on)."""
        A = self.A
        n = unit(direction)
        at = vec(at)
        s, m = NUT[std][d]
        wt = 0.0
        if washer:
            wi, wo, wt = WASHER[washer][d]
            w = A.add(f"Wsh_{name}", tube(at, at + n * wt, wo / 2, wi / 2), group, self._mat(grade), "fastener",
                      std=f"{washer} - {d:g} - {'A2' if grade.startswith('A') else '200 HV'}")
            if against:
                A.joint("clamped", w.name, against, "under the nut")
        p0 = at + n * wt
        shape = hexprism(p0, p0 + n * m, s).cut(cyl(p0 - n * 0.01, p0 + n * (m + 0.01), d / 2))
        desig = f"{std} - M{d:g} - {'A2-70' if grade.startswith('A') else '8'}"
        p = A.add(name, shape, group, self._mat(grade), "fastener", std=desig, note=note)
        if on:
            A.joint("thread", name, on, desig, gap=0.05)
        if against:
            A.joint("clamped", name, f"Wsh_{name}" if washer else against, "nut face")
        self._row(name=name, group=group, designation=desig, title=TITLE[std], d=d, L="", through="", into=on or "", thread="", clear="",
                  drill="", grip="", engaged=m, washer=washer or "", torque="", note=note)
        return p

    def washer(self, name, group, at, direction, d, std="ISO 7089", grade="A2", against=None):
        A = self.A
        n = unit(direction)
        at = vec(at)
        wi, wo, wt = WASHER[std][d]
        p = A.add(name, tube(at, at + n * wt, wo / 2, wi / 2), group, "stainless" if grade.startswith("A") else "steel", "fastener",
                  std=f"{std} - {d:g} - {grade}")
        if against:
            A.joint("clamped", name, against, "washer")
        return p

    def dowel(self, name, group, p0, p1, d, press=(), slide=(), std="ISO 8734", note=""):
        """Dowel pin from p0 to p1: pressed into the parts 'press', a sliding fit in the parts 'slide'."""
        A = self.A
        p0, p1 = vec(p0), vec(p1)
        L = (p1 - p0).Length
        desig = f"{std} - {d:g} x {L:g} - A - C1"
        p = A.add(name, cyl(p0, p1, d / 2), group, "steel", "fastener", std=desig, note=note)
        for h in press:
            A.fit(name, h, "pressed", f"{d:g} m6 pin in a {d:g} H7 hole")
        for h in slide:
            A.fit(name, h, "fitted", f"{d:g} m6 pin, sliding fit")
        self._row(name=name, group=group, designation=desig, title=TITLE.get(std, "pin"), d=d, L=L, through=", ".join(slide), into=", ".join(press),
                  thread="", clear="", drill=f"{d:g} H7", grip="", engaged="", washer="", torque="", note=note)
        return p


# ------------------------------------------------------------------------------------------------------------
def audit(A, say=None, only=None):
    """Measure every threaded fastener in the finished model.  Returns (list of findings, list of measured rows).
    only: a test on the fastener; where given, only those fasteners are measured."""
    bad, rows = [], []
    solids = [p for p in A.parts if p.kind in ("part", "bought", "optic")]
    for p in A.parts:
        m = p.meta
        if not m or (only and not only(p)):
            continue
        d, n, seat, tip = m["d"], m["n"], m["seat"], m["tip"]
        bb = p.shape.BoundBox
        named = set(m["through"]) | ({m["into"]} if m["into"] else set())
        touched = {}
        frames = {"fixedL": {"fixedL", "fixed"}, "fixed": {"fixed", "fixedL"}, "car": {"car", "carL", "foc"}, "foc": {"car", "foc"},
                  "carL": {"carL", "car"}, "carR": {"carR", "car"}}.get(p.group, {p.group})
        cx = bb.Center.x

        def flip(q):                # the host is defined as a left-hand part and this fastener is on the other side
            return (p.group == "carR" and q.group in ("car", "foc")) or (p.group == "fixed" and q.group == "fixedL" and cx < 0)

        def fpt(q, v_):
            return V(-v_.x, v_.y, v_.z) if flip(q) else v_
        for q in solids:
            if q is p or q.group not in frames:
                continue
            ps = mirror_x(p.shape) if flip(q) else p.shape
            if not ps.BoundBox.intersect(q.shape.BoundBox):
                continue
            try:
                v = ps.common(q.shape).Volume
            except Exception:
                v = -1.0
            if abs(v) > 0.02:
                touched[q.name] = v
        row = dict(name=p.name, designation=p.std, grip=round(m["grip"], 2), engaged=None, ok=True, findings=[])
        for qn, v in touched.items():
            if qn == m["into"] and not m["insert"]:
                continue
            row["findings"].append(f"overlaps {qn} by {v:.1f} mm3")
        if m["into"]:
            need = ENGAGE["insert"] if m["insert"] else ENGAGE.get(A.get(m["into"]).mat.replace("_black", ""), 1.5)
            if not m["clamp"]:
                need = min(need, 1.0)           # a sprung screw carries its spring load only, not a full preload
            if m["insert"]:
                eng = m["eng"]
            else:
                v = touched.get(m["into"], 0.0)
                eng = v / (math.pi / 4 * (d * d - TAP[d] ** 2))
                if abs(eng - m["eng"]) > 0.6:
                    row["findings"].append(f"thread measured {eng:.1f} mm, expected {m['eng']:.1f} mm")
            row["engaged"] = round(eng, 2)
            row["need"] = round(need * d, 2)
            if m["type"] == "screw" and eng < need * d - 0.26:
                row["findings"].append(f"only {eng:.1f} mm of thread in {m['into']} ({A.get(m['into']).mat}); needs {need * d:.1f} mm")
            if m["type"] == "screw" and m["std"] == "ISO 4762" and m["L"] > FULL_THREAD.get(d, 999) and m["L"] - (2 * d + 12) > m["grip"] + 0.3:
                row["findings"].append("plain shank is longer than the grip: the screw would bottom on its shank")
        if m["type"] == "screw":
            if m["L"] not in LENGTHS:
                row["findings"].append(f"{m['L']:g} mm is not a standard length")
            first = (m["through"] or [m["into"]])[0] if (m["through"] or m["into"]) else None
            if first and not m["csk"]:
                under = A.get(m["washer"]).shape if m["washer"] else m["head"]
                q1 = A.get(first)
                us = mirror_x(under) if flip(q1) else under
                ub = us.BoundBox
                host = q1.shape
                if len(host.Faces) > 40:            # measure against the piece of the host near the head: much faster
                    try:
                        loc = host.common(Part.makeBox(ub.XLength + 8, ub.YLength + 8, ub.ZLength + 8, V(ub.XMin - 4, ub.YMin - 4, ub.ZMin - 4)))
                        host = loc if loc.Volume > 1e-6 else host
                    except Exception:
                        pass
                g = us.distToShape(host)[0]
                if m["washer"]:
                    g = max(g, m["head"].distToShape(under)[0])
                if g > 0.02 and m["clamp"]:
                    row["findings"].append(f"head is {g:.2f} mm off its seat on {first}")
            for t in m["through"]:
                qt = A.get(t)
                segs = line_in(qt.shape, fpt(qt, seat - n * 1.0), fpt(qt, tip + n * 1.0))
                if segs:
                    row["findings"].append(f"no clearance hole through {t}")
        row["ok"] = not row["findings"]
        rows.append(row)
        if row["findings"]:
            bad.append((p.name, "; ".join(row["findings"])))
    return bad, rows
