'use client';

type ErrorPageProps = {
  error: Error & { digest?: string };
  reset: () => void;
};

export default function ErrorPage({ error, reset }: ErrorPageProps) {
  return (
    <main className="min-h-screen text-vs-text-primary">
      <div className="mx-auto flex min-h-screen max-w-3xl items-center justify-center px-4 py-12">
        <section className="panel w-full px-6 py-8 md:px-8">
          <p className="text-xs uppercase tracking-[0.3em] text-vs-text-muted">
            Dashboard error
          </p>
          <h1 className="mt-4 text-3xl font-medium text-vs-text-primary">
            The trade console could not load.
          </h1>
          <p className="mt-4 text-sm leading-6 text-vs-text-secondary">
            The frontend reached an unexpected failure while loading backend
            data. Use the reset action to retry with the current filters.
          </p>
          <pre className="mt-6 overflow-x-auto rounded-lg border border-[color:var(--vs-border)] bg-vs-primary/70 p-4 text-sm text-vs-highlight">
            {error.message}
          </pre>
          <button
            type="button"
            onClick={() => reset()}
            className="mt-6 rounded-md bg-vs-accent px-4 py-2 text-sm font-medium text-vs-primary transition hover:bg-vs-highlight"
          >
            Retry dashboard load
          </button>
        </section>
      </div>
    </main>
  );
}
