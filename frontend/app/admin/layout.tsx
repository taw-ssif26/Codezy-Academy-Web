import type {Metadata} from "next";
export const metadata:Metadata={robots:{index:false,follow:false}};
import type {ReactNode} from "react";
import {cookies} from "next/headers";
import {AdminNavigation} from "@/components/admin-navigation";
export default async function AdminLayout({children}:{children:ReactNode}) {
 const token=(await cookies()).get("codezy_session")?.value;
 let authorized=false;
 if(token) try{const r=await fetch(`${process.env.API_PROXY_URL??"http://localhost:8000"}/api/v1/admin/access`,{headers:{authorization:`Bearer ${token}`},cache:"no-store"});authorized=r.ok;}catch{/* The page provides the service error. */}
 return authorized?<div className="admin-shell"><AdminNavigation/><div className="admin-main">{children}</div></div>:children;
}
