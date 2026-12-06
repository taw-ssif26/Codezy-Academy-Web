import type { Metadata } from "next";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { ProfileEditor, type Profile } from "@/features/profile";
export const metadata: Metadata = {title:"Your dashboard",robots:{index:false,follow:false}};
export const dynamic = "force-dynamic";
export default async function DashboardPage() {
  const token = (await cookies()).get("codezy_session")?.value;
  if (!token) redirect("/login");
  const base = process.env.API_PROXY_URL ?? "http://localhost:8000";
  const options = {headers:{authorization:`Bearer ${token}`},cache:"no-store" as const};
  // These independent authenticated requests can run at the same time.
  const [response, list] = await Promise.all([
    fetch(`${base}/api/v1/auth/me`,options).catch(() => null),
    fetch(`${base}/api/v1/me/courses`,options).catch(() => null),
  ]);
  if (!response) return <div className="mx-auto max-w-3xl px-4 py-20"><h1 className="text-4xl">Account unavailable</h1><p className="mt-4 text-muted">We couldn’t reach the account service. Please try again later.</p></div>;
  if (response.status === 401 || response.status === 403) redirect("/login");
  if (!response.ok) return <div className="mx-auto max-w-3xl px-4 py-20"><h1 className="text-4xl">Account unavailable</h1><p className="mt-4 text-muted">Please try again later.</p></div>;
  const data = await response.json() as {data:Profile};
  let courses: {slug:string;title:string;lesson_count:number;completed_count:number}[] | null = null;
  try { if (list?.ok) courses = (await list.json()).data; } catch { /* Keep a retryable unavailable state. */ }
  return <ProfileEditor initial={data.data} courses={courses} />;
}
