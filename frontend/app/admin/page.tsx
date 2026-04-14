import Link from 'next/link';
import { redirect } from 'next/navigation';

import { logoutAction } from '../auth-actions';
import { getAdminEsiConfigCheck, getAdminEsiStatus, getAdminOverview, getAuthStatus } from '../../lib/api';
import { formatTimestamp } from '../../lib/format';

export default async function AdminPage() {
  const auth = await getAuthStatus();
  if (!auth.authenticated || !auth.user) {
    redirect('/login');
  }
  if (!auth.user.is_admin) {
    redirect('/dashboard');
  }

  const [overview, esiConfig, esiStatus] = await Promise.all([
    getAdminOverview(),
    getAdminEsiConfigCheck(),
    getAdminEsiStatus(),
  ]);

  if (!overview) {
    redirect('/dashboard');
  }

  return (
    <main className="terminal-grid min-h-screen px-4 py-6 md:px-6 lg:px-8">
      <div className="mx-auto flex max-w-7xl flex-col gap-6 pb-8">
        <header className="panel flex flex-col gap-5 px-6 py-6 md:flex-row md:items-center md:justify-between md:px-8">
          <div>
            <p className="text-xs uppercase tracking-[0.35em] text-vs-text-muted">Admin</p>
            <h1 className="mt-3 text-4xl font-medium tracking-tight md:text-5xl">Operations control surface.</h1>
            <p className="mt-3 text-sm text-vs-text-secondary">Signed in as {auth.user.email} with admins group access.</p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link href="/dashboard" className="rounded-md border border-[color:var(--vs-border-strong)] px-4 py-3 text-sm">Dashboard</Link>
            <Link href="/account" className="rounded-md border border-[color:var(--vs-border-strong)] px-4 py-3 text-sm">Account</Link>
            <form action={logoutAction}>
              <button className="rounded-md bg-vs-accent px-4 py-3 text-sm font-medium text-slate-950">Log out</button>
            </form>
          </div>
        </header>

        <section className="grid gap-6 md:grid-cols-2 xl:grid-cols-4">
          {[
            ['Users', overview.total_users],
            ['Admins', overview.admin_users],
            ['Active sessions', overview.active_sessions],
            ['Pending notifications', overview.pending_notifications],
          ].map(([label, value]) => (
            <article key={label} className="panel px-6 py-6">
              <p className="text-xs uppercase tracking-[0.2em] text-vs-text-muted">{label}</p>
              <p className="mt-4 font-data text-3xl text-vs-highlight">{value}</p>
            </article>
          ))}
        </section>

        <section className="grid gap-6 xl:grid-cols-[1.1fr_0.9fr]">
          <section className="panel px-6 py-6 md:px-8">
            <p className="text-xs uppercase tracking-[0.2em] text-vs-text-muted">Recent users</p>
            <div className="mt-5 space-y-3">
              {overview.recent_users.map((user) => (
                <div key={user.id} className="rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-4">
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <p className="text-sm text-vs-text-primary">{user.display_name}</p>
                      <p className="text-xs text-vs-text-secondary">{user.email}</p>
                    </div>
                    <div className="text-right text-xs text-vs-text-secondary">
                      <p>{user.groups.length > 0 ? user.groups.join(', ') : 'no groups'}</p>
                      <p className="mt-1">{user.is_active ? 'active' : 'inactive'} · {formatTimestamp(user.created_at)}</p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </section>

          <div className="space-y-6">
            <section className="panel px-6 py-6">
              <p className="text-xs uppercase tracking-[0.2em] text-vs-text-muted">System</p>
              <div className="mt-5 grid gap-3 text-sm text-vs-text-secondary">
                <div className="rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-4">Active users: {overview.active_users}</div>
                <div className="rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-4">Linked characters: {overview.linked_characters}</div>
                <div className="rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-4">Active subscriptions: {overview.active_subscriptions}</div>
              </div>
            </section>

            <section className="panel px-6 py-6">
              <p className="text-xs uppercase tracking-[0.2em] text-vs-text-muted">ESI live ingest</p>
              <p className="mt-4 text-sm text-vs-text-secondary">Provider {esiStatus?.selected_provider ?? 'unknown'} · connectivity {esiStatus?.connectivity_ok ? 'ok' : 'check required'}</p>
              <p className="mt-2 text-sm text-vs-text-secondary">{esiStatus?.status_message ?? 'Status unavailable'}</p>
              <div className="mt-4 rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-4 text-sm text-vs-text-secondary">
                <p>Live ready: {esiConfig?.live_ready ? 'yes' : 'no'}</p>
                <p className="mt-2">Configured regions: {esiConfig?.configured_region_ids.join(', ') || 'none'}</p>
                <p className="mt-2">Item source: {esiConfig?.item_source ?? 'unknown'} · batch size {esiConfig?.batch_size ?? 'n/a'}</p>
              </div>
              {esiConfig && esiConfig.issues.length > 0 ? (
                <ul className="mt-4 space-y-2 text-sm text-vs-text-secondary">
                  {esiConfig.issues.map((issue) => (
                    <li key={issue}>{issue}</li>
                  ))}
                </ul>
              ) : null}
            </section>
          </div>
        </section>
      </div>
    </main>
  );
}