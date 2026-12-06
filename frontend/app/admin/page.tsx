import type {Metadata} from "next";
import {cookies} from "next/headers";
import {redirect} from "next/navigation";
import Link from "next/link";
import {AdminDashboard,type Overview,type Course} from "@/features/admin";
export const metadata:Metadata={title:"Admin dashboard",robots:{index:false,follow:false}};
export const dynamic="force-dynamic";
export default async function AdminPage(){
 const token=(await cookies()).get("codezy_session")?.value;if(!token)redirect("/login");
 const api=process.env.API_PROXY_URL??"http://localhost:8000";let overview:Response,courses:Response;
 try{[overview,courses]=await Promise.all(["overview","courses"].map(path=>fetch(`${api}/api/v1/admin/${path}`,{headers:{authorization:`Bearer ${token}`},cache:"no-store"})));}
 catch{return <div className="mx-auto max-w-4xl p-8"><h1 className="text-4xl">Admin service unavailable</h1><p className="mt-4">Please try again later.</p></div>;}
 if(overview.status===401)redirect("/login");
 if(overview.status===403){const error=await overview.json();if(error.error?.code==="mfa_required")return <div className="mx-auto max-w-4xl px-6 py-20"><h1 className="text-4xl">Protect your admin account</h1><p className="mt-4 text-muted">Two-factor authentication is required before accessing the admin workspace.</p><Link href="/admin/setup-mfa" className="mt-6 inline-block bg-ink px-5 py-3 text-paper">Set up two-factor authentication →</Link><p className="mt-5 text-muted">Already set up? <Link href="/login" className="text-accent underline">Sign in again</Link> with your authenticator code.</p></div>;return <div className="mx-auto max-w-4xl px-6 py-20"><h1 className="text-4xl">Admin access required</h1><p className="mt-4 text-muted">This workspace is available only to administrators.</p><Link href="/dashboard" className="mt-6 inline-block text-accent underline">Back to your dashboard</Link></div>;}
 if(!overview.ok||!courses.ok)return <div className="mx-auto max-w-4xl p-8">Admin data is unavailable. Please try again later.</div>;
 return <AdminDashboard initial={(await overview.json()).data as Overview} courses={(await courses.json()).data as Course[]}/>;
}
