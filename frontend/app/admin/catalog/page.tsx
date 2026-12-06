import type {Metadata} from "next";
import {cookies} from "next/headers";
import {redirect} from "next/navigation";
import Link from "next/link";
import {CatalogManager,type CatalogItem} from "@/features/catalog-manager";
export const metadata:Metadata={title:"Catalog management",robots:{index:false,follow:false}};
export const dynamic="force-dynamic";
export default async function Page(){
 const token=(await cookies()).get("codezy_session")?.value;if(!token)redirect("/login");let response:Response;
 try{response=await fetch(`${process.env.API_PROXY_URL??"http://localhost:8000"}/api/v1/admin/catalog/events`,{headers:{authorization:`Bearer ${token}`},cache:"no-store"});}catch{return <div className="mx-auto max-w-4xl p-8">Admin service unavailable.</div>;}
 if(response.status===401)redirect("/login");if(response.status===403)return <div className="mx-auto max-w-4xl p-8"><h1 className="text-4xl">Admin access required</h1><Link href="/admin" className="mt-4 inline-block text-accent underline">Return to admin</Link></div>;
 if(!response.ok)return <div className="mx-auto max-w-4xl p-8">Could not load catalog.</div>;
 const result=await response.json() as {data:CatalogItem[];pagination:{has_more:boolean}};
 return <CatalogManager initial={result.data} initialMore={result.pagination.has_more}/>;
}
