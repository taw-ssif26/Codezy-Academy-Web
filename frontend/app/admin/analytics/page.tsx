import type {Metadata} from "next";
import {cookies} from "next/headers";
import {redirect} from "next/navigation";
import Link from "next/link";
export const metadata:Metadata={title:"Platform analytics",robots:{index:false,follow:false}};
export const dynamic="force-dynamic";
const labels:Record<string,string>={learners:"Learner accounts",active_learners:"Active learners",published_courses:"Published courses",direct_enrollments:"Direct enrollments",published_lessons:"Published lessons",lesson_completions:"Lessons marked complete",published_events:"Published events",event_reservations:"Event reservations",event_waitlist_places:"Waitlist places",attendance_records:"Attendance records",published_bootcamps:"Published bootcamps",bootcamp_applications:"Bootcamp applications",bootcamp_admissions:"Current admissions"};
export default async function Analytics(){
 const token=(await cookies()).get("codezy_session")?.value;if(!token)redirect("/login");let response:Response;
 try{response=await fetch(`${process.env.API_PROXY_URL??"http://localhost:8000"}/api/v1/admin/analytics`,{headers:{authorization:`Bearer ${token}`},cache:"no-store"});}catch{return <div className="p-8">Analytics are temporarily unavailable.</div>}
 if(response.status===401)redirect("/login");if(response.status===403)return <div className="p-8"><h1 className="text-3xl">Admin access required</h1><Link href="/admin" className="mt-4 inline-block text-accent underline">Return to admin</Link></div>;
 if(!response.ok)return <div className="p-8">Analytics are temporarily unavailable.</div>;
 const {data}=await response.json() as {data:Record<string,number>};
 return <div className="mx-auto max-w-6xl px-5 py-14 sm:px-8"><p className="font-mono text-xs uppercase tracking-widest text-accent">Codezy / Insights</p><h1 className="mt-4 text-5xl">Analytics<span className="text-accent">.</span></h1><p className="mt-4 max-w-2xl text-muted">Live counts from the database. Lesson completions are learner-marked; enrollments shown are direct course enrollments. These figures are not traffic or revenue estimates.</p><dl className="mt-10 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">{Object.entries(labels).map(([key,label])=><div key={key} className="border border-line bg-surface p-6"><dt className="font-mono text-xs uppercase tracking-wider text-muted">{label}</dt><dd className="mt-3 text-4xl">{data[key]}</dd></div>)}</dl><p className="mt-8 text-sm text-muted">Traffic, revenue and course completion analytics are not available yet.</p></div>;
}
