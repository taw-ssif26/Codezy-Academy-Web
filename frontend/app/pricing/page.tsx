import {seoMetadata} from "@/lib/seo";
import type { Metadata } from "next";
import { PrimaryButton, SectionHeading } from "@/components/ui";
import { api, formatBdt } from "@/lib/api";

export async function generateMetadata():Promise<Metadata>{return seoMetadata("/pricing","Pricing","Honest pricing for Codezy Academy — free courses to start, affordable paid courses, and bootcamps with clear tuition. Prices are always confirmed by our server.");}

export default async function PricingPage() {
  const [courses, bootcamps] = await Promise.all([api.courses(), api.bootcamps()]);
  const freeCourses = courses.filter((c) => c.priceBdt === 0);
  const paidCourses = courses.filter((c) => c.priceBdt > 0);

  return (
    <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 sm:py-20">
      <SectionHeading
        eyebrow="Pricing"
        title="Start free. Pay when it matters."
        intro="No subscriptions, no surprise charges. Prices below are confirmed by our server at checkout — the browser never sets the price."
      />

      <div className="mt-12 grid gap-6 lg:grid-cols-3">
        <section className="rounded-card border border-line bg-surface p-7 shadow-card">
          <h2 className="font-display text-xl font-bold">Community</h2>
          <p className="mt-1 font-display text-4xl font-bold">
            Free
          </p>
          <p className="mt-2 text-muted">For everyone getting started.</p>
          <ul className="mt-5 space-y-2 text-muted">
            <li>✓ Free courses ({freeCourses.length} available)</li>
            <li>✓ Events and Build Nights</li>
            <li>✓ Project showcase</li>
            <li>✓ Community access</li>
          </ul>
          <div className="mt-6">
            <PrimaryButton href="/register">Create free account</PrimaryButton>
          </div>
        </section>

        <section className="rounded-card border-2 border-accent bg-surface p-7 shadow-lift">
          <h2 className="font-display text-xl font-bold">Courses</h2>
          <p className="mt-1 font-display text-4xl font-bold">
            {paidCourses.length > 0 ? `from ${formatBdt(Math.min(...paidCourses.map((c) => c.priceBdt)))}` : "—"}
          </p>
          <p className="mt-2 text-muted">One-time payment per course. Yours forever.</p>
          <ul className="mt-5 space-y-2 text-muted">
            {paidCourses.slice(0, 4).map((c) => (
              <li key={c.slug}>
                ✓ {c.title} — {formatBdt(c.priceBdt)}
              </li>
            ))}
            <li>✓ Certificates on completion</li>
            <li>✓ Mentor feedback</li>
          </ul>
          <div className="mt-6">
            <PrimaryButton href="/courses">Browse courses</PrimaryButton>
          </div>
        </section>

        <section className="rounded-card border border-line bg-surface p-7 shadow-card">
          <h2 className="font-display text-xl font-bold">Bootcamps</h2>
          <p className="mt-1 font-display text-4xl font-bold">
            {bootcamps.length > 0 ? `from ${formatBdt(Math.min(...bootcamps.map((b) => b.priceBdt)))}` : "—"}
          </p>
          <p className="mt-2 text-muted">12 weeks, cohort-based, capstone included.</p>
          <ul className="mt-5 space-y-2 text-muted">
            {bootcamps.map((b) => (
              <li key={b.slug}>
                ✓ {b.title} — {formatBdt(b.priceBdt)}
              </li>
            ))}
            <li>✓ Demo day presentation</li>
            <li>✓ Priority event access</li>
          </ul>
          <div className="mt-6">
            <PrimaryButton href="/bootcamps">View bootcamps</PrimaryButton>
          </div>
        </section>
      </div>

      <p className="mt-8 text-sm text-faint">
        Payments are processed securely. Until a live payment provider is
        configured, checkout runs in clearly labelled test mode — no real
        charges are made.
      </p>
    </div>
  );
}
