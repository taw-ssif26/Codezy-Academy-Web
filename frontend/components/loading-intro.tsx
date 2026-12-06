"use client";

import { useEffect, useState } from "react";

/** A decorative first-load transition; the page remains available to assistive tech. */
export function LoadingIntro() {
  const [mounted, setMounted] = useState(true);

  useEffect(() => {
    const timer = window.setTimeout(() => setMounted(false), 750);
    return () => window.clearTimeout(timer);
  }, []);

  if (!mounted) return null;
  return (
    <div className="loading-intro" aria-hidden="true">
      <div className="loading-intro-inner">
        <div className="loading-intro-logo">
          {/* The locally hosted Codezy logo is decorative; the page is available underneath. */}
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/images/codezy-mark.png" alt="" width="72" height="89" />
        </div>
        <div className="loading-intro-wordmark">CODE<span>ZY</span></div>
        <div className="loading-intro-caption">A place for curious minds</div>
        <div className="loading-intro-line"><span /></div>
        <div className="loading-intro-footer">EXPLORE <b>·</b> LEARN <b>·</b> BUILD</div>
      </div>
    </div>
  );
}
