"use client";
import Link from "next/link";
import {useTurnstile} from "@/features/turnstile";
import { useState, type FormEvent } from "react";

type Result = { email: string; development_verification_url?: string };
const input = "mt-2 min-h-12 w-full rounded-control border border-line bg-surface px-4 text-ink";
export default function RegisterPage() {
  const [step, setStep] = useState(1);
  const challenge=useTurnstile("register",step===3);
  const [name, setName] = useState(""); const [email, setEmail] = useState("");
  const [location, setLocation] = useState(""); const [interests, setInterests] = useState("");
  const [password, setPassword] = useState(""); const [confirm, setConfirm] = useState("");
  const [error, setError] = useState(""); const [pending, setPending] = useState(false);
  const [result, setResult] = useState<Result | null>(null);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError("");
    if (step === 1 && name.trim().length < 2) { setError("Enter a name with at least two characters."); return; }
    if (step < 3) { setStep(step + 1); window.scrollTo(0, 0); return; }
    if (password !== confirm) { setError("Passwords do not match."); return; }
    if (new TextEncoder().encode(password).length > 72) { setError("Password must be no more than 72 UTF-8 bytes."); return; }
    setPending(true);
    try {
      const response = await fetch("/api/v1/auth/register", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name,email,password,location,interests,turnstile_token:challenge.token||undefined})});
      const json = await response.json() as {data?:Result;error?:{message?:string;code?:string}};
      if (!response.ok || !json.data) { setError(json.error?.message ?? "Could not create your account."); return; }
      setPassword(""); setConfirm(""); setResult(json.data);
    } catch { setError("Could not reach the server. Please try again."); } finally { challenge.reset(); setPending(false); }
  }
  if (result) return <div className="mx-auto max-w-lg px-4 py-20"><h1 className="text-4xl font-semibold">Check your email</h1><p className="mt-4 text-muted">If this address can be registered, check {result.email} for a verification link. If you already have an account, sign in or request a new link.</p>{result.development_verification_url && <div className="mt-6 border border-line bg-surface p-4"><p className="font-semibold">Development mode — no email was sent.</p><Link className="mt-2 inline-block text-accent underline" href={`/verify-email${new URL(result.development_verification_url).hash}`}>Open the test verification link</Link></div>}<p className="mt-6"><Link href="/verify-email" className="text-accent underline">Need a new link?</Link></p></div>;
  return <div className="mx-auto max-w-lg px-4 py-16 sm:py-24"><p className="font-mono text-xs uppercase tracking-wider text-accent">Create an account · Step {step} of 3</p><h1 className="mt-3 text-4xl font-semibold">{step === 1 ? "Let’s get to know you." : step === 2 ? "Your learning profile." : "Secure your account."}</h1><p className="mt-3 text-muted">{step === 1 ? "Start with your name and email." : step === 2 ? "Optional details can be changed later." : "Choose a password and verify your email after registering."}</p>
    <form onSubmit={submit} className="mt-8 space-y-5">
      {step === 1 && <><div><label htmlFor="name">Name</label><input className={input} id="name" autoComplete="name" required minLength={2} maxLength={120} value={name} onChange={e=>setName(e.target.value)} /></div><div><label htmlFor="email">Email</label><input className={input} id="email" type="email" autoComplete="email" required maxLength={255} value={email} onChange={e=>setEmail(e.target.value)} /></div></>}
      {step === 2 && <><div><label htmlFor="location">City or location <span className="text-muted">(optional)</span></label><input className={input} id="location" maxLength={120} value={location} onChange={e=>setLocation(e.target.value)} /></div><div><label htmlFor="interests">What would you like to learn? <span className="text-muted">(optional)</span></label><input className={input} id="interests" maxLength={300} placeholder="For example, web development or robotics" value={interests} onChange={e=>setInterests(e.target.value)} /></div></>}
      {step === 3 && <><div><label htmlFor="password">Password <span className="text-muted">(at least 8 characters)</span></label><input className={input} id="password" type="password" autoComplete="new-password" required minLength={8} maxLength={72} value={password} onChange={e=>setPassword(e.target.value)} /></div><div><label htmlFor="confirm">Confirm password</label><input className={input} id="confirm" type="password" autoComplete="new-password" required minLength={8} maxLength={72} value={confirm} onChange={e=>setConfirm(e.target.value)} /></div></>}
      {step===3 && challenge.control}
      {error && <p role="alert" className="border border-danger bg-surface p-4 text-danger">{error}{step===3 && <> <Link className="underline" href="/verify-email">Request a verification link</Link>.</>}</p>}
      <div className="flex gap-3">{step > 1 && <button type="button" onClick={()=>{setError("");setStep(step-1);}} className="min-h-12 flex-1 border border-line">Back</button>}<button disabled={pending || (step===3 && !challenge.ready)} type="submit" className="min-h-12 flex-1 bg-ink font-semibold text-paper disabled:opacity-60">{pending ? "Creating…" : step === 3 ? "Create account" : "Continue"}</button></div>
    </form><p className="mt-6 text-muted">Already have an account? <Link href="/login" className="text-accent underline">Sign in</Link></p></div>;
}
