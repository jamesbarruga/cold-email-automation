/* global React, ScreenShell, PageHead, Status, Flag, Ic */

function ScreenApproval() {
  const D = window.DATA || {};
  const queue = D.queue || [];
  const pilot = D.pilot || {};
  const [sel, setSel] = React.useState(0);
  const [reviewed, setReviewed] = React.useState(false);
  const [busy, setBusy] = React.useState(false);
  const cur = queue[sel] || null;
  React.useEffect(() => { setReviewed(false); }, [sel, (cur && cur.draft && cur.draft.id)]);
  const hardBlock = (cur && cur.hard_block) || [];

  const auCount = queue.filter(q => q.country === 'AU').length;
  const nzCount = queue.filter(q => q.country === 'NZ').length;
  const sentToday = (D.totals || {}).sent_today || 0;
  const cap = pilot.daily_cap || 0;

  return (
    <ScreenShell active="approval">
      <PageHead
        title="Approval Queue"
        sub={`${queue.length} pending draft${queue.length === 1 ? '' : 's'} · review one at a time · this viewer is read-only — approve via /draftthefuckout`}
        right={<>
          <button className="btn"><span className="icon"><Ic.filter /></span>All countries</button>
        </>}
      />

      {queue.length === 0 ? (
        <div className="card" style={{ padding: '48px 28px', textAlign: 'center', color: 'var(--ink-3)' }}>
          <div style={{ fontFamily: 'var(--font-display)', fontSize: 16, color: 'var(--ink-2)', marginBottom: 6 }}>Queue is empty</div>
          <div style={{ fontSize: 13 }}>No drafts are in <span className="mono">pending_approval</span> right now.</div>
        </div>
      ) : (
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 20 }}>
          {/* LEFT — queue rail (live; list scrolls within; sticky so it
              stays in view while the right card scrolls) */}
          <div className="card-solid" style={{ flex: '0 0 300px', padding: 0, overflow: 'hidden', display: 'flex', flexDirection: 'column', position: 'sticky', top: 0, maxHeight: 'calc(100vh - 96px)' }}>
            <div style={{ padding: '16px 18px', borderBottom: '1px solid var(--border-soft)' }}>
              <div className="row between">
                <h3 style={{ margin: 0, fontFamily: 'var(--font-display)', fontSize: 14 }}>Queue · {queue.length}</h3>
                <span style={{ fontSize: 11, color: 'var(--ink-3)' }}>oldest first</span>
              </div>
              <div className="row gap-2" style={{ marginTop: 10, fontSize: 11 }}>
                <span style={{ padding: '3px 9px', borderRadius: 100, background: 'oklch(28% 0.025 250)', color: 'oklch(98% 0.005 250)', fontWeight: 500 }}>All {queue.length}</span>
                <span style={{ padding: '3px 9px', borderRadius: 100, background: 'oklch(95% 0.006 250)', color: 'var(--ink-2)' }}>AU {auCount}</span>
                <span style={{ padding: '3px 9px', borderRadius: 100, background: 'oklch(95% 0.006 250)', color: 'var(--ink-2)' }}>NZ {nzCount}</span>
              </div>
            </div>
            <div className="col" style={{ overflowY: 'auto', flex: 1, minHeight: 0 }}>
              {queue.map((q, i) => (
                <div key={q.id} onClick={() => setSel(i)} style={{
                  padding: '12px 16px',
                  borderBottom: '1px solid var(--border-soft)',
                  borderLeft: i === sel ? '3px solid oklch(50% 0.13 245)' : '3px solid transparent',
                  background: i === sel ? 'linear-gradient(90deg, oklch(96% 0.04 245), transparent 80%)' : 'transparent',
                  cursor: 'pointer',
                }}>
                  <div className="row between" style={{ marginBottom: 4 }}>
                    <span style={{ fontSize: 12.5, fontWeight: 600, color: 'var(--ink)' }}>{q.business}</span>
                    {q.country && <Flag c={q.country} />}
                  </div>
                  <div style={{ fontSize: 11, color: 'var(--ink-3)' }}>{q.niche || '—'} · {q.suburb || '—'}</div>
                  <div className="row" style={{ marginTop: 6, gap: 6 }}>
                    <Status kind="drafted" label="Drafted" />
                  </div>
                </div>
              ))}
            </div>
            <div style={{ padding: '12px 16px', fontSize: 11, color: 'var(--ink-3)', borderTop: '1px solid var(--border-soft)', background: 'oklch(96% 0.006 250)' }}>
              Daily cap · {sentToday} sent · {Math.max(0, cap - sentToday)} left of {cap}
            </div>
          </div>

          {/* RIGHT — review card */}
          {cur && (
          <div className="card" style={{ flex: 1, minWidth: 0, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
            <div style={{ padding: '20px 26px 16px', borderBottom: '1px solid var(--border-soft)', flexShrink: 0 }}>
              <div className="row between" style={{ marginBottom: 10 }}>
                <div className="row gap-3" style={{ alignItems: 'center' }}>
                  <div style={{ width: 44, height: 44, borderRadius: 12, background: 'linear-gradient(135deg, oklch(88% 0.06 60), oklch(82% 0.08 40))', display: 'grid', placeItems: 'center', color: 'oklch(35% 0.1 50)', fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: 17 }}>
                    {(cur.business || '?').slice(0, 2).toUpperCase()}
                  </div>
                  <div className="col">
                    <div style={{ fontFamily: 'var(--font-display)', fontSize: 21, fontWeight: 600, letterSpacing: '-0.01em', color: 'var(--ink)' }}>
                      {cur.business}
                    </div>
                    <div style={{ fontSize: 12, color: 'var(--ink-3)', marginTop: 2, display: 'inline-flex', alignItems: 'center', gap: 10 }}>
                      {cur.country && <Flag c={cur.country} />} <span>{cur.suburb || '—'} · {cur.niche || '—'}</span>
                      {cur.website && <>
                        <span style={{ opacity: 0.5 }}>·</span>
                        <a href={cur.website} target="_blank" rel="noreferrer" style={{ color: 'var(--ink-2)', textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                          {String(cur.website).replace(/^https?:\/\/(www\.)?/, '').split('/')[0]} <Ic.ext />
                        </a>
                      </>}
                    </div>
                  </div>
                </div>
                <div className="row gap-2" style={{ alignItems: 'center' }}>
                  <span style={{ fontSize: 11, color: 'var(--ink-3)' }}>Draft #{cur.draft && cur.draft.id} · {cur.draft && cur.draft.status}</span>
                  <button className="btn btn-sm" onClick={() => window.__nav('lead-detail')}><Ic.ext /> Open lead</button>
                </div>
              </div>

              {/* Compliance strip — STRICT zone: every chip is driven by
                  the REAL cur.checks gate. pass/warn/fail + the
                  not-verified hatch + the "YOU CONFIRM" review treatment
                  are all live; nothing here is sample. */}
              <div className="row gap-2" style={{ flexWrap: 'wrap' }}>
                {(cur.checks || []).map((c, i) => <ApprovalCheck key={i} c={c} />)}
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: 0, flexShrink: 0 }}>
              {/* Exact draft (live) */}
              <div style={{ padding: '22px 26px', borderRight: '1px solid var(--border-soft)' }}>
                <div className="row between" style={{ marginBottom: 14 }}>
                  <h3 style={{ margin: 0, fontFamily: 'var(--font-display)', fontSize: 14, fontWeight: 600 }}>Exact draft</h3>
                  <span style={{ fontSize: 10, fontFamily: 'var(--font-mono)', color: 'var(--ink-4)' }}>draft id {cur.draft && cur.draft.id}</span>
                </div>

                <div className="col gap-2" style={{ marginBottom: 14 }}>
                  <FieldRow label="From">{pilot.sender_name || 'James'} (JoNex)</FieldRow>
                  <FieldRow label="To">
                    {cur.email
                      ? <>{cur.email}{' '}<span className="tag" style={{ marginLeft: 6, background: 'oklch(93% 0.045 158)', color: 'oklch(38% 0.1 155)', borderColor: 'oklch(86% 0.07 158)' }}>published · website</span>{' '}<ComingSoon inline /></>
                      : <span style={{ color: 'oklch(58% 0.22 25)' }}>no address on lead</span>}
                  </FieldRow>
                  {cur.phone && <FieldRow label="Phone">{cur.phone}</FieldRow>}
                  <FieldRow label="Subject"><b style={{ color: 'var(--ink)', fontWeight: 600 }}>{cur.draft && cur.draft.subject}</b></FieldRow>
                </div>

                <div style={{
                  background: 'oklch(99% 0.003 250)',
                  border: '1px solid var(--border-soft)',
                  borderRadius: 14,
                  padding: '18px 20px',
                  fontSize: 13.5,
                  lineHeight: 1.65,
                  color: 'var(--ink)',
                  fontFamily: 'var(--font-body)',
                  whiteSpace: 'pre-wrap',
                }}>
                  {cur.draft && cur.draft.body}
                  <div style={{ borderTop: '1px dashed var(--border)', marginTop: 14, paddingTop: 12, fontSize: 11.5, color: 'var(--ink-4)', lineHeight: 1.5 }}>
                    Opt-out footer is appended by the send worker, not stored on the draft — it is not shown here and cannot be confirmed from this viewer.
                  </div>
                </div>

                <div className="row gap-2" style={{ marginTop: 14, alignItems: 'center' }}>
                  <span style={{ fontSize: 11.5, color: 'var(--ink-3)' }}>Hook:</span>
                  <span className="tag" style={{ background: 'oklch(94% 0.045 78)', color: 'oklch(42% 0.1 65)', borderColor: 'oklch(88% 0.07 75)' }}>{cur.hook || 'none on lead'}</span>
                  <span style={{ marginLeft: 'auto', fontSize: 11, color: 'var(--ink-4)', display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                    generator v2.4 · prompt v11 <ComingSoon />
                  </span>
                </div>
              </div>

              {/* Evidence & context — real data bound from cur wherever a
                  slot exists (remark, website, email, compliance gates,
                  discovered/draft timestamps). Mocks that have no backend
                  stay VISIBLE with a "coming soon" marker + tooltip. */}
              <div style={{ padding: '22px 26px' }}>
                <h3 style={{ margin: '0 0 14px', fontFamily: 'var(--font-display)', fontSize: 14, fontWeight: 600 }}>Evidence &amp; context</h3>

                <Section label="Web-quality remark (live)">
                  <p style={{ margin: 0, fontSize: 13, color: 'var(--ink-2)', lineHeight: 1.55 }}>
                    {cur.remark ? cur.remark : <span style={{ color: 'var(--ink-4)' }}>No web remark recorded for this lead.</span>}
                  </p>
                  <div className="row gap-2" style={{ marginTop: 8, alignItems: 'center' }}>
                    <span className="tag">SSL ✓</span>
                    <span className="tag">Mobile ✓</span>
                    <span className="tag" style={{ background: 'oklch(94% 0.045 78)', color: 'oklch(42% 0.1 65)', borderColor: 'oklch(88% 0.07 75)' }}>booking score 62/100</span>
                    <ComingSoon />
                  </div>
                </Section>

                <Section label="Source evidence">
                  <div className="col gap-2">
                    {cur.website
                      ? <EvLine kind="website" url={String(cur.website).replace(/^https?:\/\/(www\.)?/, '')} found="lead source" />
                      : <EvLine kind="website" url="no website on lead" found="—" />}
                    {cur.email
                      ? <EvLine kind="email" url={cur.email} found="published address" />
                      : <EvLine kind="email" url="no address on lead" found="—" />}
                    <EvLine kind="page" url={(cur.website ? String(cur.website).replace(/^https?:\/\/(www\.)?/, '').split('/')[0] : 'example.com') + '/about'} found="founded 2012" cs />
                    <EvLine kind="snapshot" url="screenshot · 14 May 2026" found="contact page archived" cs />
                  </div>
                </Section>

                <Section label={`Compliance · ${cur.country || 'AU'}`}>
                  {(() => {
                    const ck = cur.checks || [];
                    const find = lbl => ck.find(c => c.label === lbl);
                    const regulated = find('Not a regulated vertical');
                    const suppressed = find('Not suppressed');
                    const blocked = (hardBlock && hardBlock.length > 0);
                    const allow = !blocked
                      && (!regulated || regulated.state === 'pass')
                      && (!suppressed || suppressed.state === 'pass');
                    return (
                      <div className="col gap-2" style={{ fontSize: 12.5, color: 'var(--ink-2)', lineHeight: 1.55 }}>
                        {allow
                          ? <span><b style={{ color: 'oklch(38% 0.1 155)' }}>Allow</b> · published address basis</span>
                          : <span><b style={{ color: 'oklch(45% 0.21 25)' }}>Block</b> · {blocked ? hardBlock.join(' · ') : 'failed compliance gate'}</span>}
                        <span style={{ color: 'var(--ink-3)' }}>
                          {regulated ? `Vertical: ${regulated.detail || (regulated.state === 'pass' ? 'not regulated' : 'regulated — blocked')}. ` : ''}
                          {suppressed ? `Suppression: ${suppressed.detail || (suppressed.state === 'pass' ? 'not on list' : 'on suppression list')}. ` : ''}
                        </span>
                        <span style={{ color: 'var(--ink-4)', display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                          Audit ID <span className="mono">cmp_8f2a91</span> <ComingSoon inline />
                        </span>
                      </div>
                    );
                  })()}
                </Section>

                <Section label="Recent timeline" last>
                  {(() => {
                    const draftTs = fmtTs(cur.draft && cur.draft.created_at);
                    const leadTs = fmtTs(cur.created_at);
                    return (
                      <div className="col" style={{ marginLeft: -2 }}>
                        {draftTs
                          ? <TL t={draftTs} v="Draft generated" real />
                          : <TL t="—" v="Draft generated" cs />}
                        <TL t="—" v="Web assessment recorded" cs />
                        <TL t="—" v="Compliance allow · published basis" cs />
                        <TL t="—" v="Qualified by operator" cs />
                        {leadTs
                          ? <TL t={leadTs} v="Discovered · lead source" real last />
                          : <TL t="—" v="Discovered · lead source" cs last />}
                      </div>
                    );
                  })()}
                </Section>
              </div>
            </div>

            {/* Action bar — read-only viewer: actions are disabled here on
                purpose. A real approve/send only ever happens through the
                deliberate /draftthefuckout step. */}
            <div style={{ borderTop: '1px solid var(--border-soft)', background: 'linear-gradient(180deg, oklch(98% 0.005 250), oklch(96% 0.006 250))', flexShrink: 0 }}>
              {hardBlock.length > 0 && (
                <div style={{ padding: '12px 26px', background: 'oklch(96% 0.06 25)', borderBottom: '1px solid oklch(85% 0.13 25)', fontSize: 12, color: 'oklch(42% 0.18 25)', display: 'flex', alignItems: 'center', gap: 8 }}>
                  <span style={{ width: 14, height: 14 }}><Ic.warn /></span>
                  <b>Approve blocked</b> — system cannot send this: {hardBlock.join(' · ')}. Fix upstream; not approvable here.
                </div>
              )}
              <div style={{ padding: '14px 26px', display: 'flex', alignItems: 'center', gap: 14, borderBottom: '1px solid var(--border-soft)' }}>
                <label style={{ display: 'inline-flex', alignItems: 'center', gap: 9, fontSize: 12.5, color: 'var(--ink-2)', cursor: hardBlock.length ? 'not-allowed' : 'pointer', opacity: hardBlock.length ? .5 : 1 }}>
                  <input type="checkbox" checked={reviewed} disabled={hardBlock.length > 0}
                    onChange={e => setReviewed(e.target.checked)}
                    style={{ width: 16, height: 16, accentColor: 'oklch(48% 0.13 158)' }} />
                  I reviewed this: the email is publicly published, and the pitch is relevant to this business.
                </label>
              </div>
              <div style={{ padding: '18px 26px', display: 'flex', alignItems: 'center', gap: 10 }}>
                <span style={{ fontSize: 11.5, color: 'var(--ink-3)', marginRight: 'auto', display: 'inline-flex', alignItems: 'center', gap: 8 }}>
                  <span style={{ width: 14, height: 14, color: 'oklch(48% 0.13 158)' }}><Ic.shield /></span>
                  Approve <b style={{ color: 'var(--ink-2)' }}>creates a Gmail draft</b> for this lead — <b style={{ color: 'var(--ink-2)' }}>nothing auto-sends</b>. You review and send it manually from Gmail.
                </span>
                <button className="btn" disabled={busy}
                  onClick={async () => { setBusy(true); await window.act({ action: 'skip', lead_id: cur.id }, `Skip ${cur.business}? (reversible)`); setBusy(false); }}>
                  <Ic.skip /> Skip
                </button>
                <button className="btn" disabled={busy}
                  onClick={async () => { setBusy(true); await window.act({ action: 'hold', lead_id: cur.id }, `Hold ${cur.business}? (reversible — parks the lead, never sends)`); setBusy(false); }}>
                  <Ic.hold /> Hold
                </button>
                <button className="btn btn-primary btn-lg"
                  disabled={busy || hardBlock.length > 0 || !reviewed}
                  title={hardBlock.length ? 'Blocked — see banner above' : !reviewed ? 'Tick the review box first' : 'Approve & create a Gmail draft (you send it manually; nothing auto-sends)'}
                  style={{ paddingLeft: 22, paddingRight: 22, opacity: (busy || hardBlock.length || !reviewed) ? .45 : 1, cursor: (hardBlock.length || !reviewed) ? 'not-allowed' : 'pointer' }}
                  onClick={async () => {
                    setBusy(true);
                    const r = await window.act(
                      { action: 'approve', draft_id: cur.draft.id, reviewed: true },
                      `Approve "${cur.draft.subject}" for ${cur.business}?\n\nThis creates a Gmail draft for this lead. NOTHING is sent — you review and send it manually from Gmail. Logged.`);
                    setBusy(false);
                    if (r && r.ok) setSel(s => Math.max(0, Math.min(s, queue.length - 2)));
                  }}>
                  <Ic.check /> Approve &amp; queue to Gmail
                </button>
              </div>
            </div>
          </div>
          )}
        </div>
      )}
    </ScreenShell>
  );
}

// ── pieces ────────────────────────────────────────────────────

// muted "coming soon" pill — marks a mock value/section that the
// pipeline does NOT capture yet. The mock STAYS visible (per design);
// this is just an honest label + hover tooltip, not a greyed-out box.
function ComingSoon({ inline }) {
  return (
    <span title="coming soon — not captured by the pipeline yet" style={{
      display: 'inline-flex', alignItems: 'center', gap: 4,
      padding: inline ? '1px 6px' : '2px 7px',
      borderRadius: 100,
      background: 'oklch(95% 0.006 250)',
      border: '1px dashed oklch(82% 0.012 250)',
      color: 'var(--ink-4)',
      fontSize: 9.5, fontWeight: 600, letterSpacing: '0.04em',
      textTransform: 'uppercase', whiteSpace: 'nowrap',
      verticalAlign: 'middle', cursor: 'help',
    }}>
      coming soon
    </span>
  );
}

// format an ISO-ish timestamp to a short "DD Mon · HH:MM"; falls back
// to the raw value if it isn't parseable.
function fmtTs(v) {
  if (!v) return null;
  const d = new Date(v);
  if (isNaN(d.getTime())) return String(v);
  const mon = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][d.getMonth()];
  const pad = n => String(n).padStart(2, '0');
  return `${pad(d.getDate())} ${mon} · ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

function ApprovalCheck({ c }) {
  // Full label + detail are shown inline (detailed design), the verbose
  // copy also stays in the native tooltip. State is the REAL gate.
  if (c.state === 'unverified') {
    return (
      <span className="cmp-unver" title={(c.label ? c.label + ' · NOT VERIFIED — ' : '') + (c.detail || 'Not verifiable from current pipeline data')}
        style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 11.5, padding: '5px 10px 5px 8px' }}>
        <span className="d">?</span>
        {c.label}
        {c.detail && <span style={{ opacity: 0.7, fontWeight: 400 }}>· {c.detail}</span>}
      </span>
    );
  }
  if (c.state === 'review') {
    return (
      <span title={(c.label ? c.label + ' · YOU CONFIRM — ' : '') + (c.detail || 'Human check — confirm via the review box below')}
        style={{ display: 'inline-flex', alignItems: 'center', gap: 7,
          padding: '5px 10px 5px 8px', borderRadius: 100, fontSize: 11.5, fontWeight: 600,
          background: 'oklch(96% 0.04 78)', color: 'oklch(42% 0.13 65)',
          border: '1px solid oklch(85% 0.09 70)' }}>
        <span style={{ width: 14, height: 14, borderRadius: '50%', background: 'oklch(58% 0.13 70)', display: 'grid', placeItems: 'center', color: '#fff' }}>
          <span style={{ width: 8, height: 8 }}><Ic.warn /></span>
        </span>
        {c.label} · confirm
        {c.detail && <span style={{ opacity: 0.7, fontWeight: 400 }}>· {c.detail}</span>}
      </span>
    );
  }
  const tone = c.state === 'pass' ? 'pass' : c.state === 'warn' ? 'warn' : 'fail';
  const styles = {
    pass: { bg: 'oklch(94% 0.05 158)', edge: 'oklch(86% 0.07 158)', ink: 'oklch(38% 0.1 155)', dot: 'oklch(48% 0.13 158)' },
    warn: { bg: 'oklch(96% 0.04 78)', edge: 'oklch(88% 0.07 75)', ink: 'oklch(42% 0.1 65)', dot: 'oklch(58% 0.13 70)' },
    fail: { bg: 'oklch(94% 0.07 25)', edge: 'oklch(85% 0.13 25)', ink: 'oklch(45% 0.21 25)', dot: 'oklch(58% 0.22 25)' },
  }[tone];
  return (
    <span title={(c.label ? c.label + (c.detail ? ' — ' : '') : '') + (c.detail || '')} style={{
      display: 'inline-flex', alignItems: 'center', gap: 7,
      padding: '5px 10px 5px 8px', borderRadius: 100,
      background: styles.bg, border: '1px solid ' + styles.edge,
      fontSize: 11.5, color: styles.ink, fontWeight: 500,
    }}>
      <span style={{ width: 14, height: 14, borderRadius: '50%', background: styles.dot, display: 'grid', placeItems: 'center', color: 'white' }}>
        <span style={{ width: 8, height: 8 }}>{tone === 'pass' ? <Ic.check /> : tone === 'warn' ? <Ic.warn /> : <Ic.x />}</span>
      </span>
      {c.label}
      {c.detail && <span style={{ opacity: 0.7, fontWeight: 400 }}>· {c.detail}</span>}
    </span>
  );
}

function FieldRow({ label, children }) {
  return (
    <div className="row" style={{ gap: 12, fontSize: 13, alignItems: 'flex-start' }}>
      <span style={{ width: 60, color: 'var(--ink-3)', fontSize: 11.5, paddingTop: 2 }}>{label}</span>
      <span style={{ color: 'var(--ink-2)', flex: 1, wordBreak: 'break-word' }}>{children}</span>
    </div>
  );
}

function Section({ label, children, last, comingSoon }) {
  return (
    <div style={{ paddingBottom: last ? 0 : 16, marginBottom: last ? 0 : 14, borderBottom: last ? 'none' : '1px solid var(--border-soft)' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
        <div style={{ fontSize: 10.5, color: 'var(--ink-4)', textTransform: 'uppercase', letterSpacing: '0.1em', fontWeight: 600 }}>{label}</div>
        {comingSoon && <ComingSoon />}
      </div>
      {children}
    </div>
  );
}

function EvLine({ kind, url, found, cs }) {
  return (
    <div className="row" style={{ gap: 10, fontSize: 12, color: 'var(--ink-2)' }}>
      <span className="tag" style={{ minWidth: 70, justifyContent: 'center' }}>{kind}</span>
      <span style={{ color: 'var(--ink)', flex: 1, wordBreak: 'break-word' }}>{url}</span>
      <span style={{ color: 'var(--ink-3)', fontFamily: 'var(--font-mono)', fontSize: 11 }}>{found}</span>
      {cs && <ComingSoon inline />}
    </div>
  );
}

function TL({ t, v, last, cs, real }) {
  return (
    <div className="row" style={{ gap: 12, alignItems: 'flex-start', position: 'relative', paddingLeft: 14, paddingBottom: last ? 0 : 8 }}>
      <span style={{ position: 'absolute', left: 3, top: 4, width: 6, height: 6, borderRadius: '50%', background: real ? 'oklch(48% 0.13 158)' : 'oklch(58% 0.13 245)' }} />
      {!last && <span style={{ position: 'absolute', left: 5.5, top: 12, bottom: 0, width: 1, background: 'var(--border-soft)' }} />}
      <span className="mono" style={{ color: 'var(--ink-4)', width: 78, fontSize: 10.5 }}>{t}</span>
      <span style={{ fontSize: 12, color: 'var(--ink-2)', display: 'inline-flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
        {v}{cs && <ComingSoon inline />}
      </span>
    </div>
  );
}

window.ScreenApproval = ScreenApproval;
