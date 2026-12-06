import {seoMetadata} from "@/lib/seo";
import type { Metadata } from "next";
import Image from "next/image";
import { PrimaryButton, SecondaryButton, SectionHeading } from "@/components/ui";

export async function generateMetadata():Promise<Metadata>{return seoMetadata("/about","About","Codezy Academy is a technology and learning community for young and beginner builders. Here's who we serve, what members can do, and how to join.");}

export default function AboutPage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 sm:py-20">
      <SectionHeading
        eyebrow="About Codezy"
        title="A creative entrance to a great place"
        intro="Codezy is a technology and learning community for young and beginner builders. We bring together courses, bootcamps, events, contests, projects, collaboration, mentorship, and opportunities — in one place, under one roof."
      />

      <figure className="photo-frame mt-12">
        <Image
          src="/images/workshop.jpg"
          alt="AI-generated illustration of a person soldering a circuit board at a workbench"
          width={1600}
          height={900}
          className="aspect-[16/9] w-full object-cover"
          priority
        />
        <figcaption className="photo-caption">
          Illustrative AI-generated image — not a photograph of Codezy
        </figcaption>
      </figure>

      <div className="mt-14 grid gap-12 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)]">
        <div className="space-y-10 text-lg leading-relaxed text-muted">
          <section>
            <h2 className="font-display text-2xl font-medium text-ink">Who Codezy serves</h2>
            <p className="mt-3">
              Students, hobbyists, and career-switchers who are curious about
              technology but don&apos;t know where to start — and builders who want
              a community to grow with. If you&apos;ve ever thought “I wish I could
              build that,” you belong here.
            </p>
          </section>

          <section>
            <h2 className="font-display text-2xl font-medium text-ink">What members can do</h2>
            <ul className="mt-3 list-disc space-y-2 pl-6">
              <li>Take courses across eight learning paths — AI, Web, Robotics, Automation, Games, Data, Mathematics, and Creative Technology.</li>
              <li>Join bootcamps and ship a capstone with a cohort.</li>
              <li>Attend Build Nights, hackathons, and showcases.</li>
              <li>Publish projects to the community showcase and get feedback.</li>
              <li>Find mentors and collaborators for what you&apos;re building next.</li>
            </ul>
          </section>

          <section>
            <h2 className="font-display text-2xl font-medium text-ink">How it works</h2>
            <p className="mt-3">
              Create a free account, choose a path in the Codezy Lab, and start
              with a free course. Upgrade to paid courses or bootcamps when
              you&apos;re ready. Everything you build stays yours — we&apos;re here
              to help you make it.
            </p>
          </section>

          <section>
            <h2 className="font-display text-2xl font-medium text-ink">Our promise</h2>
            <p className="mt-3">
              No fake urgency, no empty jargon, no gatekeeping. Clear writing,
              honest pricing, and a place that feels like it was made by people
              who care about what happens inside it.
            </p>
          </section>
        </div>

        <aside className="self-start rounded-card border border-line bg-surface p-7 lg:sticky lg:top-24">
          <p className="font-mono text-[11px] font-medium uppercase tracking-[0.2em] text-accent">
            Start here
          </p>
          <p className="mt-3 font-display text-2xl font-medium leading-snug">
            Curiosity is the only prerequisite.
          </p>
          <p className="mt-3 text-muted">
            Pick a path in the Lab and take a free course this week. Your first
            project is closer than you think.
          </p>
          <div className="mt-6 flex flex-col gap-3">
            <PrimaryButton href="/register">Join Codezy</PrimaryButton>
            <SecondaryButton href="/team">Meet the team</SecondaryButton>
          </div>
        </aside>
      </div>
    </div>
  );
}
