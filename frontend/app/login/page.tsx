"use client";

import Link from "next/link";
import {useTurnstile} from "@/features/turnstile";
import { useState } from "react";
import type { FormEvent } from "react";

// Same-origin via the /api rewrite proxy (see next.config.mjs).
const API_BASE = "";

export default function LoginPage() {
  const challenge=useTurnstile("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const [needsMfa, setNeedsMfa] = useState(false);
  const [mfaCode, setMfaCode] = useState("");

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setPending(true);
    try {
      const res = await fetch(`${API_BASE}/api/session`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password, ...(needsMfa ? {mfa_code:mfaCode} : {}),turnstile_token:challenge.token || undefined }),
      });
      const json = (await res.json()) as { data?: { user: unknown }; error?: { message?: string; code?: string } };
      if (!res.ok || !json.data?.user) {
        if (json.error?.code === "mfa_required") {setNeedsMfa(true);setError(null);return;}
        setError(json.error?.message ?? "Invalid email or password.");
        return;
      }
      window.location.href = "/dashboard";
    } catch {
      setError("Couldn't reach the server. Please try again in a moment.");
    } finally {
      challenge.reset();
      setPending(false);
    }
  }

  return (
    <div className="mx-auto max-w-md px-4 py-16 sm:px-6 sm:py-24">
      <h1 className="text-4xl font-bold">Welcome back</h1>
      <p className="mt-2 text-muted">Sign in to continue building.</p>

      <form onSubmit={onSubmit} className="mt-8 space-y-5" noValidate={false}>
        <div>
          <label htmlFor="email" className="font-display font-semibold">Email</label>
          <input
            id="email"
            name="email"
            type="email"
            required
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="mt-1.5 min-h-12 w-full rounded-control border border-line bg-surface px-4 text-ink focus:border-accent"
          />
        </div>
        <div>
          <label htmlFor="password" className="font-display font-semibold">Password</label>
          <input
            id="password"
            name="password"
            type="password"
            required
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="mt-1.5 min-h-12 w-full rounded-control border border-line bg-surface px-4 text-ink focus:border-accent"
          />
        </div>

        {needsMfa && <div><label htmlFor="mfa" className="font-display font-semibold">Authenticator or recovery code</label><input id="mfa" className="mt-1.5 min-h-12 w-full border border-line bg-surface px-4 text-ink" autoComplete="one-time-code" required value={mfaCode} onChange={e=>setMfaCode(e.target.value)} /><p className="mt-2 text-sm text-muted">Enter a fresh six-digit authenticator code, or a single-use recovery code.</p></div>}
        {challenge.control}
        {error && (
          <p role="alert" className="rounded-control border border-danger/40 bg-surface px-4 py-3 text-danger">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={pending || !challenge.ready}
          className="min-h-12 w-full rounded-control bg-ink font-display text-base font-semibold text-paper disabled:opacity-60"
        >
          {pending ? "Signing in…" : "Sign in"}
        </button>
      </form>

      <p className="mt-5 text-center"><Link href="/reset-password" className="text-accent underline">Forgot your password?</Link></p>
      <p className="mt-6 text-center text-muted">
        New to Codezy?{" "}
        <Link href="/register" className="font-semibold text-accent hover:underline">
          Create a free account
        </Link>
      </p>
    </div>
  );
}
