import {seoMetadata} from "@/lib/seo";
import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { SectionSkeleton } from "@/components/skeleton";
import { CodezyLab } from "@/features/lab-server";
import { MeetTheTeam } from "@/features/team-server";
import { PrimaryButton, SecondaryButton, SectionHeading } from "@/components/ui";
import { api, formatDate } from "@/lib/api";

export async function generateMetadata():Promise<Metadata>{return seoMetadata("/","Codezy Academy — Build What Doesn't Exist","Codezy is a technology and learning community for young and beginner builders. Courses, bootcamps, events, contests, projects, mentorship, and opportunities.");}

function Hero() {
  return (
    <section className="academy-hero" aria-labelledby="hero-heading">
      <div className="academy-hero-inner">
        <div className="academy-intro">
          <p data-fly className="academy-eyebrow">CODEZY ACADEMY <span> / </span> A PLACE FOR BUILDERS</p>
          <h1 data-fly id="hero-heading" className="academy-title">Build what<br />doesn’t exist.</h1>
          <p data-fly className="academy-copy">Learn technology, make things that matter to you, and find your people. Your next idea starts here.</p>
          <div data-fly className="academy-actions"><Link href="/courses" className="academy-button academy-primary">Explore courses</Link><Link href="#lab" className="academy-button">Enter the Lab</Link></div>
        </div>
        <div data-fly className="academy-pass-flight" aria-hidden="true"><div className="academy-pass-wrap">
          <div className="academy-pass">
            <div className="pass-top"><p className="pass-overline">CODEZY ACADEMY / THE LAB</p><h2>Your next<br />idea starts<br /><em>here.</em></h2><div className="pass-meta"><span><small>YOUR ENTRY</small><strong>Curiosity</strong></span><span><small>YOUR DIRECTION</small><strong>Make something</strong></span></div></div>
            <div className="pass-perf" />
            <div className="pass-bottom"><span className="pass-scan" /><svg className="pass-mark" viewBox="0 0 100 100" fill="none"><rect x="4" y="4" width="92" height="92"/><circle cx="50" cy="50" r="29"/><path d="M50 4v92M4 50h92M18 18l64 64M82 18L18 82"/><circle cx="50" cy="50" r="7" fill="currentColor"/></svg><div className="pass-bottom-copy"><small>DESTINATION</small><strong>Codezy Lab</strong><span>Explore. Learn. Build.</span></div><span className="pass-stamp">BEGIN HERE</span></div>
          </div>
          <p className="pass-caption">AN OPEN INVITATION TO BUILD</p>
        </div></div>
      </div>
    </section>
  );
}

async function ProofStrip() {
  const [projects, events] = await Promise.all([api.featuredProjects(), api.featuredEvents()]);
  const featured = projects.slice(0, 3);
  const nextEvent = events[0];
  return (
    <section aria-labelledby="proof-heading" className="border-b border-line">
      <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-20">
        <SectionHeading
          index="03"
          id="proof-heading"
          eyebrow="Proof of work"
          title="Ideas worth building"
          intro="Explore example projects and find inspiration for your next build."
        />
        <ul className="mt-10 grid gap-5 md:grid-cols-3">
          {featured.map((p) => (
            <li data-fly key={p.slug}>
              <Link
                href={`/projects/${p.slug}`}
                className="interactive-card group block h-full rounded-card border border-line bg-surface p-6 transition-all hover:-translate-y-0.5 hover:border-ink/25 hover:shadow-lift"
              >
                <h3 className="font-display text-xl font-medium group-hover:text-accent">{p.title}</h3>
                <p className="mt-2 text-[15px] leading-relaxed text-muted">{p.summary}</p>
                <p className="mt-4 font-mono text-[11px] uppercase tracking-[0.14em] text-faint">
                  by {p.authors}
                </p>
              </Link>
            </li>
          ))}
        </ul>
        {nextEvent && (
          <p className="mt-8 text-muted">
            Featured event:{" "}
            <Link href={`/events/${nextEvent.slug}`} className="font-semibold text-accent hover:underline">
              {nextEvent.title}
            </Link>{" "}
            — {formatDate(nextEvent.startsAt)} · {nextEvent.location}
          </p>
        )}
      </div>
    </section>
  );
}

function JoinCta() {
  return (
    <section aria-labelledby="join-heading" className="blueprint-grid">
      <div className="mx-auto max-w-6xl px-4 py-20 text-center sm:px-6 sm:py-28">
        <p data-fly className="font-mono text-[11px] font-medium uppercase tracking-[0.22em] text-faint">
          04 — Join
        </p>
        <h2 data-fly id="join-heading" className="mx-auto mt-4 max-w-2xl text-4xl font-medium leading-[1.1] sm:text-6xl">
          The door is open. <em className="italic text-accent">Come build.</em>
        </h2>
        <p data-fly className="mx-auto mt-5 max-w-xl text-lg text-muted">
          Create a free account, pick a path in the Lab, and ship your first
          real thing. No experience required — curiosity is the only prerequisite.
        </p>
        <div data-fly className="mt-9 flex flex-wrap justify-center gap-3">
          <PrimaryButton href="/register">Create free account</PrimaryButton>
          <SecondaryButton href="/about">About Codezy</SecondaryButton>
        </div>
      </div>
    </section>
  );
}

export default function HomePage() {
  return (
    <>
      <Hero />
      <div className="journey-band" aria-label="Discover, learn, build and connect">
        <div className="journey-flow" aria-hidden="true"><span>Discover</span><b>✦</b><span>Learn</span><b>✦</b><span>Build</span><b>✦</b><span>Connect</span><b>✦</b><span>Discover</span><b>✦</b><span>Learn</span><b>✦</b><span>Build</span><b>✦</b><span>Connect</span><b>✦</b></div>
      </div>
      <section id="lab" aria-labelledby="lab-heading" className="lab-section scroll-mt-24 border-b border-line">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-24">
          <SectionHeading
            index="01"
            id="lab-heading"
            eyebrow="Codezy Lab"
            title="What do you want to build?"
            intro="Eight paths, one starting point: curiosity. Choose a direction and we'll show you where to begin — courses, projects, and events that fit."
          />
          <div data-fly className="mt-12">
            <Suspense fallback={<SectionSkeleton label="Loading the Lab" />}><CodezyLab /></Suspense>
          </div>
        </div>
      </section>
      <section aria-labelledby="team-heading" className="team-section border-b border-line bg-surface/50">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-24">
          <SectionHeading
            index="02"
            id="team-heading"
            eyebrow="Meet the team"
            title="The people behind the build"
            intro="Every great place is built by people who care about what happens inside it. Meet ours."
          />
          <div data-fly className="mt-14">
            <Suspense fallback={<SectionSkeleton label="Loading the team" />}><MeetTheTeam /></Suspense>
          </div>
        </div>
      </section>
      <Suspense fallback={<SectionSkeleton label="Loading featured projects" />}><ProofStrip /></Suspense>
      <JoinCta />
    </>
  );
}
