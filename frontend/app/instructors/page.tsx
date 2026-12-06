import type { Metadata } from "next";
import { redirect } from "next/navigation";

export const metadata: Metadata = {
  title: "Instructors",
  description: "Meet the Codezy instructors.",
};

// Instructors are part of the team story — one canonical page, no duplication.
export default function InstructorsPage() {
  redirect("/team");
}
