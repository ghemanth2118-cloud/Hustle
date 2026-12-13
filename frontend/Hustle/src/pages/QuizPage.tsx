import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Clock,
  Lightbulb,
  ListChecks,
  XCircle,
} from 'lucide-react';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { AppShell } from '../components/AppShell';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { MasteryBadge } from '../components/MasteryBadge';
import { ProgressBar } from '../components/ProgressBar';
import { Skeleton } from '../components/Skeleton';
import { EmptyState, ErrorState } from '../components/States';
import { ApiError, documentGraph, quizAnswer, quizStart, quizSummary } from '../lib/api';
import type {
  DifficultyLevel,
  QuizAnswerResponse,
  QuizMode,
  QuizProgress,
  QuizQuestion,
  QuizSummaryResponse,
} from '../lib/types';

const OPTION_LETTERS = ['A', 'B', 'C', 'D'] as const;

const MODE_LABELS: { value: QuizMode; label: string }[] = [
  { value: 'full', label: 'Full Chapter' },
  { value: 'unit', label: 'Unit Practice' },
  { value: 'weak', label: 'Weak Concepts' },
  { value: 'random', label: 'Random Mix' },
  { value: 'exam', label: 'Exam Prep' },
  { value: 'timed', label: 'Timed (10 min)' },
];

const DIFF_LABELS: { value: '' | DifficultyLevel; label: string }[] = [
  { value: '', label: 'All difficulties' },
  { value: 'beginner', label: 'Beginner' },
  { value: 'easy', label: 'Easy' },
  { value: 'intermediate', label: 'Intermediate' },
  { value: 'advanced', label: 'Advanced' },
  { value: 'expert', label: 'Expert' },
];

const QTYPE_LABEL: Record<string, string> = {
  mcq: 'Multiple Choice',
  multi_select: 'Multiple Select',
  true_false: 'True / False',
  fill_blank: 'Fill in the Blank',
  short_answer: 'Short Answer',
  numerical: 'Numerical',
  assertion_reason: 'Assertion & Reason',
  scenario: 'Scenario',
  matching: 'Match the Following',
  debugging: 'Error Identification',
};

function formatClock(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}:${String(s).padStart(2, '0')}`;
}

export function QuizPage() {
  const { docId } = useParams<{ docId: string }>();
  const documentId = Number(docId) || 1;
  const [searchParams] = useSearchParams();
  const focusConceptParam = searchParams.get('concept');
  const focusConceptId = focusConceptParam ? Number(focusConceptParam) || null : null;
  const navigate = useNavigate();

  const [mode, setMode] = useState<QuizMode>(focusConceptId ? 'topic' : 'full');
  const [unitName, setUnitName] = useState<string>('');
  const [difficultyFilter, setDifficultyFilter] = useState<'' | DifficultyLevel>('');
  const [availableUnits, setAvailableUnits] = useState<string[]>([]);
  const [secondsLeft, setSecondsLeft] = useState<number | null>(null);

  const [sessionId, setSessionId] = useState<number | null>(null);
  const [question, setQuestion] = useState<QuizQuestion | null>(null);
  const [progress, setProgress] = useState<QuizProgress>({ answered: 0, total: 10 });

  // Answer state across all formats
  const [selectedIdx, setSelectedIdx] = useState<number | null>(null);
  const [selectedIndices, setSelectedIndices] = useState<number[]>([]);
  const [textAnswer, setTextAnswer] = useState('');
  const [matchingPairs, setMatchingPairs] = useState<Record<string, string>>({});

  const [feedback, setFeedback] = useState<QuizAnswerResponse | null>(null);
  const [summary, setSummary] = useState<QuizSummaryResponse | null>(null);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [loadingSummary, setLoadingSummary] = useState(false);
  const [errorCode, setErrorCode] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const [reloadKey, setReloadKey] = useState(0);
  const questionStartRef = useRef<number>(0);

  // Fetch unit names for selector
  useEffect(() => {
    let active = true;
    documentGraph(documentId)
      .then((res) => {
        if (!active) return;
        const units = Array.from(
          new Set(res.nodes.map((n) => n.unit_name).filter((u): u is string => Boolean(u)))
        );
        setAvailableUnits(units);
      })
      .catch(() => {
        // Ignore graph metadata errors here
      });
    return () => {
      active = false;
    };
  }, [documentId]);

  const resetAnswerInputs = useCallback(() => {
    setSelectedIdx(null);
    setSelectedIndices([]);
    setTextAnswer('');
    setMatchingPairs({});
  }, []);

  const startSession = useCallback(() => {
    setLoading(true);
    setErrorCode(null);
    setErrorMessage(null);
    setFeedback(null);
    setSummary(null);
    resetAnswerInputs();
    setReloadKey((k) => k + 1);
  }, [resetAnswerInputs]);

  useEffect(() => {
    let cancelled = false;
    const activeMode: QuizMode = focusConceptId ? 'topic' : mode;
    quizStart({
      document_id: documentId,
      concept_id: focusConceptId,
      mode: activeMode,
      unit_name: activeMode === 'unit' && unitName ? unitName : null,
      difficulty_filter: difficultyFilter || null,
      time_limit_seconds: activeMode === 'timed' ? 600 : null,
    }).then(
      (res) => {
        if (cancelled) return;
        setSessionId(res.session_id);
        setQuestion(res.question);
        setProgress(res.progress);
        setSecondsLeft(res.time_limit_seconds ?? null);
        setFeedback(null);
        setSummary(null);
        resetAnswerInputs();
        setErrorCode(null);
        setErrorMessage(null);
        setLoading(false);
        questionStartRef.current = performance.now();
      },
      (err: unknown) => {
        if (cancelled) return;
        if (err instanceof ApiError) {
          setErrorCode(err.code);
          setErrorMessage(err.message);
        } else {
          setErrorCode('INTERNAL_ERROR');
          setErrorMessage('Could not start the quiz. Please try again.');
        }
        setLoading(false);
      }
    );
    return () => {
      cancelled = true;
    };
  }, [documentId, focusConceptId, mode, unitName, difficultyFilter, reloadKey, resetAnswerInputs]);

  // Countdown timer for timed mode
  useEffect(() => {
    if (secondsLeft == null || secondsLeft <= 0 || summary) return;
    const id = window.setInterval(() => {
      setSecondsLeft((prev) => (prev != null && prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => window.clearInterval(id);
  }, [secondsLeft, summary]);

  const qtype = question?.question_type || 'mcq';

  const canSubmit = useMemo(() => {
    if (!question || submitting || feedback) return false;
    if (qtype === 'multi_select') return selectedIndices.length > 0;
    if (qtype === 'fill_blank' || qtype === 'short_answer' || qtype === 'numerical') {
      return textAnswer.trim().length > 0;
    }
    if (qtype === 'matching') {
      const prompts = question.matching_prompts ?? [];
      return prompts.length > 0 && prompts.every((p) => Boolean(matchingPairs[p]));
    }
    return selectedIdx != null;
  }, [question, submitting, feedback, qtype, selectedIndices, textAnswer, matchingPairs, selectedIdx]);

  const handleSubmit = useCallback(async () => {
    if (sessionId == null || !question || !canSubmit) return;
    setSubmitting(true);
    setErrorCode(null);
    setErrorMessage(null);

    const elapsedMs = Math.max(100, Math.round(performance.now() - questionStartRef.current));

    try {
      const res = await quizAnswer({
        session_id: sessionId,
        question_id: question.id,
        chosen_idx:
          qtype === 'multi_select' || qtype === 'fill_blank' || qtype === 'short_answer' || qtype === 'numerical' || qtype === 'matching'
            ? null
            : selectedIdx,
        chosen_indices: qtype === 'multi_select' ? selectedIndices : null,
        text_answer:
          qtype === 'fill_blank' || qtype === 'short_answer' || qtype === 'numerical'
            ? textAnswer.trim()
            : null,
        matching_pairs: qtype === 'matching' ? matchingPairs : null,
        time_taken_ms: elapsedMs,
      });
      setFeedback(res);
      setProgress(res.progress);
    } catch (err) {
      if (err instanceof ApiError) {
        setErrorCode(err.code);
        setErrorMessage(err.message);
      } else {
        setErrorCode('INTERNAL_ERROR');
        setErrorMessage('Failed to submit answer. Please try again.');
      }
    } finally {
      setSubmitting(false);
    }
  }, [sessionId, question, canSubmit, qtype, selectedIdx, selectedIndices, textAnswer, matchingPairs]);

  const handleNext = useCallback(async () => {
    if (!feedback || sessionId == null) return;

    if (feedback.finished || !feedback.next_question || secondsLeft === 0) {
      setLoadingSummary(true);
      try {
        const sum = await quizSummary(sessionId);
        setSummary(sum);
      } catch (err) {
        setErrorCode(err instanceof ApiError ? err.code : 'INTERNAL_ERROR');
        setErrorMessage(
          err instanceof ApiError ? err.message : 'Could not load quiz summary.'
        );
      } finally {
        setLoadingSummary(false);
      }
      return;
    }

    setQuestion(feedback.next_question);
    setFeedback(null);
    resetAnswerInputs();
    questionStartRef.current = performance.now();
  }, [feedback, sessionId, secondsLeft, resetAnswerInputs]);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (loading || summary || errorMessage) return;
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      const target = e.target as HTMLElement | null;
      if (target && (target.tagName === 'INPUT' || target.tagName === 'SELECT' || target.tagName === 'TEXTAREA')) {
        if (e.key === 'Enter' && !feedback && canSubmit) {
          e.preventDefault();
          void handleSubmit();
        }
        return;
      }

      if (!feedback && qtype !== 'multi_select' && ['1', '2', '3', '4'].includes(e.key)) {
        const idx = Number(e.key) - 1;
        if (question && idx < question.options.length) {
          setSelectedIdx(idx);
        }
        return;
      }

      if (e.key === 'Enter') {
        if (target && target.tagName === 'BUTTON') return;
        if (!feedback && canSubmit) {
          e.preventDefault();
          void handleSubmit();
        } else if (feedback) {
          e.preventDefault();
          void handleNext();
        }
      }
    }

    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [loading, summary, errorMessage, feedback, question, qtype, canSubmit, handleSubmit, handleNext]);

  const pct = progress.total > 0 ? (progress.answered / progress.total) * 100 : 0;
  const currentQuestionNum = feedback
    ? progress.answered
    : Math.min(progress.total, progress.answered + 1);

  return (
    <AppShell docId={documentId}>
      <div className="p-4 sm:p-8 max-w-6xl w-full mx-auto flex flex-col gap-5">
        {/* Mode & Filter Bar */}
        {!focusConceptId && !summary && (
          <Card className="p-3.5 flex items-center justify-between gap-3 flex-wrap">
            <div className="flex items-center gap-2 flex-wrap">
              <select
                aria-label="Quiz mode"
                value={mode}
                onChange={(e) => setMode(e.target.value as QuizMode)}
                className="h-8 px-2.5 rounded-md border border-light-border dark:border-dark-border bg-light-background dark:bg-dark-background text-[13px] font-medium"
              >
                {MODE_LABELS.map((m) => (
                  <option key={m.value} value={m.value}>
                    {m.label}
                  </option>
                ))}
              </select>

              {mode === 'unit' && availableUnits.length > 0 && (
                <select
                  aria-label="Select unit"
                  value={unitName}
                  onChange={(e) => setUnitName(e.target.value)}
                  className="h-8 px-2.5 rounded-md border border-light-border dark:border-dark-border bg-light-background dark:bg-dark-background text-[13px]"
                >
                  <option value="">All units</option>
                  {availableUnits.map((u) => (
                    <option key={u} value={u}>
                      {u}
                    </option>
                  ))}
                </select>
              )}

              <select
                aria-label="Difficulty filter"
                value={difficultyFilter}
                onChange={(e) => setDifficultyFilter(e.target.value as '' | DifficultyLevel)}
                className="h-8 px-2.5 rounded-md border border-light-border dark:border-dark-border bg-light-background dark:bg-dark-background text-[13px]"
              >
                {DIFF_LABELS.map((d) => (
                  <option key={d.value} value={d.value}>
                    {d.label}
                  </option>
                ))}
              </select>
            </div>

            {secondsLeft != null && (
              <span
                className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[13px] font-medium tabular-nums ${
                  secondsLeft <= 60
                    ? 'bg-weak/15 text-light-weak dark:text-weak'
                    : 'bg-light-surface-alt dark:bg-dark-surface-alt'
                }`}
              >
                <Clock className="w-3.5 h-3.5" aria-hidden="true" />
                {formatClock(secondsLeft)}
              </span>
            )}
          </Card>
        )}

        {loading ? (
          <div className="max-w-2xl w-full mx-auto flex flex-col gap-4">
            <Skeleton variant="text" className="w-40" />
            <Skeleton variant="card" className="h-72" />
          </div>
        ) : errorMessage ? (
          <div className="max-w-xl w-full mx-auto flex flex-col gap-3">
            <ErrorState
              title={errorCode === 'NOT_READY' ? 'Document still processing' : 'Quiz error'}
              message={errorMessage}
              onRetry={
                errorCode === 'NOT_READY'
                  ? () => navigate(`/processing/${documentId}`)
                  : startSession
              }
              retryLabel={errorCode === 'NOT_READY' ? 'Check processing status' : 'Retry'}
            />
          </div>
        ) : summary ? (
          <Card className="max-w-xl w-full mx-auto p-6 sm:p-8 shadow-lg flex flex-col gap-6">
            <div className="flex items-center justify-between gap-4 pb-4 border-b border-light-border dark:border-dark-border">
              <div>
                <h1 className="font-headline text-[24px] leading-8 font-semibold tabular-nums">
                  {summary.score.correct} / {summary.score.total} correct
                </h1>
                <p className="text-[14px] leading-5 text-light-on-surface-muted dark:text-dark-on-surface-muted tabular-nums">
                  {summary.concepts_tested} concepts tested
                </p>
              </div>
              <span className="px-3 py-1 rounded-full bg-light-primary-tint dark:bg-dark-primary-tint text-light-on-primary-tint dark:text-dark-on-primary-tint text-[13px] font-medium">
                Quiz complete
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="bg-light-background dark:bg-dark-background border border-light-border dark:border-dark-border rounded-md p-4 flex flex-col gap-2">
                <span className="text-[13px] font-medium text-light-weak dark:text-weak flex items-center gap-1.5">
                  <AlertTriangle className="w-4 h-4" aria-hidden="true" />
                  Newly weak
                </span>
                {summary.newly_red.length > 0 ? (
                  <ul className="flex flex-col gap-1 text-[14px]">
                    {summary.newly_red.map((item) => (
                      <li key={item.id} className="tabular-nums break-words">
                        {item.name} ({Math.round(item.mastery * 100)}%)
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                    None dropped to weak.
                  </p>
                )}
              </div>

              <div className="bg-light-background dark:bg-dark-background border border-light-border dark:border-dark-border rounded-md p-4 flex flex-col gap-2">
                <span className="text-[13px] font-medium text-light-mastered dark:text-mastered flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4" aria-hidden="true" />
                  Improved
                </span>
                {summary.improved.length > 0 ? (
                  <ul className="flex flex-col gap-1 text-[14px]">
                    {summary.improved.map((item) => (
                      <li key={item.id} className="tabular-nums break-words">
                        {item.name} ({Math.round(item.before * 100)}% →{' '}
                        {Math.round(item.after * 100)}%)
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                    Keep practicing to raise concept scores.
                  </p>
                )}
              </div>
            </div>

            <div className="flex flex-col sm:flex-row gap-3 pt-2">
              <Button
                variant="primary"
                className="flex-1"
                onClick={() => navigate(`/map/${documentId}`)}
              >
                See knowledge map
              </Button>
              <Button
                variant="secondary"
                className="flex-1"
                onClick={() => navigate(`/gaps/${documentId}`)}
              >
                See gaps
              </Button>
              <Button variant="ghost" className="flex-1" onClick={startSession}>
                New Quiz
              </Button>
            </div>
          </Card>
        ) : !question ? (
          <div className="max-w-xl w-full mx-auto">
            <EmptyState
              icon={ListChecks}
              message="No questions are available for this document yet."
              actionLabel="Back to Knowledge Map"
              onAction={() => navigate(`/map/${documentId}`)}
            />
          </div>
        ) : (
          <div className="flex flex-col lg:flex-row gap-6 items-start">
            {/* Main Question Area */}
            <div className="flex-1 w-full max-w-2xl mx-auto flex flex-col gap-5">
              <div className="flex flex-col gap-2">
                <div className="flex items-center justify-between gap-2 flex-wrap">
                  <span className="text-[13px] leading-[18px] font-medium text-light-on-surface-muted dark:text-dark-on-surface-muted tabular-nums">
                    Question {currentQuestionNum} of {progress.total}
                  </span>
                  <div className="flex items-center gap-1.5 flex-wrap">
                    <span className="px-2 py-0.5 rounded-full bg-light-surface-alt dark:bg-dark-surface-alt text-[12px] font-medium capitalize">
                      {question.difficulty_label ?? `Level ${question.difficulty}`}
                    </span>
                    <span className="px-2 py-0.5 rounded-full bg-light-surface-alt dark:bg-dark-surface-alt text-[12px] font-medium">
                      {QTYPE_LABEL[qtype] ?? qtype}
                    </span>
                    <span className="px-2.5 py-0.5 rounded-full bg-light-primary-tint dark:bg-dark-primary-tint text-light-on-primary-tint dark:text-dark-on-primary-tint text-[12px] font-medium max-w-full truncate">
                      {question.concept_name}
                    </span>
                  </div>
                </div>
                <ProgressBar value={pct} label="Quiz progress" />
              </div>

              <Card className="p-6 flex flex-col gap-5">
                <div className="flex flex-col gap-1">
                  <h1 className="font-headline text-[20px] leading-7 font-semibold break-words">
                    {question.text}
                  </h1>
                  {question.source_page != null && (
                    <span className="text-[12px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                      Source: Page {question.source_page}
                    </span>
                  )}
                </div>

                {/* Format-specific answer input */}
                {qtype === 'fill_blank' || qtype === 'short_answer' || qtype === 'numerical' ? (
                  <div className="flex flex-col gap-2">
                    <label htmlFor="text-answer-input" className="text-[13px] font-medium">
                      {qtype === 'numerical' ? 'Enter numerical value' : 'Your answer'}
                    </label>
                    <input
                      id="text-answer-input"
                      type="text"
                      disabled={Boolean(feedback) || submitting}
                      value={textAnswer}
                      onChange={(e) => setTextAnswer(e.target.value)}
                      placeholder={
                        qtype === 'numerical'
                          ? 'e.g. 9.8 or 45'
                          : 'Type your answer...'
                      }
                      className="h-11 px-3.5 rounded-md border border-light-border dark:border-dark-border bg-light-background dark:bg-dark-background text-[15px] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-indigo"
                    />
                  </div>
                ) : qtype === 'matching' && question.matching_prompts && question.matching_choices ? (
                  <div className="flex flex-col gap-3">
                    {question.matching_prompts.map((prompt) => (
                      <div
                        key={prompt}
                        className="p-3 rounded-md border border-light-border dark:border-dark-border bg-light-background dark:bg-dark-background flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                      >
                        <span className="text-[14px] font-medium">{prompt}</span>
                        <select
                          disabled={Boolean(feedback) || submitting}
                          value={matchingPairs[prompt] ?? ''}
                          onChange={(e) =>
                            setMatchingPairs((prev) => ({ ...prev, [prompt]: e.target.value }))
                          }
                          className="h-9 px-2.5 rounded-md border border-light-border dark:border-dark-border bg-light-surface dark:bg-dark-surface text-[13px] max-w-xs"
                        >
                          <option value="">Select match...</option>
                          {question.matching_choices!.map((choice) => (
                            <option key={choice} value={choice}>
                              {choice}
                            </option>
                          ))}
                        </select>
                      </div>
                    ))}
                  </div>
                ) : qtype === 'multi_select' ? (
                  <div role="group" aria-label="Select all that apply" className="flex flex-col gap-2.5">
                    {question.options.map((opt, idx) => {
                      const isChecked = selectedIndices.includes(idx);
                      return (
                        <button
                          key={idx}
                          type="button"
                          disabled={Boolean(feedback) || submitting}
                          onClick={() =>
                            setSelectedIndices((prev) =>
                              prev.includes(idx) ? prev.filter((i) => i !== idx) : [...prev, idx]
                            )
                          }
                          className={`w-full text-left p-4 rounded-md flex items-center gap-3 transition-colors duration-state-change cursor-pointer disabled:cursor-default ${
                            isChecked
                              ? 'border-2 border-accent-indigo bg-light-primary-tint/40 dark:bg-dark-primary-tint/50'
                              : 'border border-light-border dark:border-dark-border bg-light-background dark:bg-dark-background hover:border-accent-indigo'
                          }`}
                        >
                          <span
                            className={`w-5 h-5 rounded-sm border flex items-center justify-center text-[12px] shrink-0 ${
                              isChecked
                                ? 'bg-accent-indigo border-accent-indigo text-white font-semibold'
                                : 'border-light-border dark:border-dark-border'
                            }`}
                          >
                            {isChecked ? '✓' : ''}
                          </span>
                          <span className="text-[15px] leading-6 break-words">{opt}</span>
                        </button>
                      );
                    })}
                  </div>
                ) : (
                  <div
                    role="radiogroup"
                    aria-label="Answer options"
                    className="flex flex-col gap-2.5"
                  >
                    {question.options.map((opt, idx) => {
                      const isSelected = selectedIdx === idx;
                      const isCorrectOption = feedback?.correct_idx === idx;
                      const isChosenWrong = feedback && isSelected && !feedback.is_correct;

                      let cardClasses =
                        'border border-light-border dark:border-dark-border bg-light-background dark:bg-dark-background hover:border-accent-indigo';
                      let pillClasses =
                        'border border-light-border dark:border-dark-border text-light-on-surface-muted dark:text-dark-on-surface-muted';

                      if (feedback) {
                        if (isCorrectOption) {
                          cardClasses = 'border-2 border-mastered bg-mastered/10';
                          pillClasses = 'bg-mastered text-white font-semibold';
                        } else if (isChosenWrong) {
                          cardClasses = 'border-2 border-weak bg-weak/10';
                          pillClasses = 'bg-weak text-white font-semibold';
                        }
                      } else if (isSelected) {
                        cardClasses =
                          'border-2 border-accent-indigo bg-light-primary-tint/40 dark:bg-dark-primary-tint/50';
                        pillClasses = 'bg-accent-indigo text-white font-semibold';
                      }

                      return (
                        <button
                          key={idx}
                          type="button"
                          role="radio"
                          aria-checked={isSelected}
                          disabled={Boolean(feedback) || submitting}
                          onClick={() => setSelectedIdx(idx)}
                          className={`w-full text-left p-4 rounded-md flex items-center justify-between gap-3 transition-colors duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-indigo cursor-pointer disabled:cursor-default ${cardClasses}`}
                        >
                          <div className="flex items-center gap-3 min-w-0">
                            <span
                              className={`w-6 h-6 rounded-full flex items-center justify-center text-[12px] shrink-0 ${pillClasses}`}
                            >
                              {OPTION_LETTERS[idx] ?? idx + 1}
                            </span>
                            <span className="text-[15px] leading-6 break-words">{opt}</span>
                          </div>

                          {feedback && isCorrectOption && (
                            <CheckCircle2
                              className="w-5 h-5 text-mastered shrink-0"
                              aria-hidden="true"
                            />
                          )}
                          {feedback && isChosenWrong && (
                            <XCircle className="w-5 h-5 text-weak shrink-0" aria-hidden="true" />
                          )}
                        </button>
                      );
                    })}
                  </div>
                )}

                <div className="flex items-center justify-between gap-3 pt-2">
                  <span className="text-[12px] text-light-on-surface-muted dark:text-dark-on-surface-muted hidden sm:inline">
                    Tip: press 1–4 to pick, Enter to continue
                  </span>
                  {!feedback ? (
                    <Button
                      variant="primary"
                      size="md"
                      loading={submitting}
                      disabled={!canSubmit}
                      onClick={handleSubmit}
                      className="ml-auto"
                    >
                      Submit Answer
                    </Button>
                  ) : (
                    <Button
                      variant="primary"
                      size="md"
                      loading={loadingSummary}
                      onClick={handleNext}
                      className="ml-auto"
                    >
                      {feedback.finished || secondsLeft === 0 ? 'View Summary' : 'Next Question'}
                    </Button>
                  )}
                </div>
              </Card>
            </div>

            {/* Diagnosis / Feedback Panel */}
            {feedback && (
              <aside aria-live="polite" className="w-full lg:w-[360px] shrink-0">
                <Card className="p-5 bg-light-surface/95 dark:bg-dark-surface/95 backdrop-blur-md flex flex-col gap-4 shadow-lg">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      {feedback.is_correct ? (
                        <CheckCircle2
                          className="w-5 h-5 text-mastered shrink-0"
                          aria-hidden="true"
                        />
                      ) : (
                        <AlertTriangle className="w-5 h-5 text-weak shrink-0" aria-hidden="true" />
                      )}
                      <h2 className="font-headline text-[18px] leading-6 font-semibold">
                        {feedback.is_correct ? 'Correct' : "Let's check why"}
                      </h2>
                    </div>
                    <MasteryBadge
                      status={feedback.mastery.status}
                      mastery={feedback.mastery.after}
                      compact
                    />
                  </div>

                  {feedback.correct_answer_text && !feedback.is_correct && (
                    <div className="text-[13px] rounded-md bg-mastered/10 border border-mastered/40 px-3 py-2">
                      <strong>Correct answer:</strong> {feedback.correct_answer_text}
                    </div>
                  )}

                  <div className="text-[13px] leading-[18px] text-light-on-surface-muted dark:text-dark-on-surface-muted tabular-nums">
                    Concept mastery: {Math.round(feedback.mastery.before * 100)}% →{' '}
                    <strong className="text-light-on-surface dark:text-dark-on-surface">
                      {Math.round(feedback.mastery.after * 100)}%
                    </strong>
                  </div>

                  <p className="text-[14px] leading-5 text-light-on-surface dark:text-dark-on-surface">
                    {feedback.explanation}
                  </p>

                  {feedback.misconception && (
                    <div className="bg-light-background dark:bg-dark-background border border-light-border dark:border-dark-border rounded-md p-3.5 flex items-start gap-2.5">
                      <Lightbulb
                        className="w-4 h-4 text-accent-cyan shrink-0 mt-0.5"
                        aria-hidden="true"
                      />
                      <p className="text-[13px] leading-[18px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                        {feedback.misconception}
                      </p>
                    </div>
                  )}

                  {feedback.recommended_action && (
                    <div className="text-[12px] leading-5 text-light-on-surface-muted dark:text-dark-on-surface-muted border-t border-light-border dark:border-dark-border pt-2.5">
                      <strong className="text-light-on-surface dark:text-dark-on-surface">
                        Recommended next step:
                      </strong>{' '}
                      {feedback.recommended_action}
                    </div>
                  )}

                  {feedback.root_cause && (
                    <div className="flex flex-col gap-3 pt-2 border-t border-light-border dark:border-dark-border">
                      <div className="bg-weak/10 border border-weak/50 rounded-md p-3.5 flex items-center justify-between gap-2">
                        <div className="min-w-0">
                          <div className="text-[12px] font-medium text-light-weak dark:text-weak">
                            Root cause found
                          </div>
                          <div className="font-headline text-[16px] leading-6 font-semibold break-words">
                            {feedback.root_cause.name}
                          </div>
                        </div>
                        <MasteryBadge
                          status={feedback.root_cause.status}
                          mastery={feedback.root_cause.mastery}
                          compact
                        />
                      </div>

                      <div className="flex flex-col gap-1.5">
                        <span className="text-[12px] font-medium text-light-on-surface-muted dark:text-dark-on-surface-muted">
                          Prerequisite trace
                        </span>
                        <div className="flex flex-wrap items-center gap-1.5 text-[12px]">
                          {feedback.root_cause.path.map((step, i) => (
                            <span key={step.id} className="inline-flex items-center gap-1.5">
                              <span
                                className={`px-2 py-1 rounded-sm border ${
                                  i === 0
                                    ? 'border-weak text-light-weak dark:text-weak font-medium'
                                    : 'border-light-border dark:border-dark-border text-light-on-surface dark:text-dark-on-surface'
                                }`}
                              >
                                {step.name}
                              </span>
                              {i < feedback.root_cause!.path.length - 1 && (
                                <ArrowRight
                                  className="w-3.5 h-3.5 text-light-on-surface-muted dark:text-dark-on-surface-muted shrink-0"
                                  aria-hidden="true"
                                />
                              )}
                            </span>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}
                </Card>
              </aside>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}
