import Link from "next/link";
import type { ReactNode } from "react";

/* ── Buttons ─────────────────────────────────────────────────────── */

export function PrimaryButton({
  href,
  children,
  className = "",
}: {
  href: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <Link
      href={href}
      className={`inline-flex min-h-12 items-center justify-center rounded-control bg-ink px-6 py-3 text-base font-semibold text-paper transition-colors hover:bg-accent ${className}`}
    >
      {children}
    </Link>
  );
}

export function SecondaryButton({
  href,
  children,
  className = "",
}: {
  href: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <Link
      href={href}
      className={`inline-flex min-h-12 items-center justify-center rounded-control border border-ink/20 bg-transparent px-6 py-3 text-base font-semibold text-ink transition-colors hover:border-ink hover:bg-ink hover:text-paper ${className}`}
    >
      {children}
    </Link>
  );
}

/* ── Section heading with editorial numbering ────────────────────── */

export function SectionHeading({
  index,
  eyebrow,
  title,
  intro,
  id,
}: {
  index?: string;
  eyebrow: string;
  title: string;
  intro?: string;
  id?: string;
}) {
  return (
    <div className="section-heading max-w-2xl">
      <p data-fly className="flex items-center gap-3 font-mono text-[11px] font-medium uppercase tracking-[0.2em] text-faint">
        {index && <span className="text-accent">{index}</span>}
        <span aria-hidden="true" className="section-marker h-px w-8 bg-line" />
        {eyebrow}
      </p>
      <h2 data-fly id={id} className="mt-4 text-4xl font-medium leading-[1.08] sm:text-5xl">
        {title}
      </h2>
      {intro ? <p data-fly className="mt-5 text-lg leading-relaxed text-muted">{intro}</p> : null}
    </div>
  );
}

/* ── Cards ───────────────────────────────────────────────────────── */

export function CourseCard({
  href,
  title,
  summary,
  meta,
}: {
  href: string;
  title: string;
  summary: string;
  meta: string;
}) {
  return (
    <Link
      href={href}
      className="interactive-card group flex h-full flex-col rounded-card border border-line bg-surface p-6 transition-all hover:-translate-y-0.5 hover:border-ink/25 hover:shadow-lift"
    >
      <h3 className="font-display text-[22px] font-medium leading-snug group-hover:text-accent">
        {title}
      </h3>
      <p className="mt-2 flex-1 leading-relaxed text-muted">{summary}</p>
      <p className="mt-5 border-t border-line pt-4 font-mono text-[11px] uppercase tracking-[0.14em] text-faint">
        {meta}
      </p>
    </Link>
  );
}

/* ── Skeletons (match final content geometry to prevent layout shift) ────── */

export function CardSkeleton() {
  return (
    <div className="rounded-card border border-line bg-surface p-6" aria-hidden="true">
      <div className="skeleton h-6 w-2/3" />
      <div className="skeleton mt-3 h-4 w-full" />
      <div className="skeleton mt-2 h-4 w-5/6" />
      <div className="skeleton mt-4 h-3 w-1/3" />
    </div>
  );
}

export function HeroSkeleton() {
  return (
    <div aria-hidden="true" className="space-y-4">
      <div className="skeleton h-14 w-3/4 sm:h-20" />
      <div className="skeleton h-14 w-1/2 sm:h-20" />
      <div className="skeleton h-5 w-2/3" />
      <div className="skeleton h-12 w-44" />
    </div>
  );
}

/* ── Empty / error states ────────────────────────────────────────── */

export function EmptyState({ title, body }: { title: string; body: string }) {
  return (
    <div className="rounded-card border border-dashed border-line bg-surface p-10 text-center">
      <h3 className="font-display text-2xl font-medium">{title}</h3>
      <p className="mx-auto mt-2 max-w-md text-muted">{body}</p>
    </div>
  );
}

export function ErrorState({
  title = "Something went wrong",
  body = "We couldn't load this content. Please try again in a moment.",
  retryHref,
}: {
  title?: string;
  body?: string;
  retryHref?: string;
}) {
  return (
    <div
      role="alert"
      className="rounded-card border border-danger/40 bg-surface p-10 text-center"
    >
      <h3 className="font-display text-2xl font-medium text-danger">{title}</h3>
      <p className="mx-auto mt-2 max-w-md text-muted">{body}</p>
      {retryHref ? (
        <Link
          href={retryHref}
          className="mt-5 inline-flex min-h-11 items-center rounded-control bg-ink px-5 py-2 font-semibold text-paper"
        >
          Try again
        </Link>
      ) : null}
    </div>
  );
}
