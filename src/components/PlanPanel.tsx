import { useEffect, useRef, useState } from 'react';
import { api } from '../api';
import { ApiError } from '../api/client';
import { SECTION_ICONS, SECTION_TITLES, sleep } from '../format';
import type { JobStatus, Plan, PlanFormat } from '../types';
import { Icon } from './Icons';
import Logo from './Logo';
import { Reveal } from './Reveal';

const POLL_MS = 2000;
const MAX_POLLS = 150; // about 5 minutes, then stop waiting
const STAGES = [
  { id: 'queued', label: 'Queued' },
  { id: 'running', label: 'Writing and checking numbers' },
  { id: 'done', label: 'Ready' },
];

export default function PlanPanel({ ventureId }: { ventureId: number }) {
  const [plan, setPlan] = useState<Plan | null>(null);
  const [status, setStatus] = useState<JobStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const alive = useRef(true);

  useEffect(() => {
    alive.current = true;
    api.getPlan(ventureId)
      .then((p) => alive.current && setPlan(p))
      .catch((e) => {
        if (!(e instanceof ApiError && e.status === 404)) setError(e instanceof Error ? e.message : 'Could not load the plan');
      })
      .finally(() => alive.current && setLoading(false));
    return () => {
      alive.current = false;
    };
  }, [ventureId]);

  async function generate() {
    setError('');
    setPlan(null);
    setStatus('queued');
    try {
      const { job_id } = await api.startPlan(ventureId);
      for (let i = 0; ; i++) {
        if (i >= MAX_POLLS) throw new Error('Plan generation is taking longer than expected. Please check back in a few minutes.');
        await sleep(POLL_MS);
        if (!alive.current) return;
        const job = await api.getJob(job_id);
        setStatus(job.status);
        if (job.status === 'done') break;
        if (job.status === 'failed') throw new Error('Plan generation failed. Please try again.');
      }
      setPlan(await api.getPlan(ventureId));
      setStatus(null);
    } catch (e) {
      setStatus(null);
      setError(e instanceof Error ? e.message : 'Plan generation failed');
    }
  }

  async function save(format: PlanFormat) {
    try {
      const blob = await api.downloadPlan(ventureId, format);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `business-plan-${ventureId}.${format}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Download failed');
    }
  }

  if (loading) return <div className="skeleton-card pcard" aria-busy="true"><div className="skeleton line" /><div className="skeleton line short" /></div>;

  const stageIdx = status === 'running' ? 1 : 0;
  return (
    <div>
      <div className="toolbar">
        <button className="btn" onClick={generate} disabled={status !== null}>
          <Icon name="spark" size={18} /> {status ? 'Generating...' : plan ? 'Regenerate plan' : 'Generate business plan'}
        </button>
        {plan && (['pdf', 'docx', 'json'] as PlanFormat[]).map((f) => (
          <button key={f} className="btn ghost" onClick={() => save(f)}><Icon name="download" size={17} /> Download {f.toUpperCase()}</button>
        ))}
      </div>

      {status && (
        <div className="gen">
          <ol className="stages">
            {STAGES.map((s, i) => <li key={s.id} className={i < stageIdx ? 'done' : i === stageIdx ? 'on' : ''}><span>{i < stageIdx ? <Icon name="check" size={13} /> : i + 1}</span>{s.label}</li>)}
          </ol>
          <div className="progress" role="progressbar" aria-label="Generating plan" />
          <p className="muted">This can take up to a minute. You can stay on this page.</p>
          {[0, 1, 2].map((i) => <div key={i} className="pcard skeleton-card"><div className="skeleton line" /><div className="skeleton line" /><div className="skeleton line short" /></div>)}
        </div>
      )}
      {error && <p className="error" role="alert">{error}</p>}

      {!plan && !status && !error && (
        <div className="empty">
          <Logo size={56} />
          <h3>No business plan yet</h3>
          <p>Generate a six-section plan from your venture details and the area analysis. Run the analysis first for the best results.</p>
        </div>
      )}

      {plan && plan.sections.map((s, i) => (
        <Reveal key={s.key} delay={Math.min(i, 3) * 60}>
          <section className="pcard">
            <header>
              <span className="pcard-ic"><Icon name={SECTION_ICONS[s.key] ?? 'doc'} size={20} /></span>
              <h3>{SECTION_TITLES[s.key] ?? s.key}</h3>
              {s.valid
                ? <span className="badge ok"><Icon name="check" size={13} /> Figures verified</span>
                : <span className="badge warn"><Icon name="alert" size={13} /> Needs review</span>}
            </header>
            {!s.valid && (
              <p className="warn">
                Some figures in this section could not be verified against the data
                {s.unsupported_numbers.length > 0 && s.unsupported_numbers[0] !== 'empty' ? `: ${s.unsupported_numbers.join(', ')}` : ''}.
                Please review it before using it.
              </p>
            )}
            <p className="plan-text">{s.text}</p>
            {s.citations.length > 0 && (
              <p className="sources">
                Sources: {s.citations.map((c) => `${c.source}${c.as_of ? ` (as of ${c.as_of})` : ''}`).join('; ')}
              </p>
            )}
          </section>
        </Reveal>
      ))}
    </div>
  );
}
