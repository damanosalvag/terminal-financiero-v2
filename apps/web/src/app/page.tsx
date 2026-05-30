export default function Home() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-bg-primary">
      <main className="flex flex-col items-center gap-6 p-16 text-center">
        <h1 className="text-3xl font-bold tracking-tight text-text-primary">
          Financial Terminal
        </h1>
        <p className="max-w-md text-lg text-text-secondary">
          Institutional-grade portfolio analytics, market heatmaps, and
          AI-powered sentiment analysis.
        </p>
      </main>
    </div>
  );
}
