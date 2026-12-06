import {seoMetadata} from "@/lib/seo";
import { Pagination } from "@/components/pagination";
import type { Metadata } from "next";
import Link from "next/link";
import { EmptyState, SectionHeading } from "@/components/ui";
import { api, parsePage, formatDateTime } from "@/lib/api";

export async function generateMetadata({searchParams}:{searchParams:Promise<{page?:string|string[]}>}):Promise<Metadata>{
 const page=parsePage((await searchParams).page);
 return seoMetadata('/events',"Events","Build Nights, hackathons, showcases, and open labs at Codezy — places to meet builders, get feedback, and ship something small.",page>1?'/events?page='+page:'/events');
}

export default async function EventsPage({searchParams}: {searchParams: Promise<{page?: string | string[]}>}) {
  const page = parsePage((await searchParams).page);
  const result = await api.eventPage(page);
  const events = result.items;
  return (
    <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 sm:py-20">
      <SectionHeading
        eyebrow="Events"
        title="Show up. Build something."
        intro="Events are where Codezy becomes a place, not just a website. Come for one evening — stay for the people."
      />
      {events.length === 0 && page > 1 ? (
        <div className="mt-10"><EmptyState title="No items on this page" body="Go back to an earlier page to continue browsing." /></div>
      ) : events.length === 0 ? (
        <div className="mt-10">
          <EmptyState
                        title="No upcoming events"
            body="New events are being planned. Follow the community page to hear about them first."
          />
        </div>
      ) : (
        <ul className="mt-10 space-y-5">
          {events.map((e) => {
            const seatsLeft = e.capacity - e.registered;
            return (
              <li data-fly key={e.slug}>
                <Link
                  href={`/events/${e.slug}`}
                  className="group flex flex-col gap-4 rounded-card border border-line bg-surface p-6 shadow-card transition-all hover:-translate-y-0.5 hover:shadow-lift sm:flex-row sm:items-center"
                >
                  <div className="flex-1">
                    <h2 className="font-display text-xl font-semibold group-hover:text-accent">{e.title}</h2>
                    <p className="mt-1 text-muted">{e.summary}</p>
                    <p className="mt-2 text-sm text-faint">
                      {formatDateTime(e.startsAt)} · {e.location}
                    </p>
                  </div>
                  <span
                    className={`inline-flex shrink-0 items-center rounded-full px-3 py-1 text-sm font-semibold ${
                      seatsLeft <= 10
                        ? "bg-accent-soft text-accent"
                        : "border border-line text-muted"
                    }`}
                  >
                    {seatsLeft > 0 ? `${seatsLeft} seats left` : "Full · waitlist available"}
                  </span>
                </Link>
              </li>
            );
          })}
        </ul>
      )}
      <Pagination base="/events" page={page} total={result.total} pageSize={result.pageSize} />
    </div>
  );
}
