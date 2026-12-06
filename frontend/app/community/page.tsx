import {seoMetadata} from "@/lib/seo";
import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { PrimaryButton, SectionHeading } from "@/components/ui";
import { api, formatDate } from "@/lib/api";

export async function generateMetadata():Promise<Metadata>{return seoMetadata("/community","Community","The Codezy community — projects, events, mentorship, and people who care about what happens inside the place. Here's how to take part.");}

export default async function CommunityPage() {
  const [projects, events] = await Promise.all([api.projects(), api.events()]);

  return (
    <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 sm:py-20">
      <SectionHeading
        eyebrow="Community"
        title="A great place is its people"
        intro="Codezy is a community first. Here's how to take part — from your first Build Night to publishing your own project."
      />

      <figure className="photo-frame mt-12">
        <Image
          src="/images/hackathon.jpg"
          alt="AI-generated illustration of people collaborating around laptops and a small robot"
          width={1600}
          height={900}
          className="aspect-[16/9] w-full object-cover"
          priority
        />
        <figcaption className="photo-caption">
          Illustrative AI-generated image — not a photograph of a Codezy event
        </figcaption>
      </figure>

      <div className="mt-14 grid gap-12 lg:grid-cols-2">
        <section aria-labelledby="community-projects">
          <h2 id="community-projects" className="font-display text-2xl font-medium">
            Recent projects
          </h2>
          <ul className="mt-5 divide-y divide-line border-y border-line">
            {projects.slice(0, 4).map((p) => (
              <li key={p.slug}>
                <Link href={`/projects/${p.slug}`} className="group block py-4">
                  <span className="font-display text-lg font-medium group-hover:text-accent">{p.title}</span>
                  <span className="block text-sm text-muted">{p.summary}</span>
                  <span className="mt-1 block font-mono text-[11px] uppercase tracking-[0.14em] text-faint">
                    by {p.authors}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
          <p className="mt-5">
            <Link href="/projects" className="font-semibold text-accent hover:underline">
              Browse all projects →
            </Link>
          </p>
        </section>

        <section aria-labelledby="community-events">
          <h2 id="community-events" className="font-display text-2xl font-medium">
            Upcoming gatherings
          </h2>
          <ul className="mt-5 divide-y divide-line border-y border-line">
            {events.map((e) => (
              <li key={e.slug}>
                <Link href={`/events/${e.slug}`} className="group block py-4">
                  <span className="font-display text-lg font-medium group-hover:text-accent">{e.title}</span>
                  <span className="block text-sm text-muted">{e.summary}</span>
                  <span className="mt-1 block font-mono text-[11px] uppercase tracking-[0.14em] text-faint">
                    {formatDate(e.startsAt)} · {e.location}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
          <p className="mt-5">
            <Link href="/events" className="font-semibold text-accent hover:underline">
              All events →
            </Link>
          </p>
        </section>
      </div>

      <section className="blueprint-grid mt-16 rounded-card border border-line bg-surface p-8 text-center sm:p-12">
        <h2 className="font-display text-3xl font-medium">How to take part</h2>
        <ol className="mx-auto mt-6 max-w-xl list-decimal space-y-2.5 pl-6 text-left text-muted">
          <li>Create a free account.</li>
          <li>Pick a path in the Lab and start a free course.</li>
          <li>Show up to a Build Night with what you&apos;ve made.</li>
          <li>Publish your project and help someone else start theirs.</li>
        </ol>
        <div className="mt-8">
          <PrimaryButton href="/register">Join the community</PrimaryButton>
        </div>
      </section>
    </div>
  );
}
