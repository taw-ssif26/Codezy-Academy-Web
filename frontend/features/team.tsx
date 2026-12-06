"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { TeamMember } from "@/lib/types";

/**
 * Meet the Team — "The people behind the build."
 *
 * Floating profile cards composed at different positions and depths with varied
 * idle drift (never in sync). Hover/focus raises one card and de-emphasizes the
 * rest. Activation opens an accessible <dialog> profile; closing returns focus
 * to the card that opened it. Touch: tap opens. Reduced motion: static cards.
 * Mobile: touch-friendly stack.
 */

interface CardSpot {
  left: string;
  top: string;
  depth: number;
  drift: string;
  delay: string;
  rot: string;
}

const SPOTS: CardSpot[] = [
  { left: "1%", top: "4%", depth: 0.92, drift: "11s", delay: "0s", rot: "-0.8deg" },
  { left: "19%", top: "38%", depth: 1, drift: "8s", delay: "-3s", rot: "0.5deg" },
  { left: "38%", top: "0%", depth: 0.88, drift: "13s", delay: "-6s", rot: "-0.4deg" },
  { left: "57%", top: "34%", depth: 1, drift: "9s", delay: "-1.5s", rot: "0.6deg" },
  { left: "70%", top: "6%", depth: 0.95, drift: "10s", delay: "-4.5s", rot: "-0.5deg" },
  { left: "30%", top: "64%", depth: 0.93, drift: "12s", delay: "-8s", rot: "0.3deg" },
];

function initials(name: string): string {
  return name
    .replace(/^Placeholder\s*—\s*/i, "")
    .split(/\s+/)
    .slice(0, 2)
    .map((w) => w[0]?.toUpperCase() ?? "")
    .join("");
}

function safeHttps(value: string | null | undefined): boolean {
  try { const url = new URL(value ?? ""); return url.protocol === "https:" && !!url.hostname && !url.username && !url.password; } catch { return false; }
}

function Avatar({ member, large = false }: { member: TeamMember; large?: boolean }) {
  const [failed, setFailed] = useState(false);
  const size = large ? "h-20 w-20 text-2xl" : "h-12 w-12 text-base";
  return (
    <span
      aria-hidden="true"
      className={`relative grid shrink-0 place-items-center rounded-full border border-line bg-accent-soft font-display font-medium text-accent ${size}`}
    >
      <span className="orbit-ring absolute inset-0" />
      <span className="orbit-dot absolute -top-[3px] left-1/2 h-[6px] w-[6px] -translate-x-1/2" />
      {member.portrait && (safeHttps(member.portrait) || /^\/api\/v1\/media\/[a-f0-9-]{36}$/.test(member.portrait)) && !failed ? (
        // Direct approved HTTPS portraits; initials remain as a fallback.
        // eslint-disable-next-line @next/next/no-img-element
        <img src={member.portrait} alt="" loading="lazy" referrerPolicy="no-referrer" onError={() => setFailed(true)} className="h-full w-full rounded-full object-cover" />
      ) : initials(member.name)}
    </span>
  );
}

function ProfileDialog({
  member,
  onClose,
}: {
  member: TeamMember;
  onClose: () => void;
}) {
  const dialogRef = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dlg = dialogRef.current;
    if (dlg && !dlg.open) dlg.showModal();
  }, []);

  const requestClose = () => dialogRef.current?.close();

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="profile-name"
      onClose={onClose}
      onClick={(e) => {
        if (e.target === dialogRef.current) requestClose();
      }}
      className="w-[min(92vw,34rem)] rounded-card border border-line bg-surface p-0 text-ink shadow-lift backdrop:bg-ink/50"
    >
      <div className="p-7 sm:p-9">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-center gap-4">
            <Avatar member={member} large />
            <div>
              <h3 id="profile-name" className="font-display text-2xl font-medium">
                {member.name}
              </h3>
              <p className="text-accent">{member.role}</p>
              {member.placeholder && (
                <p className="mt-1.5 inline-block rounded-full bg-accent-soft px-2.5 py-0.5 text-xs font-semibold text-accent">
                  Placeholder profile — editable in admin
                </p>
              )}
            </div>
          </div>
          <button
            type="button"
            onClick={requestClose}
            aria-label="Close profile"
            className="inline-flex min-h-11 min-w-11 items-center justify-center rounded-control border border-line text-xl leading-none hover:border-ink hover:text-ink"
          >
            ×
          </button>
        </div>

        <p className="mt-5 leading-relaxed text-muted">{member.intro}</p>

        <h4 className="mt-7 font-mono text-[11px] font-medium uppercase tracking-[0.18em] text-faint">
          What they work on
        </h4>
        <p className="mt-2 leading-relaxed">{member.focus}</p>

        {member.skills.length > 0 && (
          <>
            <h4 className="mt-7 font-mono text-[11px] font-medium uppercase tracking-[0.18em] text-faint">
              Skills &amp; interests
            </h4>
            <ul className="mt-3 flex flex-wrap gap-2">
              {member.skills.map((s) => (
                <li
                  key={s}
                  className="rounded-full border border-line bg-paper px-3 py-1 text-sm text-muted"
                >
                  {s}
                </li>
              ))}
            </ul>
          </>
        )}

        {member.principle && (
          <blockquote className="mt-7 border-l-2 border-accent pl-4 font-display text-lg italic text-muted">
            {member.principle}
          </blockquote>
        )}

        {member.links.length > 0 && (
          <ul className="mt-7 flex flex-wrap gap-3">
            {member.links.filter((l) => safeHttps(l.href)).map((l) => (
              <li key={l.href}>
                <a
                  href={l.href}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex min-h-11 items-center rounded-control bg-ink px-4 py-2 font-semibold text-paper hover:bg-accent"
                >
                  {l.label} ↗
                </a>
              </li>
            ))}
          </ul>
        )}
      </div>
    </dialog>
  );
}

export function TeamShowcase({ members }: { members: TeamMember[] }) {
  const [activeId, setActiveId] = useState<string | null>(null);
  const [openMember, setOpenMember] = useState<TeamMember | null>(null);
  const cardRefs = useRef<Map<string, HTMLButtonElement>>(new Map());
  const showcaseRef = useRef<HTMLDivElement>(null);
  const [inView, setInView] = useState(false);
  useEffect(() => {
    const element = showcaseRef.current;
    if (!element) return;
    if (!("IntersectionObserver" in window)) { setInView(true); return; }
    const observer = new IntersectionObserver(([entry]) => setInView(entry.isIntersecting));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  const openProfile = useCallback((member: TeamMember) => {
    setOpenMember(member);
  }, []);

  const closeProfile = useCallback(() => {
    setOpenMember(null);
    if (openMember) {
      cardRefs.current.get(openMember.id)?.focus();
    }
  }, [openMember]);

  const cardButton = (member: TeamMember, spot: CardSpot | undefined, index: number) => {
    const isActive = activeId === member.id;
    const dimmed = activeId !== null && !isActive;
    const depth = spot?.depth ?? 1;

    return (
      <button
        key={member.id}
        ref={(el) => {
          if (el) cardRefs.current.set(member.id, el);
        }}
        type="button"
        onClick={() => openProfile(member)}
        onMouseEnter={() => setActiveId(member.id)}
        onMouseLeave={() => setActiveId(null)}
        onFocus={() => setActiveId(member.id)}
        onBlur={() => setActiveId(null)}
        aria-haspopup="dialog"
        aria-label={`${member.name}, ${member.role} — view profile`}
        className="group w-full text-left transition-all duration-300"
        style={
          spot
            ? {
                transform: isActive
                  ? "translateY(-10px) scale(1.04) rotate(0deg)"
                  : `scale(${depth}) rotate(${spot.rot})`,
                opacity: dimmed ? 0.45 : 1,
                zIndex: isActive ? 30 : 10 + index,
              }
            : { opacity: dimmed ? 0.6 : 1 }
        }
      >
        <span
          className="block animate-drift"
          style={
            spot
              ? ({
                  "--drift-duration": spot.drift,
                  animationDelay: spot.delay,
                  animationPlayState: inView ? "running" : "paused",
                } as React.CSSProperties)
              : undefined
          }
        >
          <span
            className={`block rounded-card border bg-surface p-5 transition-all duration-300 ${
              isActive
                ? "border-ink/25 shadow-lift"
                : "border-line shadow-card"
            }`}
          >
            <span className="flex items-center gap-3">
              <Avatar member={member} />
              <span>
                <span className="block font-display text-lg font-medium leading-tight">
                  {member.name}
                </span>
                <span className="block text-sm text-accent">{member.role}</span>
              </span>
            </span>
            <span className="mt-3 block text-sm leading-relaxed text-muted">{member.focus}</span>
            <span className="mt-4 flex items-center justify-between border-t border-line pt-3">
              {member.placeholder ? (
                <span className="rounded-full bg-accent-soft px-2.5 py-0.5 text-xs font-semibold text-accent">
                  Placeholder
                </span>
              ) : (
                <span />
              )}
              <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-faint transition-colors group-hover:text-accent">
                View profile →
              </span>
            </span>
          </span>
        </span>
      </button>
    );
  };

  return (
    <>
      <div ref={showcaseRef}>
      {/* Desktop: floating composition */}
      <div className="relative hidden min-h-[620px] lg:block" aria-label="Team members">
        {members.slice(0, SPOTS.length).map((member, i) => (
          <div
            key={member.id}
            className="absolute w-[270px]"
            style={{ left: SPOTS[i % SPOTS.length].left, top: SPOTS[i % SPOTS.length].top }}
          >
            {cardButton(member, SPOTS[i % SPOTS.length], i)}
          </div>
        ))}
      </div>

      {members.length > SPOTS.length && <div className="hidden gap-4 lg:grid lg:grid-cols-3">{members.slice(SPOTS.length).map((member) => <div key={member.id}>{cardButton(member, undefined, 0)}</div>)}</div>}

      {/* Mobile/tablet: touch-friendly stack */}
      <div className="grid gap-4 sm:grid-cols-2 lg:hidden">
        {members.map((member) => (
          <div key={member.id}>{cardButton(member, undefined, 0)}</div>
        ))}
      </div>

      </div>
      {openMember ? <ProfileDialog member={openMember} onClose={closeProfile} /> : null}
    </>
  );
}

