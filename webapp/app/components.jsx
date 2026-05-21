/* global React */
// NOTE: every text/babel file shares ONE global scope. Do not declare
// `const { useState } = React;` here — the app shell already does, and a
// second global const of the same name aborts the whole Babel batch.

// ─── ICONS ────────────────────────────────────────────────────
// Small stroke icons. Keep simple geometry.
const Ic = {
  dash: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><rect x="2" y="2" width="5" height="6" rx="1.2"/><rect x="9" y="2" width="5" height="4" rx="1.2"/><rect x="2" y="10" width="5" height="4" rx="1.2"/><rect x="9" y="8" width="5" height="6" rx="1.2"/></svg>,
  leads: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><path d="M2.5 4h11M2.5 8h11M2.5 12h11"/><circle cx="4" cy="4" r="0.6" fill="currentColor"/><circle cx="4" cy="8" r="0.6" fill="currentColor"/><circle cx="4" cy="12" r="0.6" fill="currentColor"/></svg>,
  approve: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><path d="M2.5 8.5l3 3 8-8"/><path d="M2.5 13.5h7"/></svg>,
  web: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><circle cx="8" cy="8" r="5.5"/><path d="M2.5 8h11M8 2.5c2 2.5 2 8.5 0 11M8 2.5c-2 2.5-2 8.5 0 11"/></svg>,
  out: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><circle cx="8" cy="8" r="5.5"/><path d="M8 5v3.5l2 1.5"/></svg>,
  reply: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><path d="M2 4.5l6 4 6-4"/><rect x="2" y="3.5" width="12" height="9" rx="1.5"/></svg>,
  set: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><circle cx="8" cy="8" r="2"/><path d="M8 1v2M8 13v2M1 8h2M13 8h2M3 3l1.5 1.5M11.5 11.5L13 13M3 13l1.5-1.5M11.5 4.5L13 3"/></svg>,
  audit: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><rect x="2.5" y="2" width="11" height="12" rx="1.5"/><path d="M5 5.5h6M5 8h6M5 10.5h3.5"/></svg>,
  search: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><circle cx="7" cy="7" r="4.5"/><path d="M10.5 10.5L14 14"/></svg>,
  filter: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><path d="M2 3.5h12L9.5 9v4l-3-1.5V9L2 3.5z"/></svg>,
  plus: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"><path d="M8 3v10M3 8h10"/></svg>,
  chev: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><path d="M6 4l4 4-4 4"/></svg>,
  ext: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><path d="M6 3H3.5v9.5h9.5V10M9 3h4v4M13 3L7.5 8.5"/></svg>,
  hold: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><rect x="4" y="3" width="2.5" height="10" rx="0.8"/><rect x="9.5" y="3" width="2.5" height="10" rx="0.8"/></svg>,
  skip: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><path d="M3 4l5 4-5 4V4z"/><path d="M11 4v8" strokeLinecap="round"/></svg>,
  edit: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><path d="M11 2.5l2.5 2.5L6 12.5l-3.5 1 1-3.5L11 2.5z"/></svg>,
  bell: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><path d="M3.5 11.5h9l-1-1.5V7a3.5 3.5 0 0 0-7 0v3l-1 1.5zM6.5 13a1.5 1.5 0 0 0 3 0"/></svg>,
  warn: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><path d="M8 2L14 13H2L8 2z"/><path d="M8 6.5v3M8 11.2v0.1"/></svg>,
  check: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"><path d="M3 8.5l3 3 7-7"/></svg>,
  x: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round"><path d="M4 4l8 8M12 4l-8 8"/></svg>,
  globe: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><circle cx="8" cy="8" r="5.5"/><path d="M2.5 8h11M8 2.5c1.8 2 2.5 4 2.5 5.5S9.8 11.5 8 13.5M8 2.5c-1.8 2-2.5 4-2.5 5.5S6.2 11.5 8 13.5"/></svg>,
  phone: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><path d="M3 3.5c0 5 4 9 9 9l1.5-2-3-1.5-1 1c-1.5-.5-3.5-2.5-4-4l1-1L5 2 3 3.5z"/></svg>,
  mail: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><rect x="2" y="3.5" width="12" height="9" rx="1.5"/><path d="M2.5 4.5L8 9l5.5-4.5"/></svg>,
  pin: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><path d="M8 2c2.5 0 4 1.8 4 4 0 3-4 8-4 8s-4-5-4-8c0-2.2 1.5-4 4-4z"/><circle cx="8" cy="6" r="1.4"/></svg>,
  spark: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><path d="M8 2l1.5 4.5L14 8l-4.5 1.5L8 14l-1.5-4.5L2 8l4.5-1.5L8 2z"/></svg>,
  dup: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="3" width="8" height="8" rx="1.2"/><rect x="6" y="6" width="7" height="7" rx="1.2"/></svg>,
  shield: () => <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><path d="M8 2l5 1.5v4.5c0 3-2.5 5-5 6-2.5-1-5-3-5-6V3.5L8 2z"/><path d="M5.5 8l2 2 3-4"/></svg>,
};

// ─── BRAND / TOPBAR ───────────────────────────────────────────
function Topbar({ capUsed = 14, capMax = 40 }) {
  const pct = Math.round((capUsed / capMax) * 100);
  return (
    <header className="topbar">
      <div className="brand">
        <div className="brand-mark" />
        <div className="brand-name">JoNex<span>LeadGen</span></div>
      </div>
      <div className="center">
        <div className="trust-strip">
          <span className="dot" />
          <span><b>Published contact only</b></span>
          <span className="sep" />
          <span><b>Human-approved</b></span>
          <span className="sep" />
          <span><b>Daily cap active</b></span>
          <span className="sep" />
          <span><b>Opt-out included</b></span>
          <span className="sep" />
          <span><b>Suppression active</b></span>
        </div>
      </div>
      <div className="right">
        <div className="cap-meter" title="Daily Gmail cap">
          <div className="track"><div className="fill" style={{ width: pct + '%' }} /></div>
          <span><b>{capUsed}</b>/{capMax} <span style={{opacity:0.6}}>today</span></span>
        </div>
        <button className="btn-icon" style={{
          width: 30, height: 30, borderRadius: 8, display: 'grid', placeItems: 'center',
          background: 'oklch(26% 0.02 250)', border: '1px solid oklch(32% 0.022 250)',
          color: 'var(--slate-text)', cursor: 'pointer'
        }}><Ic.bell /></button>
        <div className="user-pill">
          <div className="avatar">JN</div>
          <span>James N.</span>
        </div>
      </div>
    </header>
  );
}

// ─── SIDEBAR ──────────────────────────────────────────────────
const NAV = [
  { id: 'dashboard', label: 'Dashboard', icon: Ic.dash, group: 'cockpit' },
  { id: 'approval', label: 'Approval Queue', icon: Ic.approve, group: 'cockpit', badge: '12', hot: true },
  { id: 'replies', label: 'Replies', icon: Ic.reply, group: 'cockpit', badge: '3', cool: true },
  { id: 'leads', label: 'Leads', icon: Ic.leads, group: 'pipeline' },
  { id: 'outstanding', label: 'Outstanding', icon: Ic.out, group: 'pipeline', badge: '28' },
  { id: 'weakweb', label: 'Weak Web Presence', icon: Ic.web, group: 'pipeline' },
  { id: 'audit', label: 'Audit Log', icon: Ic.audit, group: 'admin' },
  { id: 'settings', label: 'Settings', icon: Ic.set, group: 'admin' },
];

// live badge counts off the snapshot (lead-detail shares the 'leads' item)
function liveBadge(id) {
  const t = (window.DATA && window.DATA.totals) || {};
  const m = { approval: t.queue, replies: t.replies, outstanding: t.outstanding };
  const v = m[id];
  return v ? String(v) : null;
}

function NavItem({ n, active }) {
  const badge = liveBadge(n.id);
  return (
    <div
      className={'nav-item' + (active === n.id ? ' active' : '')}
      style={{ cursor: 'pointer' }}
      onClick={() => window.__nav && window.__nav(n.id)}
    >
      <span className="icon"><n.icon /></span>
      <span>{n.label}</span>
      {badge && <span className={'badge' + (n.hot ? ' hot' : n.cool ? ' cool' : '')}>{badge}</span>}
    </div>
  );
}

function Sidebar({ active }) {
  return (
    <aside className="sidebar">
      <div className="nav-label" style={{ paddingTop: 4 }}>Cockpit</div>
      {NAV.filter(n => n.group === 'cockpit').map(n => <NavItem key={n.id} n={n} active={active} />)}
      <div className="nav-label">Pipeline</div>
      {NAV.filter(n => n.group === 'pipeline').map(n => <NavItem key={n.id} n={n} active={active} />)}
      <div className="nav-label">Admin</div>
      {NAV.filter(n => n.group === 'admin').map(n => <NavItem key={n.id} n={n} active={active} />)}

      <div className="sidebar-footer">
        <div className="row" style={{ justifyContent: 'space-between' }}>
          <span>Mailbox</span>
          <b>james@jonex.au</b>
        </div>
        <div className="row" style={{ justifyContent: 'space-between' }}>
          <span>Health</span>
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
            <span style={{ width: 6, height: 6, borderRadius: '50%', background: 'oklch(72% 0.14 155)', boxShadow: '0 0 0 3px oklch(72% 0.14 155 / 0.2)' }} />
            <b>OK</b>
          </span>
        </div>
      </div>
    </aside>
  );
}

// ─── STATUS CHIP ──────────────────────────────────────────────
function Status({ kind, label, dup }) {
  const labels = {
    new: 'New', qualified: 'Qualified', drafted: 'Drafted', approved: 'Approved',
    sent: 'Sent', replied: 'Replied', grey: 'No-email', blocked: 'Blocked', dup: 'Duplicate',
    suppressed: 'Suppressed', cancelled: 'Cancelled', hold: 'On Hold'
  };
  const cls = {
    new: 'chip-new', qualified: 'chip-qualified', drafted: 'chip-drafted',
    approved: 'chip-approved', sent: 'chip-sent', replied: 'chip-replied',
    grey: 'chip-grey', suppressed: 'chip-grey', cancelled: 'chip-grey', hold: 'chip-grey',
    blocked: 'chip-blocked', dup: 'chip-dup',
  };
  return <span className={'chip ' + cls[kind]}>{label || labels[kind]}</span>;
}

function Flag({ c }) { return <span className={'flag flag-' + c.toLowerCase()}>{c}</span>; }

// ─── PAGE HEAD ────────────────────────────────────────────────
function PageHead({ title, sub, right }) {
  return (
    <div className="page-head">
      <div className="left">
        <h1>{title}</h1>
        {sub && <p>{sub}</p>}
      </div>
      <div className="right">{right}</div>
    </div>
  );
}

// ─── SIDEBAR RESIZER ──────────────────────────────────────────
// Drag the sidebar/workspace seam to resize the dark nav column.
// The whole app runs under a CSS `zoom` on .app (default 0.85), so a
// screen-pixel mouse delta must be divided by that zoom to get the
// correct layout-px delta. Width persists via window.UIPrefs (sideW).
function SideResizer() {
  const ref = React.useRef(null);
  const onPointerDown = (e) => {
    e.preventDefault();
    const app = document.querySelector('.app');
    if (!app) return;
    const cs = getComputedStyle(app);
    const effZoom = parseFloat(cs.zoom) || 1;
    const startX = e.clientX;
    const startW = parseFloat(cs.getPropertyValue('--side-w')) ||
      (window.UIPrefs ? window.UIPrefs.get().sideW : 232);
    const MIN = (window.UIPrefs && window.UIPrefs.SIDE_MIN) || 170;
    const MAX = (window.UIPrefs && window.UIPrefs.SIDE_MAX) || 460;
    if (ref.current) ref.current.classList.add('dragging');
    document.body.classList.add('side-resizing');
    let lastW = startW;
    const move = (ev) => {
      let w = startW + (ev.clientX - startX) / effZoom;
      if (w < MIN) w = MIN;
      if (w > MAX) w = MAX;
      lastW = Math.round(w);
      // live: write the var directly so the drag feels immediate;
      // UIPrefs.apply()'s rAF re-stamp keeps it idempotent.
      app.style.setProperty('--side-w', lastW + 'px');
    };
    const up = () => {
      window.removeEventListener('pointermove', move);
      window.removeEventListener('pointerup', up);
      if (ref.current) ref.current.classList.remove('dragging');
      document.body.classList.remove('side-resizing');
      if (window.UIPrefs) window.UIPrefs.set({ sideW: lastW }); // persist
    };
    window.addEventListener('pointermove', move);
    window.addEventListener('pointerup', up);
  };
  return (
    <div ref={ref} className="side-resizer" onPointerDown={onPointerDown}
      role="separator" aria-orientation="vertical" aria-label="Resize sidebar" />
  );
}

// ─── SHELL ────────────────────────────────────────────────────
function Shell({ active, children, capUsed, capMax }) {
  return (
    <div className="app">
      <Topbar capUsed={capUsed} capMax={capMax} />
      <Sidebar active={active} />
      <SideResizer />
      <div className="glow-extra" />
      <main className="workspace">{children}</main>
    </div>
  );
}

// Mini sparkline (random-ish but deterministic)
function Spark({ data, color = 'oklch(58% 0.13 245)', height = 28, fill = true }) {
  const w = 100, h = height;
  const max = Math.max(...data), min = Math.min(...data);
  const pts = data.map((v, i) => [
    (i / (data.length - 1)) * w,
    h - ((v - min) / Math.max(1, max - min)) * (h - 4) - 2
  ]);
  const d = pts.map((p, i) => (i ? 'L' : 'M') + p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join(' ');
  const dArea = d + ` L${w} ${h} L0 ${h} Z`;
  return (
    <svg viewBox={`0 0 ${w} ${h}`} preserveAspectRatio="none" style={{ width: '100%', height, display: 'block' }}>
      {fill && <path d={dArea} fill={color} fillOpacity="0.12" />}
      <path d={d} fill="none" stroke={color} strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

// Donut
function Donut({ segments, size = 120, thickness = 14, label, sublabel }) {
  const r = (size - thickness) / 2;
  const c = 2 * Math.PI * r;
  const total = segments.reduce((s, x) => s + x.value, 0);
  let acc = 0;
  return (
    <div style={{ position: 'relative', width: size, height: size }}>
      <svg viewBox={`0 0 ${size} ${size}`} style={{ transform: 'rotate(-90deg)' }}>
        <circle cx={size/2} cy={size/2} r={r} fill="none" stroke="oklch(94% 0.006 250)" strokeWidth={thickness} />
        {segments.map((s, i) => {
          const len = (s.value / total) * c;
          const off = c - acc;
          acc += len;
          return <circle key={i} cx={size/2} cy={size/2} r={r} fill="none"
            stroke={s.color} strokeWidth={thickness} strokeLinecap="butt"
            strokeDasharray={`${len} ${c}`} strokeDashoffset={off} />;
        })}
      </svg>
      <div style={{ position: 'absolute', inset: 0, display: 'grid', placeContent: 'center', textAlign: 'center' }}>
        <div className="num num-lg">{label}</div>
        <div style={{ fontSize: 11, color: 'var(--ink-3)', marginTop: 2 }}>{sublabel}</div>
      </div>
    </div>
  );
}

// Bar chart (simple)
function Bars({ data, height = 100, color = 'oklch(58% 0.13 245)' }) {
  const max = Math.max(...data.map(d => d.v));
  return (
    <div style={{ display: 'flex', alignItems: 'flex-end', gap: 6, height }}>
      {data.map((d, i) => (
        <div key={i} style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6 }}>
          <div style={{
            width: '100%',
            height: ((d.v / max) * (height - 18)) + 'px',
            background: d.highlight ? color : 'oklch(90% 0.012 250)',
            borderRadius: '6px 6px 2px 2px',
            position: 'relative',
            minHeight: 4,
          }} />
          <div style={{ fontSize: 10, color: 'var(--ink-3)', fontFamily: 'var(--font-mono)' }}>{d.l}</div>
        </div>
      ))}
    </div>
  );
}

// Funnel (horizontal stack)
function Funnel({ stages }) {
  const max = Math.max(...stages.map(s => s.v));
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
      {stages.map((s, i) => (
        <div key={i} style={{ display: 'grid', gridTemplateColumns: '110px 1fr 60px', alignItems: 'center', gap: 12 }}>
          <div style={{ fontSize: 12, color: 'var(--ink-2)' }}>{s.label}</div>
          <div style={{ height: 22, background: 'oklch(94% 0.006 250)', borderRadius: 6, overflow: 'hidden', position: 'relative' }}>
            <div style={{
              height: '100%',
              width: ((s.v / max) * 100) + '%',
              background: s.color,
              borderRadius: 6,
              display: 'flex', alignItems: 'center', paddingLeft: 10,
              fontSize: 11, fontWeight: 600, color: s.ink || 'var(--ink)',
              fontFamily: 'var(--font-display)',
              minWidth: 30,
            }}>{s.v}</div>
          </div>
          <div style={{ fontSize: 11, color: 'var(--ink-3)', fontFamily: 'var(--font-mono)', textAlign: 'right' }}>{s.pct}</div>
        </div>
      ))}
    </div>
  );
}

// Placeholder for image slots etc
function PH({ label, w = '100%', h = 80 }) {
  return (
    <div style={{
      width: w, height: h,
      borderRadius: 10,
      background: `repeating-linear-gradient(135deg, oklch(95% 0.006 250) 0 6px, oklch(93% 0.008 250) 6px 12px)`,
      display: 'grid', placeItems: 'center',
      fontFamily: 'var(--font-mono)', fontSize: 10, color: 'var(--ink-4)',
      letterSpacing: '0.05em', textTransform: 'uppercase',
      border: '1px dashed oklch(86% 0.012 250)'
    }}>{label}</div>
  );
}

window.Ic = Ic;
window.Topbar = Topbar;
window.Sidebar = Sidebar;
window.Status = Status;
window.Flag = Flag;
window.PageHead = PageHead;
window.Shell = Shell;
window.Spark = Spark;
window.Donut = Donut;
window.Bars = Bars;
window.Funnel = Funnel;
window.PH = PH;
