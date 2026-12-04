import glob
import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

# ─────────────────────────────────────────────────────────────
#  NIST CSF 2.0 Risk Dashboard — Student Org
# ─────────────────────────────────────────────────────────────
st.set_page_config(page_title="NIST CSF 2.0 · Risk Dashboard", page_icon="🛡️", layout="wide")

RED, YEL, GRN = "#FF4655", "#F5C451", "#3DDC97"
BG, CARD, CARD2, TEXT, MUTED = "#11151C", "#1C2130", "#232838", "#ECE8E1", "#8B93A7"
FUNCS = ["Govern", "Identify", "Protect", "Detect", "Respond", "Recover"]

FIXES = {
    "GV.OC-01": "Write a one-paragraph data privacy notice for sign-up forms that follows the university's student data rules.",
    "GV.RM-01": "Name a Tech/Data Officer on the exec board who owns all club accounts, files, and member data.",
    "ID.AM-01": "Review the asset list every semester and add the owner and admin(s) of each account.",
    "ID.RA-01": "Hold a 30-minute board session mapping what happens if Discord, email, or Instagram is hacked.",
    "PR.AA-01": "Keep enforcing MFA; turn on Discord's server-wide 2FA requirement for moderators.",
    "PR.DS-01": "Move rosters and financial records from personal drives into university-provided OneDrive / SharePoint.",
    "DE.CM-01": "Run a monthly 10-minute audit of who has admin rights on Discord, drive, and socials.",
    "RS.MA-01": "Write a one-page incident playbook covering hacked officer accounts and diverted funds.",
    "RS.CO-02": "Document the President's notification steps, university contacts, and a 24-hour timeline.",
    "RC.RP-01": "Create an officer offboarding checklist: remove roles, transfer ownership, rotate credentials.",
}


def tier(score):
    if score is None or pd.isna(score):
        return MUTED
    if score <= 1.2:
        return RED
    if score <= 2.2:
        return YEL
    return GRN


def tier_label(score):
    return {RED: "CRITICAL", YEL: "DEVELOPING", GRN: "STRONG"}.get(tier(score), "NOT RATED")


# ───────────────────────── Styling ─────────────────────────
st.markdown(f"""
<style>
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{ background: transparent !important; color: {TEXT}; }}
html, body {{ background: {BG} !important; }}
#nist-bg {{ position: fixed; inset: 0; z-index: -1; pointer-events: none; }}
[data-testid="stSidebarContent"] {{ max-height: 100vh; overflow-y: auto !important; }}
[data-testid="stSidebarContent"]::-webkit-scrollbar {{ width: 8px; }}
[data-testid="stSidebarContent"]::-webkit-scrollbar-thumb {{ background: {RED}88; border-radius: 8px; }}
[data-testid="stSidebarContent"]::-webkit-scrollbar-track {{ background: transparent; }}
[data-testid="stSidebarContent"] {{ scrollbar-color: {RED}88 transparent; scrollbar-width: thin; }}
.kpi, .tile, .gap {{ backdrop-filter: blur(6px); }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stSidebar"] {{ background: #0C0F15; border-right: 1px solid #262C3B; }}
[data-testid="stSidebar"] * {{ color: {TEXT}; }}
.block-container {{ padding-top: 2.2rem; max-width: 1350px; }}
h1, h2, h3, h4, p, span, label, div {{ font-family: 'Helvetica Neue', Arial, sans-serif; }}

.eyebrow {{ color: {RED}; font-weight: 800; letter-spacing: .22em; font-size: .82rem; text-transform: uppercase; }}
.hero-title {{ color: {TEXT}; font-size: 3.4rem; font-weight: 900; line-height: 1.05; margin: .35rem 0 .4rem; letter-spacing: -.01em; }}
.hero-sub {{ color: #B9B4AC; font-size: 1.2rem; margin-bottom: 1.6rem; }}
.hero-bar {{ height: 4px; width: 90px; background: {RED}; margin-bottom: 1.4rem; }}

.kpi {{ background: rgba(28,33,48,.82); border-radius: 12px; padding: 18px 22px; border-top: 3px solid {RED}; height: 100%; }}
.kpi .lbl {{ color: {RED}; font-weight: 800; letter-spacing: .14em; font-size: .72rem; text-transform: uppercase; }}
.kpi .val {{ color: {TEXT}; font-size: 2.5rem; font-weight: 900; margin-top: 6px; line-height: 1.1; }}
.kpi .sub {{ color: {MUTED}; font-size: .85rem; margin-top: 2px; }}
.delta-up {{ color: {GRN}; font-weight: 800; font-size: 1rem; margin-left: 0; }}

.sec {{ color: {RED}; font-weight: 800; letter-spacing: .18em; font-size: .78rem; text-transform: uppercase; margin: 6px 0 10px; }}

.tile {{ background: rgba(28,33,48,.85); border-radius: 10px; padding: 14px 16px; border-left: 5px solid; margin-bottom: 12px; min-height: 108px; }}
.tile .id {{ font-weight: 900; font-size: 1.05rem; color: {TEXT}; }}
.tile .nm {{ color: {MUTED}; font-size: .84rem; margin: 2px 0 8px; }}
.tile .sc {{ font-weight: 900; font-size: 1.6rem; }}
.tile .tg {{ font-size: .68rem; font-weight: 800; letter-spacing: .14em; margin-left: 6px; }}

.gap {{ background: {CARD}; border-radius: 12px; padding: 18px 20px; border: 1px solid #2B3142; margin-bottom: 14px; }}
.gap .hd {{ display: flex; justify-content: space-between; align-items: center; }}
.gap .t {{ font-weight: 900; font-size: 1.15rem; color: {TEXT}; }}
.pill {{ padding: 3px 10px; border-radius: 999px; font-weight: 800; font-size: .72rem; letter-spacing: .1em; }}
.gap .k {{ color: {RED}; font-weight: 800; letter-spacing: .14em; font-size: .7rem; margin-top: 12px; text-transform: uppercase; }}
.gap .v {{ color: #D5D1C9; font-size: .95rem; margin-top: 3px; }}
.gap .fix {{ color: {GRN}; }}

.stTabs [data-baseweb="tab-list"] {{ gap: 6px; border-bottom: 1px solid #2B3142; }}
.stTabs [data-baseweb="tab"] {{ background: {CARD}; border-radius: 8px 8px 0 0; padding: 10px 18px; color: {MUTED}; font-weight: 700; }}
.stTabs [aria-selected="true"] {{ background: {CARD2}; color: {TEXT}; border-bottom: 3px solid {RED}; }}
[data-testid="stExpander"] {{ background: {CARD}; border: 1px solid #2B3142; border-radius: 10px; }}
</style>
""", unsafe_allow_html=True)



# ───────────────────────── Animated background ─────────────────────────
# Injects a fixed canvas behind the page: drifting particles that link up and react to the mouse.
components.html("""
<script>
(function () {
  const doc = window.parent.document;
  if (doc.getElementById('nist-bg')) return;          // only inject once across reruns
  const win = window.parent;
  const c = doc.createElement('canvas'); c.id = 'nist-bg';
  doc.body.prepend(c);
  const ctx = c.getContext('2d');
  const reduce = win.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let W, H, pts = [];
  const mouse = { x: -9999, y: -9999 };
  const COLORS = ['255,70,85', '236,232,225', '255,70,85'];
  function size() {
    W = c.width = win.innerWidth; H = c.height = win.innerHeight;
    const n = Math.min(110, Math.floor(W * H / 14000));
    pts = Array.from({ length: n }, () => ({
      x: Math.random() * W, y: Math.random() * H,
      vx: (Math.random() - .5) * .35, vy: (Math.random() - .5) * .35,
      r: Math.random() * 2.2 + .9, col: COLORS[Math.floor(Math.random() * COLORS.length)]
    }));
  }
  win.addEventListener('resize', size);
  win.addEventListener('mousemove', e => { mouse.x = e.clientX; mouse.y = e.clientY; });
  doc.addEventListener('mouseleave', () => { mouse.x = mouse.y = -9999; });
  size();

  // ── Aim-trainer targets: soft orange dots that appear only in the empty side gutters ──
  const ORANGE = '255,138,61';
  const tc = doc.createElement('canvas'); tc.id = 'nist-targets';
  tc.style.cssText = 'position:fixed;inset:0;z-index:5;pointer-events:none';
  doc.body.appendChild(tc);
  const tx = tc.getContext('2d');
  function tsize() { tc.width = win.innerWidth; tc.height = win.innerHeight; }
  tsize(); win.addEventListener('resize', tsize);
  let targets = [], bursts = [], hits = 0, zones = [], tick = 0;
  const M = 40;                                    // keep-away margin from content and edges
  function rect(sel) { const el = doc.querySelector(sel); return el ? el.getBoundingClientRect() : null; }
  function computeZones() {
    const W2 = win.innerWidth, H2 = win.innerHeight;
    const sb = rect('[data-testid="stSidebar"]');
    const sbRight = sb && sb.width > 50 && sb.right > 10 ? sb.right : 0;
    const main = rect('[data-testid="stMainBlockContainer"]') || rect('.block-container');
    if (!main) { zones = []; return; }
    const z = [];
    const l1 = sbRight + M, l2 = main.left - M, r1 = main.right + M, r2 = W2 - M;
    if (l2 - l1 > 30) z.push([l1, l2]);
    if (r2 - r1 > 30) z.push([r1, r2]);
    zones = z.map(([x1, x2]) => ({ x1, x2, y1: 90, y2: H2 - 80 }));
  }
  function inZone(x, y) { return zones.some(z => x >= z.x1 && x <= z.x2 && y >= z.y1 && y <= z.y2); }
  function spawn() {
    computeZones();
    if (!zones.length) { setTimeout(spawn, 1500); return; }
    const z = zones[Math.floor(Math.random() * zones.length)];
    targets.push({ x: z.x1 + Math.random() * (z.x2 - z.x1), y: z.y1 + Math.random() * (z.y2 - z.y1),
                   t: 0, life: 600 + Math.random() * 180, r: 8 + Math.random() * 3, ph: Math.random() * 6 });
  }
  setTimeout(spawn, 600); setTimeout(spawn, 2200); setTimeout(spawn, 3800);
  const hud = doc.createElement('div'); hud.id = 'nist-hud';
  hud.style.cssText = 'position:fixed;left:50%;transform:translateX(-50%);bottom:10px;z-index:2;pointer-events:none;' +
    'font:800 10px Helvetica Neue,Arial;letter-spacing:.2em;color:rgba(255,138,61,.6)';
  hud.textContent = 'TARGETS HIT · 0'; doc.body.appendChild(hud);
  doc.addEventListener('mousedown', e => {
    for (let i = targets.length - 1; i >= 0; i--) {
      const g = targets[i];
      if (Math.hypot(e.clientX - g.x, e.clientY - g.y) <= g.r + 8) {
        bursts.push({ x: g.x, y: g.y, t: 0 });
        for (let k = 0; k < 10; k++) { const a = Math.random() * 7, v = 1.2 + Math.random() * 1.8;
          bursts.push({ x: g.x, y: g.y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, t: 0, spark: true }); }
        targets.splice(i, 1); hits++; hud.textContent = 'TARGETS HIT · ' + hits;
        setTimeout(spawn, 800 + Math.random() * 1200); break;
      }
    }
  }, true);
  function drawTargets() {
    tx.clearRect(0, 0, tc.width, tc.height);
    if (++tick % 20 === 0) computeZones();
    for (let i = targets.length - 1; i >= 0; i--) {
      const g = targets[i]; g.t++;
      // remove if expired, or if the sidebar/layout now covers it
      if (g.t > g.life || (zones.length && !inZone(g.x, g.y)) || !zones.length) {
        targets.splice(i, 1); setTimeout(spawn, 1000 + Math.random() * 1500); continue;
      }
      const fadeIn = Math.min(g.t / 50, 1), fadeOut = Math.min((g.life - g.t) / 90, 1);
      const a = Math.min(fadeIn, fadeOut);
      const shine = .75 + .25 * Math.sin(g.t / 40 + g.ph);            // slow, gentle glow
      tx.save();
      tx.shadowColor = `rgba(${ORANGE},${.8 * a})`; tx.shadowBlur = 14 * shine;
      tx.fillStyle = `rgba(${ORANGE},${.9 * a})`;
      tx.beginPath(); tx.arc(g.x, g.y, g.r, 0, 7); tx.fill();
      tx.shadowBlur = 0; tx.fillStyle = `rgba(255,236,220,${.55 * a * shine})`;
      tx.beginPath(); tx.arc(g.x - g.r * .3, g.y - g.r * .3, g.r * .3, 0, 7); tx.fill();
      tx.restore();
    }
    for (let i = bursts.length - 1; i >= 0; i--) {
      const b = bursts[i]; b.t++;
      if (b.spark) {
        b.x += b.vx; b.y += b.vy; b.vx *= .92; b.vy *= .92;
        tx.fillStyle = `rgba(${ORANGE},${.8 * (1 - b.t / 30)})`;
        tx.beginPath(); tx.arc(b.x, b.y, 1.5, 0, 7); tx.fill();
        if (b.t > 30) bursts.splice(i, 1);
      } else {
        tx.strokeStyle = `rgba(${ORANGE},${.7 * (1 - b.t / 20)})`; tx.lineWidth = 1.5;
        tx.beginPath(); tx.arc(b.x, b.y, 8 + b.t * 1.2, 0, 7); tx.stroke();
        if (b.t > 20) bursts.splice(i, 1);
      }
    }
  }

  function frame() {
    ctx.clearRect(0, 0, W, H);
    for (const p of pts) {
      const dx = p.x - mouse.x, dy = p.y - mouse.y, d = Math.hypot(dx, dy);
      if (d < 140 && d > 0) { const f = (140 - d) / 140 * .9; p.vx += dx / d * f; p.vy += dy / d * f; }
      p.vx *= .96; p.vy *= .96;
      p.vx += (Math.random() - .5) * .03; p.vy += (Math.random() - .5) * .03;
      p.x += p.vx + .15; p.y += p.vy;
      if (p.x < -10) p.x = W + 10; if (p.x > W + 10) p.x = -10;
      if (p.y < -10) p.y = H + 10; if (p.y > H + 10) p.y = -10;
    }
    for (let i = 0; i < pts.length; i++) {
      for (let j = i + 1; j < pts.length; j++) {
        const a = pts[i], b = pts[j], d = Math.hypot(a.x - b.x, a.y - b.y);
        if (d < 120) { ctx.strokeStyle = `rgba(255,70,85,${(1 - d / 120) * .32})`; ctx.lineWidth = 1;
          ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke(); }
      }
      const a = pts[i], dm = Math.hypot(a.x - mouse.x, a.y - mouse.y);
      if (dm < 180) { ctx.strokeStyle = `rgba(236,232,225,${(1 - dm / 180) * .5})`;
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(mouse.x, mouse.y); ctx.stroke(); }
    }
    for (const p of pts) {
      ctx.fillStyle = `rgba(${p.col},.85)`; ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 7); ctx.fill();
    }
    drawTargets();
    if (!reduce) win.requestAnimationFrame(frame);
  }
  frame();
})();
</script>
""", height=0)

# ───────────────────────── Data ─────────────────────────
def find_default_file():
    if os.path.exists("nist_assessment.xlsx"):
        return "nist_assessment.xlsx"
    files = sorted(glob.glob("*.xlsx"))
    return files[0] if files else None


@st.cache_data
def load(src, version=None):  # version = file modified time, so edits to the workbook bust the cache
    df = pd.read_excel(src, sheet_name="Assessment")
    df["Rating"] = pd.to_numeric(df["Rating"], errors="coerce")
    info = {}
    try:
        scope = pd.read_excel(src, sheet_name="Target Scope", header=None)
        for _, r in scope.iterrows():
            if pd.notna(r[0]) and len(r) > 1 and pd.notna(r[1]):
                info[str(r[0]).strip()] = str(r[1]).strip()
    except Exception:
        pass
    return df, info


st.sidebar.markdown('<div class="sec">01 · Data Source</div>', unsafe_allow_html=True)
uploaded = st.sidebar.file_uploader("Upload a completed assessment (.xlsx)", type=["xlsx"])
src = uploaded if uploaded is not None else find_default_file()

if src is None:
    st.markdown('<div class="eyebrow">NIST CSF 2.0 Risk Dashboard</div>', unsafe_allow_html=True)
    st.warning("Upload your completed nist_assessment.xlsx in the sidebar to begin.")
    st.stop()

try:
    raw, info = load(src, os.path.getmtime(src) if isinstance(src, str) else None)
    org_name = info.get("Organization Name", "Student Organization")
except Exception as e:
    st.error(f"Couldn't read the workbook. It needs an 'Assessment' tab with Function, Subcategory ID, "
             f"Subcategory Description, Rating and Evidence & Notes columns. ({e})")
    st.stop()

unrated = raw["Rating"].isna().sum()
raw = raw.dropna(subset=["Rating"]).copy()
raw["Rating"] = raw["Rating"].astype(int)
if "Evidence & Notes" not in raw.columns:
    raw["Evidence & Notes"] = ""

# ───────────────────────── Simulator ─────────────────────────
st.sidebar.markdown('<div class="sec" style="margin-top:18px">02 · Remediation Simulator</div>', unsafe_allow_html=True)
st.sidebar.caption("Check a control to simulate fixing it to Level 3 and watch the score change.")
sim = raw.copy()
fixed = []
for idx, row in raw[raw["Rating"] < 3].sort_values("Rating").iterrows():
    if st.sidebar.checkbox(f"{row['Subcategory ID']} · {row['Subcategory Description']} (now {row['Rating']})",
                           key=f"sim_{row['Subcategory ID']}"):
        sim.at[idx, "Rating"] = 3
        fixed.append(row["Subcategory ID"])

st.sidebar.markdown('<div class="sec" style="margin-top:18px">03 · Filter View</div>', unsafe_allow_html=True)
present = [f for f in FUNCS if f in sim["Function"].unique()]
chosen = st.sidebar.multiselect("NIST functions", present, default=present)
view = sim[sim["Function"].isin(chosen)]

# ───────────────────────── Hero ─────────────────────────
st.markdown('<div class="eyebrow">NIST CSF 2.0 Risk &amp; Governance Assessment</div>', unsafe_allow_html=True)
st.markdown(f'<div class="hero-title">{org_name}</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-sub">Interactive security maturity dashboard &amp; remediation simulator</div>'
            '<div class="hero-bar"></div>', unsafe_allow_html=True)
off = " · ".join(x for x in [info.get("Officer Interviewed (Name)", ""), info.get("Officer Role", "")] if x)
mem = info.get("Active Members (approx.)", "")
pro = [("Organization Type", info.get("Organization Type", "—")),
       ("Community Hub", info.get("Platforms & Accounts Used", "—")),
       ("Assessment Scope", "10 controls · 6 NIST functions · officer interview + passive review")]
pc = st.columns(3)
for col, (lbl, val) in zip(pc, pro):
    col.markdown(f'<div class="kpi" style="border-top:none;background:#181D29"><div class="lbl">{lbl}</div>'
                 f'<div class="sub" style="color:{TEXT};font-size:1rem;margin-top:8px">{val}</div></div>',
                 unsafe_allow_html=True)
st.write("")
if unrated:
    st.info(f"{unrated} control(s) have no rating yet and are excluded from the scores.")

# ───────────────────────── KPIs ─────────────────────────
base_avg, sim_avg = raw["Rating"].mean(), sim["Rating"].mean()
base_pct = raw["Rating"].sum() / (len(raw) * 3) * 100
sim_pct = sim["Rating"].sum() / (len(sim) * 3) * 100
crit = int((sim["Rating"] <= 1).sum())


def delta(d, fmt):
    return f'<span class="delta-up">▲ {fmt.format(d)}</span>' if d > 0.0001 else ""


k = st.columns(4)
cards = [
    ("Controls Evaluated", f"{len(sim)}", "NIST CSF 2.0 subcategories"),
    ("Average Maturity", f"{sim_avg:.2f}", (delta(sim_avg - base_avg, '+{:.2f}') or "scale 0 (ad hoc) → 3 (optimized)")),
    ("Security Posture", f"{sim_pct:.1f}%", (delta(sim_pct - base_pct, '+{:.1f}%') or f"status: {tier_label(sim_avg)}")),
    ("Critical Gaps", f"{crit}", "controls rated 0 or 1"),
]
for col, (lbl, val, sub) in zip(k, cards):
    col.markdown(f'<div class="kpi"><div class="lbl">{lbl}</div><div class="val">{val}</div>'
                 f'<div class="sub">{sub}</div></div>', unsafe_allow_html=True)

if fixed:
    st.success(f"Simulating fixes for: {', '.join(fixed)}")
st.write("")

# ───────────────────────── Tabs ─────────────────────────
t1, t2, t3 = st.tabs(["📊  Function Maturity", "🔥  Control Heatmap", "🚨  Priority Action Items"])

with t1:
    st.markdown('<div class="sec">Average maturity by NIST function</div>', unsafe_allow_html=True)
    b = raw.groupby("Function")["Rating"].mean().reindex(present)
    s = sim.groupby("Function")["Rating"].mean().reindex(present)
    s = s[s.index.isin(chosen)]
    b = b[b.index.isin(chosen)]
    fig = go.Figure()
    if fixed:
        fig.add_bar(x=b.index, y=b.values, name="Current", marker_color="#3A4155",
                    text=[f"{v:.1f}" for v in b.values], textposition="outside", textfont_color=MUTED)
    fig.add_bar(x=s.index, y=s.values, name="With fixes" if fixed else "Current",
                marker_color=[tier(v) for v in s.values],
                text=[f"{v:.1f}" for v in s.values], textposition="outside", textfont=dict(color=TEXT, size=15))
    fig.update_layout(
        barmode="group", height=430, paper_bgcolor=CARD, plot_bgcolor=CARD,
        font=dict(color=TEXT, family="Helvetica Neue, Arial"), margin=dict(l=30, r=20, t=30, b=30),
        yaxis=dict(range=[0, 3.4], gridcolor="#2B3142", tickvals=[0, 1, 2, 3], title="Score (0–3)"),
        xaxis=dict(tickfont=dict(size=14)), showlegend=bool(fixed),
        legend=dict(orientation="h", y=1.1, x=0),
    )
    for y, c in [(1.2, RED), (2.2, YEL)]:
        fig.add_hline(y=y, line_dash="dot", line_color=c, opacity=.5)
    st.plotly_chart(fig, width="stretch")
    st.caption("Red ≤ 1.2 · Yellow 1.3–2.2 · Green ≥ 2.3. Dotted lines mark the thresholds.")

with t2:
    st.markdown('<div class="sec">Control-level heatmap</div>', unsafe_allow_html=True)
    cols = st.columns(5)
    for i, (_, r) in enumerate(view.iterrows()):
        c = tier(r["Rating"])
        cols[i % 5].markdown(
            f'<div class="tile" style="border-left-color:{c}"><div class="id">{r["Subcategory ID"]}</div>'
            f'<div class="nm">{r["Function"]} · {r["Subcategory Description"]}</div>'
            f'<span class="sc" style="color:{c}">{r["Rating"]}</span><span class="tg" style="color:{c}">'
            f'{tier_label(r["Rating"])}</span></div>', unsafe_allow_html=True)

    st.markdown('<div class="sec" style="margin-top:14px">Full assessment data</div>', unsafe_allow_html=True)
    show = view[["Function", "Subcategory ID", "Subcategory Description", "Rating", "Evidence & Notes"]]
    st.dataframe(show, width="stretch", hide_index=True,
                 column_config={"Rating": st.column_config.ProgressColumn("Rating", min_value=0, max_value=3, format="%d"),
                                "Evidence & Notes": st.column_config.TextColumn(width="large")})
    st.download_button("⬇  Download assessment (CSV)", show.to_csv(index=False).encode("utf-8"),
                       "nist_assessment_export.csv", "text/csv")

with t3:
    gaps = view[view["Rating"] <= 1].sort_values(["Rating", "Subcategory ID"])
    st.markdown(f'<div class="sec">Critical &amp; high-risk gaps · {len(gaps)} open</div>', unsafe_allow_html=True)
    if gaps.empty:
        st.success("All critical gaps are remediated. Every control is rated 2 or higher.")
    for rank, (_, r) in enumerate(gaps.iterrows(), start=1):
        c = tier(r["Rating"])
        with st.expander(f"#{rank}  {r['Subcategory ID']} — {r['Subcategory Description']}  ·  Rating {r['Rating']}",
                         expanded=rank <= 3):
            st.markdown(
                f'<div class="gap"><div class="hd"><span class="t">{r["Function"]} · {r["Subcategory Description"]}</span>'
                f'<span class="pill" style="background:{c}22;color:{c}">LEVEL {r["Rating"]} · {tier_label(r["Rating"])}</span></div>'
                f'<div class="k">Audit evidence</div><div class="v">{r["Evidence & Notes"]}</div>'
                f'<div class="k">Zero-cost fix</div><div class="v fix">{FIXES.get(r["Subcategory ID"], "Define and document an owner and process for this control.")}</div>'
                f'</div>', unsafe_allow_html=True)
