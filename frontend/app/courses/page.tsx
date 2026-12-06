import {seoMetadata} from "@/lib/seo";
import { Pagination } from "@/components/pagination";
import type { Metadata } from "next";
import { CourseCard, EmptyState, SectionHeading } from "@/components/ui";
import { api, parsePage, formatBdt } from "@/lib/api";

export async function generateMetadata({searchParams}:{searchParams:Promise<{page?:string|string[]}>}):Promise<Metadata>{
 const page=parsePage((await searchParams).page);
 return seoMetadata('/courses',"Courses","Practical courses for young and beginner builders — Python, web development, machine learning, games, data, math, creative coding, and automation.",page>1?'/courses?page='+page:'/courses');
}

export default async function CoursesPage({searchParams}: {searchParams: Promise<{page?: string | string[]}>}) {
  const page = parsePage((await searchParams).page);
  const result = await api.coursePage(page);
  const courses = result.items;
  return (
    <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 sm:py-20">
      <SectionHeading
        eyebrow="Courses"
        title="Learn by building"
        intro="Every course ends with something real you made. Start free, go deeper when you're ready."
      />
      {courses.length === 0 && page > 1 ? (
        <div className="mt-10"><EmptyState title="No items on this page" body="Go back to an earlier page to continue browsing." /></div>
      ) : courses.length === 0 ? (
        <div className="mt-10">
          <EmptyState
                        title="No courses published yet"
            body="New courses are being prepared. Check back soon — or join the Lab to see what's coming."
          />
        </div>
      ) : (
        <ul className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {courses.map((c) => (
            <li data-fly key={c.slug}>
              <CourseCard
                href={`/courses/${c.slug}`}
                title={c.title}
                summary={c.summary}
                meta={`${c.level} · ${c.durationWeeks} weeks · ${formatBdt(c.priceBdt)}`}
              />
            </li>
          ))}
        </ul>
      )}
      <Pagination base="/courses" page={page} total={result.total} pageSize={result.pageSize} />
    </div>
  );
}
