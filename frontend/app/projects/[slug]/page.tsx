import {seoMetadata} from "@/lib/seo";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { SecondaryButton } from "@/components/ui";
import {ProjectReportForm} from "@/features/project-report-form";
import { api } from "@/lib/api";

export const dynamic = 'force-dynamic';

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const project = await api.project(slug);
  if (!project) return { title: "Project not found", robots: {index: false, follow: false} };
  return seoMetadata(`/projects/${slug}`, project.title, project.summary);
}

export default async function ProjectPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const project = await api.project(slug);
  if (!project) notFound();

  return (
    <article className="mx-auto max-w-3xl px-4 py-14 sm:px-6 sm:py-20">
      <Link href="/projects" className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-accent hover:underline">
        ← All projects
      </Link>
      <p className="mt-4 font-mono text-xs font-semibold uppercase tracking-wider text-accent">
        {project.path} path
      </p>
      <h1 data-fly className="mt-2 text-4xl font-bold leading-tight sm:text-5xl">{project.title}</h1>
      <p className="mt-3 text-muted">Built by {project.authors}</p>
      <p className="mt-6 text-xl leading-relaxed text-muted">{project.summary}</p>

      <ProjectReportForm slug={project.slug}/>
      <div className="mt-10 rounded-card border border-dashed border-line bg-surface p-6">
        <h2 className="font-display text-lg font-semibold">Want to build something like this?</h2>
        <p className="mt-1 text-muted">
          Every project in the showcase started with a first step. Pick a path in
          the Lab and start yours.
        </p>
        <div className="mt-4">
          <SecondaryButton href="/#lab">Open the Lab</SecondaryButton>
        </div>
      </div>
    </article>
  );
}
