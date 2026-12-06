import { NextRequest, NextResponse } from "next/server";
const api = process.env.API_PROXY_URL ?? "http://localhost:8000";
export async function POST(request: NextRequest) {
  if (request.headers.get("sec-fetch-site") === "cross-site") return NextResponse.json({error:{message:"Invalid request."}}, {status:403});
  if (!request.headers.get("content-type")?.includes("application/json")) return NextResponse.json({error:{message:"Invalid request."}}, {status:415});
  try {
    const body = await request.json();
    const upstream = await fetch(`${api}/api/v1/auth/login`, {method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(body),cache:"no-store"});
    const data = await upstream.json();
    if (!upstream.ok) return NextResponse.json(data,{status:upstream.status});
    const response = NextResponse.json({data:{user:data.data.user}});
    response.cookies.set("codezy_session", data.data.access_token, {httpOnly:true,secure:process.env.NODE_ENV === "production",sameSite:"strict",path:"/",maxAge:60*60*12});
    response.headers.set("Cache-Control","no-store");
    return response;
  } catch { return NextResponse.json({error:{message:"The sign-in service is unavailable."}},{status:503}); }
}
export async function DELETE(request: NextRequest) {
  if (request.headers.get("sec-fetch-site") === "cross-site") return NextResponse.json({error:{message:"Invalid request."}},{status:403});
  const token = request.cookies.get("codezy_session")?.value;
  if (token) {
    try {
      const upstream = await fetch(`${api}/api/v1/auth/logout`, {method:"POST", headers:{authorization:`Bearer ${token}`}, cache:"no-store"});
      if (!upstream.ok && upstream.status !== 401) return NextResponse.json({error:{message:"Could not sign out. Please try again."}},{status:503});
    } catch { return NextResponse.json({error:{message:"Could not sign out. Please try again."}},{status:503}); }
  }
  const response = NextResponse.json({data:{signed_out:true}});
  response.cookies.set("codezy_session", "", {httpOnly:true,secure:process.env.NODE_ENV === "production",sameSite:"strict",path:"/",maxAge:0});
  response.headers.set("Cache-Control","no-store");
  return response;
}
