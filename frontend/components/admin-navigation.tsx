"use client";
import Link from "next/link";
import {SectionIcon} from "@/components/section-icon";
import {usePathname} from "next/navigation";
import {useEffect,useRef,useState} from "react";

const sections=[
 {href:"/admin",label:"Overview",detail:"Dashboard and quick actions"},
 {href:"/admin/learners",label:"Learners",detail:"Search and manage access"},
 {href:"/admin/content",label:"Courses & lessons",detail:"Create and publish learning content"},
 {href:"/admin/catalog",label:"Events & bootcamps",detail:"Manage catalog, cohorts and registrations"},
 {href:"/admin/project-submissions",label:"Project submissions",detail:"Review learner submissions"},
 {href:"/admin/project-reports",label:"Project reports",detail:"Review reports and unpublish"},
 {href:"/admin/team",label:"Team",detail:"Edit team profiles"},
 {href:"/admin/media",label:"Media",detail:"Manage uploaded images"},
 {href:"/admin/seo",label:"SEO & search",detail:"Page titles, descriptions and search tags"},
 {href:"/admin/chat",label:"AI assistant",detail:"Configure chatbot and knowledge"},
 {href:"/admin/mail",label:"Email messages",detail:"Compose and review admin emails"},
 {href:"/admin/analytics",label:"Analytics",detail:"View recorded platform counts"},
 {href:"/admin/audit-log",label:"Audit log",detail:"Review recorded admin actions"},
 {href:"/admin/security",label:"Security",detail:"Authenticator settings"},
];
export function AdminNavigation(){
 const path=usePathname();const dialog=useRef<HTMLDialogElement>(null);const input=useRef<HTMLInputElement>(null);const [query,setQuery]=useState("");
 const options=sections.filter(s=>`${s.label} ${s.detail}`.toLowerCase().includes(query.toLowerCase().trim()));
 function open(){setQuery("");if(!dialog.current?.open)dialog.current?.showModal();requestAnimationFrame(()=>input.current?.focus());}
 useEffect(()=>{function onKey(e:KeyboardEvent){if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==="k"){e.preventDefault();open();}}document.addEventListener("keydown",onKey);return()=>document.removeEventListener("keydown",onKey)},[]);
 useEffect(()=>{if(dialog.current?.open)dialog.current.close()},[path]);
 return <><aside className="admin-rail" aria-label="Admin workspace navigation"><div className="admin-rail-head"><p className="font-mono text-xs uppercase tracking-widest text-accent">Codezy / Mission control</p><button type="button" onClick={open} className="admin-search-button" aria-haspopup="dialog">Search workspace <kbd>⌘ K</kbd></button></div><nav aria-label="Admin sections" className="admin-rail-links">{sections.map(item=><Link key={item.href} href={item.href} aria-current={path===item.href?"page":undefined} className={path===item.href?"admin-rail-link active":"admin-rail-link"}><SectionIcon href={item.href}/>{item.label}</Link>)}</nav></aside><dialog ref={dialog} className="admin-command" aria-labelledby="admin-command-title"><div className="admin-command-header"><h2 id="admin-command-title" className="text-2xl">Go to a section</h2><button type="button" onClick={()=>dialog.current?.close()} aria-label="Close search" className="min-h-11 min-w-11 text-xl">×</button></div><label htmlFor="admin-command-search" className="sr-only">Search admin sections</label><input ref={input} id="admin-command-search" value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search courses, learners, events…" className="mt-4 min-h-12 w-full border border-line bg-paper px-4 text-ink"/><nav aria-label="Search results" className="mt-4 max-h-80 overflow-y-auto">{options.length?options.map(item=><Link key={item.href} href={item.href} onClick={()=>dialog.current?.close()} className="admin-command-result"><span className="font-semibold">{item.label}</span><span className="text-sm text-muted">{item.detail}</span></Link>):<p className="py-4 text-muted">No matching sections.</p>}</nav><p className="mt-4 text-xs text-muted">Only available admin sections are listed. Press Escape to close.</p></dialog></>;
}
