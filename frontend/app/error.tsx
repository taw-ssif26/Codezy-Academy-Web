"use client";

import { ErrorState } from "@/components/ui";

export default function Error({
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="mx-auto max-w-2xl px-4 py-20 sm:px-6">
      <ErrorState
        title="Something went wrong"
        body="We couldn't load this page. Your place is still here — try again."
      />
      <div className="mt-6 text-center">
        <button
          type="button"
          onClick={reset}
          className="inline-flex min-h-12 items-center rounded-control bg-ink px-6 py-3 font-display font-semibold text-paper"
        >
          Try again
        </button>
      </div>
    </div>
  );
}
