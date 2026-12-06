"use client";
import {useEffect,useRef,useState} from "react";

type WidgetOptions={sitekey:string;action:string;callback:(token:string)=>void;"expired-callback":()=>void;"error-callback":()=>void;"timeout-callback":()=>void};
type TurnstileApi={render:(container:HTMLElement,options:WidgetOptions)=>string;reset:(id:string)=>void;remove:(id:string)=>void};
declare global {interface Window {turnstile?:TurnstileApi}}
let scriptPromise:Promise<void>|null=null;
function loadScript():Promise<void>{
 if(window.turnstile)return Promise.resolve();
 if(scriptPromise)return scriptPromise;
 scriptPromise=new Promise<void>((resolve,reject)=>{
  const script=document.createElement('script');script.src='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';script.async=true;script.defer=true;
  script.onload=()=>window.turnstile?resolve():reject(new Error('Challenge script unavailable'));
  script.onerror=()=>{script.remove();reject(new Error('Challenge script unavailable'))};
  document.head.appendChild(script);
 }).catch(e=>{scriptPromise=null;throw e});
 return scriptPromise;
}
export function useTurnstile(action:string,active=true){
 const container=useRef<HTMLDivElement>(null),widget=useRef<string|null>(null);
 const [state,setState]=useState<'loading'|'disabled'|'waiting'|'ready'|'error'>('loading');
 const [token,setToken]=useState('');const [attempt,setAttempt]=useState(0);
 useEffect(()=>{
  if(!active)return;
  let cancelled=false;setToken('');setState('loading');
  async function setup(){
   try{
    const response=await fetch('/api/v1/auth/turnstile',{cache:'no-store'});if(!response.ok)throw Error('config');
    const result=await response.json() as {data:{enabled:boolean;site_key:string}};
    if(cancelled)return;
    if(!result.data.enabled){setState('disabled');return;}
    if(!result.data.site_key)throw Error('config');
    await loadScript();if(cancelled)return;
    if(!container.current||!window.turnstile)throw Error('widget');
    setState('waiting');
    widget.current=window.turnstile.render(container.current,{sitekey:result.data.site_key,action,
     callback:(value)=>{if(!cancelled){setToken(value);setState('ready')}},
     'expired-callback':()=>{if(!cancelled){setToken('');setState('waiting')}},
     'timeout-callback':()=>{if(!cancelled){setToken('');setState('error')}},
     'error-callback':()=>{if(!cancelled){setToken('');setState('error')}}});
   }catch{if(!cancelled){setToken('');setState('error')}}
  }
  void setup();
  return ()=>{cancelled=true;if(widget.current&&window.turnstile){window.turnstile.remove(widget.current);widget.current=null}};
 },[action,active,attempt]);
 function reset(){setToken('');if(widget.current&&window.turnstile){setState('waiting');window.turnstile.reset(widget.current)}}
 const ready=active&&(state==='disabled'||state==='ready');
 const control=active?<div><div ref={container} /><div className="mt-2 text-sm text-muted" role="status">{state==='loading'?'Loading security check…':state==='waiting'?'Complete the security check to continue.':state==='ready'?'Security check complete.':state==='error'?'Security check unavailable. Check your connection and try again.':null}</div>{state==='error'&&<button type="button" onClick={()=>setAttempt(x=>x+1)} className="min-h-11 text-sm text-accent underline">Retry security check</button>}</div>:null;
 return {control,token,ready,reset};
}
