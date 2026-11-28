"""2D plane-stress FEA of the weakest gear tooth (12T, as built) with scikit-fem.

Meshes one tooth plus a slice of rim straight from the involute profile used in the CAD,
clamps the rim, applies a normal force along the line of action at the tooth tip
(worst case for bending), and reports the peak root stress. Compares against the Lewis
formula used in strength_check.py to get a stress-concentration factor for the hand calcs.

usage: python fea_tooth.py [out.json]
"""
import json, math, os, sys
import numpy as np
import triangle as tr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.tri import Triangulation
from shapely.geometry import Polygon, Point
from shapely import affinity
from skfem import MeshTri, Basis, ElementVector, ElementTriP2, FacetBasis, asm, solve, condense, LinearForm
from skfem.models.elasticity import linear_elasticity, lame_parameters

sys.path.insert(0, os.path.dirname(__file__))
from gearprofile import ext_poly, PA
from build_cad import P

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E, NU = 3500.0, 0.36            # PLA, MPa
N_TEETH = 12
LEWIS_Y = 0.27


FILLET = 0.0


def tooth_domain(n):
    g = ext_poly(n, backlash=P["backlash"], addendum=P["addendum"], dedendum=P["dedendum"])
    rp = n / 2
    r_cut = rp - P["dedendum"] - 2.0                  # clamp 2 mm below the root circle
    half = 1.5 * math.pi / n                          # one tooth +/- half a pitch
    wedge = Polygon([(0, 0)] + [(10 * rp * math.cos(a), 10 * rp * math.sin(a))
                                for a in np.linspace(-half, half, 40)])
    dom = g.intersection(wedge).difference(Point(0, 0).buffer(r_cut, 256))
    dom = affinity.rotate(dom, 90, origin=(0, 0))     # tooth points +y
    if FILLET > 0:                                    # root fillet: round the concave root corners
        hull = dom
        dom = dom.buffer(FILLET, 512).buffer(-FILLET, 512).intersection(hull.convex_hull)
    return dom.simplify(0.002), r_cut, rp


def mesh(dom, max_area=0.0015):
    xy = np.asarray(dom.exterior.coords)[:-1]
    seg = np.c_[np.arange(len(xy)), (np.arange(len(xy)) + 1) % len(xy)]
    t = tr.triangulate({"vertices": xy, "segments": seg}, f"pq30a{max_area}")
    return MeshTri(t["vertices"].T, t["triangles"].T)


def run(F_per_mm=1.0):
    dom, r_cut, rp = tooth_domain(N_TEETH)
    m = mesh(dom)
    e = ElementVector(ElementTriP2())
    ib = Basis(m, e)
    lam, mu = lame_parameters(E, NU)
    lam = 2 * lam * mu / (lam + 2 * mu)               # plane stress
    K = asm(linear_elasticity(lam, mu), ib)
    # clamp the inner arc and the two side cuts (rim continues into the gear)
    p = m.p
    r = np.hypot(p[0], p[1])
    ra = rp + P["addendum"]
    clamp = m.facets_satisfying(lambda x: np.hypot(x[0], x[1]) < r_cut + 0.02)
    sides = m.facets_satisfying(lambda x: (np.hypot(x[0], x[1]) < rp - P["dedendum"] + 0.05) &
                                (np.abs(np.arctan2(x[0], x[1])) > 1.3 * math.pi / N_TEETH))
    D = ib.get_dofs(np.concatenate([clamp, sides])).all()
    # load: normal to the right flank near the tip, along the line of action
    xs = p[0]; ys = p[1]
    tip_facets = m.facets_satisfying(lambda x: (np.hypot(x[0], x[1]) > ra - 0.35) & (x[0] > 0.02))
    fb = FacetBasis(m, e, facets=tip_facets)
    L_patch = float(np.sum([np.linalg.norm(m.p[:, m.facets[0, f]] - m.p[:, m.facets[1, f]]) for f in tip_facets]))
    # direction: pushes the tooth tangentially (-x) and radially inward along the pressure line at the tip
    a_tip = math.acos((rp * math.cos(PA)) / ra)
    dirn = np.array([-math.cos(a_tip), -math.sin(a_tip)])
    trac = F_per_mm / L_patch

    @LinearForm
    def load(v, w):
        return trac * (dirn[0] * v.value[0] + dirn[1] * v.value[1])
    f = asm(load, fb)
    u = solve(*condense(K, f, D=D))
    # stresses at nodes (P1 projection of the P2 field)
    from skfem.helpers import sym_grad
    from skfem import ElementTriP1, Functional
    basis0 = ib.with_element(ElementVector(ElementTriP1()))
    uh = ib.interpolate(u)
    C = lambda T: 2 * mu * T + lam * np.einsum("ii...", T) * np.eye(2)[:, :, None, None]
    s = C(sym_grad(uh))
    sxx, syy, sxy = s[0, 0], s[1, 1], s[0, 1]
    smax = (sxx + syy) / 2 + np.sqrt(((sxx - syy) / 2) ** 2 + sxy ** 2)      # max principal (tension)
    peak = float(smax.max())
    # where is it? quadrature point coordinates
    X = ib.global_coordinates().value
    k = np.unravel_index(np.argmax(smax), smax.shape)
    loc = (float(X[0][k]), float(X[1][k]))
    # Lewis for the same tangential load
    Ft = F_per_mm * math.cos(a_tip)
    lewis = Ft / (1.0 * LEWIS_Y)       # per mm of face, m = 1
    return dict(m=m, u=u, ib=ib, smax=smax, X=X, peak=peak, loc=loc, lewis=lewis, rp=rp, r_cut=r_cut,
                nodes=int(m.p.shape[1]), elements=int(m.t.shape[1]))


if __name__ == "__main__":
    out = {"tooth": f"{N_TEETH}T, m=1, 25 deg PA, stub addendum {P['addendum']}, backlash {P['backlash']}",
           "material": "PLA E=3500 MPa nu=0.36 (plane stress)",
           "load": "1 N per mm of face width, normal to the flank at the tip (worst case for bending)",
           "cases": {}}
    keep = None
    for rho, label in ((0.0, "sharp root (CAD as built)"), (0.2, "0.2 mm root radius (what a 0.4 mm nozzle leaves)"),
                       (0.3, "0.3 mm designed root fillet")):
        FILLET = rho
        conv = []
        for a in (0.004, 0.0015, 0.0005, 0.0002):
            mesh.__defaults__ = (a,)
            r = run(1.0)
            conv.append({"nodes": r["nodes"], "peak_MPa": round(r["peak"], 2)})
        out["cases"][label] = {"fillet_mm": rho, "mesh_convergence": conv,
                               "converged": abs(conv[-1]["peak_MPa"] - conv[-2]["peak_MPa"]) / conv[-1]["peak_MPa"] < 0.02,
                               "peak_MPa_per_N_per_mm": conv[-1]["peak_MPa"],
                               "factor_vs_lewis": round(conv[-1]["peak_MPa"] / r["lewis"], 2),
                               "peak_r_mm": round(math.hypot(*r["loc"]), 2)}
        if rho == 0.3: keep = r
    out["lewis_MPa_per_N_per_mm"] = round(keep["lewis"], 3)
    print(json.dumps(out, indent=1))
    json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "results", "fea_tooth.json"), "w"), indent=1)
    r = keep; X = r["X"]; sm = r["smax"]
    fig, axs = plt.subplots(1, 2, figsize=(12, 6), gridspec_kw={"width_ratios": [1.2, 1]})
    ax = axs[0]
    tri = Triangulation(r["m"].p[0], r["m"].p[1], r["m"].t.T)          # the real mesh, no fill across gaps
    t = ax.tripcolor(tri, facecolors=np.clip(sm.mean(axis=1), 0, None), cmap="inferno", shading="flat")
    ax.plot(*r["loc"], "c*", ms=14); ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title(f"12T tooth with 0.3 mm root fillet, 1 N/mm at the tip\nmax principal stress (MPa), peak {r['peak']:.2f} at the star")
    fig.colorbar(t, ax=ax, fraction=0.046)
    ax = axs[1]
    for label, c in out["cases"].items():
        ax.plot([x["nodes"] for x in c["mesh_convergence"]], [x["peak_MPa"] for x in c["mesh_convergence"]], "o-", label=label)
    ax.axhline(out["lewis_MPa_per_N_per_mm"], color="gray", ls="--", label="Lewis formula")
    ax.set_xscale("log"); ax.set_xlabel("mesh nodes"); ax.set_ylabel("peak root stress, MPa per N/mm")
    ax.set_title("Mesh convergence: a sharp root never converges"); ax.legend(fontsize=8); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(os.path.join(ROOT, "docs", "engineering", "fea_tooth.png"), dpi=110)
