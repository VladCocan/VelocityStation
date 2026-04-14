export default function Loading() {
  return (
    <main className="min-h-screen text-vs-text-primary">
      <div className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-6 px-4 pb-8 pt-4 md:px-6 lg:px-8">
        <div className="panel h-20 animate-pulse bg-vs-primary/70" />
        <div className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
          <div className="panel h-72 animate-pulse bg-vs-primary/60" />
          <div className="panel h-72 animate-pulse bg-vs-primary/50" />
        </div>
        <div className="panel h-96 animate-pulse bg-vs-primary/50" />
      </div>
    </main>
  );
}
