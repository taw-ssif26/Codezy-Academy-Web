"use client";
import {useEffect,useState} from 'react';
export function ProfileAvatar({name,version,large=false}:{name:string;version:string|null;large?:boolean}){
 const [failed,setFailed]=useState(false);useEffect(()=>setFailed(false),[version]);
 const initials=name.trim().split(/\s+/).slice(0,2).map(part=>part[0]?.toUpperCase()).join('')||'?';
 return <span className={large?'profile-avatar profile-avatar-large':'profile-avatar'} aria-hidden="true">{version&&!failed?(
 // Authenticated same-origin image route; no external requests or public URLs.
 // eslint-disable-next-line @next/next/no-img-element
 <img src={`/api/session/avatar?v=${encodeURIComponent(version)}`} alt="" onError={()=>setFailed(true)} />):initials}</span>;
}
