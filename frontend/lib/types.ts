/**
 * Shared domain types. These mirror the API contract in contracts/api-contract.md.
 * The frontend consumes the contract — it never invents endpoints or shapes.
 */

export interface Course {
  slug: string;
  title: string;
  summary: string;
  level: "Beginner" | "Intermediate" | "Advanced";
  durationWeeks: number;
  priceBdt: number; // 0 = free
  path: LabPathId;
  published: boolean;
}

export interface Bootcamp {
  slug: string;
  title: string;
  summary: string;
  durationWeeks: number;
  priceBdt: number;
  nextCohort: string; // ISO date
  seats: number;
  published: boolean;
}

export interface CodezyEvent {
  slug: string;
  title: string;
  summary: string;
  startsAt: string; // ISO datetime
  location: string;
  capacity: number;
  registered: number;
  published: boolean;
}

export interface Project {
  slug: string;
  title: string;
  summary: string;
  authors: string;
  path: LabPathId;
  published: boolean;
}

export interface TeamMember {
  id: string;
  name: string;
  role: string;
  intro: string;
  focus: string;
  skills: string[];
  principle?: string;
  portrait?: string; // URL or initials fallback
  links: { label: string; href: string }[];
  order: number;
  published: boolean;
  /** True when this is an editable placeholder, not a real person. */
  placeholder: boolean;
}

export type LabPathId =
  | "ai"
  | "web"
  | "robotics"
  | "automation"
  | "games"
  | "data"
  | "math"
  | "creative";

export interface LabPath {
  id: LabPathId;
  name: string;
  tagline: string;
  description: string;
  firstSteps: string[];
  courseSlugs: string[];
  projectSlugs: string[];
  eventSlugs: string[];
}
