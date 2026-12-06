import type {Metadata} from "next";
import {cookies} from "next/headers";
import {redirect,notFound} from "next/navigation";
import Link from "next/link";
export const metadata:Metadata={title:"Your lessons",robots:{index:false,follow:false}};
export const dynamic="force-dynamic";
export default async function LearnPage({params}:{params:Promise<{slug:string}>}){
 const {slug}=await params;const token=(await cookies()).get("codezy_session")?.value;if(!token)redirect("/login");
 let res:Response;try{res=await fetch(`${process.env.API_PROXY_URL??"http://localhost:8000"}/api/v1/me/courses/${encodeURIComponent(slug)}/lessons`,{headers:{authorization:`Bearer ${token}`},cache:"no-store"});}catch{return <div className="mx-auto max-w-3xl p-8">Learning service unavailable. Please try again later.</div>;}
 if(res.status===401)redirect("/login");if(res.status===404)notFound();
 if(res.status===403)return <div className="mx-auto max-w-3xl p-8"><h1 className="text-3xl">You are not enrolled</h1><Link className="mt-4 inline-block text-accent underline" href={`/courses/${encodeURIComponent(slug)}`}>View course</Link></div>;
 if(!res.ok)return <div className="mx-auto max-w-3xl p-8">Could not load lessons. Please try again.</div>;
 const json=await res.json() as {data:{slug:string;title:string;completed:boolean}[]};
 return <div className="mx-auto max-w-3xl px-4 py-16"><Link href="/dashboard" className="text-accent underline">← Your dashboard</Link><h1 className="mt-6 text-4xl">Your lessons</h1>{json.data.length===0?<p className="mt-5 text-muted">No lessons are published yet.</p>:<><p className="mt-4 text-sm text-muted">{json.data.filter(l=>l.completed).length} of {json.data.length} lessons completed</p><ol className="mt-8 border-t border-line">{json.data.map((lesson,i)=><li key={lesson.slug} className="border-b border-line"><Link className="flex min-h-16 items-center gap-4 py-4 hover:text-accent" href={`/learn/${encodeURIComponent(slug)}/${encodeURIComponent(lesson.slug)}`}><span className="font-mono text-sm text-muted">{String(i+1).padStart(2,"0")}</span>{lesson.title}<span className="ml-auto text-sm text-muted">{lesson.completed ? "Completed ✓" : "Not completed"}</span><span aria-hidden="true">→</span></Link></li>)}</ol></>}</div>;
}
