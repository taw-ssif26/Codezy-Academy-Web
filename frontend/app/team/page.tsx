import {seoMetadata} from "@/lib/seo";
import { Suspense } from "react";
import { SectionSkeleton } from "@/components/skeleton";
import type { Metadata } from "next";
import { MeetTheTeam } from "@/features/team-server";
import { SectionHeading } from "@/components/ui";

export async function generateMetadata():Promise<Metadata>{return seoMetadata("/team","Team","Meet the people behind the build — the instructors, engineers, and community leads who care about what happens inside Codezy.");}

export default function TeamPage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 sm:py-20">
      <SectionHeading
        eyebrow="Meet the team"
        title="The people behind the build"
        intro="Every great place is built by people who care about what happens inside it. Tap a card to meet someone."
      />
      <div className="mt-12">
        <Suspense fallback={<SectionSkeleton label="Loading the team" />}><MeetTheTeam /></Suspense>
      </div>
    </div>
  );
}
