import { PrimaryButton, SecondaryButton } from "@/components/ui";

export default function NotFound() {
  return (
    <div className="mx-auto max-w-2xl px-4 py-24 text-center sm:px-6">
      <p className="font-mono text-sm font-semibold uppercase tracking-[0.25em] text-accent">
        404
      </p>
      <h1 className="mt-3 text-4xl font-bold sm:text-5xl">This page doesn&apos;t exist yet.</h1>
      <p className="mx-auto mt-4 max-w-md text-lg text-muted">
        Fitting, really — building what doesn&apos;t exist is our whole thing.
        Let&apos;s get you somewhere real.
      </p>
      <div className="mt-8 flex flex-wrap justify-center gap-3">
        <PrimaryButton href="/">Go home</PrimaryButton>
        <SecondaryButton href="/courses">Browse courses</SecondaryButton>
      </div>
    </div>
  );
}
