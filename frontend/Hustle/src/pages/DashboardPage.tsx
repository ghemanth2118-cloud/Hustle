import {
  AlertTriangle,
  ArrowRight,
  Award,
  CheckCircle2,
  CircleDashed,
  CircleDot,
  FileText,
  Flame,
  ListChecks,
  Target,
} from 'lucide-react';
import { useCallback, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip as RechartsTooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AppShell } from '../components/AppShell';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { ProgressRing } from '../components/ProgressRing';
import { Skeleton } from '../components/Skeleton';
import { EmptyState, ErrorState } from '../components/States';
import { Tooltip } from '../components/Tooltip';
import { dashboard as fetchDashboard, listDocuments } from '../lib/api';
import { useAsyncData } from '../lib/useAsyncData';

function formatShortDate(dateStr: string): string {
  const d = new Date(dateStr);
  if (Number.isNaN(d.getTime())) return dateStr;
  return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
}

export function DashboardPage() {
  const navigate = useNavigate();
  const [selectedDocId, setSelectedDocId] = useState<number | undefined>(undefined);

  const fetchAll = useCallback(async () => {
    const [dashRes, docsRes] = await Promise.all([
      fetchDashboard(selectedDocId),
      listDocuments(),
    ]);
    return { dash: dashRes, docs: docsRes.documents };
  }, [selectedDocId]);

  const { data, loading, error, retry: loadAll } = useAsyncData(
    fetchAll,
    'Could not load dashboard data.'
  );
  const dash = data?.dash ?? null;
  const docs = data?.docs ?? [];

  const testedCount = dash ? dash.counts.green + dash.counts.yellow + dash.counts.red : 0;
  const totalCount = dash ? testedCount + dash.counts.untested : 0;

  const trendData = (dash?.mastery_trend ?? []).map((point) => ({
    date: formatShortDate(point.date),
    percent: Math.round(point.average * 100),
  }));

  const unitData = (dash?.unit_performance ?? []).map((u) => ({
    name: u.unit_name.length > 16 ? `${u.unit_name.slice(0, 14)}..` : u.unit_name,
    accuracy: Math.round(u.accuracy),
    mastery: Math.round(u.mastery_avg * 100),
  }));

  const diffData = (dash?.difficulty_accuracy ?? []).map((d) => ({
    name: d.difficulty.charAt(0).toUpperCase() + d.difficulty.slice(1),
    accuracy: Math.round(d.accuracy),
  }));

  return (
    <AppShell docId={selectedDocId ?? docs[0]?.id ?? 1}>
      <div className="p-4 sm:p-8 max-w-6xl w-full mx-auto flex flex-col gap-6">
        <header className="flex items-center justify-between gap-4 flex-wrap">
          <div>
            <h1 className="font-headline text-[24px] sm:text-[28px] leading-8 sm:leading-9 font-semibold">
              Dashboard
            </h1>
            <p className="text-[15px] leading-6 text-light-on-surface-muted dark:text-dark-on-surface-muted">
              Track your readiness estimate, accuracy, unit mastery, and daily reviews.
            </p>
          </div>
          <div className="flex items-center gap-2.5 flex-wrap">
            {docs.length > 1 && (
              <select
                aria-label="Filter dashboard by chapter"
                value={selectedDocId ?? ''}
                onChange={(e) =>
                  setSelectedDocId(e.target.value ? Number(e.target.value) : undefined)
                }
                className="h-10 px-3 rounded-md border border-light-border dark:border-dark-border bg-light-surface dark:bg-dark-surface text-[13px] font-medium"
              >
                <option value="">All Chapters</option>
                {docs.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.title}
                  </option>
                ))}
              </select>
            )}
            <Button variant="primary" size="md" onClick={() => navigate('/upload')}>
              Upload PDF
            </Button>
          </div>
        </header>

        {loading ? (
          <div className="flex flex-col gap-6">
            <Skeleton variant="card" className="h-44" />
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <Skeleton variant="card" className="h-52" />
              <Skeleton variant="card" className="h-52" />
              <Skeleton variant="card" className="h-52" />
            </div>
          </div>
        ) : error ? (
          <ErrorState message={error} onRetry={loadAll} />
        ) : !dash || docs.length === 0 ? (
          <EmptyState
            icon={FileText}
            message="No chapters mapped yet. Upload a PDF or load the demo to start."
            actionLabel="Upload PDF"
            onAction={() => navigate('/upload')}
          />
        ) : (
          <>
            {/* Readiness + 4 Status Cards */}
            <section className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
              <Card className="lg:col-span-5 p-6 flex flex-col sm:flex-row items-center text-center sm:text-left gap-5">
                <ProgressRing
                  value={dash.readiness.value}
                  label={`Readiness estimate ${dash.readiness.value}%`}
                />
                <div className="flex flex-col gap-1.5 min-w-0">
                  <div className="flex items-center justify-center sm:justify-start gap-1.5">
                    <h2 className="font-headline text-[20px] leading-7 font-semibold">
                      Readiness {dash.readiness.label}
                    </h2>
                    <Tooltip
                      label="Explain readiness estimate"
                      content="Weighted average of tested concept mastery (untested concepts count as 0%). This is an estimate, not a score prediction."
                    />
                  </div>
                  <p className="text-[13px] leading-[18px] text-light-on-surface-muted dark:text-dark-on-surface-muted tabular-nums">
                    Based on {testedCount} of {totalCount} concepts tested.
                  </p>
                  <div className="flex items-center justify-center sm:justify-start gap-4 pt-1 text-[12px] tabular-nums">
                    <span className="inline-flex items-center gap-1">
                      <Target className="w-3.5 h-3.5 text-accent-indigo" aria-hidden="true" />
                      Accuracy: <strong>{dash.accuracy ?? 0}%</strong> ({dash.total_attempts ?? 0} attempts)
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <Award className="w-3.5 h-3.5 text-mastered" aria-hidden="true" />
                      Completion: <strong>{dash.completion_percent ?? 0}%</strong>
                    </span>
                  </div>
                </div>
              </Card>

              <div className="lg:col-span-7 grid grid-cols-2 gap-4">
                <Card className="p-4 flex items-center justify-between gap-2">
                  <div>
                    <div className="text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                      Mastered
                    </div>
                    <div className="font-headline text-[28px] leading-9 font-semibold text-light-mastered dark:text-mastered tabular-nums">
                      {dash.counts.green}
                    </div>
                  </div>
                  <CheckCircle2 className="w-6 h-6 text-mastered shrink-0" aria-hidden="true" />
                </Card>

                <Card className="p-4 flex items-center justify-between gap-2">
                  <div>
                    <div className="text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                      Learning
                    </div>
                    <div className="font-headline text-[28px] leading-9 font-semibold text-light-learning dark:text-learning tabular-nums">
                      {dash.counts.yellow}
                    </div>
                  </div>
                  <CircleDot className="w-6 h-6 text-learning shrink-0" aria-hidden="true" />
                </Card>

                <Card className="p-4 flex items-center justify-between gap-2">
                  <div>
                    <div className="text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                      Weak
                    </div>
                    <div className="font-headline text-[28px] leading-9 font-semibold text-light-weak dark:text-weak tabular-nums">
                      {dash.counts.red}
                    </div>
                  </div>
                  <AlertTriangle className="w-6 h-6 text-weak shrink-0" aria-hidden="true" />
                </Card>

                <Card className="p-4 flex items-center justify-between gap-2">
                  <div>
                    <div className="text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                      Not tested
                    </div>
                    <div className="font-headline text-[28px] leading-9 font-semibold text-light-on-surface-muted dark:text-dark-on-surface-muted tabular-nums">
                      {dash.counts.untested}
                    </div>
                  </div>
                  <CircleDashed className="w-6 h-6 text-untested shrink-0" aria-hidden="true" />
                </Card>
              </div>
            </section>

            {/* Streak + Today Revision + Mastery Trend + Recent Activity */}
            <section className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
              <div className="lg:col-span-4 flex flex-col gap-4">
                <Card className="p-5 flex items-center gap-3.5">
                  <div className="w-10 h-10 rounded-full bg-learning/15 text-learning flex items-center justify-center shrink-0">
                    <Flame className="w-5 h-5" aria-hidden="true" />
                  </div>
                  <div>
                    <div className="font-headline text-[20px] leading-7 font-semibold tabular-nums">
                      {dash.streak_days} day streak
                    </div>
                    <div className="text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                      Keep daily reviews steady
                    </div>
                  </div>
                </Card>

                <Card className="p-5 flex flex-col justify-between gap-4 flex-1">
                  <div>
                    <h2 className="font-headline text-[18px] leading-6 font-semibold">
                      Today&apos;s Revision
                    </h2>
                    <p className="text-[15px] text-light-on-surface-muted dark:text-dark-on-surface-muted tabular-nums mt-1">
                      {dash.today_tasks} {dash.today_tasks === 1 ? 'task' : 'tasks'} due today
                    </p>
                  </div>
                  <Button
                    variant="primary"
                    size="md"
                    onClick={() => navigate('/revision')}
                  >
                    Go to Revision
                  </Button>
                </Card>
              </div>

              {/* Recharts Mastery Trend */}
              <Card className="lg:col-span-4 p-5 flex flex-col gap-3">
                <div className="flex items-center justify-between">
                  <h2 className="font-headline text-[18px] leading-6 font-semibold">
                    Mastery Trend
                  </h2>
                  <span className="text-[12px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                    7-day avg
                  </span>
                </div>
                {trendData.length === 0 ? (
                  <div className="w-full h-44 flex items-center justify-center text-center text-[14px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                    Complete a quiz to see your mastery trend.
                  </div>
                ) : (
                  <div className="w-full h-44 min-w-0">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={trendData} margin={{ top: 8, right: 8, bottom: 0, left: -20 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#94A3B8" opacity={0.2} />
                        <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                        <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} unit="%" />
                        <RechartsTooltip
                          formatter={(value) => [`${String(value)}%`, 'Avg mastery']}
                        />
                        <Line
                          type="monotone"
                          dataKey="percent"
                          stroke="#4CC9F0"
                          strokeWidth={2.5}
                          dot={{ r: 3, fill: '#4CC9F0' }}
                          activeDot={{ r: 5 }}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </Card>

              {/* Recent Activity */}
              <Card className="lg:col-span-4 p-5 flex flex-col gap-3">
                <h2 className="font-headline text-[18px] leading-6 font-semibold">
                  Recent Activity
                </h2>
                {dash.recent_activity.length === 0 ? (
                  <p className="text-[14px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                    No activity recorded yet.
                  </p>
                ) : (
                  <ul className="flex flex-col gap-3">
                    {dash.recent_activity.map((act, idx) => (
                      <li key={idx} className="flex items-start gap-2.5 text-[14px]">
                        {act.type === 'quiz' ? (
                          <ListChecks
                            className="w-4 h-4 text-accent-indigo mt-0.5 shrink-0"
                            aria-hidden="true"
                          />
                        ) : act.type === 'diagnosis' ? (
                          <AlertTriangle
                            className="w-4 h-4 text-weak mt-0.5 shrink-0"
                            aria-hidden="true"
                          />
                        ) : (
                          <FileText
                            className="w-4 h-4 text-mastered mt-0.5 shrink-0"
                            aria-hidden="true"
                          />
                        )}
                        <div className="min-w-0">
                          <div className="leading-5">{act.text}</div>
                          <div className="text-[12px] text-light-on-surface-muted dark:text-dark-on-surface-muted tabular-nums">
                            {formatShortDate(act.at)}
                          </div>
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </Card>
            </section>

            {/* Real Unit-Wise & Difficulty-Wise Analytics Charts */}
            <section className="grid grid-cols-1 lg:grid-cols-2 gap-6 items-stretch">
              <Card className="p-5 flex flex-col gap-3">
                <h2 className="font-headline text-[18px] leading-6 font-semibold">
                  Unit-wise Performance
                </h2>
                {unitData.length === 0 || (dash.total_attempts ?? 0) === 0 ? (
                  <div className="h-44 flex items-center justify-center text-center text-[14px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                    Answer questions to see unit accuracy and mastery.
                  </div>
                ) : (
                  <div className="w-full h-48 min-w-0">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={unitData} margin={{ top: 8, right: 8, bottom: 0, left: -20 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#94A3B8" opacity={0.2} />
                        <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                        <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} unit="%" />
                        <RechartsTooltip />
                        <Bar dataKey="mastery" name="Mastery %" fill="#7C5CFF" radius={[4, 4, 0, 0]} />
                        <Bar dataKey="accuracy" name="Accuracy %" fill="#4CC9F0" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </Card>

              <Card className="p-5 flex flex-col gap-3">
                <h2 className="font-headline text-[18px] leading-6 font-semibold">
                  Difficulty-wise Accuracy
                </h2>
                {diffData.length === 0 ? (
                  <div className="h-44 flex items-center justify-center text-center text-[14px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                    No difficulty metrics recorded yet.
                  </div>
                ) : (
                  <div className="w-full h-48 min-w-0">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={diffData} margin={{ top: 8, right: 8, bottom: 0, left: -20 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#94A3B8" opacity={0.2} />
                        <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                        <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} unit="%" />
                        <RechartsTooltip formatter={(value) => [`${String(value)}%`, 'Accuracy']} />
                        <Bar dataKey="accuracy" fill="#2ECC71" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </Card>
            </section>

            {/* Strongest, Weakest & Revision Due */}
            <section className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <Card className="p-5 flex flex-col gap-2.5">
                <h2 className="font-headline text-[16px] font-semibold text-light-mastered dark:text-mastered">
                  Strongest Concepts
                </h2>
                {(dash.strongest_concepts ?? []).length === 0 ? (
                  <p className="text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                    No tested concepts yet.
                  </p>
                ) : (
                  <ul className="flex flex-col gap-1.5 text-[13px]">
                    {dash.strongest_concepts!.map((c) => (
                      <li key={c.concept_id} className="flex items-center justify-between gap-2 tabular-nums">
                        <span className="truncate">{c.name}</span>
                        <strong>{Math.round(c.mastery * 100)}%</strong>
                      </li>
                    ))}
                  </ul>
                )}
              </Card>

              <Card className="p-5 flex flex-col gap-2.5">
                <h2 className="font-headline text-[16px] font-semibold text-light-weak dark:text-weak">
                  Weakest Concepts
                </h2>
                {(dash.weakest_concepts ?? []).length === 0 ? (
                  <p className="text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                    No weak concepts detected.
                  </p>
                ) : (
                  <ul className="flex flex-col gap-1.5 text-[13px]">
                    {dash.weakest_concepts!.map((c) => (
                      <li key={c.concept_id} className="flex items-center justify-between gap-2 tabular-nums">
                        <span className="truncate">{c.name}</span>
                        <strong>{Math.round(c.mastery * 100)}%</strong>
                      </li>
                    ))}
                  </ul>
                )}
              </Card>

              <Card className="p-5 flex flex-col gap-2.5">
                <h2 className="font-headline text-[16px] font-semibold text-light-learning dark:text-learning">
                  Needs Revision
                </h2>
                {(dash.revision_due ?? []).length === 0 ? (
                  <p className="text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                    All tested concepts are on track.
                  </p>
                ) : (
                  <ul className="flex flex-col gap-1.5 text-[13px]">
                    {dash.revision_due!.slice(0, 5).map((c) => (
                      <li key={c.concept_id} className="flex items-center justify-between gap-2 tabular-nums">
                        <span className="truncate">{c.name}</span>
                        <strong>{Math.round(c.mastery * 100)}%</strong>
                      </li>
                    ))}
                  </ul>
                )}
              </Card>
            </section>

            {/* Documents List */}
            <section className="flex flex-col gap-3">
              <h2 className="font-headline text-[20px] leading-7 font-semibold">Your Chapters</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {docs.map((doc) => {
                  const targetRoute =
                    doc.status === 'ready' ? `/map/${doc.id}` : `/processing/${doc.id}`;
                  return (
                    <Card
                      key={doc.id}
                      variant="interactive"
                      onClick={() => navigate(targetRoute)}
                      className="p-4 flex items-center justify-between gap-4"
                    >
                      <div className="flex items-center gap-3 min-w-0">
                        <div className="w-10 h-10 rounded-md bg-light-primary-tint dark:bg-dark-primary-tint text-light-on-primary-tint dark:text-dark-on-primary-tint flex items-center justify-center shrink-0">
                          <FileText className="w-5 h-5" aria-hidden="true" />
                        </div>
                        <div className="min-w-0">
                          <div className="font-medium text-[15px] truncate">{doc.title}</div>
                          <div className="text-[12px] text-light-on-surface-muted dark:text-dark-on-surface-muted tabular-nums">
                            {doc.subject ?? 'General'} · {doc.concept_count} concepts · {doc.status}
                          </div>
                        </div>
                      </div>
                      <Link
                        to={targetRoute}
                        onClick={(e) => e.stopPropagation()}
                        className="inline-flex items-center gap-1 text-[13px] font-medium text-light-on-primary-tint dark:text-dark-on-primary-tint hover:underline shrink-0"
                      >
                        <span>{doc.status === 'ready' ? 'Open Map' : 'Status'}</span>
                        <ArrowRight className="w-3.5 h-3.5" aria-hidden="true" />
                      </Link>
                    </Card>
                  );
                })}
              </div>
            </section>
          </>
        )}
      </div>
    </AppShell>
  );
}
