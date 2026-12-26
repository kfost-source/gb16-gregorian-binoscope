"""
gb16_router.py -- routes the controller board.  Any Python with numpy runs it (KiCad's own does).

    python gb16_router.py            reads kicad/pads.json (written by kicad_board.py build), writes kicad/routes.json

How it works.  The board has four copper layers: tracks on the two outer ones, a ground plane and a power plane inside.
The power path from the 24 V terminal through fuse and switch is laid by hand (pre_routes below), as a designer would
do it.  Everything else is found by a maze router on a grid of 0.3175 mm, an eighth of the 2.54 mm pin pitch, so that a
track meets the pins of sockets and connectors squarely and can pass midway between two of them:

  - every pad, track and via is drawn into a map for each track width, grown by the clearance; a cell is free for a net
    if no copper of another net is nearer than the clearance to a track centred there
  - a net is joined piece by piece: the cheapest path (A*, eight directions, two layers, vias where both layers are free)
    from one of its pieces to any other; running close past the pads of other nets costs extra, so their way out stays open
  - a net that has a plane (ground, 3.3 V, the 24 V island) is joined by taking each surface-mounted pad to the nearest
    place where a via can go down to that plane; its through-hole pins reach the plane by themselves
  - a connection that finds no way is tried narrower; if it still finds none, the search is repeated across the tracks
    in its way, those connections are taken up, this one is laid, and the ones taken up are routed again

KiCad's design-rule check is the judge of the result, not this script: it measures every clearance and finds every
pad that is not connected.
"""
import heapq
import json
import math
import os
import sys
import time
from collections import deque

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.join(HERE, "kicad")
G = 2.54 / 8                        # grid
CL = 0.20                           # clearance rule (KiCad checks this one)
SLACK = 0.07                        # what the grid costs: a segment between two free cells stays outside the clearance
EDGE = 0.5                          # copper to board edge
VIA = {"small": (0.8, 0.4), "power": (1.0, 0.6)}
VIA_COST = 28.0
NEAR_PAD, NEAR_COST = 0.75, 2.5     # a cell this near a pad costs this much more: tracks do not hug other parts' pads
RIP_COST = 25.0                     # per cell, when a search is allowed to cross tracks that will then be taken up
MAX_RIPS = 500
WIDTHS = [0.25, 0.4, 0.6, 0.8, 1.0, 1.2]           # track widths the maps are kept for (0.8 and 1.0 are also the via pads)
PLANE_NETS = {"GND": "all", "+3V3": "outside", "+24V": "inside"}     # where on its plane layer each net has copper

J = json.load(open(os.path.join(PRJ, "pads.json")))
W, H = J["size"]
NX, NY = int(W / G) + 1, int(H / G) + 1
N = NX * NY
XS, YS = np.arange(NX) * G, np.arange(NY) * G
PADS = [p for p in J["pads"] if p["copper"] or p["kind"] == "npth"]
NETS = sorted({p["net"] for p in PADS if p["net"]})
NID = {n: i + 1 for i, n in enumerate(NETS)}
P24 = J["plane_24v"]
NETCLASS = J["net_class"]
SEED = int(os.environ.get("GB16_ROUTE_SEED", "1"))     # rev L board (J20, TP1-TP12): seed 1 routes every connection (pass 2); seed 3 (rev J/K) and the other seeds tried did not (dvp/stage5/revL/elec/out/route_seed_trials.txt)


def net_width(net):
    if net in ("GND", "+3V3"):
        return 0.4
    if net == "+24V":
        return 1.2
    c = NETCLASS.get(net, "Default")
    return {"Default": 0.25, "Rail": 0.6, "Motor": 1.0, "Power": 0.6}[c]


def net_via(net):
    return VIA["power"] if (net == "+24V" or NETCLASS.get(net) in ("Motor", "Power")) else VIA["small"]


# ------------------------------------------------------------------------------------------------ the hand-laid power path
def pad_xy(ref, num):
    for p in PADS:
        if p["ref"] == ref and p["num"] == num and p["kind"] != "npth":
            if not (ref in ("Q1", "Q2", "U5") and num == "2") or max(p["w"], p["h"]) > 3:
                return p["x"], p["y"]
    raise KeyError((ref, num))


def pre_routes():
    j1, f1a, f1b = pad_xy("J1", "1"), pad_xy("F1", "1"), pad_xy("F1", "2")
    q1s, q2s, q2d, tvk, tva = pad_xy("Q1", "3"), pad_xy("Q2", "3"), pad_xy("Q2", "2"), pad_xy("D2", "1"), pad_xy("D2", "2")
    d = f1a[1] - 1.04 - j1[1]
    tr = [("+24V_IN", "F", 2.0, [j1, (f1a[0] - d, j1[1]), (f1a[0], f1a[1] - 1.04), f1a]),
          ("+24V_F", "F", 2.0, [f1b, (f1b[0] + 3.0, f1b[1]), (f1b[0] + 6.5, f1b[1] - 3.5)]),
          ("+24V_MID", "F", 2.0, [q1s, (q1s[0], q1s[1] - 3.25), (q2s[0], q2s[1] - 3.25), q2s]),
          ("+24V", "F", 2.4, [q2d, (q2d[0], tvk[1]), tvk]),
          ("GND", "F", 2.3, [tva, (tva[0] + 2.4, tva[1])])]
    vias = [("+24V", q2d[0] + dx, y, *VIA["power"]) for y in (q2d[1] + 4.2, q2d[1] + 5.7, q2d[1] + 7.2) for dx in (-0.6, 0.6)]
    vias += [("+24V", q2d[0] + 2.4, tvk[1], *VIA["power"])]
    vias += [("GND", tva[0] + 2.4, tva[1] + dy, *VIA["power"]) for dy in (-0.65, 0.65)]
    return tr, vias


# ------------------------------------------------------------------------------------------------ maps
def _window(x0, y0, x1, y1, r):
    i0, i1 = max(int((x0 - r) / G), 0), min(int((x1 + r) / G) + 2, NX)
    j0, j1 = max(int((y0 - r) / G), 0), min(int((y1 + r) / G) + 2, NY)
    return i0, i1, j0, j1


def _dist(shape, i0, i1, j0, j1):
    """Distance from each cell centre of the window to the copper shape (0 inside)."""
    X, Y = XS[None, i0:i1], YS[j0:j1, None]
    kind = shape[0]
    if kind == "rect":
        _, cx, cy, hw, hh = shape
        return np.hypot(np.maximum(np.abs(X - cx) - hw, 0), np.maximum(np.abs(Y - cy) - hh, 0))
    if kind == "circle":
        _, cx, cy, r = shape
        return np.maximum(np.hypot(X - cx, Y - cy) - r, 0)
    _, ax, ay, bx, by, r = shape                                        # capsule: a track, or an oval pad
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0, 1) if L2 > 1e-12 else 0.0
    return np.maximum(np.hypot(X - (ax + t * dx), Y - (ay + t * dy)) - r, 0)


def _bbox(shape):
    if shape[0] == "rect":
        return shape[1] - shape[3], shape[2] - shape[4], shape[1] + shape[3], shape[2] + shape[4]
    if shape[0] == "circle":
        return shape[1] - shape[3], shape[2] - shape[3], shape[1] + shape[3], shape[2] + shape[3]
    return min(shape[1], shape[3]) - shape[5], min(shape[2], shape[4]) - shape[5], max(shape[1], shape[3]) + shape[5], max(shape[2], shape[4]) + shape[5]


class Maps:
    """For each track width and each outer layer: 0 free, n > 0 free for net n only, -1 blocked.
    'hard' holds what never moves (board edge, pads, the hand-laid tracks); 'blk' holds that and every routed track."""

    def __init__(self):
        self.hard = {w: [np.zeros((NY, NX), np.int16), np.zeros((NY, NX), np.int16)] for w in WIDTHS}
        self.novia_hard = np.zeros((NY, NX), bool)
        self.near = [np.zeros((NY, NX), bool), np.zeros((NY, NX), bool)]
        for w in WIDTHS:
            m = EDGE + w / 2
            edge = (XS[None, :] < m) | (XS[None, :] > W - m) | (YS[:, None] < m) | (YS[:, None] > H - m)
            for lay in (0, 1):
                self.hard[w][lay][edge] = -1
        self.reset()

    def reset(self):
        self.blk = {w: [a.copy() for a in self.hard[w]] for w in WIDTHS}
        self.novia = self.novia_hard.copy()

    def add(self, shape, net_id, layers, hard=False, extra=0.0):
        """Draw a copper shape of a net (net_id -1: belongs to no net) into every map."""
        bb = _bbox(shape)
        for w in WIDTHS:
            r = w / 2 + CL + SLACK + extra
            i0, i1, j0, j1 = _window(*bb, r)
            near = _dist(shape, i0, i1, j0, j1) < r - 1e-9
            for target in ((self.hard, self.blk) if hard else (self.blk,)):
                for lay in layers:
                    a = target[w][lay][j0:j1, i0:i1]
                    if net_id > 0:
                        clash = near & (a != 0) & (a != net_id)
                        a[near & (a == 0)] = net_id
                        a[clash] = -1
                    else:
                        a[near] = -1

    def forbid_vias(self, shape, r, hard=False):
        i0, i1, j0, j1 = _window(*_bbox(shape), r)
        m = _dist(shape, i0, i1, j0, j1) < r
        self.novia[j0:j1, i0:i1] |= m
        if hard:
            self.novia_hard[j0:j1, i0:i1] |= m

    def mark_near(self, shape, layers):
        i0, i1, j0, j1 = _window(*_bbox(shape), NEAR_PAD)
        m = _dist(shape, i0, i1, j0, j1) < NEAR_PAD
        for lay in layers:
            self.near[lay][j0:j1, i0:i1] |= m

    @staticmethod
    def cells_inside(shape):
        i0, i1, j0, j1 = _window(*_bbox(shape), 0.0)
        jj, ii = np.nonzero(_dist(shape, i0, i1, j0, j1) < 1e-9)
        return [int((j + j0) * NX + (i + i0)) for j, i in zip(jj, ii)]


def pad_shape(p):
    if p["kind"] == "npth":
        return ("circle", p["x"], p["y"], p["drill"] / 2)
    if p["shape"] == "circle":
        return ("circle", p["x"], p["y"], p["w"] / 2)
    if p["shape"] == "oval":
        r = min(p["w"], p["h"]) / 2
        if p["w"] >= p["h"]:
            return ("capsule", p["x"] - p["w"] / 2 + r, p["y"], p["x"] + p["w"] / 2 - r, p["y"], r)
        return ("capsule", p["x"], p["y"] - p["h"] / 2 + r, p["x"], p["y"] + p["h"] / 2 - r, r)
    return ("rect", p["x"], p["y"], p["w"] / 2, p["h"] / 2)


def plane_mask(mode):
    """Cells where a via reaches the plane copper of a net (1 mm inside the copper's outline)."""
    X, Y = XS[None, :], YS[:, None]
    board = (X > 1.0) & (X < W - 1.0) & (Y > 1.0) & (Y < H - 1.0)
    x0, x1 = min(p[0] for p in P24), max(p[0] for p in P24)
    y0, y1 = min(p[1] for p in P24), max(p[1] for p in P24)
    if mode == "all":
        return board & np.ones((NY, NX), bool)
    if mode == "inside":
        return board & (X > x0 + 1.0) & (X < x1 - 1.0) & (Y > y0 + 1.0) & (Y < y1 - 1.0)
    return board & ~((X > x0 - 1.5) & (X < x1 + 1.5) & (Y > y0 - 1.5) & (Y < y1 + 1.5))


XY = lambda c: ((c % NX) * G, (c // NX) * G)
CELL = lambda x, y: min(int(round(y / G)), NY - 1) * NX + min(int(round(x / G)), NX - 1)


# ------------------------------------------------------------------------------------------------ the router
class Router:
    def __init__(self, order_first=()):
        self.maps = Maps()
        self.records = []                               # every laid connection: dict(net, tracks, vias, cells, start, end, plane, fixed)
        self.cells = {n: [dict(), dict()] for n in NETS}                    # net -> per layer {cell: node}
        self.through = {n: set() for n in NETS}                             # cells where the net changes layer for free
        self.parent, self.net_of, self.pts = [], [], []                     # union-find over pads, connections, planes
        self.nodes_of = {n: [] for n in NETS}
        self.plane = {n: plane_mask(m) for n, m in PLANE_NETS.items() if n in NID}
        self.plane_node, self.pad_node, self.pad_cells = {}, {}, {}
        self.pads_of = {n: [] for n in NETS}
        self.rips, self.net_rips, self.log = 0, {}, []
        self.order_first = list(order_first)
        for k, p in enumerate(PADS):
            shape = pad_shape(p)
            if p["kind"] == "npth":
                self.maps.add(shape, -1, (0, 1), hard=True, extra=0.1)
                self.maps.forbid_vias(shape, 0.3 + 0.5 + 0.25, hard=True)
                continue
            layers = (0,) if p["kind"] == "smd" else (0, 1)
            self.maps.add(shape, NID.get(p["net"], -1), layers, hard=True)
            self.maps.forbid_vias(shape, 0.4 + 0.2, hard=True)
            self.maps.mark_near(shape, layers)
            if p["net"]:
                self.pads_of[p["net"]].append(k)
                self.pad_cells[k] = (layers, self.maps.cells_inside(shape))
        self.near = [m.ravel().astype(np.uint8).tobytes() for m in self.maps.near]
        tr, vias = pre_routes()
        for net, lay, width, pts in tr:
            rec = dict(net=net, tracks=[("FB".index(lay), width, a, b) for a, b in zip(pts, pts[1:])], vias=[], cells=[], start=None, end=None, plane=False,
                       fixed=True, pads=[k for k in self.pads_of[net] for q in pts
                                         if abs(PADS[k]["x"] - q[0]) <= PADS[k]["w"] / 2 and abs(PADS[k]["y"] - q[1]) <= PADS[k]["h"] / 2], pts=list(pts))
            rec["vias"] = [(x, y, pad, drill) for n2, x, y, pad, drill in vias if n2 == net]
            self.records.append(rec)
            self.draw(rec)
        for net in NETS:
            self.reset_net(net)

    # ---- union-find
    def node(self, net, pt):
        self.parent.append(len(self.parent))
        self.net_of.append(net)
        self.pts.append([pt] if pt else [])
        self.nodes_of[net].append(len(self.parent) - 1)
        return len(self.parent) - 1

    def find(self, a):
        while self.parent[a] != a:
            self.parent[a] = self.parent[self.parent[a]]
            a = self.parent[a]
        return a

    def union(self, a, b):
        a, b = self.find(a), self.find(b)
        if a != b:
            self.parent[b] = a
            self.pts[a] += self.pts[b]
            self.pts[b] = []
        return a

    def roots(self, net):
        plane_root = self.find(self.plane_node[net]) if net in self.plane_node else None
        rs = {self.find(nd) for nd in self.nodes_of[net]}
        return [r for r in rs if self.pts[r] or r == plane_root], plane_root

    # ---- drawing copper into the maps, and the bookkeeping of one net
    def draw(self, rec):
        nid = NID[rec["net"]]
        for lay, width, a, b in rec["tracks"]:
            self.maps.add(("capsule", a[0], a[1], b[0], b[1], width / 2), nid, (lay,), hard=rec["fixed"])
        for x, y, pad, drill in rec["vias"]:
            shape = ("circle", x, y, pad / 2)
            self.maps.add(shape, nid, (0, 1), hard=rec["fixed"])
            self.maps.forbid_vias(shape, pad / 2 + 0.5 + 0.1, hard=rec["fixed"])       # the next via keeps its hole clear of this one

    def attach(self, rec):
        """Enter a connection into the bookkeeping of its net.  False if what it hung on is gone."""
        net = rec["net"]
        ends = []
        for key in (rec["start"], rec["end"]):
            if key is not None:
                nd = self.cells[net][key[0]].get(key[1])
                if nd is None:
                    return False
                ends.append(nd)
        nd = self.node(net, None)
        for e in ends:
            self.union(nd, e)
        for k in rec.get("pads", ()):
            self.union(nd, self.pad_node[k])
        for lay, c in rec["cells"]:
            self.cells[net][lay].setdefault(c, nd)
        for x, y, pad, drill in rec["vias"]:
            if not rec["fixed"]:
                c = CELL(x, y)
                self.cells[net][0].setdefault(c, nd)
                self.cells[net][1].setdefault(c, nd)
                self.through[net].add(c)
            if net in self.plane and self.plane[net].flat[CELL(x, y)]:
                self.union(nd, self.plane_node[net])
        self.pts[self.find(nd)] += rec["pts"]
        return True

    def reset_net(self, net):
        """Rebuild the bookkeeping of one net from its pads and the connections it still has."""
        for nd in self.nodes_of[net]:
            self.net_of[nd] = None
        self.nodes_of[net] = []
        self.cells[net] = [dict(), dict()]
        self.through[net] = set()
        if net in self.plane:
            self.plane_node[net] = self.node(net, None)
        for k in self.pads_of[net]:
            p = PADS[k]
            nd = self.node(net, (p["x"], p["y"]))
            self.pad_node[k] = nd
            layers, cells = self.pad_cells[k]
            for c in cells:
                for lay in layers:
                    self.cells[net][lay][c] = nd
            if p["kind"] == "tht":
                self.through[net].update(cells)
                if net in self.plane and self.plane[net].flat[CELL(p["x"], p["y"])]:
                    self.union(nd, self.plane_node[net])
        dropped = 0
        for rec in [r for r in self.records if r["net"] == net]:
            if not self.attach(rec):
                self.records.remove(rec)                # it hung on a connection that was taken up
                dropped += 1
        return dropped

    def redraw(self):
        self.maps.reset()
        for rec in self.records:
            if not rec["fixed"]:
                self.draw(rec)

    # ---- one connection
    def connect(self, net, src, target, width, use_plane, relaxed=False):
        """A* from the cells of group src to any other copper of the net (or down to its plane).
        Normally lays the connection and returns True.  relaxed: tracks of other nets may be crossed at a price;
        nothing is laid and the path is returned."""
        nid = NID[net]
        vpad, vdrill = net_via(net)

        def freemaps(src_maps, novia):
            m, vm = src_maps[width], src_maps[vpad]
            fr = [((m[l] == 0) | (m[l] == nid)).ravel().astype(np.uint8).tobytes() for l in (0, 1)]
            vo = (((vm[0] == 0) | (vm[0] == nid)) & ((vm[1] == 0) | (vm[1] == nid)) & ~novia).ravel().astype(np.uint8).tobytes()
            return fr, vo
        free, viaok = freemaps(self.maps.blk, self.maps.novia)
        pfree, pviaok = freemaps(self.maps.hard, self.maps.novia_hard) if relaxed else (free, viaok)
        plane = self.plane[net].ravel().astype(np.uint8).tobytes() if use_plane else None
        through = self.through[net]
        near = self.near
        goal = [bytearray(N), bytearray(N)]
        starts = []
        for l in (0, 1):
            for c, nd in self.cells[net][l].items():
                if self.find(nd) == src:
                    if pfree[l][c]:
                        starts.append(l * N + c)
                else:
                    goal[l][c] = 1
        if not starts:
            return False
        tx, ty = (int(round(target[0] / G)), int(round(target[1] / G))) if target else (None, None)
        SINK = 2 * N
        best, par, heap = {}, {}, []
        for s in starts:
            best[s] = 0.0
            heapq.heappush(heap, (0.0, 0.0, s))
        # the outer layers each have a preferred direction, which keeps tracks from fencing each other in
        moves = [[(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.35), (0, -1, 1.35), (1, 1, 1.6), (1, -1, 1.6), (-1, 1, 1.6), (-1, -1, 1.6)],
                 [(1, 0, 1.35), (-1, 0, 1.35), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.6), (1, -1, 1.6), (-1, 1, 1.6), (-1, -1, 1.6)]]
        end, pops, limit = None, 0, (2500000 if relaxed else 900000)
        while heap:
            f, g, key = heapq.heappop(heap)
            if g > best.get(key, 1e18):
                continue
            if key == SINK:
                end = key
                break
            l, c = divmod(key, N)
            if goal[l][c]:
                end = key
                break
            pops += 1
            if pops > limit:
                break
            if plane is not None and plane[c] and pviaok[c] and c not in through:
                ng = g + VIA_COST + (0.0 if viaok[c] else 3 * RIP_COST)
                if ng < best.get(SINK, 1e18):
                    best[SINK] = ng
                    par[SINK] = key
                    heapq.heappush(heap, (ng, ng, SINK))
            i, j = c % NX, c // NX
            fl, pl, nr = free[l], pfree[l], near[l]
            for di, dj, cost in moves[l]:
                nc = c + dj * NX + di
                if not pl[nc]:
                    continue
                ng = g + cost + (NEAR_COST if nr[nc] else 0.0) + (0.0 if fl[nc] else RIP_COST)
                nk = l * N + nc
                if ng < best.get(nk, 1e18):
                    best[nk] = ng
                    par[nk] = key
                    if tx is None:
                        h = 0.0
                    else:
                        ax, ay = abs(i + di - tx), abs(j + dj - ty)
                        h = max(ax, ay) + 0.414 * min(ax, ay)
                    heapq.heappush(heap, (ng + 1.25 * h, ng, nk))
            ol = 1 - l
            if pfree[ol][c]:
                if c in through:
                    cost = 0.3
                elif pviaok[c]:
                    cost = VIA_COST + (0.0 if viaok[c] else 3 * RIP_COST)
                else:
                    cost = None
                if cost is not None:
                    ng = g + cost + (0.0 if free[ol][c] else RIP_COST)
                    nk = ol * N + c
                    if ng < best.get(nk, 1e18):
                        best[nk] = ng
                        par[nk] = key
                        if tx is None:
                            h = 0.0
                        else:
                            ax, ay = abs(i - tx), abs(j - ty)
                            h = max(ax, ay) + 0.414 * min(ax, ay)
                        heapq.heappush(heap, (ng + 1.25 * h, ng, nk))
        if end is None:
            return False
        path = []
        key = end
        to_plane = end == SINK
        if to_plane:
            key = par[key]
        while True:
            path.append(key)
            if key not in par:
                break
            key = par[key]
        path.reverse()
        if relaxed:
            return path, to_plane
        # lay it: runs on one layer, a via wherever the layer changes away from a through-hole pin or an own via
        first_l, first_c = divmod(path[0], N)
        last_l, last_c = divmod(path[-1], N)
        start_pt = self._pad_centre(net, first_l, first_c)
        end_pt = None if to_plane else self._pad_centre(net, last_l, last_c)
        rec = dict(net=net, tracks=[], vias=[], cells=[], start=(first_l, first_c), end=None if to_plane else (last_l, last_c), plane=to_plane, fixed=False, pts=[])
        run, runs = [path[0]], []
        for a, b in zip(path, path[1:]):
            if a // N != b // N:
                runs.append(run)
                run = [b]
                if a % N not in through:
                    rec["vias"].append((*XY(a % N), vpad, vdrill))
            else:
                run.append(b)
        runs.append(run)
        for k, run in enumerate(runs):
            l = run[0] // N
            pts = [XY(c % N) for c in run]
            if k == 0 and start_pt:
                pts.insert(0, start_pt)
            if k == len(runs) - 1 and end_pt:
                pts.append(end_pt)
            pts = self._simplify(pts)
            rec["tracks"] += [(l, width, a, b) for a, b in zip(pts, pts[1:]) if math.hypot(a[0] - b[0], a[1] - b[1]) > 1e-6]
            rec["cells"] += [(l, c % N) for c in run]
            rec["pts"] += pts
        if to_plane:
            rec["vias"].append((*XY(path[-1] % N), vpad, vdrill))
        self.records.append(rec)
        self.draw(rec)
        ok = self.attach(rec)
        assert ok
        return True

    def _pad_centre(self, net, l, c):
        nd = self.cells[net][l].get(c)
        for k in self.pads_of[net]:
            if self.pad_node[k] == nd:
                return (PADS[k]["x"], PADS[k]["y"])
        return None

    @staticmethod
    def _simplify(pts):
        out = [pts[0]]
        for p in pts[1:]:
            if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) < 1e-9:
                continue
            if len(out) >= 2:
                ax, ay = out[-1][0] - out[-2][0], out[-1][1] - out[-2][1]
                bx, by = p[0] - out[-1][0], p[1] - out[-1][1]
                if abs(ax * by - ay * bx) < 1e-9 and ax * bx + ay * by > 0:
                    out[-1] = p
                    continue
            out.append(p)
        return out

    def in_the_way(self, net, path, width):
        """The laid connections of other nets that a track along this path would come too close to."""
        vpad = net_via(net)[0]
        pts = {0: [], 1: []}
        via_pts = []
        for a, b in zip(path, path[1:]):
            if a // N != b // N and (a % N) not in self.through[net]:
                via_pts.append(XY(a % N))
        for key in path:
            pts[key // N].append(XY(key % N))
        hit = set()
        for ri, rec in enumerate(self.records):
            if rec["fixed"] or rec["net"] == net:
                continue
            for lay, w, a, b in rec["tracks"]:
                cand = [(pts[lay], width / 2)] + [(via_pts, vpad / 2)]
                for group, half in cand:
                    if not group:
                        continue
                    Pn = np.asarray(group)
                    dx, dy = b[0] - a[0], b[1] - a[1]
                    L2 = dx * dx + dy * dy
                    t = np.clip(((Pn[:, 0] - a[0]) * dx + (Pn[:, 1] - a[1]) * dy) / L2, 0, 1) if L2 > 1e-12 else 0.0
                    dmin = np.hypot(Pn[:, 0] - (a[0] + t * dx), Pn[:, 1] - (a[1] + t * dy)).min()
                    if dmin < half + w / 2 + CL + SLACK:
                        hit.add(ri)
            for x, y, pad, drill in rec["vias"]:
                for group, half in ((pts[0] + pts[1], width / 2), (via_pts, vpad / 2 + 0.6)):
                    if group:
                        Pn = np.asarray(group)
                        if np.hypot(Pn[:, 0] - x, Pn[:, 1] - y).min() < half + pad / 2 + CL + SLACK:
                            hit.add(ri)
        return [self.records[ri] for ri in sorted(hit)]

    # ---- a whole net
    def route_net(self, net, queue):
        widths = [w for w in WIDTHS if w <= net_width(net) + 1e-9 and w != 0.8][::-1]
        guard, skip = 0, set()
        while guard < 400:
            guard += 1
            roots, plane_root = self.roots(net)
            if len(roots) < 2:
                return True
            if all(r in skip or r == plane_root for r in roots):
                return False
            # the piece to grow from: the one nearest to any other piece (the plane counts as everywhere it reaches)
            best = None
            for r in roots:
                if r == plane_root or r in skip:
                    continue
                for q in roots:
                    if q == r:
                        continue
                    if q == plane_root:
                        d, t = min((self._to_plane(net, p) for p in self.pts[r]), key=lambda v: v[0])
                    elif not self.pts[q]:
                        continue
                    else:
                        d, t = min(((math.hypot(a[0] - b[0], a[1] - b[1]), b) for a in self.pts[r] for b in self.pts[q]), key=lambda v: v[0])
                    if best is None or d < best[0]:
                        best = (d, r, q, t)
            d, r, q, t = best
            use_plane = plane_root is not None and r != plane_root
            target = None if (use_plane and q == plane_root and d == 0.0) else t
            done = False
            for w in widths:
                if self.connect(net, r, target, w, use_plane):
                    done = True
                    if w < widths[0]:
                        self.log.append(f"{net}: one connection narrowed to {w} mm")
                    break
            if not done and self.rips < MAX_RIPS:
                for w in widths:
                    found = self.connect(net, r, target, w, use_plane, relaxed=True)
                    if not found:
                        continue
                    victims = self.in_the_way(net, found[0], w)
                    if not victims or any(self.net_rips.get(v["net"], 0) >= 8 for v in victims):
                        continue
                    nets = sorted({v["net"] for v in victims})
                    for v in victims:
                        self.records.remove(v)
                    for n2 in nets:
                        self.net_rips[n2] = self.net_rips.get(n2, 0) + 1
                        self.reset_net(n2)
                    self.rips += 1
                    self.redraw()
                    done = self.connect(net, r, target, w, use_plane)
                    for n2 in nets:
                        if n2 not in queue:
                            queue.append(n2)
                    if done:
                        break
            if not done:
                skip.add(r)                             # leave this piece and go on with the others; another may still reach it
        return False

    def _to_plane(self, net, p):
        if self.plane[net].flat[CELL(p[0], p[1])]:
            return 0.0, p
        x0, x1 = min(q[0] for q in P24), max(q[0] for q in P24)
        y0, y1 = min(q[1] for q in P24), max(q[1] for q in P24)
        if PLANE_NETS[net] == "inside":
            t = (min(max(p[0], x0 + 1.5), x1 - 1.5), min(max(p[1], y0 + 1.5), y1 - 1.5))
        else:
            cands = [(x0 - 2.0, p[1]), (x1 + 2.0, p[1]), (p[0], y0 - 2.0)]
            t = min(cands, key=lambda c: math.hypot(c[0] - p[0], c[1] - p[1]))
        return max(math.hypot(t[0] - p[0], t[1] - p[1]), 0.01), t

    def unrouted(self):
        """What is still in pieces: (net, a point of the piece) for every piece beyond the main one of each net."""
        out = []
        for net in NETS:
            roots, plane_root = self.roots(net)
            if len(roots) > 1:
                main = plane_root if plane_root is not None else max(roots, key=lambda r: len(self.pts[r]))
                out += [(net, [round(v, 2) for v in self.pts[r][0]]) for r in roots if r != main]
        return out

    def run(self):
        def span(net):
            ps = [(PADS[k]["x"], PADS[k]["y"]) for k in self.pads_of[net]]
            return (max(q[0] for q in ps) - min(q[0] for q in ps)) + (max(q[1] for q in ps) - min(q[1] for q in ps))
        todo = [n for n in NETS if len(self.pads_of[n]) >= 2]
        rank = {"Motor": 1, "Power": 0, "Rail": 3, "Default": 4}
        key = lambda n: (0 if n in self.order_first else 1, 0 if n in PLANE_NETS else 1, rank[NETCLASS.get(n, "Default")] if n not in PLANE_NETS else 0,
                         span(n) * (1.0 + 0.15 * (((NID[n] * 7919 + SEED * 104729) % 97) / 97.0 - 0.5) * (1 if SEED else 0)))
        queue = deque(sorted(todo, key=key))
        t0 = time.time()
        while queue:
            self.route_net(queue.popleft(), queue)
        self.failed = self.unrouted()
        # what is left over gets further turns on the board as it stands, with the count of removals started afresh and the shortest-lived
        # tracks made dearer to cross each time
        global RIP_COST
        keep, first_cost = (len(self.failed), list(self.records)), RIP_COST
        for turn in range(int(os.environ.get("GB16_ROUTE_TURNS", "0"))):
            if not self.failed:
                break
            self.net_rips, self.rips = {}, 0
            RIP_COST = first_cost * (0.3, 1.0, 2.5, 0.6)[(turn + SEED) % 4]
            queue = deque(sorted({n for n, _ in self.failed}, key=lambda n: (NID[n] * 7919 + (turn + 1) * 104729 * (SEED + 1)) % 97))
            while queue:
                self.route_net(queue.popleft(), queue)
            self.failed = self.unrouted()
            print(f"  turn {turn + 1}: {len(self.failed)} left ({', '.join(sorted({n for n, _ in self.failed}))}), {self.rips} removals, {time.time() - t0:.0f} s", flush=True)
            if len(self.failed) <= keep[0]:
                keep = (len(self.failed), list(self.records))
        RIP_COST = first_cost
        if keep[0] < len(self.failed):
            self.records = keep[1]
            for net in NETS:
                self.reset_net(net)
            self.redraw()
            self.failed = self.unrouted()
        return time.time() - t0

    def start_from(self, path):
        """Take over the tracks of an earlier routes.json (GB16_ROUTE_FROM), so that a small change of the circuit leaves the rest of the
        board as it was.  Copper of a net that is gone or that now runs too close to a pad is left out and routed afresh."""
        old = json.load(open(path))
        fixed = {(n, "FB".index(l), round(a[0], 3), round(a[1], 3), round(b[0], 3), round(b[1], 3)) for n, l, w, p in pre_routes()[0] for a, b in zip(p, p[1:])}
        fvias = {(n, round(x, 3), round(y, 3)) for n, x, y, _, _ in pre_routes()[1]}
        skip = set(filter(None, os.environ.get("GB16_ROUTE_AFRESH", "").split(",")))
        kept = dropped = 0
        # the old tracks were clean against the old parts, so only parts that carry no old net name need a look: GB16_ROUTE_NEW lists them
        names = set(os.environ.get("GB16_ROUTE_NEW", "").split(","))
        fresh = [((0,) if p["kind"] == "smd" else (0, 1), p["net"], p["x"], p["y"], p["w"] / 2, p["h"] / 2) for p in PADS if p["ref"] in names]
        for net in NETS:
            if net in skip:
                continue
            tr = [("FB".index(l), w, (x0, y0), (x1, y1)) for n, l, w, x0, y0, x1, y1 in old["tracks"] if n == net
                  and (n, "FB".index(l), round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3)) not in fixed]
            vi = [(x, y, p, d) for n, x, y, p, d in old["vias"] if n == net and (n, round(x, 3), round(y, 3)) not in fvias]
            hits = lambda q, half, lays: any(nn != net and set(ly) & set(lays) and math.hypot(max(abs(q[0] - x) - hw, 0), max(abs(q[1] - y) - hh, 0)) < half + CL + SLACK
                                             for ly, nn, x, y, hw, hh in fresh)
            walk = lambda t: [(t[2][0] + (t[3][0] - t[2][0]) * k / 40, t[2][1] + (t[3][1] - t[2][1]) * k / 40) for k in range(41)]
            n0 = len(tr) + len(vi)
            tr = [t for t in tr if not any(hits(q, t[1] / 2, (t[0],)) for q in walk(t))]
            vi = [v for v in vi if not hits(v[:2], v[2] / 2, (0, 1))]
            if n0 > len(tr) + len(vi):
                dropped += n0 - len(tr) - len(vi)
                self.log.append(f"{net}: {n0 - len(tr) - len(vi)} old pieces of track taken up")
            up = list(range(len(tr) + len(vi)))

            def top(i):
                while up[i] != i:
                    i = up[i]
                return i

            def on(q, t):
                (ax, ay), (bx, by) = t[2], t[3]
                L2 = (bx - ax) ** 2 + (by - ay) ** 2
                k = min(max(((q[0] - ax) * (bx - ax) + (q[1] - ay) * (by - ay)) / L2, 0), 1) if L2 else 0
                return math.hypot(q[0] - ax - k * (bx - ax), q[1] - ay - k * (by - ay)) < 2e-3
            for i, t in enumerate(tr):
                for j, u in enumerate(tr):
                    if j != i and t[0] == u[0] and (on(t[2], u) or on(t[3], u)):
                        up[top(i)] = top(j)
                for j, v in enumerate(vi):
                    if on(v[:2], t):
                        up[top(i)] = top(len(tr) + j)
            for g in sorted({top(i) for i in range(len(up))}):
                T = [t for i, t in enumerate(tr) if top(i) == g]
                V = [v for i, v in enumerate(vi) if top(len(tr) + i) == g]
                cells = []
                for lay, w, a, b in T:
                    n = max(int(math.hypot(b[0] - a[0], b[1] - a[1]) / G * 2), 1)
                    for k in range(n + 1):
                        c = CELL(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
                        if not cells or cells[-1] != (lay, c):
                            cells.append((lay, c))
                pads = [k for k in self.pads_of[net] if any(lay in self.pad_cells[k][0] and abs(PADS[k]["x"] - q[0]) <= PADS[k]["w"] / 2
                        and abs(PADS[k]["y"] - q[1]) <= PADS[k]["h"] / 2 for lay, w, a, b in T for q in (a, b))]
                rec = dict(net=net, tracks=T, vias=V, cells=cells, start=None, end=None, plane=False, fixed=False, pads=pads, pts=[q for t in T for q in t[2:]] or [V[0][:2]])
                self.records.append(rec)
                self.draw(rec)
                self.attach(rec)
                kept += 1
        print(f"taken over from {os.path.basename(path)}: {kept} pieces, {dropped} segments taken up, {len(self.unrouted())} connections to make", flush=True)

    def prune(self, tracks, vias):
        """Take away the loose ends that are left where old tracks were taken up."""
        def on(q, t):
            dx, dy = t[5] - t[3], t[6] - t[4]
            L2 = dx * dx + dy * dy
            k = min(max(((q[0] - t[3]) * dx + (q[1] - t[4]) * dy) / L2, 0), 1) if L2 else 0
            return math.hypot(q[0] - t[3] - k * dx, q[1] - t[4] - k * dy) < max(t[2] / 2 - 0.02, 0.01)

        def pad(net, q, lay):
            return any(lay in self.pad_cells[k][0] and abs(PADS[k]["x"] - q[0]) <= PADS[k]["w"] / 2 and abs(PADS[k]["y"] - q[1]) <= PADS[k]["h"] / 2 for k in self.pads_of[net])
        while True:
            T, V = {}, {}
            for t in tracks:
                T.setdefault(t[0], []).append(t)
            for v in vias:
                V.setdefault(v[0], []).append(v)
            ok = lambda t, q: (any(u is not t and u[1] == t[1] and on(q, u) for u in T[t[0]]) or pad(t[0], q, "FB".index(t[1]))
                               or any(math.hypot(v[1] - q[0], v[2] - q[1]) < v[3] / 2 for v in V.get(t[0], [])))
            t2 = [t for t in tracks if t[2] >= 1.9 or (ok(t, t[3:5]) and ok(t, t[5:7]))]
            v2 = [v for v in vias if v[0] in self.plane or len({t[1] for t in T.get(v[0], []) if on(v[1:3], t)}) == 2]
            if len(t2) == len(tracks) and len(v2) == len(vias):
                return tracks, vias
            tracks, vias = t2, v2

    def output(self):
        tracks = [(r["net"], "FB"[lay], w, round(a[0], 4), round(a[1], 4), round(b[0], 4), round(b[1], 4)) for r in self.records for lay, w, a, b in r["tracks"]]
        vias = [(r["net"], round(x, 4), round(y, 4), pad, drill) for r in self.records for x, y, pad, drill in r["vias"]]
        if os.environ.get("GB16_ROUTE_FROM"):
            tracks, vias = self.prune(tracks, vias)
        return tracks, vias


def main():
    first, best = [], None
    for attempt in range(1, 2 if os.environ.get("GB16_ROUTE_TURNS") else 5):
        r = Router(order_first=first)
        if os.environ.get("GB16_ROUTE_FROM"):
            r.start_from(os.environ["GB16_ROUTE_FROM"])
        secs = r.run()
        nets_failed = sorted({n for n, _ in r.failed})
        tracks, vias = r.output()
        print(f"pass {attempt}: {len(tracks)} segments, {len(vias)} vias, {r.rips} times tracks taken up and relaid, "
              f"{len(r.failed)} connections not made ({', '.join(nets_failed) or 'none'}), {secs:.0f} s", flush=True)
        if best is None or len(r.failed) < len(best.failed):
            best = r
        if not r.failed:
            break
        new = [n for n in nets_failed if n not in first]
        if not new:
            break
        first = new + first
    r = best
    tracks, vias = r.output()
    length = sum(math.hypot(t[5] - t[3], t[6] - t[4]) for t in tracks)
    json.dump(dict(size=[W, H], tracks=tracks, vias=vias, failed=r.failed), open(os.path.join(PRJ, "routes.json"), "w"))
    lines = [f"router: {len(tracks)} track segments, {length:.0f} mm; {len(vias)} vias; tracks taken up and relaid {r.rips} times; "
             f"connections not made: {len(r.failed)}"]
    lines += [f"  not made: {n} near {p}" for n, p in r.failed] + [f"  {m}" for m in r.log]
    open(os.path.join(PRJ, "route_report.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 1 if r.failed else 0


if __name__ == "__main__":
    sys.exit(main())
