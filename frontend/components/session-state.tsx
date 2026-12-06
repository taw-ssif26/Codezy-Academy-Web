"use client";
import {createContext,useContext,useEffect,useState,type ReactNode} from "react";
import {usePathname} from "next/navigation";
type User={name:string;role:string;avatar_version:string|null};
type Session={status:"checking"|"signed-in"|"signed-out"|"unavailable";user:User|null};
const SessionContext=createContext<Session>({status:"checking",user:null});
export function SessionProvider({children}:{children:ReactNode}){
 const path=usePathname();const [session,setSession]=useState<Session>({status:"checking",user:null});
 useEffect(()=>{
  const controller=new AbortController();let current=0;
  async function check(){const request=++current;try{
   const r=await fetch('/api/session/me',{cache:'no-store',signal:controller.signal});
   if(controller.signal.aborted||request!==current)return;
   if(r.status===401){setSession({status:'signed-out',user:null});return}
   if(!r.ok)throw Error('unavailable');
   const result=await r.json();const user=result.data;
   if(controller.signal.aborted||request!==current)return;
   if(!user||typeof user.name!=='string'||typeof user.role!=='string')throw Error('invalid response');
   setSession({status:'signed-in',user:{name:user.name,role:user.role,avatar_version:typeof user.avatar_version==='string'?user.avatar_version:null}});
  }catch{if(!controller.signal.aborted&&request===current)setSession(previous=>previous.status==='signed-in'?previous:{status:'unavailable',user:null})}}
  const visible=()=>{if(document.visibilityState==='visible')void check()};
  void check();document.addEventListener('visibilitychange',visible);window.addEventListener('codezy:session-refresh',check);
  return()=>{controller.abort();document.removeEventListener('visibilitychange',visible);window.removeEventListener('codezy:session-refresh',check)};
 },[path]);
 return <SessionContext.Provider value={session}>{children}</SessionContext.Provider>;
}
export function useSession(){return useContext(SessionContext)}
