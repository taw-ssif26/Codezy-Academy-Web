"use client";
import Link from "next/link";
import {useTurnstile} from "@/features/turnstile";
import { useEffect, useRef, useState, type FormEvent } from "react";

export default function VerifyEmailPage() {
  const started = useRef(false);
  const [status, setStatus] = useState<"idle"|"checking"|"verified"|"error">("idle");
  const [message, setMessage] = useState(""); const [email, setEmail] = useState("");
  const [preview, setPreview] = useState(""); const [sending, setSending] = useState(false);
  const challenge=useTurnstile("resend",status!=="verified");
  useEffect(()=>{
    if (started.current) return; started.current = true;
    const token = new URLSearchParams(window.location.hash.slice(1)).get("token");
    if (!token) return;
    history.replaceState(null,"",window.location.pathname); setStatus("checking");
    fetch("/api/v1/auth/verify-email",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({token})})
      .then(async response=>{const json=await response.json(); if(!response.ok) throw new Error(json.error?.message ?? "Verification failed."); setStatus("verified");})
      .catch((e:unknown)=>{setMessage(e instanceof Error ? e.message : "Verification failed.");setStatus("error");});
  },[]);
  async function resend(e:FormEvent){ e.preventDefault();setSending(true);setPreview("");setMessage("");try{
    const response=await fetch("/api/v1/auth/resend-verification",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email,turnstile_token:challenge.token||undefined})});const json=await response.json();
    if(!response.ok) throw new Error(json.error?.message ?? "Could not send the request.");
    setMessage(json.data.message); if(json.data.development_verification_url) setPreview(`/verify-email${new URL(json.data.development_verification_url).hash}`);
  }catch(error){setMessage(error instanceof Error ? error.message : "Could not send the request.");}finally{challenge.reset();setSending(false);}}
  return <div className="mx-auto max-w-lg px-4 py-20"><h1 className="text-4xl font-semibold">{status === "verified" ? "Email verified" : "Verify your email"}</h1>
    <div role="status" className="mt-4 text-muted">{status === "checking" ? "Checking your link…" : status === "verified" ? "Your email is verified. You can now sign in." : status === "error" ? message : "Open the link we sent to your inbox, or request a new one below."}</div>
    {status === "verified" ? <Link href="/login" className="mt-6 inline-flex min-h-12 items-center bg-ink px-6 font-semibold text-paper">Sign in</Link> : <form onSubmit={resend} className="mt-8 space-y-4"><label htmlFor="email" className="block">Email address</label><input id="email" type="email" required autoComplete="email" value={email} onChange={e=>setEmail(e.target.value)} className="min-h-12 w-full border border-line bg-surface px-4"/>{challenge.control}<button disabled={sending || !challenge.ready} className="min-h-12 bg-ink px-6 font-semibold text-paper disabled:opacity-60">{sending ? "Requesting…" : "Request verification link"}</button>{message && status !== "error" && <p role="status" className="text-muted">{message}</p>}{preview && <div className="border border-line bg-surface p-4"><p>Development mode — no email was sent.</p><Link href={preview} onClick={(event)=>{event.preventDefault();window.location.hash = new URL(preview, window.location.origin).hash; window.location.reload();}} className="text-accent underline">Open test verification link</Link></div>}</form>}
  </div>;
}
