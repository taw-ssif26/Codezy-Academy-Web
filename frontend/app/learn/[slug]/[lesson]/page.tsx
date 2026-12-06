import type {Metadata} from "next";
import {cookies} from "next/headers";
import {redirect,notFound} from "next/navigation";
import Link from "next/link";
import {LessonCompletion} from "@/features/lesson-completion";
export const metadata:Metadata={title:"Lesson",robots:{index:false,follow:false}};
export const dynamic="force-dynamic";
export default async function LessonPage({params}:{params:Promise<{slug:string;lesson:string}>}){
 const {slug,lesson}=await params;const token=(await cookies()).get("codezy_session")?.value;if(!token)redirect("/login");
 let res:Response;try{res=await fetch(`${process.env.API_PROXY_URL??"http://localhost:8000"}/api/v1/me/courses/${encodeURIComponent(slug)}/lessons/${encodeURIComponent(lesson)}`,{headers:{authorization:`Bearer ${token}`},cache:"no-store"});}catch{return <div className="mx-auto max-w-3xl p-8">Learning service unavailable. Please try again later.</div>;}
 if(res.status===401)redirect("/login");if(res.status===404)notFound();
 if(res.status===403)return <div className="mx-auto max-w-3xl p-8"><h1 className="text-3xl">You are not enrolled</h1><Link className="mt-4 inline-block text-accent underline" href={`/courses/${encodeURIComponent(slug)}`}>View course</Link></div>;
 if(!res.ok)return <div className="mx-auto max-w-3xl p-8">Could not load this lesson. Please try again.</div>;
 const json=await res.json() as {data:{title:string;body:string;completed:boolean}};
 let neighbours: {slug:string;title:string}[] = [];
 try {
  const list = await fetch(`${process.env.API_PROXY_URL??"http://localhost:8000"}/api/v1/me/courses/${encodeURIComponent(slug)}/lessons`,{headers:{authorization:`Bearer ${token}`},cache:"no-store"});
  if(list.ok) neighbours = (await list.json()).data;
 } catch { /* The lesson remains usable if the list is temporarily unavailable. */ }
 const current = neighbours.findIndex(item => item.slug === lesson);
 const previous = current > 0 ? neighbours[current-1] : null;
 const next = current >= 0 ? neighbours[current+1] : null;
 return <article className="mx-auto max-w-3xl px-4 py-16"><Link className="text-accent underline" href={`/learn/${encodeURIComponent(slug)}`}>← All lessons</Link><h1 className="mt-6 text-4xl">{json.data.title}</h1><div className="mt-8 whitespace-pre-wrap text-lg leading-8 text-ink">{json.data.body}</div><LessonCompletion course={slug} lesson={lesson} initial={json.data.completed}/><nav aria-label="Lesson navigation" className="mt-8 flex flex-wrap justify-between gap-4 border-t border-line pt-6">{previous ? <Link className="text-accent underline" href={`/learn/${encodeURIComponent(slug)}/${encodeURIComponent(previous.slug)}`}>← {previous.title}</Link> : <span />}{next && <Link className="text-accent underline" href={`/learn/${encodeURIComponent(slug)}/${encodeURIComponent(next.slug)}`}>{next.title} →</Link>}</nav></article>;
}
