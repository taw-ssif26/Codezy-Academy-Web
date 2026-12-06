"use client";
import {useState} from "react";
import {useRouter} from "next/navigation";

export function LessonCompletion({course,lesson,initial}:{course:string;lesson:string;initial:boolean}) {
  const [completed,setCompleted]=useState(initial);
  const [pending,setPending]=useState(false);
  const [message,setMessage]=useState("");
  const router=useRouter();
  async function toggle() {
    setPending(true);setMessage("");
    try {
      const res=await fetch(`/api/session/learning/${encodeURIComponent(course)}/${encodeURIComponent(lesson)}/completion`,{method:completed?"DELETE":"PUT"});
      const data=await res.json();
      if(!res.ok) throw new Error(data.error?.message??"Progress could not be saved.");
      setCompleted(data.data.completed);setMessage(data.data.completed?"Lesson marked complete.":"Lesson marked incomplete.");router.refresh();
    } catch (error) {setMessage(error instanceof Error?error.message:"Progress could not be saved.");}
    finally {setPending(false);}
  }
  return <div className="mt-12 border-t border-line pt-6"><button type="button" onClick={toggle} disabled={pending} className="min-h-12 rounded-control bg-accent px-6 font-semibold text-on-accent disabled:opacity-60">{pending?"Saving…":completed?"Mark as incomplete":"Mark lesson complete"}</button><p role="status" className="mt-3 text-sm text-muted">{message || (completed?"Completed":"Mark this lesson complete when you’re ready.")}</p></div>;
}
