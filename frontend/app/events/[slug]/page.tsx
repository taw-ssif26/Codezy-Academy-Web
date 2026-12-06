import {seoMetadata} from "@/lib/seo";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { SecondaryButton } from "@/components/ui";
import { EventRegistration } from "@/features/event-registration";
import { api, formatDateTime } from "@/lib/api";

export const dynamic = "force-dynamic";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const event = await api.event(slug);
  if (!event) return { title: "Event not found", robots: {index: false, follow: false} };
  return seoMetadata(`/events/${slug}`, event.title, event.summary);
}

export default async function EventPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const event = await api.event(slug);
  if (!event) notFound();

  const seatsLeft = event.capacity - event.registered;

  return (
    <article className="mx-auto max-w-3xl px-4 py-14 sm:px-6 sm:py-20">
      <Link href="/events" className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-accent hover:underline">
        ← All events
      </Link>
      <h1 data-fly className="mt-4 text-4xl font-bold leading-tight sm:text-5xl">{event.title}</h1>
      <p className="mt-4 text-xl leading-relaxed text-muted">{event.summary}</p>

      <dl data-fly className="mt-8 grid grid-cols-2 gap-4 rounded-card border border-line bg-surface p-6 sm:grid-cols-3">
        <div>
          <dt className="font-mono text-xs uppercase tracking-wider text-faint">When</dt>
          <dd className="mt-1 font-display text-lg font-semibold">{formatDateTime(event.startsAt)}</dd>
        </div>
        <div>
          <dt className="font-mono text-xs uppercase tracking-wider text-faint">Where</dt>
          <dd className="mt-1 font-display text-lg font-semibold">{event.location}</dd>
        </div>
        <div>
          <dt className="font-mono text-xs uppercase tracking-wider text-faint">Seats</dt>
          <dd className="mt-1 font-display text-lg font-semibold">
            {seatsLeft > 0 ? `${seatsLeft} of ${event.capacity} left` : "Full"}
          </dd>
        </div>
      </dl>

      <div className="mt-8 flex flex-wrap gap-3">
        <EventRegistration slug={slug} />
        <SecondaryButton href="/events">More events</SecondaryButton>
      </div>
      <p className="mt-4 text-sm text-faint">
        Registration is free for members. Staff offer available seats to the waitlist in order; waitlisting does not confirm a seat. An in-app notification is created on promotion; no email is sent.
      </p>
    </article>
  );
}
