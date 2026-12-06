import { NextRequest, NextResponse } from "next/server";
const api = process.env.API_PROXY_URL ?? "http://localhost:8000";
export async function POST(request: NextRequest, {params}:{params:Promise<{slug:string}>}) {
  if (request.headers.get("sec-fetch-site") === "cross-site") return NextResponse.json({error:{message:"Invalid request."}},{status:403});
  const token=request.cookies.get("codezy_session")?.value;
  if(!token) return NextResponse.json({error:{message:"Sign in required."}},{status:401});
  const {slug}=await params;
  try {
    const upstream=await fetch(`${api}/api/v1/courses/${encodeURIComponent(slug)}/enroll`,{method:"POST",headers:{authorization:`Bearer ${token}`},cache:"no-store"});
    return NextResponse.json(await upstream.json(),{status:upstream.status,headers:{"Cache-Control":"no-store"}});
  } catch { return NextResponse.json({error:{message:"Enrollment is unavailable. Please try again."}},{status:503}); }
}
