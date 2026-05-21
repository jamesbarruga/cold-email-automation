/* global React, ScreenShell, PageHead, Status, Flag, Ic */

function ScreenLeadDetail() {
  const D = window.DATA || {};
  // pick the most informative lead to show: first queued (has draft), else
  // first lead that has any draft, else first lead.
  const leads = D.leads || [];
  const lead = (D.queue && D.queue[0])
    || leads.find(l => l.draft) || leads[0] || {};
  const draft = lead.draft;
  const domain = lead.website ? String(lead.website).replace(/^https?:\/\/(www\.)?/, '').split('/')[0] : null;

  return (
    <ScreenShell active="leads">
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12, color: 'var(--ink-3)', marginBottom: 14 }}>
        <span style={{ color: 'var(--ink-3)', cursor: 'pointer' }} onClick={() => window.__nav('leads')}>Leads</span>
        <span style={{ color: 'var(--ink-4)' }}>/</span>
        <span style={{ color: 'var(--ink)' }}>{lead.business || '—'}</span>
      </div>

      <div className="card" style={{ padding: '20px 24px', marginBottom: 16 }}>
        <div className="row between" style={{ alignItems: 'flex-start' }}>
          <div className="row gap-4" style={{ alignItems: 'center' }}>
            <div style={{ width: 56, height: 56, borderRadius: 16, background: 'linear-gradient(135deg, oklch(88% 0.06 60), oklch(82% 0.08 40))', display: 'grid', placeItems: 'center', color: 'oklch(35% 0.1 50)', fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: 21 }}>
              {(lead.business || '?').slice(0, 2).toUpperCase()}
            </div>
            <div className="col">
              <div style={{ fontFamily: 'var(--font-display)', fontSize: 26, fontWeight: 600, letterSpacing: '-0.02em', color: 'var(--ink)' }}>
                {lead.business || '—'}
              </div>
              <div style={{ display: 'flex', gap: 14, marginTop: 6, fontSize: 13, color: 'var(--ink-3)', alignItems: 'center', flexWrap: 'wrap' }}>
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>{lead.country && <Flag c={lead.country} />} {lead.suburb || '—'}</span>
                <span style={{ opacity: 0.5 }}>·</span>
                <span>{lead.niche || '—'}</span>
                {domain && <><span style={{ opacity: 0.5 }}>·</span>
                  <a href={lead.website} target="_blank" rel="noreferrer" style={{ color: 'var(--ink-2)', textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: 5 }}>{domain} <Ic.ext /></a></>}
                <span style={{ opacity: 0.5 }}>·</span>
                <span className="mono" style={{ fontSize: 11 }}>lead #{lead.id}</span>
              </div>
            </div>
          </div>
          <div className="row gap-2" style={{ alignItems: 'center' }}>
            <Status kind={lead.chip || 'grey'} />
            <button className="btn btn-sm"
              onClick={() => window.act({ action: 'hold', lead_id: lead.id }, `Hold ${lead.business}? (reversible — parks the lead, never sends)`)}>
              <Ic.hold /> Hold
            </button>
            <button className="btn btn-sm"
              onClick={() => window.act({ action: 'skip', lead_id: lead.id }, `Cancel ${lead.business}? (reversible — marks it skipped)`)}>
              <Ic.x /> Cancel
            </button>
            {lead.draft && lead.draft.status === 'pending_approval' && (
              <button className="btn btn-sm btn-primary" onClick={() => window.__nav('approval')}>
                <Ic.approve /> Open in queue
              </button>
            )}
          </div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.05fr', gap: 16 }}>
        {/* LEFT */}
        <div className="col gap-4">
          {/* Business facts — live */}
          <div className="card-solid">
            <div className="card-head"><h3>Business facts</h3><span style={{ fontSize: 11, color: 'var(--ink-3)' }}>live</span></div>
            <div style={{ padding: '0 22px 18px' }}>
              <DefRow label="Website">{lead.website ? <a href={lead.website} target="_blank" rel="noreferrer" style={{ color: 'var(--ink)', textDecoration: 'none' }}>{domain}</a> : <span style={{ color: 'var(--ink-4)' }}>none</span>}</DefRow>
              <DefRow label="Phone">{lead.phone || <span style={{ color: 'var(--ink-4)' }}>not on record</span>}</DefRow>
              <DefRow label="Primary email">{lead.email ? <>{lead.email}</> : <span style={{ color: 'oklch(58% 0.22 25)' }}>no address on lead</span>}</DefRow>
              <DefRow label="Country">{lead.country ? <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}><Flag c={lead.country} /> {lead.country === 'AU' ? 'Australia' : 'New Zealand'}</span> : <span style={{ color: 'var(--ink-4)' }}>unmapped from suburb</span>}</DefRow>
              <DefRow label="Suburb">{lead.suburb || '—'}</DefRow>
              <DefRow label="Trade">{lead.niche || '—'}</DefRow>
              <DefRow label="Status">{lead.status} {lead.reason ? `· ${lead.reason}` : ''}</DefRow>
              <DefRow label="Created" last><span className="mono" style={{ fontSize: 12 }}>{lead.created_at || '—'}</span></DefRow>
            </div>
          </div>

          {/* Web quality — only the remark is real; score+checks are not */}
          <div className="card-solid">
            <div className="card-head"><h3>Web-quality remark</h3><span style={{ fontSize: 11, color: 'var(--ink-3)' }}>live</span></div>
            <div style={{ padding: '0 22px 18px' }}>
              <p style={{ margin: 0, fontSize: 13, color: 'var(--ink-2)', lineHeight: 1.55 }}>
                {lead.remark ? lead.remark : <span style={{ color: 'var(--ink-4)' }}>No web remark recorded for this lead.</span>}
              </p>
              <window.Mock pill="no backend" reason="The pipeline stores a free-text remark only — there is no numeric web-quality score or per-criterion checks.">
                <div className="row gap-2" style={{ flexWrap: 'wrap', marginTop: 12 }}>
                  <LDCheck pass label="SSL" />
                  <LDCheck pass label="Mobile-friendly" />
                  <LDCheck pass label="Clear CTA" />
                  <LDCheck warn label="No same-day booking" />
                </div>
              </window.Mock>
            </div>
          </div>

          {/* Compliance — published address is real-ish; rest not stored */}
          <div className="card-solid">
            <div className="card-head"><h3>Compliance</h3></div>
            <div style={{ padding: '0 22px 18px' }}>
              <div className="col gap-2">
                <ComplianceLine label="Published email present" pass={!!(lead.email && String(lead.email).trim())}
                  detail={lead.email ? lead.email : 'no address on lead'} />
              </div>
              <window.Mock pill="no backend" reason="Legal-basis / anti-unsolicited / relevance are not evaluated or stored by the pipeline. Shown here only as the design intends them to look — not a verdict.">
                <div className="col gap-2" style={{ marginTop: 10 }}>
                  <ComplianceLine label="Published-address legal basis" pass />
                  <ComplianceLine label="Relevance check" pass />
                  <ComplianceLine label="Anti-unsolicited statement" pass detail="not scanned by pipeline" />
                </div>
              </window.Mock>
            </div>
          </div>

          {/* Source evidence + audit — not captured */}
          <window.Mock pill="no backend" reason="No evidence-artifact store and no append-only event log exist in the pipeline yet.">
            <div className="card-solid">
              <div className="card-head"><h3>Source evidence</h3><span style={{ fontSize: 11, color: 'var(--ink-3)' }}>placeholder</span></div>
              <div style={{ padding: '0 22px 18px' }}>
                <div className="col gap-2">
                  <SrcLine kind="website" url="contact page" content="email · phone" date="—" />
                  <SrcLine kind="page" url="about page" content="founded year" date="—" />
                </div>
              </div>
            </div>
          </window.Mock>

          <window.Mock pill="no backend" reason="No per-lead event log in the pipeline yet.">
            <div className="card-solid">
              <div className="card-head"><h3>Audit log</h3><span style={{ fontSize: 11, color: 'var(--ink-3)' }}>placeholder</span></div>
              <div style={{ padding: '8px 22px 18px' }}>
                <Audit t="08:34" actor="System" action="draft.generated" detail="—" />
                <Audit t="07:55" actor="System" action="lead.discovered" detail="—" last />
              </div>
            </div>
          </window.Mock>
        </div>

        {/* RIGHT */}
        <div className="col gap-4">
          {/* Email preview — live draft if any */}
          <div className="card">
            <div className="card-head">
              <div>
                <h3>Email preview · current draft</h3>
                <div style={{ fontSize: 12, color: 'var(--ink-3)', marginTop: 2 }}>{draft ? `draft #${draft.id} · ${draft.status}` : 'no draft for this lead'}</div>
              </div>
            </div>
            {draft ? (
              <>
                <div style={{ padding: '0 22px 8px' }}>
                  <DefRow label="To">{lead.email || <span style={{ color: 'oklch(58% 0.22 25)' }}>no address</span>}</DefRow>
                  <DefRow label="Subject" last><b style={{ color: 'var(--ink)' }}>{draft.subject}</b></DefRow>
                </div>
                <div style={{ padding: '0 22px 18px' }}>
                  <div style={{
                    background: 'oklch(99% 0.003 250)', border: '1px solid var(--border-soft)',
                    borderRadius: 14, padding: '16px 18px', fontSize: 13, lineHeight: 1.65,
                    color: 'var(--ink)', whiteSpace: 'pre-wrap',
                  }}>
                    {draft.body}
                    <div style={{ borderTop: '1px dashed var(--border)', paddingTop: 10, marginTop: 12, fontSize: 11.5, color: 'var(--ink-4)', lineHeight: 1.5 }}>
                      Opt-out footer is appended at send by the worker — not part of the stored draft.
                    </div>
                  </div>
                </div>
              </>
            ) : (
              <div style={{ padding: '24px 22px', fontSize: 13, color: 'var(--ink-3)' }}>This lead has no draft yet.</div>
            )}
          </div>

          {/* Personalization hook — text live, the stats are not */}
          <div className="card-solid">
            <div className="card-head"><h3>Personalization hook</h3></div>
            <div style={{ padding: '0 22px 18px', fontSize: 12.5, color: 'var(--ink-2)', lineHeight: 1.6 }}>
              {lead.hook ? lead.hook : <span style={{ color: 'var(--ink-4)' }}>No hook recorded on this lead.</span>}
              <window.Mock pill="no backend" reason="Segment matching and prior-reply stats are not computed or stored by the pipeline.">
                <div className="row gap-2" style={{ marginTop: 10 }}>
                  <span className="tag">segment · trades</span>
                  <span className="tag">match · n prior</span>
                  <span className="tag">k positive replies</span>
                </div>
              </window.Mock>
            </div>
          </div>

          {/* Draft revisions — not stored (single draft row only) */}
          <window.Mock pill="no backend" reason="The drafts table stores one row per draft — no revision history or content hash.">
            <div className="card-solid">
              <div className="card-head"><h3>Draft revisions</h3><span style={{ fontSize: 11, color: 'var(--ink-3)' }}>placeholder</span></div>
              <div style={{ padding: '0 8px 14px' }}>
                <Revision n={2} active sha="——" time="—" note="placeholder — no revision history stored" />
                <Revision n={1} sha="——" time="—" note="placeholder" />
              </div>
            </div>
          </window.Mock>

          <div style={{
            padding: '14px 18px', borderRadius: 14,
            background: 'oklch(94% 0.025 245)', border: '1px solid oklch(88% 0.04 245)',
            display: 'flex', alignItems: 'flex-start', gap: 12,
          }}>
            <span style={{ width: 18, height: 18, color: 'oklch(38% 0.13 245)', marginTop: 1, flexShrink: 0 }}><Ic.shield /></span>
            <div style={{ fontSize: 12.5, color: 'oklch(35% 0.1 245)', lineHeight: 1.55 }}>
              This is a <b>read-only viewer</b>. Approving / sending only ever happens through the deliberate <b>/draftthefuckout</b> step — never from this app.
            </div>
          </div>
        </div>
      </div>
    </ScreenShell>
  );
}

// ── pieces ────────────────────────────────────────────────────

function DefRow({ label, children, last }) {
  return (
    <div className="row" style={{ padding: '8px 0', borderBottom: last ? 'none' : '1px solid var(--border-soft)', fontSize: 13, alignItems: 'baseline', gap: 12 }}>
      <span style={{ width: 110, fontSize: 11.5, color: 'var(--ink-3)', flexShrink: 0 }}>{label}</span>
      <span style={{ color: 'var(--ink-2)', flex: 1, wordBreak: 'break-word' }}>{children}</span>
    </div>
  );
}

function LDCheck({ pass, warn, label }) {
  const styles = pass
    ? { bg: 'oklch(94% 0.05 158)', edge: 'oklch(86% 0.07 158)', ink: 'oklch(38% 0.1 155)', dot: 'oklch(48% 0.13 158)' }
    : { bg: 'oklch(96% 0.04 78)', edge: 'oklch(88% 0.07 75)', ink: 'oklch(42% 0.1 65)', dot: 'oklch(58% 0.13 70)' };
  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, padding: '4px 10px 4px 8px', borderRadius: 100, background: styles.bg, border: '1px solid ' + styles.edge, fontSize: 11.5, color: styles.ink, fontWeight: 500 }}>
      <span style={{ width: 12, height: 12, borderRadius: '50%', background: styles.dot }} />
      {label}
    </span>
  );
}

function ComplianceLine({ label, pass, detail }) {
  return (
    <div className="row" style={{ gap: 10, fontSize: 12.5, alignItems: 'flex-start' }}>
      <span style={{ width: 16, height: 16, color: pass ? 'oklch(48% 0.13 158)' : 'oklch(58% 0.22 25)', marginTop: 1, flexShrink: 0 }}>
        {pass ? <Ic.check /> : <Ic.x />}
      </span>
      <div className="col">
        <span style={{ color: 'var(--ink-2)' }}>{label}</span>
        {detail && <span style={{ color: 'var(--ink-3)', fontSize: 11.5, marginTop: 2 }}>{detail}</span>}
      </div>
    </div>
  );
}

function SrcLine({ kind, url, content, date }) {
  return (
    <div className="row" style={{ gap: 10, fontSize: 12.5, padding: '8px 10px', borderRadius: 8, background: 'oklch(97% 0.005 250)', border: '1px solid var(--border-soft)' }}>
      <span className="tag" style={{ minWidth: 78, justifyContent: 'center' }}>{kind}</span>
      <div className="col" style={{ flex: 1, minWidth: 0 }}>
        <span style={{ color: 'var(--ink)' }}>{url}</span>
        <span style={{ color: 'var(--ink-3)', fontSize: 11.5 }}>{content}</span>
      </div>
      <span className="mono" style={{ color: 'var(--ink-4)', fontSize: 10.5 }}>{date}</span>
    </div>
  );
}

function Audit({ t, actor, action, detail, last }) {
  return (
    <div className="row" style={{ gap: 12, padding: '8px 0', borderBottom: last ? 'none' : '1px solid var(--border-soft)', alignItems: 'center' }}>
      <span className="mono" style={{ width: 38, color: 'var(--ink-4)', fontSize: 10.5 }}>{t}</span>
      <span className="mono" style={{ minWidth: 110, color: 'oklch(38% 0.13 245)', fontSize: 11 }}>{action}</span>
      <span style={{ fontSize: 12, color: 'var(--ink-2)', flex: 1 }}>{detail}</span>
      <span style={{ fontSize: 11.5, color: 'var(--ink-3)' }}>{actor}</span>
    </div>
  );
}

function Revision({ n, active, sha, time, note }) {
  return (
    <div style={{ padding: '12px 14px', borderRadius: 10, background: active ? 'oklch(96% 0.025 245)' : 'transparent', border: '1px solid ' + (active ? 'oklch(88% 0.04 245)' : 'transparent'), margin: '4px 8px' }}>
      <div className="row between">
        <span style={{ fontSize: 12.5, fontWeight: 600, color: 'var(--ink)', display: 'inline-flex', alignItems: 'center', gap: 8 }}>
          Revision {n}
          {active && <span className="tag" style={{ background: 'oklch(94% 0.04 245)', color: 'oklch(38% 0.13 245)', borderColor: 'oklch(88% 0.06 245)' }}>current</span>}
        </span>
        <span className="mono" style={{ fontSize: 10.5, color: 'var(--ink-4)' }}>{sha}</span>
      </div>
      <div style={{ fontSize: 11.5, color: 'var(--ink-3)', marginTop: 4 }}>{time}</div>
      <div style={{ fontSize: 12, color: 'var(--ink-2)', marginTop: 6 }}>{note}</div>
    </div>
  );
}

window.ScreenLeadDetail = ScreenLeadDetail;
