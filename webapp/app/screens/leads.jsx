/* global React, ScreenShell, PageHead, Status, Flag, Ic */

function ScreenLeads() {
  const D = window.DATA || {};
  const leads = D.leads || [];
  const sc = D.status_counts || {};
  const [qstr, setQ] = React.useState('');
  const [filter, setFilter] = React.useState(null);

  const sideStates = (sc.no_email || 0) + (sc.suppressed || 0) + (sc.blocked_compliance || 0);
  const norm = s => (s || '').toLowerCase();
  const rows = leads.filter(l => {
    if (filter && l.status !== filter) return false;
    if (!qstr) return true;
    const h = norm(l.business) + norm(l.suburb) + norm(l.website) + norm(l.niche);
    return h.includes(qstr.toLowerCase());
  });

  const pills = [
    { k: null, label: `All ${leads.length}` },
    { k: 'qualified', label: `Qualified ${sc.qualified || 0}` },
    { k: 'drafted', label: `Drafted ${sc.drafted || 0}` },
    { k: 'contacted', label: `Sent ${sc.contacted || 0}` },
    { k: 'no_email', label: `No-email ${sc.no_email || 0}` },
    { k: 'suppressed', label: `Suppressed ${sc.suppressed || 0}` },
    { k: 'blocked_compliance', label: `Blocked ${sc.blocked_compliance || 0}`, tone: 'warn' },
  ];

  return (
    <ScreenShell active="leads">
      <PageHead
        title="Leads"
        sub={<>{leads.length} total · {sc.qualified || 0} qualified · {sideStates} in side states</>}
        right={<>
          <button className="btn"><Ic.filter />Filters</button>
          <button className="btn"><Ic.web />AU + NZ</button>
        </>}
      />

      {/* filter bar */}
      <div className="card-solid" style={{ padding: '10px 12px', marginBottom: 14, display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
        <div className="input-icon" style={{ flex: 1, maxWidth: 320 }}>
          <span className="icon"><Ic.search /></span>
          <input className="input" placeholder="Search business, suburb, domain…" value={qstr} onChange={e => setQ(e.target.value)} style={{ width: '100%' }} />
        </div>
        {pills.map((p, i) => (
          <LeadsPill key={i} active={filter === p.k} tone={p.tone} onClick={() => setFilter(p.k)}>{p.label}</LeadsPill>
        ))}
        <span style={{ marginLeft: 'auto', fontSize: 11.5, color: 'var(--ink-3)' }}>Sort: id ↑</span>
      </div>

      {/* table-as-cards */}
      <div className="card-solid" style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{
          display: 'grid',
          gridTemplateColumns: '2.2fr 1fr 1.6fr 1.8fr 1.4fr 1fr',
          gap: 16, padding: '12px 20px',
          fontSize: 10.5, fontWeight: 600, color: 'var(--ink-4)',
          textTransform: 'uppercase', letterSpacing: '0.1em',
          borderBottom: '1px solid var(--border-soft)',
          background: 'oklch(98% 0.005 250)',
        }}>
          <div>Business</div>
          <div>Location · Trade</div>
          <div>Email · Web remark</div>
          <div>Personalization hook</div>
          <div>Status</div>
          <div>Draft</div>
        </div>

        {rows.slice(0, 200).map((l, i) => <LeadRow key={l.id} l={l} />)}

        <div style={{ padding: '12px 20px', display: 'flex', alignItems: 'center', gap: 12, fontSize: 12, color: 'var(--ink-3)', background: 'oklch(98% 0.005 250)' }}>
          Showing {Math.min(rows.length, 200)} of {rows.length}{rows.length !== leads.length ? ` (filtered from ${leads.length})` : ''}
        </div>
      </div>
    </ScreenShell>
  );
}

function LeadRow({ l }) {
  const hasEmail = !!(l.email && String(l.email).trim());
  const emailNode = l.status === 'suppressed'
    ? <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 12.5, color: 'var(--ink-3)' }}>
        <span style={{ width: 6, height: 6, borderRadius: '50%', background: 'oklch(70% 0.012 250)' }} />
        Suppressed
      </span>
    : hasEmail
    ? <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 12.5, color: 'var(--ink-2)' }}>
        <span style={{ width: 6, height: 6, borderRadius: '50%', background: 'oklch(58% 0.13 158)' }} />
        {l.email}
      </span>
    : <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 12.5, color: 'var(--ink-3)' }}>
        <span style={{ width: 6, height: 6, borderRadius: '50%', background: 'oklch(70% 0.012 250)' }} />
        No email on record
      </span>;

  return (
    <div
      onClick={() => window.__nav('lead-detail')}
      style={{
        display: 'grid',
        gridTemplateColumns: '2.2fr 1fr 1.6fr 1.8fr 1.4fr 1fr',
        gap: 16, padding: '14px 20px',
        borderBottom: '1px solid var(--border-soft)',
        alignItems: 'center',
        transition: 'background 0.12s',
        cursor: 'pointer',
      }}>
      <div className="col" style={{ gap: 4 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span style={{ fontSize: 13.5, fontWeight: 600, color: 'var(--ink)' }}>{l.business}</span>
        </div>
        <div style={{ fontSize: 11.5, color: 'var(--ink-3)', display: 'flex', alignItems: 'center', gap: 5, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          {l.website ? <><Ic.globe /> {String(l.website).replace(/^https?:\/\/(www\.)?/, '').split('/')[0]}</> : <span style={{ color: 'var(--ink-4)' }}>no website</span>}
        </div>
      </div>
      <div className="col" style={{ gap: 4 }}>
        <div style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 12.5, color: 'var(--ink-2)' }}>
          {l.country ? <Flag c={l.country} /> : null} {l.suburb || '—'}
        </div>
        <div style={{ fontSize: 11, color: 'var(--ink-3)' }}>{l.niche || '—'}</div>
      </div>
      <div className="col" style={{ gap: 4 }}>
        {emailNode}
        <div style={{ fontSize: 11.5, color: 'var(--ink-3)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{l.remark ? l.remark : <span style={{ color: 'var(--ink-4)' }}>no web remark</span>}</div>
      </div>
      <div style={{ fontSize: 12.5, color: 'var(--ink-2)', lineHeight: 1.4, overflow: 'hidden', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical' }}>{l.hook || <span style={{ color: 'var(--ink-4)' }}>—</span>}</div>
      <div><Status kind={l.chip} /></div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 6 }}>
        <span style={{ fontSize: 12, color: 'var(--ink-2)' }}>{l.draft ? l.draft.status.replace('_', ' ') : '—'}</span>
        <span style={{ width: 14, height: 14, color: 'var(--ink-4)' }}><Ic.chev /></span>
      </div>
    </div>
  );
}

function LeadsPill({ children, active, tone, onClick }) {
  const bg = active ? 'oklch(28% 0.025 250)' : tone === 'warn' ? 'oklch(96% 0.04 78)' : 'oklch(96% 0.006 250)';
  const c = active ? 'oklch(98% 0.005 250)' : tone === 'warn' ? 'oklch(42% 0.1 65)' : 'var(--ink-2)';
  const bd = active ? 'transparent' : tone === 'warn' ? 'oklch(88% 0.07 75)' : 'var(--border-soft)';
  return (
    <span onClick={onClick} style={{
      padding: '4px 10px', borderRadius: 100,
      background: bg, color: c, border: '1px solid ' + bd,
      fontSize: 12, fontWeight: 500, cursor: 'pointer', whiteSpace: 'nowrap',
    }}>{children}</span>
  );
}

window.ScreenLeads = ScreenLeads;
