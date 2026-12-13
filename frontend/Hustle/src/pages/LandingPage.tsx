import { motion } from 'framer-motion';
import {
  AlertTriangle,
  ArrowRight,
  Play,
  Sparkles,
  Upload,
} from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { MasteryBadge } from '../components/MasteryBadge';
import { ThemeToggle } from '../components/ThemeToggle';
import { useToast } from '../lib/toastContext';
import { ApiError, demoLoad } from '../lib/api';

export function LandingPage() {
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [loadingDemo, setLoadingDemo] = useState(false);

  async function handleTryDemo() {
    setLoadingDemo(true);
    try {
      const res = await demoLoad();
      navigate(`/map/${res.document_id}`);
    } catch (err) {
      const message =
        err instanceof ApiError ? err.message : 'Could not load the demo chapter.';
      showToast({ message, variant: 'error' });
    } finally {
      setLoadingDemo(false);
    }
  }

  return (
    <div className="min-h-screen bg-light-background dark:bg-dark-background text-light-on-surface dark:text-dark-on-surface flex flex-col">
      <a
        href="#landing-main"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:px-4 focus:py-2 focus:rounded-md focus:bg-light-primary focus:text-light-on-primary focus:font-medium"
      >
        Skip to content
      </a>

      {/* Landing Header (no sidebar) */}
      <header className="sticky top-0 z-30 bg-light-background/90 dark:bg-dark-background/90 backdrop-blur-md border-b border-light-border dark:border-dark-border">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <Link
            to="/"
            className="flex items-center gap-2 rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-indigo"
          >
            <span className="w-9 h-9 rounded-md bg-[#141A2A] dark:bg-dark-surface-alt border border-light-border dark:border-dark-border flex items-center justify-center shrink-0">
              <img src="/logoForDark.png" alt="Hustle logo" className="w-6 h-6 object-contain" />
            </span>
            <span className="font-headline text-[20px] leading-7 font-semibold">Hustle</span>
          </Link>

          <nav aria-label="Primary" className="hidden md:flex items-center gap-8">
            <a
              href="#how-it-works"
              className="text-[13px] leading-[18px] font-medium text-light-on-surface-muted dark:text-dark-on-surface-muted hover:text-light-on-surface dark:hover:text-dark-on-surface transition-colors duration-state-change"
            >
              How it works
            </a>
            <Link
              to="/dashboard"
              className="text-[13px] leading-[18px] font-medium text-light-on-surface-muted dark:text-dark-on-surface-muted hover:text-light-on-surface dark:hover:text-dark-on-surface transition-colors duration-state-change"
            >
              Dashboard
            </Link>
          </nav>

          <div className="flex items-center gap-2">
            <ThemeToggle size="md" />
            <Link to="/upload">
              <Button variant="secondary" size="md">
                Upload PDF
              </Button>
            </Link>
            <Button variant="primary" size="md" loading={loadingDemo} onClick={handleTryDemo}>
              Try the demo
            </Button>
          </div>
        </div>
      </header>

      <main id="landing-main" className="flex-1">
        {/* Hero */}
        <section className="max-w-6xl mx-auto px-4 sm:px-6 py-12 lg:py-20 grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-12 items-center">
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.22 }}
            className="lg:col-span-6 flex flex-col gap-6"
          >
            <span className="self-start inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-light-primary-tint dark:bg-dark-primary-tint text-light-on-primary-tint dark:text-dark-on-primary-tint text-[13px] font-medium">
              <Sparkles className="w-3.5 h-3.5" aria-hidden="true" />
              Diagnostic AI Knowledge Map
            </span>

            <h1 className="font-headline text-[28px] leading-9 lg:text-[36px] lg:leading-[44px] font-bold tracking-tight">
              Don&apos;t just see what you got wrong. See why.
            </h1>

            <p className="text-[16px] leading-6 text-light-on-surface-muted dark:text-dark-on-surface-muted max-w-prose">
              Most study tools only mark answers wrong. Hustle maps every concept in your chapter,
              pinpoints the exact missing prerequisite underneath a mistake, and builds a focused
              revision path to fix it.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Button variant="primary" size="lg" loading={loadingDemo} onClick={handleTryDemo}>
                <Play className="w-4 h-4" aria-hidden="true" />
                Try the demo
              </Button>
              <Link to="/upload">
                <Button variant="secondary" size="lg">
                  <Upload className="w-4 h-4" aria-hidden="true" />
                  Upload a PDF
                </Button>
              </Link>
            </div>
          </motion.div>

          {/* Example Mini-Map */}
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.22, delay: 0.05 }}
            className="lg:col-span-6"
          >
            <Card className="p-6 shadow-lg flex flex-col gap-5">
              <div className="flex items-center justify-between gap-2 flex-wrap">
                <span className="text-[13px] leading-[18px] font-medium text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  Kinematics · Prerequisite Trace
                </span>
                <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-light-surface dark:bg-weak/15 border border-weak/60 text-light-weak dark:text-weak text-[13px] font-medium">
                  <AlertTriangle className="w-3.5 h-3.5 text-weak" aria-hidden="true" />
                  Root cause found
                </span>
              </div>

              <div className="bg-light-background dark:bg-dark-background border border-light-border dark:border-dark-border rounded-md p-4 flex flex-col gap-4">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div className="bg-light-surface dark:bg-dark-surface border border-mastered/60 rounded-md p-3 flex flex-col gap-2">
                    <MasteryBadge status="green" mastery={0.88} compact />
                    <span className="text-[14px] font-medium">Trigonometry</span>
                  </div>

                  <div className="bg-light-surface dark:bg-dark-surface border-2 border-weak rounded-md p-3 flex flex-col gap-2 shadow-sm">
                    <MasteryBadge status="red" mastery={0.32} compact />
                    <span className="text-[14px] font-medium">Vectors</span>
                  </div>

                  <div className="bg-light-surface dark:bg-dark-surface border border-learning/60 rounded-md p-3 flex flex-col gap-2">
                    <MasteryBadge status="yellow" mastery={0.41} compact />
                    <span className="text-[14px] font-medium">Projectile Motion</span>
                  </div>
                </div>

                <div className="flex flex-wrap items-center justify-center gap-2 pt-3 border-t border-light-border dark:border-dark-border text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  <span className="text-light-weak dark:text-weak font-medium">Vectors (32%)</span>
                  <ArrowRight className="w-3.5 h-3.5 text-weak" aria-hidden="true" />
                  <span>Vector Components</span>
                  <ArrowRight className="w-3.5 h-3.5 text-weak" aria-hidden="true" />
                  <span className="text-light-learning dark:text-learning font-medium">
                    Projectile Motion (41%)
                  </span>
                </div>
              </div>

              <p className="text-[13px] leading-[18px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                You missed Projectile Motion — our graph traced the real blocker two steps earlier
                to <strong className="text-light-on-surface dark:text-dark-on-surface">Vectors</strong>.
              </p>
            </Card>
          </motion.div>
        </section>

        {/* How it works */}
        <section
          id="how-it-works"
          className="max-w-6xl mx-auto px-4 sm:px-6 pb-16 pt-4 grid grid-cols-1 md:grid-cols-3 gap-4"
        >
          <Card className="p-6 flex flex-col gap-2">
            <span className="text-[13px] font-medium text-accent-indigo tabular-nums">01</span>
            <h2 className="font-headline text-[18px] leading-6 font-semibold">Upload a chapter</h2>
            <p className="text-[14px] leading-5 text-light-on-surface-muted dark:text-dark-on-surface-muted">
              Drop any text-based study PDF to extract concepts, prerequisites, and targeted checks.
            </p>
          </Card>

          <Card className="p-6 flex flex-col gap-2">
            <span className="text-[13px] font-medium text-accent-indigo tabular-nums">02</span>
            <h2 className="font-headline text-[18px] leading-6 font-semibold">
              Trace the root cause
            </h2>
            <p className="text-[14px] leading-5 text-light-on-surface-muted dark:text-dark-on-surface-muted">
              Wrong answers trigger prerequisite probes so you stop guessing and fix what actually broke.
            </p>
          </Card>

          <Card className="p-6 flex flex-col gap-2">
            <span className="text-[13px] font-medium text-accent-indigo tabular-nums">03</span>
            <h2 className="font-headline text-[18px] leading-6 font-semibold">
              Revise what matters
            </h2>
            <p className="text-[14px] leading-5 text-light-on-surface-muted dark:text-dark-on-surface-muted">
              Track mastery per concept, readiness estimates with coverage, and daily review tasks.
            </p>
          </Card>
        </section>
      </main>
    </div>
  );
}
