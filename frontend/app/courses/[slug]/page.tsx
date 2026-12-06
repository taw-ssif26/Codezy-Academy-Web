import {seoMetadata} from "@/lib/seo";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { SecondaryButton } from "@/components/ui";
import { EnrollButton } from "@/features/enroll";
import { api, formatBdt } from "@/lib/api";

export const dynamic = "force-dynamic";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const course = await api.course(slug);
  if (!course) return { title: "Course not found", robots: {index: false, follow: false} };
  return seoMetadata(`/courses/${slug}`, course.title, course.summary);
}

export default async function CoursePage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const course = await api.course(slug);
  if (!course) notFound();
  let availability: { free_enrollment_available: boolean; published_lessons: number } | null = null;
  try {
    const res = await fetch(`${process.env.API_PROXY_URL ?? "http://localhost:8000"}/api/v1/courses/${encodeURIComponent(slug)}/availability`, {cache:"no-store"});
    if (res.ok) availability = (await res.json()).data;
  } catch { /* Show a truthful unavailable state. */ }

  return (
    <article className="mx-auto max-w-3xl px-4 py-14 sm:px-6 sm:py-20">
      <Link href="/courses" className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-accent hover:underline">
        ← All courses
      </Link>
      <h1 data-fly className="mt-4 text-4xl font-bold leading-tight sm:text-5xl">{course.title}</h1>
      <p className="mt-4 text-xl leading-relaxed text-muted">{course.summary}</p>

      <dl data-fly className="mt-8 grid grid-cols-2 gap-4 rounded-card border border-line bg-surface p-6 sm:grid-cols-4">
        {[
          ["Level", course.level],
          ["Duration", `${course.durationWeeks} weeks`],
          ["Price", formatBdt(course.priceBdt)],
          ["Path", course.path],
        ].map(([term, value]) => (
          <div key={term}>
            <dt className="font-mono text-xs uppercase tracking-wider text-faint">{term}</dt>
            <dd className="mt-1 font-display text-lg font-semibold capitalize">{value}</dd>
          </div>
        ))}
      </dl>

      <div className="mt-8 flex flex-wrap items-start gap-3">
        {availability?.free_enrollment_available && <EnrollButton slug={course.slug} />}
        <SecondaryButton href="/pricing">See pricing</SecondaryButton>
      </div>
      <p className="mt-4 text-sm text-faint">
        {!availability ? "Enrollment status is unavailable. Please try again later." : course.priceBdt > 0 ? "Paid enrollment and payments are not available yet." : availability.free_enrollment_available ? `${availability.published_lessons} published lesson${availability.published_lessons === 1 ? "" : "s"} available. Some development content may be labelled as a demo.` : "Enrollment is not open because no lessons are published yet."}
      </p>
    </article>
  );
}
