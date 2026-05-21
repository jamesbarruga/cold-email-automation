/* global React, Shell, PageHead, Status, Flag, Spark, Donut, Bars, Funnel, Ic */

function ScreenDashboard() {
  const D = window.DATA || {};
  const sc = D.status_counts || {};
  const t = D.totals || {};
  const pilot = D.pilot || {};
  const cap = pilot.daily_cap ?? 0;
  const sentToday = t.sent_today ?? 0;
  const headroom = Math.max(0, cap - sentToday);
  const queued = (D.approved || []).length;
  const capPct = cap ? Math.round((sentToday / cap) * 100) : 0;

  // sparkline data has no historical source -> mock-only decoration
  const upward = [4, 6, 5, 8, 7, 9, 11, 10, 13, 12, 14, 14];
  const flat = [8, 9, 8, 10, 9, 9, 11, 10, 9, 11, 10, 12];

  return (
    <ScreenShell active="dashboard">
      <PageHead
        title={`Good ${new Date().getHours() < 12 ? 'morning' : 'afternoon'}, ${pilot.sender_name || 'James'}`}
        sub={`${t.queue || 0} drafts in queue · ${sentToday}/${cap} sent today · ${t.replies || 0} replies · live from outreach.db`}
        right={<>
          <button className="btn" onClick={() => window.__nav('leads')}><span className="icon"><Ic.leads /></span>All leads</button>
          <button className="btn btn-primary" onClick={() => window.__nav('approval')}><span className="icon"><Ic.approve /></span>Open Approval Queue</button>
        </>}
      />

      {/* KPI row — values live; the +delta and sparkline are not (no history) */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, marginBottom: 16 }}>
        <KPI title="Waiting in queue" value={String(t.queue || 0)} tone="qualified" foot="Pending drafts to approve" spark={upward} sparkColor="oklch(50% 0.12 70)" />
        <KPI title="Approved · queued" value={String(queued)} tone="approved" foot="Frozen, awaiting daily drip" spark={flat} sparkColor="oklch(50% 0.15 245)" />
        <KPI title="Sent today" value={String(sentToday)} delta={`of ${cap}`} tone="sent" foot={`Daily cap ${capPct}% used`} spark={upward} sparkColor="oklch(45% 0.13 158)" />
        <KPI title="Replies" value={String(t.replies || 0)} tone="replied" foot={t.replies ? 'Awaiting classification' : 'None yet — inbox clear'} spark={[1,1,1,1,1,1,1,1,1,1,1,1]} sparkColor="oklch(40% 0.16 152)" />
      </div>

      {/* Second row */}
      <div style={{ display: 'grid', gridTemplateColumns: '1.4fr 1fr', gap: 16, marginBottom: 16 }}>
        <div className="card">
          <div className="card-head">
            <div>
              <h3>Pipeline</h3>
              <div style={{ fontSize: 12, color: 'var(--ink-3)', marginTop: 2 }}>Discovered → Qualified → Drafted → Approved → Sent → Replied</div>
            </div>
            <span className="tag">live</span>
          </div>
          <div style={{ padding: '0 22px 20px' }}>
            <Funnel stages={(D.funnel || []).map((f, i) => ({
              label: f.stage, v: f.v, pct: f.pct,
              color: ['oklch(88% 0.012 250)', 'oklch(88% 0.07 75)', 'oklch(92% 0.04 78)', 'oklch(86% 0.06 240)', 'oklch(86% 0.07 158)', 'oklch(78% 0.14 155)'][i],
              ink: ['oklch(35% 0.02 250)', 'oklch(38% 0.1 70)', 'oklch(42% 0.09 70)', 'oklch(38% 0.13 245)', 'oklch(38% 0.1 155)', 'oklch(32% 0.13 152)'][i],
            }))} />
          </div>
        </div>

        <div className="card">
          <div className="card-head">
            <h3>Today's drip</h3>
            <span className="tag">{(pilot.business_hours || {}).tz || 'AEST'}</span>
          </div>
          <div style={{ padding: '4px 22px 18px' }}>
            <div className="row between" style={{ marginBottom: 14 }}>
              <div className="col">
                <div className="num num-xl">{sentToday}<span style={{ fontSize: 18, color: 'var(--ink-3)', fontWeight: 500, marginLeft: 4 }}>/{cap}</span></div>
                <div style={{ fontSize: 12, color: 'var(--ink-3)', marginTop: 4 }}>sent today · {headroom} capacity left</div>
              </div>
              <Donut
                size={108}
                thickness={12}
                segments={[
                  { value: Math.max(sentToday, 0.0001), color: 'oklch(48% 0.13 158)' },
                  { value: Math.max(queued, 0.0001), color: 'oklch(58% 0.13 245)' },
                  { value: Math.max(headroom, 0.0001), color: 'oklch(92% 0.008 250)' },
                ]}
                label={capPct + '%'}
                sublabel="cap used"
              />
            </div>
            <div className="col gap-2" style={{ fontSize: 12 }}>
              <Legend dot="oklch(48% 0.13 158)" label="Sent today" v={String(sentToday)} />
              <Legend dot="oklch(58% 0.13 245)" label="Approved · queued" v={String(queued)} />
              <Legend dot="oklch(92% 0.008 250)" label="Headroom" v={String(headroom)} />
            </div>
          </div>
        </div>
      </div>

      {/* Third row — state grid (live counts) */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 16, marginBottom: 16 }}>
        <StateCard title="Outstanding" value={String(t.outstanding || 0)} sub="qualified · no draft" tone="qualified" items={[
          { l: 'Qualified, no draft', v: t.outstanding || 0 },
        ]} onClick={() => window.__nav('outstanding')} />
        <StateCard title="Weak web presence" value={String(t.weak_web || 0)} sub="opportunity pipeline" tone="approved" items={[
          { l: 'No / weak website', v: t.weak_web || 0 },
        ]} onClick={() => window.__nav('weakweb')} />
        <StateCard title="Side states" value={String((sc.no_email || 0) + (sc.suppressed || 0) + (sc.blocked_compliance || 0))} sub="blocked / suppressed / no-email" tone="grey" items={[
          { l: 'No-email', v: sc.no_email || 0, chip: 'grey' },
          { l: 'Suppressed', v: sc.suppressed || 0, chip: 'grey' },
          { l: 'Compliance-blocked', v: sc.blocked_compliance || 0, chip: 'blocked' },
        ]} />
      </div>

      {/* Country breakdown (live) + activity stream (no event log -> mock) */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.4fr', gap: 16 }}>
        <div className="card">
          <div className="card-head">
            <h3>Country &amp; city</h3>
            <span className="tag">all leads</span>
          </div>
          <div style={{ padding: '0 22px 22px' }}>
            <div className="col gap-3" style={{ marginBottom: 14 }}>
              {(D.countries || []).map((c, i) => (
                <CountryRow key={i} flag={c.country} name={c.country === 'AU' ? 'Australia' : c.country === 'NZ' ? 'New Zealand' : 'Unmapped'} v={c.n} pct={c.pct} cities={c.cities} />
              ))}
            </div>
            <div style={{ borderTop: '1px solid var(--border-soft)', paddingTop: 12, fontSize: 11.5, color: 'var(--ink-3)', display: 'flex', alignItems: 'center', gap: 8 }}>
              <span style={{ width: 14, height: 14, display: 'inline-grid', placeItems: 'center', color: 'var(--ink-3)' }}><Ic.shield /></span>
              Country derived from suburb where it maps to a known city — otherwise “unmapped”
            </div>
          </div>
        </div>

        <window.Mock reason="No append-only event log in the pipeline yet. Activity stream is a visual placeholder until per-action logging exists.">
          <div className="card">
            <div className="card-head">
              <h3>Activity stream</h3>
              <span style={{ fontSize: 11, color: 'var(--ink-3)' }}>append-only · audit log</span>
            </div>
            <div style={{ padding: '0 22px 18px' }}>
              <div className="col">
                <Activity time="08:34" actor="James N." action="approved" target="Halcyon Plumbing · halcyon.com.au" meta={<Status kind="approved" />} />
                <Activity time="08:31" actor="System" action="reply received from" target="Steel & Stone Builders" meta={<Status kind="replied" />} />
                <Activity time="08:22" actor="James N." action="held" target="Lakeside Electrical (needs evidence)" meta={<Status kind="hold" label="On Hold" />} />
                <Activity time="08:14" actor="System" action="blocked" target="MedCare Allied (regulated industry)" meta={<Status kind="blocked" />} />
                <Activity time="07:55" actor="James N." action="approved" target="Wharf Coffee Roasters · wharfroasters.nz" meta={<Status kind="approved" />} />
              </div>
            </div>
          </div>
        </window.Mock>
      </div>
    </ScreenShell>
  );
}

// ── Small sub-components ──────────────────────────────────────

function KPI({ title, value, delta, tone, foot, spark, sparkColor }) {
  const toneAccent = {
    qualified: 'oklch(50% 0.1 70)',
    approved: 'oklch(40% 0.13 245)',
    sent: 'oklch(40% 0.1 155)',
    replied: 'oklch(34% 0.13 152)',
  }[tone];
  return (
    <div className="card" style={{ padding: '18px 20px 14px', display: 'flex', flexDirection: 'column', gap: 4, position: 'relative', overflow: 'hidden' }}>
      <div className="row between" style={{ marginBottom: 6 }}>
        <span style={{ fontSize: 12, color: 'var(--ink-3)', fontWeight: 500 }}>{title}</span>
        {delta && <span className="delta delta-flat">{delta}</span>}
      </div>
      <div className="num num-xl" style={{ color: toneAccent }}>{value}</div>
      <div style={{ fontSize: 11.5, color: 'var(--ink-3)', marginTop: 6 }}>{foot}</div>
      <div title="No historical snapshots retained — trend line is decorative." style={{ marginTop: 8, marginLeft: -8, marginRight: -8, marginBottom: -10, filter: 'grayscale(.82)', opacity: .4 }}>
        <Spark data={spark} color={sparkColor} height={32} />
      </div>
    </div>
  );
}

function Legend({ dot, label, v }) {
  return (
    <div className="row between" style={{ fontSize: 12 }}>
      <span className="row gap-2">
        <span style={{ width: 8, height: 8, borderRadius: 2, background: dot }} />
        <span style={{ color: 'var(--ink-2)' }}>{label}</span>
      </span>
      <span className="num" style={{ fontSize: 13 }}>{v}</span>
    </div>
  );
}

function StateCard({ title, value, sub, tone, items, onClick }) {
  const accent = {
    qualified: 'oklch(50% 0.1 70)',
    approved: 'oklch(40% 0.13 245)',
    grey: 'oklch(48% 0.015 250)',
  }[tone];
  return (
    <div className="card" style={{ padding: '18px 20px 16px', cursor: onClick ? 'pointer' : 'default' }} onClick={onClick}>
      <div className="row between" style={{ marginBottom: 8 }}>
        <div className="col">
          <span style={{ fontSize: 12, color: 'var(--ink-3)', fontWeight: 500 }}>{title}</span>
          <span className="num num-xl" style={{ marginTop: 4, color: accent }}>{value}</span>
        </div>
        <span style={{ fontSize: 11, color: 'var(--ink-3)', textAlign: 'right', maxWidth: 100, lineHeight: 1.3 }}>{sub}</span>
      </div>
      <div className="col gap-2" style={{ marginTop: 10, borderTop: '1px solid var(--border-soft)', paddingTop: 12 }}>
        {items.map((it, i) => (
          <div key={i} className="row between">
            <span style={{ fontSize: 12, color: 'var(--ink-2)', display: 'inline-flex', alignItems: 'center', gap: 8 }}>
              {it.chip && <Status kind={it.chip} label="" />}
              {it.l}
            </span>
            <span className="num" style={{ fontSize: 13 }}>{it.v}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function CountryRow({ flag, name, v, pct, cities }) {
  return (
    <div className="col gap-2">
      <div className="row between">
        <span className="row gap-2"><Flag c={flag} /><span style={{ fontSize: 13, fontWeight: 500, color: 'var(--ink)' }}>{name}</span></span>
        <span className="row gap-3">
          <span className="num num-md">{v}</span>
          <span style={{ fontSize: 11, color: 'var(--ink-3)', fontFamily: 'var(--font-mono)' }}>{pct}</span>
        </span>
      </div>
      <div style={{ height: 6, background: 'oklch(94% 0.006 250)', borderRadius: 100, overflow: 'hidden' }}>
        <div style={{ height: '100%', width: pct, background: flag === 'AU' ? 'linear-gradient(90deg, oklch(58% 0.13 245), oklch(68% 0.1 220))' : 'linear-gradient(90deg, oklch(52% 0.12 200), oklch(62% 0.1 180))', borderRadius: 100 }} />
      </div>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 4 }}>
        {cities.map((c, i) => <span key={i} style={{ fontSize: 11, padding: '2px 8px', borderRadius: 100, background: 'oklch(96% 0.006 250)', color: 'var(--ink-2)', border: '1px solid var(--border-soft)' }}>{c}</span>)}
      </div>
    </div>
  );
}

function Activity({ time, actor, action, target, meta }) {
  return (
    <div className="row" style={{ padding: '10px 0', gap: 14, borderBottom: '1px solid var(--border-soft)', alignItems: 'center' }}>
      <span className="mono" style={{ color: 'var(--ink-4)', width: 38 }}>{time}</span>
      <span style={{ width: 6, height: 6, borderRadius: '50%', background: 'oklch(85% 0.012 250)' }} />
      <span style={{ fontSize: 12.5, flex: 1, color: 'var(--ink-2)' }}>
        <b style={{ color: 'var(--ink)', fontWeight: 600 }}>{actor}</b> {action} <span style={{ color: 'var(--ink)' }}>{target}</span>
      </span>
      {meta}
    </div>
  );
}

// Shared shell wrapper for every screen — injects the honest live/mock
// status bar at the top of the workspace. capUsed/capMax are live.
function ScreenShell({ active, children }) {
  const t = (window.DATA || {}).totals || {};
  const pilot = (window.DATA || {}).pilot || {};
  return (
    <Shell active={active} capUsed={t.sent_today || 0} capMax={pilot.daily_cap || 0}>
      <window.HonestyBar />
      {children}
    </Shell>
  );
}

window.ScreenDashboard = ScreenDashboard;
window.ScreenShell = ScreenShell;
