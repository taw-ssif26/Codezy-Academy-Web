import type {Metadata} from "next";
import {cookies} from "next/headers";
import {redirect} from "next/navigation";
import Link from "next/link";
import {MailManager} from "@/features/mail-manager";
export const metadata:Metadata={title:"Admin email",robots:{index:false,follow:false}};
export const dynamic="force-dynamic";
export default async function MailPage(){
 const token=(await cookies()).get("codezy_session")?.value;if(!token)redirect("/login");let response:Response;
 try{response=await fetch(`${process.env.API_PROXY_URL??"http://localhost:8000"}/api/v1/admin/mail/status`,{headers:{authorization:`Bearer ${token}`},cache:"no-store"});}catch{return <div className="p-8">Email service is unavailable.</div>}
 if(response.status===401)redirect("/login");if(response.status===403)return <div className="p-8"><h1 className="text-3xl">Admin access required</h1><Link href="/admin" className="mt-4 inline-block text-accent underline">Return to admin</Link></div>;
 if(!response.ok)return <div className="p-8">Email service is unavailable.</div>;
 const {data}=await response.json() as {data:{configured:boolean;eligible_users:number}};
 return <MailManager configured={data.configured} eligible={data.eligible_users}/>;
}
