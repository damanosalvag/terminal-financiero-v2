"use client";

interface LoadMoreButtonProps {
  onClick: () => void;
  remaining: number;
}

export function LoadMoreButton({ onClick, remaining }: LoadMoreButtonProps) {
  if (remaining <= 0) return null;

  return (
    <div className="mt-4 flex justify-center">
      <button
        data-testid="load-more-button"
        onClick={onClick}
        className="rounded border border-zinc-600 bg-zinc-800 px-6 py-2 text-sm font-medium text-zinc-200 transition-colors hover:bg-zinc-700"
      >
        Load More ({remaining} remaining)
      </button>
    </div>
  );
}
