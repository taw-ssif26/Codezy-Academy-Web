import { NextRequest, NextResponse } from "next/server";
const api = process.env.API_PROXY_URL ?? "http://localhost:8000";
async function change(request: NextRequest, {params}:{params:Promise<{slug:string;lesson:string}>}) {
  if (request.headers.get("sec-fetch-site") === "cross-site") return NextResponse.json({error:{message:"Invalid request."}},{status:403});
  const token=request.cookies.get("codezy_session")?.value;
  if(!token) return NextResponse.json({error:{message:"Sign in required."}},{status:401});
  const {slug,lesson}=await params;
  try {
    const response=await fetch(`${api}/api/v1/me/courses/${encodeURIComponent(slug)}/lessons/${encodeURIComponent(lesson)}/completion`,{method:request.method,headers:{authorization:`Bearer ${token}`},cache:"no-store"});
    return NextResponse.json(await response.json(),{status:response.status,headers:{"Cache-Control":"no-store"}});
  } catch { return NextResponse.json({error:{message:"Progress could not be saved. Please try again."}},{status:503}); }
}
export const PUT=change;
export const DELETE=change;
