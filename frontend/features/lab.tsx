"use client";

import Link from "next/link";
import { useCallback, useRef, useState } from "react";
import { formatBdt } from "@/lib/api";
import type { Course, LabPath, LabPathId, Project, CodezyEvent } from "@/lib/types";

/**
 * Codezy Lab — "What do you want to build?"
 * An editorial index: numbered paths on the left, detail on the right.
 * Radio-group pattern: arrow keys move between paths, selection updates the
 * panel. Motion is supporting feedback only. Works by keyboard and touch.
 */
export function LabExplorer({
  paths,
  courses,
  projects,
  events,
}: {
  paths: LabPath[];
  courses: Course[];
  projects: Project[];
  events: CodezyEvent[];
}) {
  const [selectedId, setSelectedId] = useState<LabPathId>(paths[0]?.id ?? "ai");
  const optionRefs = useRef<(HTMLButtonElement | null)[]>([]);

  const selected = paths.find((p) => p.id === selectedId) ?? paths[0];

  const select = useCallback((index: number, focus = false) => {
    const path = paths[index];
    if (!path) return;
    setSelectedId(path.id);
    if (focus) optionRefs.current[index]?.focus();
  }, [paths]);

  const onKeyDown = (e: React.KeyboardEvent, index: number) => {
    let next: number | null = null;
    if (e.key === "ArrowRight" || e.key === "ArrowDown") next = (index + 1) % paths.length;
    if (e.key === "ArrowLeft" || e.key === "ArrowUp") next = (index - 1 + paths.length) % paths.length;
    if (e.key === "Home") next = 0;
    if (e.key === "End") next = paths.length - 1;
    if (next !== null) {
      e.preventDefault();
      select(next, true);
    }
  };

  const relatedCourses = courses.filter((c) => selected?.courseSlugs.includes(c.slug));
  const relatedProjects = projects.filter((p) => selected?.projectSlugs.includes(p.slug));
  const relatedEvents = events.filter((e) => selected?.eventSlugs.includes(e.slug));

  return (
    <div className="grid gap-10 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)] lg:gap-14">
      {/* Path index */}
      <div role="radiogroup" aria-label="Choose a path">
        <ol className="divide-y divide-line border-y border-line">
          {paths.map((path, i) => {
            const active = path.id === selectedId;
            return (
              <li key={path.id}>
                <button
                  ref={(el) => {
                    optionRefs.current[i] = el;
                  }}
                  type="button"
                  role="radio"
                  aria-checked={active}
                  tabIndex={active ? 0 : -1}
                  onClick={() => select(i)}
                  onKeyDown={(e) => onKeyDown(e, i)}
                  className={`group flex w-full items-baseline gap-4 px-2 py-4 text-left transition-colors sm:px-3 ${
                    active ? "bg-surface" : "hover:bg-surface/70"
                  }`}
                >
                  <span
                    className={`font-mono text-xs font-medium ${active ? "text-accent" : "text-faint"}`}
                  >
                    {String(i + 1).padStart(2, "0")}
                  </span>
                  <span
                    className={`font-display text-xl font-medium leading-snug sm:text-2xl ${
                      active ? "text-ink" : "text-muted group-hover:text-ink"
                    }`}
                  >
                    {path.name}
                  </span>
                  <span
                    aria-hidden="true"
                    className={`ml-auto shrink-0 font-mono text-sm transition-all ${
                      active ? "translate-x-0 text-accent opacity-100" : "-translate-x-1 opacity-0"
                    }`}
                  >
                    →
                  </span>
                </button>
              </li>
            );
          })}
        </ol>
        <p className="mt-4 font-mono text-[11px] uppercase tracking-[0.14em] text-faint">
          Use ↑ ↓ arrow keys to browse paths
        </p>
      </div>

      {/* Selected path detail */}
      {selected && (
        <article
          key={selected.id}
          aria-live="polite"
          className="animate-fade-up self-start rounded-card border border-line bg-surface p-7 shadow-card sm:p-9"
        >
          <p className="font-mono text-[11px] font-medium uppercase tracking-[0.2em] text-accent">
            Path {String(paths.indexOf(selected) + 1).padStart(2, "0")} — {selected.name}
          </p>
          <h3 className="mt-3 font-display text-3xl font-medium leading-tight sm:text-4xl">
            {selected.tagline}
          </h3>
          <p className="mt-4 leading-relaxed text-muted">{selected.description}</p>

          <h4 className="mt-7 font-mono text-[11px] font-medium uppercase tracking-[0.18em] text-faint">
            Your first steps
          </h4>
          <ol className="mt-3 space-y-2">
            {selected.firstSteps.map((step, i) => (
              <li key={step} className="flex gap-3 text-muted">
                <span className="font-mono text-xs text-accent">{i + 1}.</span>
                <span>{step}</span>
              </li>
            ))}
          </ol>

          <div className="mt-8 grid gap-6 border-t border-line pt-7 sm:grid-cols-3">
            <div>
              <h4 className="font-mono text-[11px] font-medium uppercase tracking-[0.18em] text-faint">
                Courses
              </h4>
              <ul className="mt-3 space-y-2.5">
                {relatedCourses.map((c) => (
                  <li key={c.slug}>
                    <Link href={`/courses/${c.slug}`} className="font-medium text-ink hover:text-accent hover:underline">
                      {c.title}
                    </Link>
                    <span className="block text-xs text-faint">
                      {c.level} · {c.durationWeeks} weeks · {formatBdt(c.priceBdt)}
                    </span>
                  </li>
                ))}
                {relatedCourses.length === 0 && <li className="text-sm text-faint">Coming soon</li>}
              </ul>
            </div>
            <div>
              <h4 className="font-mono text-[11px] font-medium uppercase tracking-[0.18em] text-faint">
                Projects
              </h4>
              <ul className="mt-3 space-y-2.5">
                {relatedProjects.map((p) => (
                  <li key={p.slug}>
                    <Link href={`/projects/${p.slug}`} className="font-medium text-ink hover:text-accent hover:underline">
                      {p.title}
                    </Link>
                  </li>
                ))}
                {relatedProjects.length === 0 && <li className="text-sm text-faint">Be the first to build here</li>}
              </ul>
            </div>
            <div>
              <h4 className="font-mono text-[11px] font-medium uppercase tracking-[0.18em] text-faint">
                Events
              </h4>
              <ul className="mt-3 space-y-2.5">
                {relatedEvents.map((e) => (
                  <li key={e.slug}>
                    <Link href={`/events/${e.slug}`} className="font-medium text-ink hover:text-accent hover:underline">
                      {e.title}
                    </Link>
                  </li>
                ))}
                {relatedEvents.length === 0 && <li className="text-sm text-faint">No upcoming events</li>}
              </ul>
            </div>
          </div>
        </article>
      )}
    </div>
  );
}

