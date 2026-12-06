import {NextRequest,NextResponse} from "next/server";
const api=process.env.API_PROXY_URL??"http://localhost:8000";
export async function POST(request:NextRequest,{params}:{params:Promise<{action:string}>}){
 if(request.headers.get("sec-fetch-site")==="cross-site"||!request.headers.get("content-type")?.startsWith("application/json"))return NextResponse.json({error:{message:"Invalid request."}},{status:403});
 const {action}=await params;if(!["setup","confirm","replace-start","replace-confirm"].includes(action))return NextResponse.json({error:{message:"Not found."}},{status:404});
 const token=request.cookies.get("codezy_session")?.value;if(!token)return NextResponse.json({error:{message:"Sign in required."}},{status:401});
 try{const body=await request.json();const upstream=await fetch(`${api}/api/v1/auth/mfa/${action}`,{method:"POST",headers:{authorization:`Bearer ${token}`,"content-type":"application/json"},body:JSON.stringify(body),cache:"no-store"});const response=NextResponse.json(await upstream.json(),{status:upstream.status,headers:{"Cache-Control":"no-store"}});if(upstream.ok&&(action==="confirm"||action==="replace-confirm"))response.cookies.set("codezy_session","",{httpOnly:true,secure:process.env.NODE_ENV==="production",sameSite:"strict",path:"/",maxAge:0});return response;}catch{return NextResponse.json({error:{message:"MFA service unavailable."}},{status:503});}
}
