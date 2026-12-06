"use client";

import Link from "next/link";
import Image from "next/image";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";
import { ProfileAvatar } from "@/components/profile-avatar";
import { useSession } from "@/components/session-state";
import { ThemeSelector } from "@/components/theme";
import { SectionIcon } from "@/components/section-icon";

const LINKS = [
  { href: "/courses", label: "Courses" },
  { href: "/bootcamps", label: "Bootcamps" },
  { href: "/events", label: "Events" },
  { href: "/projects", label: "Projects" },
  { href: "/team", label: "Team" },
  { href: "/about", label: "About" },
  { href: "/pricing", label: "Pricing" },
];

function isActivePath(pathname: string, href: string) {
  return pathname === href || (href !== "/" && pathname.startsWith(`${href}/`));
}

function Wordmark() {
  return (
    <Link href="/" className="codezy-brand" aria-label="Codezy Academy — home">
      <Image src="/images/codezy-mark.png" width={368} height={457} alt="" className="codezy-brand-mark" priority />
      <span className="codezy-brand-wordmark" aria-hidden="true">
        <Image src="/images/codezy-wordmark-light.png" width={800} height={265} alt="" className="brand-word-light" priority />
        <Image src="/images/codezy-wordmark-dark.png" width={800} height={265} alt="" className="brand-word-dark" priority />
      </span>
    </Link>
  );
}

export function SiteNav() {
  const pathname = usePathname();
  const session = useSession();
  const router = useRouter();
  const [dialHref, setDialHref] = useState<string | null>(null);
  const [dialSettled, setDialSettled] = useState(false);
  const drag = useRef<{ start: number; index: number; moved: boolean } | null>(null);
  const suppressClick = useRef(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const menuButtonRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    setMenuOpen(false);
    setDialHref(null);
    setDialSettled(false);
  }, [pathname]);

  useEffect(() => {
    if (!menuOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setMenuOpen(false);
        menuButtonRef.current?.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [menuOpen]);

  const isActive = (href: string) =>
    pathname === href || (href !== "/" && pathname.startsWith(`${href}/`));
  const primaryLinks = [{ href: "/", label: "Home" }, ...LINKS];
  const hasPrimaryMatch = primaryLinks.some((link) => isActive(link.href));
  const specialLabels: Record<string, string> = { "/dashboard": "Dashboard", "/login": "Sign in", "/register": "Join", "/verify-email": "Verify", "/search": "Search", "/community": "Community" };
  const currentLabel = specialLabels[pathname] ?? "Current page";
  const orbitLinks = hasPrimaryMatch ? primaryLinks : [{ href: pathname, label: currentLabel }, ...LINKS];
  const currentIndex = orbitLinks.findIndex((link) => isActive(link.href));
  const selectedIndex = orbitLinks.findIndex((link) => link.href === dialHref);
  const centerIndex = selectedIndex >= 0 ? selectedIndex : (currentIndex < 0 ? 0 : currentIndex);
  const previousLink = orbitLinks[(centerIndex - 1 + orbitLinks.length) % orbitLinks.length];
  const currentLink = orbitLinks[centerIndex];
  const nextLink = orbitLinks[(centerIndex + 1) % orbitLinks.length];
  const orbitOffsets = [24, 12, 4, 0, 4, 12, 24, 40];

  useEffect(() => {
    if (!dialSettled || !dialHref || isActivePath(pathname, dialHref)) return;
    const timer = window.setTimeout(() => { setDialSettled(false); router.push(dialHref); }, 1000);
    return () => window.clearTimeout(timer);
  }, [dialHref, dialSettled, pathname, router]);

  const onDialDown = (event: ReactPointerEvent<HTMLElement>) => {
    if (event.button !== 0) return;
    setDialSettled(false);
    suppressClick.current = false;
    drag.current = { start: event.clientX, index: centerIndex, moved: false };
  };
  const onDialMove = (event: ReactPointerEvent<HTMLElement>) => {
    const state = drag.current;
    if (!state) return;
    const distance = event.clientX - state.start;
    if (!state.moved && Math.abs(distance) > 8) {
      state.moved = true;
      event.currentTarget.setPointerCapture(event.pointerId);
    }
    if (!state.moved) return;
    const step = Math.max(45, Math.min(90, event.currentTarget.clientWidth / 8));
    const index = ((state.index - Math.round(distance / step)) % orbitLinks.length + orbitLinks.length) % orbitLinks.length;
    setDialHref(orbitLinks[index].href);
    setDialSettled(true);
  };
  const onDialUp = () => {
    if (drag.current?.moved) { suppressClick.current = true; setDialSettled(true); }
    drag.current = null;
  };
  const onDialCancel = () => { drag.current = null; setDialHref(null); setDialSettled(false); };
  const dialHandlers = {
    onPointerDown: onDialDown, onPointerMove: onDialMove, onPointerUp: onDialUp,
    onPointerCancel: onDialCancel,
    onClickCapture: (event: React.MouseEvent<HTMLElement>) => {
      if (suppressClick.current) { event.preventDefault(); event.stopPropagation(); suppressClick.current = false; }
    },
    onDragStart: (event: React.DragEvent<HTMLElement>) => event.preventDefault(),
  };

  return (
    <header className="site-header">
      <div className="site-header-inner">
        <Wordmark />
        <div className="header-note" aria-hidden="true">A PLACE FOR CURIOUS MINDS <span> / </span> EST. FOR BUILDERS</div>
        <div className="flex items-center gap-2"><ThemeSelector />{session.status === "signed-out" ? <><Link href="/login" className="header-signin hidden sm:inline-flex">Sign in</Link><Link href="/register" className="header-join hidden sm:inline-flex">Join Codezy</Link></> : session.status === "signed-in" ? <><Link href="/dashboard" className="header-join hidden sm:inline-flex"><ProfileAvatar name={session.user?.name??""} version={session.user?.avatar_version??null}/>My dashboard</Link>{session.user?.role === "admin" && <Link href="/admin" className="header-signin hidden lg:inline-flex">Admin</Link>}</> : session.status === "unavailable" ? <Link href="/dashboard" className="header-signin hidden sm:inline-flex">Account</Link> : null}
          <button ref={menuButtonRef} type="button" aria-expanded={menuOpen} aria-controls="mobile-menu" onClick={() => setMenuOpen(v => !v)} className="mobile-nav-button lg:hidden" aria-label={menuOpen ? "Close menu" : "Open menu"}><span aria-hidden="true">{menuOpen ? "×" : "☰"}</span></button>
        </div>
      </div>
      <nav aria-label="Primary" className="orbital-nav hidden lg:block">
        <div className="orbit-stage dial-interactive" {...dialHandlers}>
          <svg className="orbital-track" viewBox="0 0 1000 110" preserveAspectRatio="none" aria-hidden="true">
            <path className="dial-frame" d="M 18 106 L 18 72 Q 500 -48 982 72 L 982 106 Z" />
            <path className="dial-guide" d="M 66 80 Q 500 -2 934 80" />
            <path className="dial-tick" d="M 500 7 L 500 17 M 332 20 L 335 27 M 668 20 L 665 27 M 170 43 L 174 49 M 830 43 L 826 49" />
          </svg>
          <ul>{orbitLinks.map((link, index) => {
            const slot = (index - centerIndex + 3 + orbitLinks.length) % orbitLinks.length;
            const active = index === centerIndex;
            return <li key={link.href} style={{ "--orbit-position": `${18.5 + slot * 10.5}%`, "--orbit-y": `${orbitOffsets[slot]}px` } as React.CSSProperties}>
              <Link href={link.href} aria-current={isActive(link.href) ? "page" : undefined} className={active ? "orbital-link active" : "orbital-link"}><SectionIcon href={link.href} />{link.label}</Link>
            </li>;
          })}</ul>
        </div>
      </nav>
      <nav className="mobile-dial-nav lg:hidden" aria-label="Mobile primary">
        <div className="mobile-dial-stage dial-interactive" {...dialHandlers}>
          <svg viewBox="0 0 360 92" preserveAspectRatio="none" aria-hidden="true" className="mobile-dial-track"><path d="M 4 87 L 4 55 Q 180 -20 356 55 L 356 87 Z" /><path d="M 24 68 Q 180 5 336 68" /><path d="M 180 8 L 180 16" /></svg>
          <Link key={`prev-${previousLink.href}`} className="mobile-dial-link mobile-dial-prev" href={previousLink.href} aria-label={`Previous destination: ${previousLink.label}`}><span aria-hidden="true">‹</span><SectionIcon href={previousLink.href} />{previousLink.label}</Link>
          <Link key={`current-${currentLink.href}`} className="mobile-dial-link mobile-dial-current" href={currentLink.href} aria-current={isActive(currentLink.href) ? "page" : undefined}><SectionIcon href={currentLink.href} />{currentLink.label}</Link>
          <Link key={`next-${nextLink.href}`} className="mobile-dial-link mobile-dial-next" href={nextLink.href} aria-label={`Next destination: ${nextLink.label}`}><SectionIcon href={nextLink.href} />{nextLink.label}<span aria-hidden="true">›</span></Link>
        </div>
      </nav>
      <p className="dial-instruction">Drag the dial · pause to explore <span className="sr-only">or select a link to navigate immediately</span></p>
      <div className="scroll-progress" aria-hidden="true" />
      {menuOpen && <nav id="mobile-menu" aria-label="Mobile navigation" className="mobile-nav lg:hidden"><ul>{[{ href: "/", label: "Home" }, ...LINKS].map(link => <li key={link.href}><Link href={link.href} aria-current={isActive(link.href) ? "page" : undefined}><SectionIcon href={link.href}/>{link.label}</Link></li>)}{session.status === "signed-out" ? <><li><Link href="/login"><SectionIcon href="/login"/>Sign in</Link></li><li><Link href="/register"><SectionIcon href="/register"/>Join Codezy</Link></li></> : session.status === "signed-in" ? <><li><Link href="/dashboard"><ProfileAvatar name={session.user?.name??""} version={session.user?.avatar_version??null}/>My dashboard</Link></li>{session.user?.role === "admin" && <li><Link href="/admin"><SectionIcon href="/admin"/>Admin dashboard</Link></li>}</> : session.status === "unavailable" ? <li><Link href="/dashboard"><SectionIcon href="/dashboard"/>Account</Link></li> : null}</ul></nav>}
    </header>
  );
}

export function SiteFooter() {
  const session = useSession();
  return (
    <footer className="border-t border-line bg-paper">
      <div className="mx-auto grid max-w-6xl gap-10 px-4 py-14 sm:grid-cols-3 sm:px-6">
        <div>
          <p className="font-display text-2xl font-semibold">Codezy Academy</p>
          <p className="mt-3 max-w-xs text-sm leading-relaxed text-muted">
            A technology and learning community for young and beginner builders.
            Build what doesn&apos;t exist.
          </p>
          <p className="mt-5 font-mono text-[11px] uppercase tracking-[0.18em] text-faint">
            Dhaka · Est. for builders
          </p>
        </div>
        <nav aria-label="Footer">
          <p className="font-mono text-[11px] font-medium uppercase tracking-[0.18em] text-faint">
            Explore
          </p>
          <ul className="mt-4 space-y-2.5 text-[15px]">
            {LINKS.map((l) => (
              <li key={l.href}>
                <Link href={l.href} className="text-muted transition-colors hover:text-accent">
                  {l.label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
        <nav aria-label="Account">
          <p className="font-mono text-[11px] font-medium uppercase tracking-[0.18em] text-faint">
            Account
          </p>
          <ul className="mt-4 space-y-2.5 text-[15px]">
            {session.status === "signed-out" ? <><li><Link href="/login" className="text-muted transition-colors hover:text-accent">Sign in</Link></li><li><Link href="/register" className="text-muted transition-colors hover:text-accent">Create account</Link></li></> : session.status === "signed-in" ? <><li><Link href="/dashboard" className="text-muted transition-colors hover:text-accent">My dashboard</Link></li>{session.user?.role === "admin" && <li><Link href="/admin" className="text-muted transition-colors hover:text-accent">Admin dashboard</Link></li>}</> : session.status === "unavailable" ? <li><Link href="/dashboard" className="text-muted transition-colors hover:text-accent">Account</Link></li> : null}
            <li><Link href="/search" className="text-muted transition-colors hover:text-accent">Search</Link></li>
            <li><Link href="/community" className="text-muted transition-colors hover:text-accent">Community</Link></li>
          </ul>
        </nav>
      </div>
      <div className="border-t border-line">
        <p className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 px-4 py-5 text-xs text-faint sm:px-6">
          <span>© {new Date().getFullYear()} Codezy Academy</span>
          <span className="font-mono uppercase tracking-[0.14em]">Build what doesn&apos;t exist</span>
        </p>
      </div>
    </footer>
  );
}
