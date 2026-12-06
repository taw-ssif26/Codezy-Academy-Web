"use client";
import {useEffect} from "react";
import {usePathname} from "next/navigation";

/* Progressive enhancement: content is visible by default, even without JS. */
export function FlightReveal(){
 const path=usePathname();
 useEffect(()=>{
  if(/^\/(admin|dashboard|learn|login|register|reset-password|verify-email)(\/|$)/.test(path)||!("IntersectionObserver" in window))return;
  const motion=window.matchMedia('(prefers-reduced-motion: reduce)');
  const data=window.matchMedia('(prefers-reduced-data: reduce)');
  if(motion.matches||data.matches)return;
  const main=document.querySelector('main');if(!main)return;
  const seen=new WeakSet<Element>();let index=0;
  const clean=(el:Element)=>{el.classList.remove('flight-pending','flight-arriving');(el as HTMLElement).style.removeProperty('--flight-x');(el as HTMLElement).style.removeProperty('--flight-y');(el as HTMLElement).style.removeProperty('--flight-rotate');(el as HTMLElement).style.removeProperty('--flight-delay')};
  const observer=new IntersectionObserver(entries=>{for(const entry of entries){if(!entry.isIntersecting)continue;const el=entry.target;observer.unobserve(el);el.classList.add('flight-arriving');el.addEventListener('animationend',()=>clean(el),{once:true});}},{rootMargin:'80px 0px',threshold:0});
  const scan=()=>{main.querySelectorAll<HTMLElement>('[data-fly]').forEach(el=>{if(seen.has(el))return;seen.add(el);const n=index++;const dirs=[['-38px','8px','-1deg'],['38px','-8px','1deg'],['0px','32px','0deg'],['0px','-28px','0deg']];const [x,y,rotation]=dirs[n%dirs.length];el.style.setProperty('--flight-x',x);el.style.setProperty('--flight-y',y);el.style.setProperty('--flight-rotate',rotation);el.style.setProperty('--flight-delay',`${(n%4)*55}ms`);el.classList.add('flight-pending');observer.observe(el);});};
  const focus=(event:FocusEvent)=>{const target=event.target as Element|null;const element=target?.closest('.flight-pending');if(element){observer.unobserve(element);clean(element)}};
  const disable=()=>{if(motion.matches||data.matches){observer.disconnect();main.querySelectorAll('.flight-pending').forEach(clean)}};
  scan();const mutations=new MutationObserver(scan);mutations.observe(main,{childList:true,subtree:true});main.addEventListener('focusin',focus);motion.addEventListener('change',disable);data.addEventListener('change',disable);
  return()=>{observer.disconnect();mutations.disconnect();main.removeEventListener('focusin',focus);motion.removeEventListener('change',disable);data.removeEventListener('change',disable);main.querySelectorAll('.flight-pending').forEach(clean)};
 },[path]);
 return null;
}
