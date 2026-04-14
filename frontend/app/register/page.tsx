import Link from 'next/link';
import { redirect } from 'next/navigation';

import { registerAction } from '../auth-actions';
import { getAuthStatus } from '../../lib/api';

export default async function RegisterPage() {
  const auth = await getAuthStatus();
  if (auth.authenticated) {
    redirect('/dashboard');
  }

  return (
    <main className="terminal-grid min-h-screen px-4 py-6 md:px-6">
      <div className="mx-auto flex min-h-screen max-w-xl items-center">
        <section className="panel w-full px-6 py-7 md:px-8">
          <p className="text-xs uppercase tracking-[0.3em] text-vs-text-muted">Register</p>
          <h1 className="mt-3 text-3xl font-medium">Create a pilot workspace.</h1>
          <form action={registerAction} className="mt-8 space-y-4">
            <input name="display_name" type="text" placeholder="Display name" className="w-full rounded-md border border-[color:var(--vs-border)] bg-black/10 px-4 py-3" />
            <input name="email" type="email" placeholder="pilot@corp.net" className="w-full rounded-md border border-[color:var(--vs-border)] bg-black/10 px-4 py-3" />
            <input name="password" type="password" placeholder="Password" className="w-full rounded-md border border-[color:var(--vs-border)] bg-black/10 px-4 py-3" />
            <button className="w-full rounded-md bg-vs-accent px-4 py-3 font-medium text-slate-950">Create account</button>
          </form>
          <p className="mt-6 text-sm text-vs-text-secondary">
            Already registered? <Link href="/login" className="text-vs-highlight">Log in</Link>
          </p>
        </section>
      </div>
    </main>
  );
}