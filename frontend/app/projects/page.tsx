import {seoMetadata} from "@/lib/seo";
import { Pagination } from "@/components/pagination";
import type { Metadata } from "next";
import Link from "next/link";
import { EmptyState, SectionHeading } from "@/components/ui";
import { api, parsePage } from "@/lib/api";

export async function generateMetadata({searchParams}:{searchParams:Promise<{page?:string|string[]}>}):Promise<Metadata>{
 const page=parsePage((await searchParams).page);
 return seoMetadata('/projects',"Projects","Projects built by the Codezy community — bots, robots, games, and tools. Proof that beginners here ship real things.",page>1?'/projects?page='+page:'/projects');
}

export default async function ProjectsPage({searchParams}: {searchParams: Promise<{page?: string | string[]}>}) {
  const page = parsePage((await searchParams).page);
  const result = await api.projectPage(page);
  const projects = result.items;
  return (
    <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 sm:py-20">
      <SectionHeading
        eyebrow="Projects"
        title="Built by the community"
        intro="Every project here started as someone's first idea. Browse them for inspiration — then build yours."
      />
      {projects.length === 0 && page > 1 ? (
        <div className="mt-10"><EmptyState title="No items on this page" body="Go back to an earlier page to continue browsing." /></div>
      ) : projects.length === 0 ? (
        <div className="mt-10">
          <EmptyState
                        title="No projects yet"
            body="The showcase is waiting for its first entry. It could be yours."
          />
        </div>
      ) : (
        <ul className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {projects.map((p) => (
            <li data-fly key={p.slug}>
              <Link
                href={`/projects/${p.slug}`}
                className="group flex h-full flex-col rounded-card border border-line bg-surface p-6 shadow-card transition-all hover:-translate-y-1 hover:shadow-lift"
              >
                <span className="font-mono text-xs font-semibold uppercase tracking-wider text-accent">
                  {p.path}
                </span>
                <h2 className="mt-2 font-display text-xl font-semibold group-hover:text-accent">{p.title}</h2>
                <p className="mt-2 flex-1 leading-relaxed text-muted">{p.summary}</p>
                <p className="mt-4 text-sm text-faint">by {p.authors}</p>
              </Link>
            </li>
          ))}
        </ul>
      )}
      <Pagination base="/projects" page={page} total={result.total} pageSize={result.pageSize} />
    </div>
  );
}
