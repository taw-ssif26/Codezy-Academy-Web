import type {Metadata} from "next";
import {cookies} from "next/headers";
import {redirect} from "next/navigation";
import Link from "next/link";
import {ContentManager} from "@/features/content-manager";
export const metadata:Metadata={title:"Course management",robots:{index:false,follow:false}};
export const dynamic="force-dynamic";
export default async function ContentPage(){
 const token=(await cookies()).get("codezy_session")?.value;if(!token)redirect("/login");
 let response:Response;try{response=await fetch(`${process.env.API_PROXY_URL??"http://localhost:8000"}/api/v1/admin/courses`,{headers:{authorization:`Bearer ${token}`},cache:"no-store"});}catch{return <div className="mx-auto max-w-4xl p-8">Admin service unavailable. Please try again.</div>;}
 if(response.status===401)redirect("/login");if(response.status===403)return <div className="mx-auto max-w-4xl px-6 py-20"><h1 className="text-4xl">Admin access required</h1><Link className="mt-5 inline-block underline" href="/dashboard">Back to your account</Link></div>;
 if(!response.ok)return <div className="mx-auto max-w-4xl p-8">Could not load courses.</div>;
 return <ContentManager initial={(await response.json()).data}/>;
}
