import Link from 'next/link';
import { redirect } from 'next/navigation';

import { changePasswordAction, logoutAction } from '../auth-actions';
import { getAuthStatus, getBillingOverview, getNotificationPreferences } from '../../lib/api';
import { formatTimestamp } from '../../lib/format';

export default async function AccountPage() {
  const auth = await getAuthStatus();
  if (!auth.authenticated || !auth.user) {
    redirect('/login');
  }

  const [billing, preferences] = await Promise.all([
    getBillingOverview(),
    getNotificationPreferences(),
  ]);

  return (
    <main className="terminal-grid min-h-screen px-4 py-6 md:px-6">
      <div className="mx-auto flex max-w-5xl flex-col gap-6">
        <header className="panel flex flex-col gap-4 px-6 py-6 md:flex-row md:items-center md:justify-between md:px-8">
          <div>
            <p className="text-xs uppercase tracking-[0.3em] text-vs-text-muted">Account</p>
            <h1 className="mt-3 text-4xl font-medium tracking-tight">{auth.user.display_name}</h1>
            <p className="mt-2 text-sm text-vs-text-secondary">{auth.user.email} · Joined {formatTimestamp(auth.user.created_at)}</p>
            {auth.user.is_admin ? (
              <p className="mt-2 text-sm text-vs-highlight">admins group enabled</p>
            ) : null}
          </div>
          <div className="flex flex-wrap gap-3">
            {auth.user.is_admin ? (
              <Link href="/admin" className="rounded-md border border-[color:var(--vs-border-strong)] px-4 py-3 text-sm">Admin</Link>
            ) : null}
            <form action={logoutAction}>
              <button className="rounded-md bg-vs-accent px-4 py-3 text-sm font-medium text-slate-950">Log out</button>
            </form>
          </div>
        </header>

        <section className="grid gap-6 md:grid-cols-2">
          <section className="panel px-6 py-6">
            <p className="text-xs uppercase tracking-[0.2em] text-vs-text-muted">Security</p>
            <form action={changePasswordAction} className="mt-5 space-y-4">
              <input name="current_password" type="password" placeholder="Current password" className="w-full rounded-md border border-[color:var(--vs-border)] bg-black/10 px-4 py-3" />
              <input name="new_password" type="password" placeholder="New password" className="w-full rounded-md border border-[color:var(--vs-border)] bg-black/10 px-4 py-3" />
              <button className="w-full rounded-md border border-[color:var(--vs-border-strong)] px-4 py-3">Change password</button>
            </form>
          </section>

          <section className="panel px-6 py-6">
            <p className="text-xs uppercase tracking-[0.2em] text-vs-text-muted">Plan and notifications</p>
            <p className="mt-4 font-data text-2xl text-vs-highlight">{billing?.current_plan_label ?? 'Unknown plan'}</p>
            <p className="mt-2 text-sm text-vs-text-secondary">Notifications: in-app {preferences.in_app_enabled ? 'on' : 'off'}, email {preferences.email_enabled ? 'on' : 'off'}, webhook {preferences.webhook_enabled ? 'on' : 'off'}</p>
            <div className="mt-5 space-y-3 text-sm text-vs-text-secondary">
              {billing?.entitlements.map((entitlement) => (
                <div key={entitlement.feature_code} className="rounded-lg border border-[color:var(--vs-border)] bg-black/10 px-4 py-3">
                  {entitlement.feature_code} · limit {entitlement.limit_value ?? 'unbounded'}
                </div>
              ))}
            </div>
          </section>
        </section>
      </div>
    </main>
  );
}