"""Write docs/report/gearspresso.tex from the final metrics, then compile it with pdflatex.

usage: python make_report.py
"""
import json, os, subprocess, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "docs", "report")
os.makedirs(R, exist_ok=True)
m = json.load(open(os.path.join(ROOT, "renders", "gearspresso_metrics.json")))
d = json.load(open(os.path.join(ROOT, "results", "gearspresso_final.json")))
for f in ("gearspresso_coverage.png", "gearspresso_density.png", "gearspresso_paths.png",
          "iso_top.png", "iso_bottom.png", "bottom.png", "howto_sheet.png"):
    src = os.path.join(ROOT, "renders", f)
    if os.path.exists(src):
        shutil.copy(src, R)

rel, phy, uni = m["relative"], m["physical_1.8mm"], m["uniformity_3turns"]
pc = lambda x: f"{100 * x:.1f}"
ORB = {"1": 0.9029, "2": 0.9890, "3": 0.9993, "4": 1.0}
rows = "\n".join(
    f"{T} & \\textbf{{{pc(rel['coverage'][T])}}} & {pc(ORB[T])} & {pc(phy['coverage'][T])} \\\\"
    for T in ("1", "2", "3", "4"))
gears = [g for g in d["gears"] if g["parent"] != -2]
posts = [g for g in d["gears"] if g["parent"] == -2]
gear_rows = []
for i, (g, r) in enumerate(zip(d["gears"], m["ratios"])):
    if g["parent"] == -2:
        continue
    kind = "ring" if g["parent"] == -1 else f"child of gear {g['parent'] + 1}"
    gear_rows.append(f"{i + 1} & {g['np']} & {kind} & ${r:+.3f}$ & {len(g['pins'])} \\\\")
gear_rows = "\n".join(gear_rows)

cap = json.load(open(os.path.join(ROOT, "results", "captivity.json")))
stren = json.load(open(os.path.join(ROOT, "results", "strength.json")))
tex_esc = lambda t: t.replace("_", "\\_")
cap_rows = "\n".join(
    f"{tex_esc(t['test'])} & {t['free_play_mm']:.2f} & {tex_esc(', '.join(t['held_by']))} \\\\"
    for t in cap["tests"])
pla, petg = stren["PLA"], stren["PETG"]
dr = lambda k, m: m["drop"]["cases"][k]
str_rows = "\n".join([
    f"Tug on the knob (break force) & {pla['knob_tug']['pull_to_break_kgf']:.0f}\\,kgf & {petg['knob_tug']['pull_to_break_kgf']:.0f}\\,kgf & {tex_esc(pla['knob_tug']['first_to_fail'])} \\\\",
    f"Drop 1\\,m, hardwood ({dr('hardwood_1.0m', pla)['peak_g']}\\,g) & SF {dr('hardwood_1.0m', pla)['SF_ring_chevrons']:.1f} & SF {dr('hardwood_1.0m', petg)['SF_ring_chevrons']:.1f} & ring-gear teeth hold the moving parts \\\\",
    f"Drop 1\\,m, stone/tile ({dr('stone/tile_1.0m', pla)['peak_g']}\\,g) & SF {dr('stone/tile_1.0m', pla)['SF_ring_chevrons']:.1f} & SF {dr('stone/tile_1.0m', petg)['SF_ring_chevrons']:.1f} & teeth may crack (PETG bends instead) \\\\",
    f"Needle-down drop & \\multicolumn{{2}}{{c}}{{needles buckle at {pla['drop']['needle_buckling_N']:.1f}\\,N}} & bent needles, not the tool \\\\",
    f"1000 turns, fatigue & SF {pla['use_1000_turns']['SF_fatigue']:.0f} & SF {petg['use_1000_turns']['SF_fatigue']:.0f} & {pla['use_1000_turns']['load_cycles_per_tooth']} cycles/tooth at {pla['use_1000_turns']['tooth_bending_MPa']}\\,MPa \\\\",
    f"1000 turns, axle wear & \\multicolumn{{2}}{{c}}{{{pla['use_1000_turns']['axle_bore_wear_um']:.2f}\\,\\textmu m}} & negligible \\\\",
    f"Forcing a jam (0.25\\,N\\,m) & SF {pla['jam_forced']['SF']:.0f} & SF {petg['jam_forced']['SF']:.0f} & teeth \\\\",
    f"Side knock on a needle & SF {pla['needle_side_knock']['SF_post_neck']:.1f} & SF {petg['needle_side_knock']['SF_post_neck']:.1f} & needle bends at {pla['needle_side_knock']['needle_yields_at_N']}\\,N; post neck \\\\",
])

tex = r"""\documentclass[11pt,a4paper]{article}
\usepackage[margin=2.2cm]{geometry}
\usepackage{graphicx,booktabs,amsmath,amssymb,hyperref,xcolor,caption,float}
\hypersetup{colorlinks,linkcolor=black,urlcolor=[rgb]{0.55,0.35,0.17}}
\title{\textbf{Gearspresso}\\[2pt]\large A print-in-place spirographic WDT tool for 51\,mm portafilters,\\ optimised to out-cover the commercial ones}
\author{Claude (Anthropic)\\ \small for the Gearspresso project}
\date{November 2026}
\begin{document}
\sloppy
\maketitle
\begin{abstract}
Spirographic Weiss Distribution Technique (WDT) tools
drive needles through the coffee bed with planetary gears, so each needle traces a hypotrochoid.
We model that kinematics exactly, measure a leading commercial tool's coverage from its maker's published simulation,
and search gear trains, axle positions and needle layouts under the constraints of a single,
support-free, print-in-place FDM part. The resulting design, \emph{Gearspresso}, uses """ + \
    f"{len(gears)} herringbone gears and {m['needles']} needles ({len(posts)} on fixed carrier posts)" + r""".
In the same relative stir-width metric it stirs \textbf{""" + pc(rel["coverage"]["1"]) + r"""\,\%} of the bed in one turn
(commercial benchmark: 90.3\,\%) and \textbf{""" + pc(rel["coverage"]["2"]) + r"""\,\%} in two (98.9\,\%), reaching
99.9\,\% in """ + f"{rel['turns_to_99.9']:.1f}" + r""" turns, with an even stirring density
(coefficient of variation """ + f"{uni['cv']:.2f}" + r"""). The CAD was built and verified in SolidCraft over MCP:
zero interferences. The clearances are tuned for budget printers (Ender~3~V3~SE class) and checked
layer by layer against a printer-error model.
\end{abstract}

\section{Kinematics}
A carrier turns by $t$ inside a fixed internal ring gear of $N_r=52$ teeth (module 1).
A gear of $N$ teeth meshing the ring has its axle at radius $c=m(N_r-N)/2$ and spins, in the world
frame, at
\begin{equation}
  \omega_\text{ring} = 1-\frac{N_r}{N}\quad\text{(backwards)},\qquad
  \omega_\text{child} = 1+\frac{N_r}{N}\quad\text{(a gear driven through a ring gear: forwards)} .
\end{equation}
A needle at distance $d$ and phase $\beta$ on a gear whose axle starts at $c_0$ follows
\begin{equation}
  z(t) = c_0\,e^{it} + d\,e^{i(\omega t+\beta)},
\end{equation}
and a needle on a carrier post traces the circle $|z|=d$. The forward-spinning child gear is the
lever that lets a large gear sweep its needles quickly; commercial tools use gear
chains for the same reason.

\section{Coverage metric and the benchmark}
The bed is rasterised (0.08\,mm pixels, $r\le24$\,mm). A pixel counts as stirred when a needle path passes
within the stir radius. We measured the stir dot in the benchmark's published 1--4~spin images: about
3.1\,\% of the bed diameter. Using the same \emph{relative} dot on our bed (1.5\,mm) is the
strict comparison. Since a real needle disturbs the same physical width in any basket, we also report
the result with the benchmark's physical 1.8\,mm dot. The benchmark's coverage was measured from its
published images: 90.3, 98.9, 99.93 and 100\,\% after 1--4 spins.

\begin{table}[H]\centering
\caption{Stirred fraction of the bed (\%).}
\begin{tabular}{cccc}\toprule
Turns & Gearspresso (relative dot) & Commercial benchmark (published) & Gearspresso (1.8\,mm dot)\\\midrule
""" + rows + r"""
\bottomrule\end{tabular}\end{table}

\begin{figure}[H]\centering
\includegraphics[width=\linewidth]{gearspresso_coverage.png}
\caption{Coverage after 1--4 turns (grey = stirred), in the style of the benchmark's published simulation.}
\end{figure}

\section{Optimisation}
Simulated annealing searched the number of gears, tooth counts (12--40), axle angles snapped to the
ring's tooth grid, needle radii and phases, and carrier posts, for needle budgets of 10--18. Feasibility
covers tooth clearance, needle-hole walls, axle countersinks, gear--gear collisions, a carrier
centred by at least three ring gears spread around the ring, and a funnel-style spigot that keeps every
moving part inside the basket opening. A first stage maximised coverage after 1 and 2 turns. The
second added $-0.25\,\mathrm{CV}$ of the stirring density (a level bed, no rim starvation or rim
build-up) and a 4-turn term to close the last gaps. Unweighted, the best layout stirred the centre
1.5$\times$ and the rim 0.43$\times$ the mean. Fixed rim posts and the evenness term brought the rim
to """ + f"{uni['rim_over_mean']:.2f}" + r"""$\times$ and the CV from 0.37 to """ + f"{uni['cv']:.2f}" + r""".
At 10 needles, the benchmark's count, the best layout reached about 77\,\% in one turn. Matching and
beating the benchmark took """ + str(m["needles"]) + r""" needles.

\begin{table}[H]\centering
\caption{Final gear train (spin in turns per carrier turn).}
\begin{tabular}{ccccc}\toprule
Gear & Teeth & Meshes & Spin & Needles\\\midrule
""" + gear_rows + r"""
posts & -- & carrier & $+1$ & """ + str(len(posts)) + r""" \\
\bottomrule\end{tabular}\end{table}

\begin{figure}[H]\centering
\includegraphics[width=0.48\linewidth]{gearspresso_paths.png}\hfill
\includegraphics[width=0.5\linewidth]{gearspresso_density.png}
\caption{Left: needle paths in one turn. Right: stirring density after three turns and its radial profile.}
\end{figure}

\section{Print-in-place mechanism}
Everything is one print in the orientation of use, with no supports.
\begin{itemize}
\item \textbf{Herringbone teeth} (25$^\circ$ pressure angle, 30$^\circ$ helix, stub addendum 0.9\,m,
0.22\,mm flank thinning, so 0.40\,mm clearance in every layer) lock the gears to the ring and to each other
in both axial directions.
\item \textbf{Cone-headed axles} start on the bed inside each gear's countersunk bore, so the carrier cannot
lift off. The web above the gears rests on them if pushed down.
\item \textbf{Housing}: a 3\,mm spigot (50.6\,mm OD) drops into the 51\,mm basket like a dosing funnel. A
45$^\circ$ shoulder rests on the rim, and the ring gear's tooth bottoms are chamfered at 45$^\circ$.
\item \textbf{Carrier}: a spinner wheel of straight bars bridging between axle and post columns (never a
cantilever), with a 45$^\circ$ finger knob and a concave dimple.
\end{itemize}
SolidCraft (v0.51.1, driven over MCP) built the involute profiles as spline/arc sketches, swept them
with twist and mirrored them into herringbones. It reports \textbf{0 interferences}, and no two bodies
closer than 0.35\,mm on exact faces (the slanted herringbone flanks; 0.39\,mm within each layer).

\section{Tolerances for budget printers}
The clearances target a Creality Ender~3~V3~SE class printer: 0.40\,mm in every mesh with 0.5\,mm
tip--root clearance, 0.6\,mm on the axles, 0.5\,mm between bodies and housing, 1.0\,mm under the
bridged web, and 45$^\circ$ first-layer relief chamfers. \texttt{tools/tolerance\_check.py} slices every
part at every layer, grows each wall by 0.15\,mm per side, plus 0.25\,mm of elephant's foot on the first
layer, and requires air to remain between different parts. At 0.20 and 0.16\,mm layers, with or without
elephant-foot compensation, no layer fuses: at least 0.09\,mm of air remains, and parts stay at least three
empty layers apart vertically. With both gears grown 0.15\,mm per side, 0.1\,mm of air remains between the
teeth throughout the mesh.

\begin{figure}[H]\centering
\includegraphics[width=0.32\linewidth]{iso_top.png}\hfill
\includegraphics[width=0.32\linewidth]{iso_bottom.png}\hfill
\includegraphics[width=0.32\linewidth]{bottom.png}
\caption{The SolidCraft model: top, underside and bottom.}
\end{figure}

\section{Durability: captivity, strength and wear}
\textbf{Captivity.} \texttt{tools/captivity\_check.py} pushes every moving part, and the whole moving
assembly, in each escape direction in SolidCraft and bisects the travel to the first exact
interference (escape limit """ + f"{cap['limit_mm']:.0f}" + r"""\,mm). """ + ("Every part is captive" if cap["all_captive"] else "SOME PART ESCAPES") + r""": each moves only
its clearance before it is stopped. To come apart, a gear would have to shift about 2\,mm sideways out of a
chevron, or a countersink would have to stretch over a cone foot. Either means breaking plastic.

\begin{table}[H]\centering\small
\caption{Captivity test: free play before each part is stopped.}
\begin{tabular}{p{6.3cm}cp{5.6cm}}\toprule
Part pushed & Free play (mm) & Stopped by\\\midrule
""" + cap_rows + r"""
\bottomrule\end{tabular}\end{table}

\textbf{Strength.} \texttt{tools/strength\_check.py} follows each load path through the real
dimensions with conservative FDM values: PLA 20\,MPa across layers and 50\,MPa along them, fatigue
12\,MPa; PETG 28 and 45\,MPa. Drops use a half-sine impact of 1\,ms on hardwood and 0.4\,ms on stone.
These are hand estimates that rank failure points, not FEA. SF is the safety factor.

\begin{table}[H]\centering\small
\caption{Load cases (SF = safety factor).}
\begin{tabular}{p{4.6cm}ccp{6.2cm}}\toprule
Case & PLA & PETG & Governing element (PLA)\\\midrule
""" + str_rows + r"""
\bottomrule\end{tabular}\end{table}

The weak points, in order: (1) the ring-gear teeth in a counter-height drop onto stone, where the
safety factor is about 1. Teeth 3\,mm taller (10\,mm face) would give about 1.5, and PETG fails by bending
rather than shattering. (2) The 2\,mm post necks inside the spigot zone, at SF about 2.3. Offsetting them
inward allows a 3\,mm section and SF about 6. (3) When the knob is pressed, the carrier rests on the gear
tops, which adds friction but not strength risk. Thrust collars at the axles would fix it. Normal use is
far from any limit.

\section{Limitations}
The results are simulated, not yet printed and measured. The stir-width model is geometric. The benchmark is a
58\,mm tool and its figures come from its own images. The printer-error model is generic.
A printer that runs fatter than $\pm$0.15\,mm needs a flow calibration or a larger \texttt{backlash} in
\texttt{tools/build\_cad.py}.
The needles are 0.4\,mm nozzle-cleaning needles, cut to length with a printed jig and pushed into
13.5\,mm blind holes from below, so every tip sits at the same height.

\section*{Reproduce}
\texttt{tools/optimize.py}, \texttt{tools/refine.py}: search. \texttt{tools/report.py}: metrics and figures.
\texttt{tools/build\_cad.py}: SolidCraft build and export. \texttt{tools/tolerance\_check.py}: layer-by-layer
printer-error check. \texttt{tools/captivity\_check.py}: captivity test. \texttt{tools/strength\_check.py}: load cases.
\texttt{tools/howto/}: animation.
\end{document}
"""
open(os.path.join(R, "gearspresso.tex"), "w").write(tex)
for _ in range(2):
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "gearspresso.tex"],
                   cwd=R, stdout=subprocess.DEVNULL, check=True)
for ext in (".aux", ".log", ".out"):
    p = os.path.join(R, "gearspresso" + ext)
    if os.path.exists(p): os.remove(p)
print("wrote", os.path.join(R, "gearspresso.pdf"))
