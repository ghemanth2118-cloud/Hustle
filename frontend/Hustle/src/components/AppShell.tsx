import {
  AlertTriangle,
  Calendar,
  Home,
  ListChecks,
  Network,
  Upload,
} from 'lucide-react';
import type { ReactNode } from 'react';
import { Link, NavLink, useParams } from 'react-router-dom';
import { ThemeToggle } from './ThemeToggle';

export interface AppShellProps {
  children: ReactNode;
  docId?: number;
}

export function AppShell({ children, docId }: AppShellProps) {
  const params = useParams<{ docId?: string }>();
  const activeDocId = docId ?? (params.docId ? Number(params.docId) || 1 : 1);

  const navItems = [
    { label: 'Dashboard', to: '/dashboard', icon: Home },
    { label: 'Map', to: `/map/${activeDocId}`, icon: Network },
    { label: 'Quiz', to: `/quiz/${activeDocId}`, icon: ListChecks },
    { label: 'Gaps', to: `/gaps/${activeDocId}`, icon: AlertTriangle },
    { label: 'Revision', to: '/revision', icon: Calendar },
  ];

  return (
    <div className="min-h-screen bg-light-background dark:bg-dark-background text-light-on-surface dark:text-dark-on-surface flex flex-col lg:flex-row">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:px-4 focus:py-2 focus:rounded-md focus:bg-light-primary focus:text-light-on-primary focus:font-medium"
      >
        Skip to content
      </a>

      {/* Desktop Sidebar (240px) */}
      <aside className="hidden lg:flex w-60 shrink-0 min-h-screen sticky top-0 max-h-screen bg-light-surface dark:bg-dark-surface border-r border-light-border dark:border-dark-border flex-col justify-between p-4">
        <div className="flex flex-col gap-8">
          <div className="flex items-center justify-between px-2 pt-1">
            <Link
              to="/"
              className="flex items-center gap-2 rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-indigo"
            >
              <span className="w-9 h-9 rounded-md bg-[#141A2A] dark:bg-dark-surface-alt border border-light-border dark:border-dark-border flex items-center justify-center shrink-0">
                <img src="/logoForDark.png" alt="Hustle logo" className="w-6 h-6 object-contain" />
              </span>
              <span className="font-headline text-[20px] leading-7 font-semibold">Hustle</span>
            </Link>
            <ThemeToggle size="sm" />
          </div>

          <nav aria-label="Main navigation" className="flex flex-col gap-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.label}
                  to={item.to}
                  className={({ isActive }) =>
                    `relative h-10 px-4 rounded-md flex items-center gap-2.5 text-[13px] leading-[18px] font-medium transition-colors duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-indigo ${
                      isActive
                        ? 'bg-light-primary-tint dark:bg-dark-primary-tint text-light-on-primary-tint dark:text-dark-on-primary-tint'
                        : 'text-light-on-surface-muted dark:text-dark-on-surface-muted hover:bg-light-surface-alt dark:hover:bg-dark-surface-alt hover:text-light-on-surface dark:hover:text-dark-on-surface'
                    }`
                  }
                >
                  {({ isActive }) => (
                    <>
                      {isActive && (
                        <span
                          className="absolute left-0 top-1.5 bottom-1.5 w-1 bg-accent-indigo rounded-r-full"
                          aria-hidden="true"
                        />
                      )}
                      <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                      <span>{item.label}</span>
                    </>
                  )}
                </NavLink>
              );
            })}
          </nav>

          <Link
            to="/upload"
            className="h-10 px-4 rounded-md border border-light-border dark:border-dark-border text-light-on-surface dark:text-dark-on-surface hover:border-accent-indigo flex items-center gap-2 text-[13px] leading-[18px] font-medium transition-colors duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-indigo"
          >
            <Upload className="w-4 h-4 text-accent-indigo shrink-0" aria-hidden="true" />
            <span>Upload PDF</span>
          </Link>
        </div>

        <div className="p-2.5 rounded-md bg-light-surface-alt dark:bg-dark-surface-alt border border-light-border dark:border-dark-border flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-full bg-light-primary-tint dark:bg-dark-primary-tint text-light-on-primary-tint dark:text-dark-on-primary-tint flex items-center justify-center text-[13px] font-medium shrink-0">
            AS
          </div>
          <div className="flex flex-col min-w-0">
            <span className="text-[13px] leading-[18px] font-medium truncate">Demo Student</span>
            <span className="text-[12px] leading-4 text-light-on-surface-muted dark:text-dark-on-surface-muted truncate">
              Kinematics
            </span>
          </div>
        </div>
      </aside>

      {/* Mobile Top Header */}
      <header className="lg:hidden sticky top-0 z-30 h-14 px-4 bg-light-surface/95 dark:bg-dark-surface/95 backdrop-blur-md border-b border-light-border dark:border-dark-border flex items-center justify-between gap-2">
        <Link to="/" className="flex items-center gap-2">
          <span className="w-8 h-8 rounded-md bg-[#141A2A] dark:bg-dark-surface-alt border border-light-border dark:border-dark-border flex items-center justify-center shrink-0">
            <img src="/logoForDark.png" alt="Hustle logo" className="w-5 h-5 object-contain" />
          </span>
          <span className="font-headline text-[18px] leading-6 font-semibold">Hustle</span>
        </Link>
        <div className="flex items-center gap-2">
          <Link
            to="/upload"
            aria-label="Upload PDF"
            className="h-8 px-3 rounded-md border border-light-border dark:border-dark-border text-[13px] font-medium inline-flex items-center gap-1.5"
          >
            <Upload className="w-3.5 h-3.5 text-accent-indigo" aria-hidden="true" />
            <span>Upload</span>
          </Link>
          <ThemeToggle size="sm" />
        </div>
      </header>

      {/* Main Content */}
      <main id="main-content" className="flex-1 min-w-0 pb-20 lg:pb-0">
        {children}
      </main>

      {/* Mobile Bottom Tab Bar (5 items) */}
      <nav
        aria-label="Mobile navigation"
        className="lg:hidden fixed bottom-0 inset-x-0 z-30 h-16 bg-light-surface/95 dark:bg-dark-surface/95 backdrop-blur-md border-t border-light-border dark:border-dark-border grid grid-cols-5"
      >
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.label}
              to={item.to}
              className={({ isActive }) =>
                `flex flex-col items-center justify-center gap-1 text-[11px] leading-4 font-medium transition-colors duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-accent-indigo ${
                  isActive
                    ? 'text-light-on-primary-tint dark:text-dark-on-primary-tint'
                    : 'text-light-on-surface-muted dark:text-dark-on-surface-muted'
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>
    </div>
  );
}
