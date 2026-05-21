/* global React, ScreenShell, PageHead, Status, Flag, Ic */

// ────────────────────────────────────────────────────────────
//  WEAK WEB PRESENCE  (live)
// ────────────────────────────────────────────────────────────
function ScreenWeakWeb() {
  const D = window.DATA || {};
  const items = (D.weak_web || []).map(l => {
    const hasSite = !!(l.website && String(l.website).trim());
    const r = (l.remark || '').toLowerCase();
    let cat = 'No website', tone = 'no-site';
    if (hasSite) {
      if (r.includes('poor') || r.includes('broken')) { cat = 'Poor / broken'; tone = 'poor'; }
      else if (r.includes('mobile') || r.includes('outdated')) { cat = 'Outdated mobile'; tone = 'outdated'; }
      else { cat = 'Weak CTA / other'; tone = 'weak-cta'; }
    }
    return { name: l.business, country: l.country, city: l.suburb, trade: l.niche,
      cat, tone, remark: l.remark || 'No remark recorded.' };
  });
  const count = (t) => items.filter(i => i.tone === t).length;
  const toneStyles = {
    'no-site': { bg: 'oklch(94% 0.07 25)', edge: 'oklch(85% 0.13 25)', ink: 'oklch(45% 0.21 25)' },
    'poor': { bg: 'oklch(94% 0.07 25)', edge: 'oklch(85% 0.13 25)', ink: 'oklch(45% 0.21 25)' },
    'outdated': { bg: 'oklch(94% 0.045 78)', edge: 'oklch(88% 0.07 75)', ink: 'oklch(42% 0.1 65)' },
    'weak-cta': { bg: 'oklch(94% 0.04 245)', edge: 'oklch(88% 0.06 245)', ink: 'oklch(38% 0.13 245)' },
  };
  const pc = (n) => items.length ? Math.round(100 * n / items.length) + '%' : '0%';

  return (
    <ScreenShell active="weakweb">
      <PageHead
        title="Weak web presence"
        sub={`${items.length} leads with no / weak site · first-class opportunity pipeline`}
        right={<button className="btn"><Ic.web />AU + NZ</button>}
      />

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, marginBottom: 18 }}>
        <CatCard title="No website" v={String(count('no-site'))} sub="Strong opportunity · we can offer site help" tone="no-site" pct={pc(count('no-site'))} />
        <CatCard title="Poor / broken" v={String(count('poor'))} sub="Loading issues, broken links, no SSL" tone="poor" pct={pc(count('poor'))} />
        <CatCard title="Outdated mobile" v={String(count('outdated'))} sub="Layout / mobile problems" tone="outdated" pct={pc(count('outdated'))} />
        <CatCard title="Weak CTA / other" v={String(count('weak-cta'))} sub="Has site but conversion path leaks" tone="weak-cta" pct={pc(count('weak-cta'))} />
      </div>

      <div className="card-solid" style={{ padding: 0, overflow: 'hidden' }}>
        <div className="row between" style={{ padding: '14px 20px', borderBottom: '1px solid var(--border-soft)' }}>
          <h3 style={{ margin: 0, fontFamily: 'var(--font-display)', fontSize: 14 }}>{items.length} weak-web leads</h3>
          <span style={{ fontSize: 11.5, color: 'var(--ink-3)' }}>category from web remark + website presence</span>
        </div>
        {items.length === 0 && <div style={{ padding: '28px 20px', fontSize: 13, color: 'var(--ink-3)' }}>No weak-web leads.</div>}
        {items.map((it, i) => {
          const t = toneStyles[it.tone];
          return (
            <div key={i} style={{ padding: '14px 20px', borderBottom: '1px solid var(--border-soft)', display: 'grid', gridTemplateColumns: '2.2fr 1.4fr 3fr', gap: 16, alignItems: 'center' }}>
              <div className="col" style={{ gap: 4 }}>
                <span style={{ fontSize: 13.5, fontWeight: 600, color: 'var(--ink)' }}>{it.name}</span>
                <span style={{ fontSize: 11.5, color: 'var(--ink-3)', display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                  {it.country && <Flag c={it.country} />} {it.city || '—'} · {it.trade || '—'}
                </span>
              </div>
              <div>
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 7, padding: '5px 10px 5px 8px', borderRadius: 100, background: t.bg, border: '1px solid ' + t.edge, color: t.ink, fontSize: 12, fontWeight: 500 }}>
                  <span style={{ width: 8, height: 8, borderRadius: '50%', background: t.ink, opacity: 0.7 }} />
                  {it.cat}
                </span>
              </div>
              <div style={{ fontSize: 12.5, color: 'var(--ink-2)', lineHeight: 1.5 }}>{it.remark}</div>
            </div>
          );
        })}
      </div>
    </ScreenShell>
  );
}

function CatCard({ title, v, sub, tone, pct }) {
  const accents = { 'no-site': 'oklch(45% 0.21 25)', 'poor': 'oklch(45% 0.21 25)', 'outdated': 'oklch(42% 0.1 65)', 'weak-cta': 'oklch(38% 0.13 245)' };
  const bgs = { 'no-site': 'oklch(94% 0.07 25)', 'poor': 'oklch(94% 0.07 25)', 'outdated': 'oklch(94% 0.045 78)', 'weak-cta': 'oklch(94% 0.04 245)' };
  return (
    <div className="card" style={{ padding: '18px 20px 16px', position: 'relative', overflow: 'hidden' }}>
      <div style={{ position: 'absolute', top: -20, right: -20, width: 90, height: 90, borderRadius: '50%', background: bgs[tone], opacity: 0.6, filter: 'blur(8px)' }} />
      <div className="row between" style={{ position: 'relative' }}>
        <span style={{ fontSize: 12, color: 'var(--ink-3)', fontWeight: 500 }}>{title}</span>
        <span style={{ fontSize: 11, color: 'var(--ink-3)', fontFamily: 'var(--font-mono)' }}>{pct}</span>
      </div>
      <div className="num num-xl" style={{ color: accents[tone], marginTop: 4, position: 'relative' }}>{v}</div>
      <p style={{ margin: '10px 0 0', fontSize: 11.5, color: 'var(--ink-3)', lineHeight: 1.4, position: 'relative' }}>{sub}</p>
    </div>
  );
}

// ────────────────────────────────────────────────────────────
//  OUTSTANDING  (live)
// ────────────────────────────────────────────────────────────
function ScreenOutstanding() {
  const D = window.DATA || {};
  const rows = D.outstanding || [];
  const enq = new Set(D.enqueued || []);
  const [busy, setBusy] = React.useState(0);
  const withHook = rows.filter(r => r.hook && String(r.hook).trim()).length;
  const noHook = rows.length - withHook;

  return (
    <ScreenShell active="outstanding">
      <PageHead
        title="Outstanding"
        sub={<>{rows.length} qualified leads with no draft · <b style={{ color: 'oklch(42% 0.1 65)' }}>this is where revenue leaks</b></>}
      />

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16, marginBottom: 18 }}>
        <Bucket title="Qualified · no draft" v={String(rows.length)} desc="Ready to draft — don't lose them" tone="qualified" />
        <Bucket title="Hook ready" v={String(withHook)} desc="Has a personalization hook on the lead" tone="qualified" />
        <Bucket title="No hook yet" v={String(noHook)} desc="Qualified but no hook recorded" tone="grey" />
      </div>

      <div className="card-solid" style={{ padding: 0, overflow: 'hidden' }}>
        <div className="row between" style={{ padding: '14px 20px', borderBottom: '1px solid var(--border-soft)' }}>
          <h3 style={{ margin: 0, fontFamily: 'var(--font-display)', fontSize: 14 }}>Outstanding leads</h3>
          <span style={{ fontSize: 11.5, color: 'var(--ink-3)' }}>qualified · no draft row</span>
        </div>
        {rows.length === 0 && <div style={{ padding: '28px 20px', fontSize: 13, color: 'var(--ink-3)' }}>Nothing outstanding — every qualified lead has a draft.</div>}
        {rows.map((l, i) => {
          const queued = enq.has(l.id);
          return (
          <div key={l.id} style={{ padding: '14px 20px', borderBottom: '1px solid var(--border-soft)', display: 'grid', gridTemplateColumns: '2fr 1.3fr 2.6fr 150px', gap: 16, alignItems: 'center' }}>
            <div className="col" style={{ gap: 4 }}>
              <span style={{ fontSize: 13.5, fontWeight: 600, color: 'var(--ink)' }}>{l.business}</span>
              <span style={{ fontSize: 11.5, color: 'var(--ink-3)', display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                {l.country && <Flag c={l.country} />} {l.suburb || '—'} · {l.niche || '—'}
              </span>
            </div>
            <Status kind={l.hook ? 'qualified' : 'grey'} label={l.hook ? 'Hook ready' : 'No hook'} />
            <span style={{ fontSize: 12.5, color: 'var(--ink-2)', lineHeight: 1.5 }}>{l.hook ? l.hook : <span style={{ color: 'var(--ink-4)' }}>no hook recorded</span>}</span>
            {queued ? (
              <span style={{ fontSize: 12, fontWeight: 600, color: 'oklch(38% 0.1 155)', display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                <span style={{ width: 14, height: 14 }}><Ic.check /></span> Queued for draft
              </span>
            ) : (
              <button className="btn btn-sm" disabled={busy === l.id}
                onClick={async () => { setBusy(l.id); await window.act({ action: 'enqueue_draft', lead_id: l.id }, `Request a draft for ${l.business}? It'll be written on the next /draftthefuckout run.`); setBusy(0); }}>
                <Ic.plus /> Request draft
              </button>
            )}
          </div>
          );
        })}
      </div>
    </ScreenShell>
  );
}

function Bucket({ title, v, desc, tone }) {
  const accent = tone === 'qualified' ? 'oklch(42% 0.1 65)' : 'oklch(48% 0.015 250)';
  return (
    <div className="card" style={{ padding: '18px 20px 16px' }}>
      <div className="row between">
        <span style={{ fontSize: 12, color: 'var(--ink-3)', fontWeight: 500 }}>{title}</span>
      </div>
      <div className="num num-xl" style={{ color: accent, marginTop: 4 }}>{v}</div>
      <p style={{ margin: '10px 0 0', fontSize: 11.5, color: 'var(--ink-3)', lineHeight: 1.4 }}>{desc}</p>
    </div>
  );
}

// ────────────────────────────────────────────────────────────
//  REPLIES  (live — currently empty)
// ────────────────────────────────────────────────────────────
function ScreenReplies() {
  const D = window.DATA || {};
  const replies = D.replies || [];

  return (
    <ScreenShell active="replies">
      <PageHead
        title="Replies"
        sub={`${replies.length} reply record${replies.length === 1 ? '' : 's'} · detected by reply_scan`}
        right={<button className="btn"><Ic.mail />Open Gmail</button>}
      />

      {replies.length === 0 ? (
        <div className="card" style={{ padding: '48px 28px', textAlign: 'center', color: 'var(--ink-3)' }}>
          <div style={{ fontFamily: 'var(--font-display)', fontSize: 16, color: 'var(--ink-2)', marginBottom: 6 }}>No replies yet</div>
          <div style={{ fontSize: 13, maxWidth: 460, margin: '0 auto', lineHeight: 1.5 }}>
            The <span className="mono">replies</span> table is empty. When <span className="mono">reply_scan</span> records one, it appears here. The rich classifier UI below is a design placeholder until reply bodies + classification are stored.
          </div>
        </div>
      ) : (
        <div className="card-solid" style={{ padding: 0, overflow: 'hidden' }}>
          {replies.map((r, i) => (
            <div key={i} style={{ padding: '14px 20px', borderBottom: '1px solid var(--border-soft)', display: 'grid', gridTemplateColumns: '2fr 1fr', gap: 16 }}>
              <span style={{ fontSize: 13, fontWeight: 600, color: 'var(--ink)' }}>{r.business || `lead #${r.lead_id}`}</span>
              <span className="mono" style={{ fontSize: 11.5, color: 'var(--ink-3)', textAlign: 'right' }}>{r.detected_at}</span>
            </div>
          ))}
        </div>
      )}

      <div style={{ marginTop: 16 }}>
        <window.Mock pill="no backend" reason="reply_scan records (lead_id, detected_at) only — no reply body, sender, or classification is stored. This panel is the design's intended shape, not live data.">
          <div className="card">
            <div className="card-head" style={{ padding: '18px 22px 12px' }}>
              <h3 style={{ margin: 0, fontFamily: 'var(--font-display)', fontSize: 16 }}>Reply classifier (design placeholder)</h3>
            </div>
            <div style={{ padding: '8px 22px 20px' }}>
              <div style={{ background: 'oklch(99% 0.003 250)', border: '1px solid var(--border-soft)', borderRadius: 14, padding: '18px 20px', fontSize: 13.5, lineHeight: 1.65, color: 'var(--ink)' }}>
                <p style={{ margin: '0 0 12px' }}>Reply body, sender, and positive/neutral/negative classification would render here once the pipeline stores them.</p>
              </div>
              <div className="row gap-2" style={{ marginTop: 14, flexWrap: 'wrap' }}>
                {['Positive', 'Neutral', 'Negative', 'Unsubscribe', 'Auto-reply', 'Bounce'].map(k => (
                  <span key={k} style={{ padding: '6px 12px', borderRadius: 100, background: 'oklch(98% 0.005 250)', border: '1px solid var(--border)', color: 'var(--ink-2)', fontSize: 12 }}>{k}</span>
                ))}
              </div>
            </div>
          </div>
        </window.Mock>
      </div>
    </ScreenShell>
  );
}

// ────────────────────────────────────────────────────────────
//  SETTINGS
// ────────────────────────────────────────────────────────────
function ScreenSettings() {
  return (
    <ScreenShell active="settings">
      <PageHead
        title="Settings &amp; controls"
        sub="The kill switches and safety rails for the cockpit"
        right={<button className="btn" onClick={() => window.__nav && window.__nav('audit')}>Audit history</button>}
      />

      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 24 }}>
        {/* Settings nav — flex child, not stretched, so sticky actually pins */}
        <div className="col gap-2" style={{ flex: '0 0 220px', position: 'sticky', top: 0, maxHeight: 'calc(100vh - 96px)', overflowY: 'auto' }}>
          <SetNav active>Display &amp; appearance</SetNav>
          <SetNav>Sending &amp; Gmail</SetNav>
          <SetNav>Daily cap &amp; pacing</SetNav>
          <SetNav>Compliance · AU</SetNav>
          <SetNav>Compliance · NZ</SetNav>
          <SetNav>Suppression list</SetNav>
          <SetNav>Email footer / signature</SetNav>
          <SetNav>Discovery &amp; sources</SetNav>
          <SetNav>Audit log retention</SetNav>
        </div>

        {/* Settings panels */}
        <div className="col gap-4" style={{ flex: 1, minWidth: 0 }}>
          {/* Display & appearance — user-controlled, live + persisted */}
          <AppearanceCard />

          {/* Gmail */}
          <div className="card-solid">
            <div className="card-head"><h3>Gmail mailbox</h3>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 12, color: 'oklch(38% 0.1 155)', fontWeight: 600 }}>
                <span style={{ width: 8, height: 8, borderRadius: '50%', background: 'oklch(48% 0.13 158)' }} /> Connected · healthy
              </span>
            </div>
            <div style={{ padding: '0 22px 18px' }}>
              <Field label="Sending address" v="james@jonex.au" />
              <Field label="Display name" v="JoNex Trade Outreach" />
              <Field label="OAuth scope" v="gmail.send · gmail.readonly (replies)" mono />
              <Field label="Last health check" v="08:40 AEST · ok" mono />
              <Field label="Refresh token" v="••••••••  rotated 6 May 2026" mono last />
              <div className="row gap-2" style={{ marginTop: 14 }}>
                <button className="btn btn-sm" disabled title="Not wired yet — future build">Re-authorise</button>
                <button className="btn btn-sm" disabled title="Not wired yet — future build">Pause sending</button>
                <button className="btn btn-sm btn-danger" disabled title="Not wired yet — future build">Disconnect</button>
              </div>
            </div>
          </div>

          {/* Cap — configurable */}
          <CapPacingCard />

          {/* AU compliance */}
          <div className="card-solid">
            <div className="card-head"><h3>Compliance · Australia <span style={{ marginLeft: 8, fontSize: 11, color: 'var(--ink-4)', fontWeight: 400 }}>strict</span></h3>
              <Flag c="AU" />
            </div>
            <div style={{ padding: '0 22px 18px' }}>
              <p style={{ margin: '0 0 12px', fontSize: 12.5, color: 'var(--ink-2)', lineHeight: 1.55 }}>
                Australia is stricter. First-touch cold commercial email is <b>blocked by default</b> unless a legal basis or consent evidence is recorded against the lead.
              </p>
              <span style={{ display: 'block', opacity: 0.6, cursor: 'not-allowed' }} title="Not wired yet — future build">
                <Toggle label="Default-block first-touch AU outreach" sub="Required by default. Disabling needs operator confirmation." on locked />
              </span>
              <span style={{ display: 'block', opacity: 0.6, cursor: 'not-allowed' }} title="Not wired yet — future build">
                <Toggle label="Require published-address evidence" sub="Lead must have a captured source URL with the recipient email visible." on />
              </span>
              <span style={{ display: 'block' }} title="Enforced in scripts/lib/compliance.py">
                <Toggle label="Block regulated industries · health, legal, finance (enforced)" sub="Allow-list industries individually if needed" on locked />
              </span>
              <span style={{ display: 'block', opacity: 0.6, cursor: 'not-allowed' }} title="Not wired yet — future build">
                <Toggle label="Require relevance check" sub="Trade-relevance must be recorded before approval" on />
              </span>
            </div>
          </div>

          {/* NZ compliance */}
          <div className="card-solid">
            <div className="card-head"><h3>Compliance · New Zealand</h3><Flag c="NZ" /></div>
            <div style={{ padding: '0 22px 18px' }}>
              <p style={{ margin: '0 0 12px', fontSize: 12.5, color: 'var(--ink-2)', lineHeight: 1.55 }}>
                Deemed consent is allowed only when the email address is conspicuously published, the message is relevant, and no anti-unsolicited statement is present.
              </p>
              <span style={{ display: 'block', opacity: 0.6, cursor: 'not-allowed' }} title="Not wired yet — future build">
                <Toggle label="Allow deemed consent" sub="Published + relevant + no anti-unsolicited statement" on />
              </span>
              <span style={{ display: 'block', opacity: 0.6, cursor: 'not-allowed' }} title="Not wired yet — future build">
                <Toggle label="Scan for anti-unsolicited statements" sub="Auto-block if 'do not contact', 'no marketing', etc. is found near the address" on />
              </span>
              <span style={{ display: 'block', opacity: 0.6, cursor: 'not-allowed' }} title="Not wired yet — future build">
                <Toggle label="Block regulated industries · health, legal, finance" on />
              </span>
            </div>
          </div>

          {/* Footer */}
          <div className="card-solid">
            <div className="card-head"><h3>Opt-out footer (required)</h3><span className="tag" style={{ background: 'oklch(93% 0.045 158)', color: 'oklch(38% 0.1 155)', borderColor: 'oklch(86% 0.07 158)' }}>injected on every send</span></div>
            <div style={{ padding: '0 22px 18px' }}>
              <div style={{
                background: 'oklch(99% 0.003 250)', border: '1px solid var(--border-soft)',
                borderRadius: 12, padding: '14px 16px', fontSize: 12.5, color: 'var(--ink-2)', lineHeight: 1.6,
              }}>
                This is a one-off message based on your published business contact. If you'd rather not hear from me, reply with "no thanks" and I'll suppress this address. JoNex · Sydney NSW
              </div>
              <div style={{ marginTop: 10, fontSize: 11.5, color: 'var(--ink-3)' }}>
                Approval and the send worker both refuse to dispatch without this footer present.
              </div>
            </div>
          </div>
        </div>
      </div>
    </ScreenShell>
  );
}

function SetNav({ children, active }) {
  return (
    <div style={{
      padding: '9px 12px', borderRadius: 10,
      background: active ? 'oklch(96% 0.025 245)' : 'transparent',
      color: active ? 'oklch(35% 0.13 245)' : 'var(--ink-2)',
      border: '1px solid ' + (active ? 'oklch(88% 0.04 245)' : 'transparent'),
      fontSize: 12.5, fontWeight: active ? 600 : 500, cursor: 'pointer',
    }}>{children}</div>
  );
}

function NumField({ label, v, hint, title }) {
  return (
    <div className="col" style={{ gap: 4 }} title={title}>
      <span style={{ fontSize: 11.5, color: 'var(--ink-3)' }}>{label}</span>
      <span className="num num-md" style={{ color: 'var(--ink)' }}>{v}</span>
      <span style={{ fontSize: 11, color: 'var(--ink-4)' }}>{hint}</span>
    </div>
  );
}

// Editable field: always-editable input, commit on blur + Enter (Enter blurs,
// single commit path), Escape reverts, re-syncs from live prop via useEffect.
function EditField({ label, live, type, hint, onCommit }) {
  const liveStr = String(live ?? '');
  const [val, setVal] = React.useState(liveStr);
  const revertRef = React.useRef(false);
  React.useEffect(() => { setVal(String(live ?? '')); }, [live]);
  const commit = () => {
    if (revertRef.current) { revertRef.current = false; return; }
    if (String(val) === String(live ?? '')) return;
    onCommit(val);
  };
  return (
    <div className="col" style={{ gap: 4 }}>
      <span style={{ fontSize: 11.5, color: 'var(--ink-3)' }}>{label}</span>
      <input
        type={type === 'text' ? 'text' : 'number'}
        value={val}
        onChange={e => setVal(e.target.value)}
        onBlur={commit}
        onKeyDown={e => {
          if (e.key === 'Enter') { e.preventDefault(); e.currentTarget.blur(); }
          else if (e.key === 'Escape') { revertRef.current = true; setVal(String(live ?? '')); e.currentTarget.blur(); }
        }}
        style={{
          fontFamily: 'var(--font-mono)', fontSize: 15, fontWeight: 600,
          color: 'var(--ink)', background: 'oklch(99% 0.003 250)',
          border: '1px solid var(--border)', borderRadius: 8,
          padding: '7px 10px', width: '100%', outline: 'none',
        }}
      />
      <span style={{ fontSize: 11, color: 'var(--ink-4)', lineHeight: 1.4 }}>{hint}</span>
    </div>
  );
}

function CapPacingCard() {
  const p = (window.DATA && window.DATA.pilot) || {};
  const bh = p.business_hours || {};
  const tz = bh.tz || 'Australia/Sydney';
  const setKey = (key, value) => window.act({ action: 'config_set', key, value });
  return (
    <div className="card-solid">
      <div className="card-head"><h3>Daily cap &amp; pacing</h3><span style={{ fontSize: 11, color: 'var(--ink-3)' }}>shared across all queued sends · live config</span></div>
      <div style={{ padding: '0 22px 18px' }}>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 18, marginBottom: 14 }}>
          <EditField label="Daily cap" live={p.daily_cap} type="number"
            hint="Recommended 6 (max 8). Low volume protects sender reputation and keeps the pilot quiet — 8 is the hard server ceiling."
            onCommit={v => { const n = parseInt(v, 10); if (!isNaN(n)) setKey('daily_cap', n); }} />
          <EditField label="Harvest cap" live={p.harvest_cap} type="number"
            hint="Recommended 30. Enough fresh leads per run without flooding your review queue."
            onCommit={v => { const n = parseInt(v, 10); if (!isNaN(n)) setKey('harvest_cap', n); }} />
          <EditField label="Sending window — start hr" live={bh.start} type="number"
            hint="Recommended 9. B2B trades reply in business hours; off-hours sends look automated."
            onCommit={v => { const n = parseInt(v, 10); if (!isNaN(n)) { const lv = (window.DATA && window.DATA.pilot && window.DATA.pilot.business_hours) || {}; window.act({ action: 'config_set', key: 'business_hours', value: { tz: lv.tz || 'Australia/Brisbane', start: n, end: lv.end } }); } }} />
          <EditField label="Sending window — end hr" live={bh.end} type="number"
            hint={`Recommended 16. Keep sends inside trade business hours (tz ${tz}).`}
            onCommit={v => { const n = parseInt(v, 10); if (!isNaN(n)) { const lv = (window.DATA && window.DATA.pilot && window.DATA.pilot.business_hours) || {}; window.act({ action: 'config_set', key: 'business_hours', value: { tz: lv.tz || 'Australia/Brisbane', start: lv.start, end: n } }); } }} />
          <EditField label="Location cooldown (days)" live={p.location_cooldown_days} type="number"
            hint="Recommended 14. Don't re-hit the same town too soon — looks spammy and burns the market."
            onCommit={v => { const n = parseInt(v, 10); if (!isNaN(n)) setKey('location_cooldown_days', n); }} />
          <EditField label="Follow-up days" live={(p.followup_days || []).join(', ')} type="text"
            hint="Recommended 3, 7. Two spaced nudges; more reads as pestering."
            onCommit={s => { const a = String(s).split(',').map(x => parseInt(x.trim(), 10)).filter(n => !isNaN(n)); if (a.length) setKey('followup_days', a); }} />
        </div>
      </div>
    </div>
  );
}

// Segmented control matching the cockpit card aesthetic.
function Seg({ options, value, onChange }) {
  return (
    <div className="row" style={{
      display: 'inline-flex', padding: 3, gap: 3, borderRadius: 10,
      background: 'var(--surface-tint)', border: '1px solid var(--border)',
    }}>
      {options.map(o => {
        const on = o.value === value;
        return (
          <button key={o.value} type="button" onClick={() => onChange(o.value)}
            style={{
              appearance: 'none', cursor: 'pointer',
              padding: '6px 14px', borderRadius: 8, border: 'none',
              fontFamily: 'var(--font-body)', fontSize: 12.5,
              fontWeight: on ? 600 : 500,
              background: on ? 'var(--accent)' : 'transparent',
              color: on ? 'oklch(98% 0.01 245)' : 'var(--ink-2)',
              boxShadow: on ? '0 1px 3px oklch(20% 0.02 250 / 0.25)' : 'none',
              transition: 'background 0.12s, color 0.12s',
            }}>
            {o.label}
          </button>
        );
      })}
    </div>
  );
}

function AppearanceRow({ label, sub, children }) {
  return (
    <div className="row" style={{ padding: '12px 0', borderBottom: '1px solid var(--border-soft)', gap: 16, alignItems: 'flex-start' }}>
      <div className="col" style={{ flex: 1, minWidth: 0 }}>
        <span style={{ fontSize: 13, fontWeight: 500, color: 'var(--ink)' }}>{label}</span>
        {sub && <span style={{ fontSize: 11.5, color: 'var(--ink-3)', marginTop: 2 }}>{sub}</span>}
      </div>
      <div style={{ flexShrink: 0 }}>{children}</div>
    </div>
  );
}

// All controls are live: each change calls window.UIPrefs.set(...) which
// persists + applies instantly, then we mirror into local state so the
// UI reflects the saved prefs (also on remount, via the initializer).
function AppearanceCard() {
  const P = (window.UIPrefs && window.UIPrefs.get()) || {};
  const [theme, setTheme] = React.useState(P.theme || 'light');
  const [scaleMode, setScaleMode] = React.useState(P.scaleMode || 'manual');
  const [manualScale, setManualScale] = React.useState(P.manualScale != null ? P.manualScale : 0.85);
  const [fontScale, setFontScale] = React.useState(P.fontScale || 'm');
  const [sideW, setSideW] = React.useState(P.sideW != null ? P.sideW : 232);
  const SIDE_DEFAULT = (window.UIPrefs && window.UIPrefs.SIDE_DEFAULT) || 232;

  const push = (partial) => {
    if (!window.UIPrefs) return;
    const next = window.UIPrefs.set(partial);
    setTheme(next.theme);
    setScaleMode(next.scaleMode);
    setManualScale(next.manualScale);
    setFontScale(next.fontScale);
    setSideW(next.sideW);
  };

  // Reflect a live sidebar drag (which writes the CSS var + persists on
  // mouseup) back into the displayed width without a tight loop.
  React.useEffect(() => {
    const id = setInterval(() => {
      if (!window.UIPrefs) return;
      const w = window.UIPrefs.get().sideW;
      setSideW(prev => (prev !== w ? w : prev));
    }, 400);
    return () => clearInterval(id);
  }, []);

  return (
    <div className="card-solid">
      <div className="card-head"><h3>Display &amp; appearance</h3>
        <span style={{ fontSize: 11, color: 'var(--ink-3)' }}>your view · this device</span>
      </div>
      <div style={{ padding: '0 22px 18px' }}>
        <AppearanceRow label="Theme" sub="Light or dark cockpit">
          <Seg
            options={[{ value: 'light', label: 'Light' }, { value: 'dark', label: 'Dark' }]}
            value={theme}
            onChange={v => push({ theme: v })}
          />
        </AppearanceRow>

        <AppearanceRow label="UI scale" sub="Auto-fit sizes to your window · Manual is a fixed zoom · 100% is true size">
          <div className="col" style={{ gap: 10, alignItems: 'flex-end' }}>
            <Seg
              options={[
                { value: 'auto', label: 'Auto-fit' },
                { value: 'manual', label: 'Manual' },
                { value: 'full', label: '100%' },
              ]}
              value={scaleMode}
              onChange={v => push({ scaleMode: v })}
            />
            {scaleMode === 'manual' && (
              <div className="row" style={{ gap: 12, alignItems: 'center' }}>
                <input
                  type="range" min="0.5" max="1.3" step="0.05"
                  value={manualScale}
                  onChange={e => push({ manualScale: parseFloat(e.target.value) })}
                  style={{ width: 200, accentColor: 'var(--accent)', cursor: 'pointer' }}
                />
                <span style={{
                  fontFamily: 'var(--font-mono)', fontSize: 13, fontWeight: 600,
                  color: 'var(--ink)', minWidth: 44, textAlign: 'right',
                }}>{Math.round(manualScale * 100)}%</span>
              </div>
            )}
          </div>
        </AppearanceRow>

        <AppearanceRow label="Font size" sub="Scales all cockpit text proportionally">
          <Seg
            options={[
              { value: 's', label: 'Small' },
              { value: 'm', label: 'Normal' },
              { value: 'l', label: 'Large' },
            ]}
            value={fontScale}
            onChange={v => push({ fontScale: v })}
          />
        </AppearanceRow>

        <AppearanceRow label="Sidebar width" sub="Drag the edge of the nav column to resize it">
          <div className="row" style={{ gap: 12, alignItems: 'center' }}>
            <span style={{
              fontFamily: 'var(--font-mono)', fontSize: 13, fontWeight: 600,
              color: 'var(--ink)', minWidth: 52, textAlign: 'right',
            }}>{Math.round(sideW)}px</span>
            <button type="button" className="btn btn-sm"
              disabled={Math.round(sideW) === SIDE_DEFAULT}
              onClick={() => push({ sideW: SIDE_DEFAULT })}>
              Reset
            </button>
          </div>
        </AppearanceRow>

        <div style={{ marginTop: 12, fontSize: 11.5, color: 'var(--ink-3)' }}>
          Changes are saved on this device and apply instantly.
        </div>
      </div>
    </div>
  );
}

function Field({ label, v, mono, last }) {
  return (
    <div className="row" style={{ padding: '8px 0', borderBottom: last ? 'none' : '1px solid var(--border-soft)', alignItems: 'baseline', gap: 12 }}>
      <span style={{ width: 150, fontSize: 11.5, color: 'var(--ink-3)', flexShrink: 0 }}>{label}</span>
      <span style={{ flex: 1, fontSize: 13, color: 'var(--ink-2)', fontFamily: mono ? 'var(--font-mono)' : 'var(--font-body)', wordBreak: 'break-word' }}>{v}</span>
    </div>
  );
}

function Toggle({ label, sub, on, locked }) {
  return (
    <div className="row" style={{ padding: '10px 0', borderBottom: '1px solid var(--border-soft)', gap: 12, alignItems: 'flex-start' }}>
      <div className="col" style={{ flex: 1 }}>
        <span style={{ fontSize: 13, fontWeight: 500, color: 'var(--ink)', display: 'inline-flex', alignItems: 'center', gap: 8 }}>
          {label}
          {locked && <span style={{ fontSize: 10, color: 'var(--ink-4)', fontWeight: 400 }}>(enforced)</span>}
        </span>
        <span style={{ fontSize: 11.5, color: 'var(--ink-3)', marginTop: 2 }}>{sub}</span>
      </div>
      <div style={{ width: 34, height: 20, borderRadius: 100, background: on ? 'oklch(48% 0.13 158)' : 'oklch(88% 0.012 250)', position: 'relative', flexShrink: 0, marginTop: 2 }}>
        <div style={{ position: 'absolute', top: 2, left: on ? 16 : 2, width: 16, height: 16, borderRadius: '50%', background: 'white', boxShadow: '0 1px 3px rgba(0,0,0,0.2)' }} />
      </div>
    </div>
  );
}

window.ScreenWeakWeb = ScreenWeakWeb;
window.ScreenOutstanding = ScreenOutstanding;
window.ScreenReplies = ScreenReplies;
window.ScreenSettings = ScreenSettings;
