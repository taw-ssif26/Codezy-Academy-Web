import {seoMetadata} from "@/lib/seo";
import type { Metadata } from "next";
import { EmptyState, SectionHeading } from "@/components/ui";
import { BootcampApplication } from "@/features/bootcamp-application";
import { api, formatBdt, formatDate } from "@/lib/api";

export async function generateMetadata():Promise<Metadata>{return seoMetadata("/bootcamps","Bootcamps","Intensive 12-week bootcamps for committed beginners — Builder Bootcamp and AI Bootcamp, ending with a shipped capstone and demo day.");}

export default async function BootcampsPage() {
  const bootcamps = await api.bootcamps();
  return (
    <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 sm:py-20">
      <SectionHeading
        eyebrow="Bootcamps"
        title="Twelve weeks. One shipped thing."
        intro="Bootcamps are for builders who want momentum: structured cohorts, mentors, and a capstone you present to a real audience."
      />
      {bootcamps.length === 0 ? (
        <div className="mt-10">
          <EmptyState
            title="No bootcamps scheduled"
            body="The next cohort dates will be announced here. Join the community to hear first."
          />
        </div>
      ) : (
        <ul className="mt-10 grid gap-6 md:grid-cols-2">
          {bootcamps.map((b) => (
            <li data-fly
              key={b.slug}
              className="flex h-full flex-col rounded-card border border-line bg-surface p-7 shadow-card"
            >
              <h2 className="text-2xl font-bold">{b.title}</h2>
              <p className="mt-2 flex-1 leading-relaxed text-muted">{b.summary}</p>
              <dl className="mt-5 grid grid-cols-3 gap-3 border-t border-line pt-4 text-sm">
                <div>
                  <dt className="text-faint">Duration</dt>
                  <dd className="font-semibold">{b.durationWeeks} weeks</dd>
                </div>
                <div>
                  <dt className="text-faint">Next cohort</dt>
                  <dd className="font-semibold">{formatDate(b.nextCohort)}</dd>
                </div>
                <div>
                  <dt className="text-faint">Tuition</dt>
                  <dd className="font-semibold">{formatBdt(b.priceBdt)}</dd>
                </div>
              </dl>
              <p className="mt-3 text-sm text-faint">{b.seats} seats per cohort</p>
              <BootcampApplication slug={b.slug} title={b.title} />
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
