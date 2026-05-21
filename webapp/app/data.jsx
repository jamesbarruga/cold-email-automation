/* global React */
// ──────────────────────────────────────────────────────────────
//  data.jsx — live-data plumbing + the ONE "not-wired" treatment.
//
//  Honesty rule (the whole point): a panel is either fed by real
//  data from outreach.db, or it is visibly marked a placeholder.
//  Nothing fake is ever shown as if it were real — especially not
//  on the Approval screen, where a wrong "looks fine" can cause a
//  real send.
// ──────────────────────────────────────────────────────────────

// WIRED registry — single source of truth for what is live vs mock.
// Flip a value to true the day its data exists; the screen lights up
// with zero other code changes.
window.WIRED = {
  // live now
  status_counts: true, funnel: true, daily_cap: true, country_city: true,
  leads_table: true, lead_facts: true, approval_queue: true,
  approval_exact_draft: true, approval_compliance: true, // partial: see checks
  replies_inbox: true, outstanding: true, weak_web: true, settings_pilot: true,
  // NOT backed by the pipeline yet -> shown shaded + tooltip
  sparklines: false, kpi_deltas: false, activity_stream: false,
  per_lead_timeline: false, audit_log: false, source_evidence: false,
  web_quality_score: false, draft_revisions: false, hook_stats: false,
  reply_classification: false, settings_gmail_oauth: false,
};

const MOCK_NOTE_CSS = [
  '.mock-wrap{position:relative;border-radius:12px}',
  '.mock-wrap>*:not(.mock-pill){filter:grayscale(.82);opacity:.5;',
  '  pointer-events:none!important;user-select:none}',
  '.mock-wrap{cursor:not-allowed}',
  '.mock-pill{position:absolute;top:8px;right:8px;z-index:3;',
  '  font:600 9.5px/1 var(--font-mono,monospace);letter-spacing:.08em;',
  '  text-transform:uppercase;padding:4px 7px;border-radius:6px;',
  '  background:oklch(92% 0.008 250);color:oklch(45% 0.02 250);',
  '  border:1px solid oklch(85% 0.012 250);cursor:help}',
  '.mock-inline{filter:grayscale(.82);opacity:.55;cursor:help;',
  '  text-decoration:underline dotted 1px}',
  // unverified compliance pill — deliberately NOT a faint shade. Must
  // read as "not checked", never glance as a green pass.
  '.cmp-unver{display:inline-flex;align-items:center;gap:7px;',
  '  padding:5px 10px 5px 8px;border-radius:100px;font-size:11.5px;',
  '  font-weight:600;background:repeating-linear-gradient(135deg,',
  '  oklch(95% 0.006 250) 0 6px,oklch(92% 0.01 250) 6px 12px);',
  '  color:oklch(40% 0.02 250);border:1px dashed oklch(72% 0.02 250)}',
  '.cmp-unver .d{width:14px;height:14px;border-radius:50%;',
  '  border:1.5px dashed oklch(55% 0.02 250);display:grid;',
  '  place-items:center;font-size:10px}',
  '.honesty-bar{display:flex;align-items:center;gap:10px;flex-wrap:wrap;',
  '  font-size:11.5px;color:var(--ink-3);background:oklch(98% 0.005 250);',
  '  border:1px solid var(--border-soft);border-radius:10px;',
  '  padding:8px 14px;margin-bottom:16px}',
  '.honesty-bar b{color:var(--ink-2)}',
  '.honesty-bar .dot{width:7px;height:7px;border-radius:50%;',
  '  background:oklch(60% 0.13 158);display:inline-block}',
].join('');
if (!document.getElementById('mock-note-css')) {
  const s = document.createElement('style');
  s.id = 'mock-note-css';
  s.textContent = MOCK_NOTE_CSS;
  document.head.appendChild(s);
}

// A panel the pipeline can't feed yet. Per James: keep the design's
// look (card + heading, normal styling — NOT greyed, NOT fake data),
// just render an honest EMPTY state in the same visual language.
function Mock({ reason, title, children, pill }) {
  return (
    <div className="card-solid" title={reason || 'No pipeline data for this panel yet.'}>
      <div className="card-head">
        <h3>{title || 'Not captured yet'}</h3>
        <span className="tag">no data yet</span>
      </div>
      <div style={{ padding: '26px 22px 30px', textAlign: 'center' }}>
        <div style={{ fontSize: 13, color: 'var(--ink-3)', lineHeight: 1.5 }}>
          Nothing here yet — the pipeline doesn’t record this.
        </div>
        <div style={{ fontSize: 11.5, color: 'var(--ink-4)', marginTop: 6 }}>
          The panel lights up automatically once that data exists.
        </div>
      </div>
    </div>
  );
}
// Inline placeholder for a single value inside an otherwise-live panel.
function MockInline({ children, reason }) {
  return <span className="mock-inline"
    title={reason || 'Placeholder value — not from live data.'}>{children}</span>;
}

// Honest status strip shown at the top of every screen's workspace.
function HonestyBar() {
  const D = window.DATA || {};
  const t = D.totals || {};
  return (
    <div className="honesty-bar">
      <span className="dot" />
      <span><b>Live</b> · read-only from outreach.db</span>
      <span style={{ opacity: .4 }}>·</span>
      <span>{t.leads ?? '—'} leads · {t.queue ?? '—'} in queue · {t.sent_today ?? 0}/{(D.pilot || {}).daily_cap ?? '—'} sent today</span>
      <span style={{ opacity: .4 }}>·</span>
      <span>shaded panels = no backend yet (hover for why)</span>
      <span style={{ marginLeft: 'auto', fontFamily: 'var(--font-mono)', opacity: .6 }}>
        snapshot {D.generated_at || '…'}
      </span>
    </div>
  );
}

// tiny accessor with a safe default
window.D = (path, dflt) => {
  let v = window.DATA;
  for (const k of path.split('.')) { v = v && v[k]; if (v == null) return dflt; }
  return v;
};

// Single gateway for every write. Confirms, posts, surfaces blocked/review
// reasons plainly, then refreshes the snapshot so the UI reflects the DB.
window.act = async function (payload, confirmMsg) {
  if (confirmMsg && !window.confirm(confirmMsg)) return { cancelled: true };
  let r;
  try {
    r = await fetch('/api/action', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  } catch (e) {
    alert('Action failed to reach the server:\n' + e); return { error: e };
  }
  const j = await r.json().catch(() => ({ error: 'bad response' }));
  if (j.error === 'review_required') {
    alert('Tick "I reviewed legal basis + relevance" before approving.');
  } else if (j.error === 'blocked') {
    alert('Approve BLOCKED — the system cannot send this:\n\n• '
      + (j.reasons || []).join('\n• ')
      + '\n\nThis protects you from a red-flag send.');
  } else if (j.error) {
    alert('Could not complete: ' + j.error);
  } else if (j.ok && j.note) {
    // soft confirmation for approve (queued, not sent)
    console.log('[cockpit]', j.note);
  }
  if (j.ok && window.__refresh) await window.__refresh();
  return j;
};

window.Mock = Mock;
window.MockInline = MockInline;
window.HonestyBar = HonestyBar;
