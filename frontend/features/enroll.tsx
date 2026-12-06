"use client";
import Link from "next/link";
import { useState } from "react";
import { useRouter } from "next/navigation";
export function EnrollButton({slug}:{slug:string}) {
  const [pending,setPending]=useState(false);const [error,setError]=useState("");const [signIn,setSignIn]=useState(false);const router=useRouter();
  async function enroll(){setPending(true);setError("");try{
    const res=await fetch(`/api/session/courses/${encodeURIComponent(slug)}/enroll`,{method:"POST"});
    if(res.status===401){setSignIn(true);return;}
    const json=await res.json();if(!res.ok)throw new Error(json.error?.message ?? "Enrollment failed.");
    router.push(`/learn/${encodeURIComponent(slug)}`);router.refresh();
  }catch(e){setError(e instanceof Error?e.message:"Enrollment failed.");}finally{setPending(false);}}
  return <div><button onClick={enroll} disabled={pending} className="min-h-12 rounded-control bg-ink px-6 font-semibold text-paper disabled:opacity-60">{pending?"Enrolling…":"Enroll for free"}</button>{signIn && <p className="mt-4 text-muted">Please <Link href="/login" className="text-accent underline">sign in</Link> or <Link href="/register" className="text-accent underline">create an account</Link> to enroll.</p>}{error && <p role="alert" className="mt-4 text-danger">{error}</p>}</div>;
}
