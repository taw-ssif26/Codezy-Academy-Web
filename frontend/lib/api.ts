import {
  BOOTCAMPS,
  COURSES,
  EVENTS,
  LAB_PATHS,
  PROJECTS,
  TEAM_PLACEHOLDERS,
} from "./content";
import type {
  Bootcamp,
  CodezyEvent,
  Course,
  LabPath,
  Project,
  TeamMember,
} from "./types";

/**
 * Typed API client for /api/v1.
 *
 * The API speaks snake_case (see contracts/api-contract.md); the frontend
 * uses camelCase. The mappers below are the single translation point —
 * components never see raw API shapes.
 *
 * Server Components call these helpers. If the API is unreachable (e.g.
 * backend not running yet), they fall back to the typed content source so
 * the public site always renders complete, real content.
 */

const API_BASE =
  (process.env.API_PROXY_URL ?? process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

/* ── Raw API shapes (snake_case) ─────────────────────────────────── */

interface RawCourse {
  slug: string;
  title: string;
  summary: string;
  level: string;
  duration_weeks: number;
  price_bdt: number;
  path: string;
  published: boolean;
}

interface RawBootcamp {
  slug: string;
  title: string;
  summary: string;
  duration_weeks: number;
  price_bdt: number;
  next_cohort: string;
  seats: number;
  published: boolean;
}

interface RawEvent {
  slug: string;
  title: string;
  summary: string;
  starts_at: string;
  location: string;
  capacity: number;
  registered: number;
  published: boolean;
}

interface RawProject {
  slug: string;
  title: string;
  summary: string;
  authors: string;
  path: string;
  published: boolean;
}

interface RawLabPath {
  id: string;
  name: string;
  tagline: string;
  description: string;
  first_steps: string[];
  course_slugs: string[];
  project_slugs: string[];
  event_slugs: string[];
}

/* ── Mappers: API → frontend types ───────────────────────────────── */

const toCourse = (r: RawCourse): Course => ({
  slug: r.slug,
  title: r.title,
  summary: r.summary,
  level: r.level as Course["level"],
  durationWeeks: r.duration_weeks,
  priceBdt: r.price_bdt,
  path: r.path as Course["path"],
  published: r.published,
});

const toBootcamp = (r: RawBootcamp): Bootcamp => ({
  slug: r.slug,
  title: r.title,
  summary: r.summary,
  durationWeeks: r.duration_weeks,
  priceBdt: r.price_bdt,
  nextCohort: r.next_cohort,
  seats: r.seats,
  published: r.published,
});

const toEvent = (r: RawEvent): CodezyEvent => ({
  slug: r.slug,
  title: r.title,
  summary: r.summary,
  startsAt: r.starts_at,
  location: r.location,
  capacity: r.capacity,
  registered: r.registered,
  published: r.published,
});

const toProject = (r: RawProject): Project => ({
  slug: r.slug,
  title: r.title,
  summary: r.summary,
  authors: r.authors,
  path: r.path as Project["path"],
  published: r.published,
});

const toLabPath = (r: RawLabPath): LabPath => ({
  id: r.id as LabPath["id"],
  name: r.name,
  tagline: r.tagline,
  description: r.description,
  firstSteps: r.first_steps,
  courseSlugs: r.course_slugs,
  projectSlugs: r.project_slugs,
  eventSlugs: r.event_slugs,
});

/* ── Fetch helpers ───────────────────────────────────────────────── */

async function getRaw<T>(path: string, live = false): Promise<T | null> {
  try {
    const res = await fetch(`${API_BASE}/api/v1${path}`, {
      ...(live ? {cache: "no-store" as const} : {next: { revalidate: 60 }}),
      signal: AbortSignal.timeout(4000),
    });
    if (!res.ok) return null;
    const json = (await res.json()) as { data?: T } | T;
    return ((json as { data?: T }).data ?? (json as T)) as T;
  } catch {
    return null;
  }
}

async function getList<T, R>(
  path: string,
  map: (r: R) => T,
  fallback: T[],
  live = false,
): Promise<T[]> {
  const raw = await getRaw<R[]>(path, live);
  if (!raw || !Array.isArray(raw)) return fallback;
  return raw.map(map);
}

async function getOne<T, R>(path: string, map: (r: R) => T, live = false): Promise<T | undefined> {
  const response = await fetch(`${API_BASE}/api/v1${path}`, { ...(live ? {cache: "no-store" as const} : {next: { revalidate: 60 }}), signal: AbortSignal.timeout(4000) });
  if (response.status === 404) return undefined;
  if (!response.ok) throw new Error("The catalog service is unavailable.");
  const json = await response.json() as {data: R};
  return map(json.data);
}

export type Page<T> = { items: T[]; total: number; page: number; pageSize: number };
export const CATALOG_PAGE_SIZE = 12;
export function parsePage(value: string | string[] | undefined): number {
  if (typeof value !== "string" || !/^[1-9]\d{0,3}$/.test(value)) return 1;
  return Math.min(Number(value), 1000);
}
async function getPage<T, R>(path: string, map: (r: R) => T, page: number, live = false): Promise<Page<T>> {
  const pageSize = CATALOG_PAGE_SIZE, offset = (page - 1) * pageSize;
  const response = await fetch(`${API_BASE}/api/v1${path}?limit=${pageSize}&offset=${offset}`, {
    ...(live ? {cache: "no-store" as const} : {next: {revalidate: 60}}), signal: AbortSignal.timeout(4000),
  });
  if (!response.ok) throw new Error("The catalog service is unavailable.");
  const body = await response.json() as {data: R[]; meta: {total: number}};
  if (!Array.isArray(body.data) || !Number.isInteger(body.meta?.total)) throw new Error("Invalid catalog response.");
  return {items: body.data.map(map), total: body.meta.total, page, pageSize};
}

/* ── Public API ──────────────────────────────────────────────────── */

export const api = {
  coursePage: (page: number) => getPage<Course, RawCourse>("/courses", toCourse, page),
  eventPage: (page: number) => getPage<CodezyEvent, RawEvent>("/events", toEvent, page, true),
  projectPage: (page: number) => getPage<Project, RawProject>("/projects", toProject, page, true),
  featuredProjects: () => getList<Project, RawProject>("/projects?limit=3", toProject, PROJECTS.filter(p => p.published).slice(0, 3), true),
  featuredEvents: () => getList<CodezyEvent, RawEvent>("/events?limit=1", toEvent, EVENTS.filter(e => e.published).slice(0, 1)),
  courses: (): Promise<Course[]> =>
    getList<Course, RawCourse>("/courses", toCourse, COURSES.filter((c) => c.published)),
  course: (slug: string): Promise<Course | undefined> =>
    getOne<Course, RawCourse>(`/courses/${slug}`, toCourse),
  bootcamps: (): Promise<Bootcamp[]> =>
    getList<Bootcamp, RawBootcamp>("/bootcamps", toBootcamp, BOOTCAMPS.filter((b) => b.published)),
  events: (): Promise<CodezyEvent[]> =>
    getList<CodezyEvent, RawEvent>("/events", toEvent, EVENTS.filter((e) => e.published)),
  event: (slug: string): Promise<CodezyEvent | undefined> =>
    getOne<CodezyEvent, RawEvent>(`/events/${slug}`, toEvent, true),
  projects: (): Promise<Project[]> =>
    getList<Project, RawProject>("/projects", toProject, PROJECTS.filter((p) => p.published), true),
  project: (slug: string): Promise<Project | undefined> =>
    getOne<Project, RawProject>(`/projects/${slug}`, toProject, true),
  team: (): Promise<TeamMember[]> =>
    getList<TeamMember, TeamMember>("/team", (m) => m, TEAM_PLACEHOLDERS.filter((t) => t.published)),
  labPaths: (): Promise<LabPath[]> =>
    getList<LabPath, RawLabPath>("/lab-paths", toLabPath, LAB_PATHS),
};

export function formatBdt(amount: number): string {
  if (amount === 0) return "Free";
  return `৳${amount.toLocaleString("en-IN")}`;
}

export function formatDate(iso: string): string {
  return new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
  }).format(new Date(iso));
}

export function formatDateTime(iso: string): string {
  return new Intl.DateTimeFormat("en-GB", {
    weekday: "short",
    day: "numeric",
    month: "long",
    hour: "numeric",
    minute: "2-digit",
  }).format(new Date(iso));
}
