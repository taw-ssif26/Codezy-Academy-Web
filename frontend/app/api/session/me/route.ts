import { NextRequest, NextResponse } from "next/server";
const api = process.env.API_PROXY_URL ?? "http://localhost:8000";
async function forward(request: NextRequest, method: "GET" | "PATCH") {
  if (method === "PATCH" && (request.headers.get("sec-fetch-site") === "cross-site" || !request.headers.get("content-type")?.includes("application/json"))) return NextResponse.json({error:{message:"Invalid request."}},{status:403});
  const token = request.cookies.get("codezy_session")?.value;
  if (!token) return NextResponse.json({error:{message:"Sign in required."}},{status:401});
  try {
    const body = method === "PATCH" ? JSON.stringify(await request.json()) : undefined;
    const upstream = await fetch(`${api}/api/v1/auth/me`, {method,headers:{authorization:`Bearer ${token}`,"content-type":"application/json"},body,cache:"no-store",signal:AbortSignal.timeout(8000)});
    return NextResponse.json(await upstream.json(),{status:upstream.status,headers:{"Cache-Control":"no-store"}});
  } catch { return NextResponse.json({error:{message:"The account service is unavailable."}},{status:503}); }
}
export async function GET(request: NextRequest) { return forward(request,"GET"); }
export async function PATCH(request: NextRequest) { return forward(request,"PATCH"); }
