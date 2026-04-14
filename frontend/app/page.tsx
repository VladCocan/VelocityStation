import Link from 'next/link';

import { getAuthStatus, getBackendHealth } from '../lib/api';

export default async function LandingPage() {
  const [auth, health] = await Promise.all([getAuthStatus(), getBackendHealth()]);

  return (
    <main className="terminal-grid min-h-screen px-4 py-6 md:px-6 lg:px-8">
      <div className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-6">
        <header className="panel flex flex-col gap-5 px-6 py-6 md:flex-row md:items-center md:justify-between md:px-8">
          <div>
            <p className="text-xs uppercase tracking-[0.35em] text-vs-text-muted">
              VelocityStation
            </p>
            <h1 className="mt-3 max-w-3xl text-4xl font-medium tracking-tight md:text-6xl">
              Build EVE trade workflows around signal, not spreadsheet drag.
            </h1>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <Link
              href={auth.authenticated ? '/dashboard' : '/login'}
              className="rounded-md bg-vs-accent px-4 py-3 text-sm font-medium text-slate-950"
            >
              {auth.authenticated ? 'Open dashboard' : 'Log in'}
            </Link>
            {auth.authenticated && auth.user?.is_admin ? (
              <Link
                href="/admin"
                className="rounded-md border border-[color:var(--vs-border-strong)] px-4 py-3 text-sm"
              >
                Admin
              </Link>
            ) : null}
            <Link
              href={auth.authenticated ? '/account' : '/register'}
              className="rounded-md border border-[color:var(--vs-border-strong)] px-4 py-3 text-sm"
            >
              {auth.authenticated ? 'Account' : 'Create account'}
            </Link>
          </div>
        </header>

        <section className="grid gap-6 lg:grid-cols-[1.2fr_0.8fr]">
          <div className="panel px-6 py-7 md:px-8">
            <p className="text-sm leading-7 text-vs-text-secondary">
              The product surface now spans authenticated dashboards, linked
              character sync, route analytics, notifications, plan enforcement,
              and account flows. Backend health is{' '}
              <span className="font-data text-vs-highlight">
                {health?.status ?? 'unknown'}
              </span>
              .
            </p>
            <div className="mt-8 grid gap-4 md:grid-cols-3">
              {[
                {
                  title: 'Signals',
                  text: 'Opportunity rankings carry analytics, route history, and stronger alert criteria.',
                },
                {
                  title: 'Identity',
                  text: 'Session auth, onboarding state, billing entitlements, and account controls are active.',
                },
                {
                  title: 'Operations',
                  text: 'Linked characters, sync jobs, notifications, and worker orchestration share one model.',
                },
              ].map((feature) => (
                <div
                  key={feature.title}
                  className="rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-4"
                >
                  <p className="text-xs uppercase tracking-[0.2em] text-vs-text-muted">
                    {feature.title}
                  </p>
                  <p className="mt-3 text-sm leading-6 text-vs-text-primary">
                    {feature.text}
                  </p>
                </div>
              ))}
            </div>
          </div>

          <aside className="panel px-6 py-7">
            <p className="text-xs uppercase tracking-[0.3em] text-vs-text-muted">
              Plans
            </p>
            <div className="mt-5 space-y-4">
              <div className="rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-4">
                <p className="font-data text-2xl text-vs-text-primary">Free</p>
                <p className="mt-2 text-sm text-vs-text-secondary">
                  Up to 2 watchlists, 3 saved filters, 3 alert rules, and 1 linked character.
                </p>
              </div>
              <div className="rounded-lg border border-[color:var(--vs-border-strong)] bg-vs-highlight/10 px-4 py-4">
                <p className="font-data text-2xl text-vs-highlight">Pro</p>
                <p className="mt-2 text-sm text-vs-text-secondary">
                  More headroom for alerts, linked characters, and delivery channels.
                </p>
              </div>
            </div>
          </aside>
        </section>
      </div>
    </main>
  );
}