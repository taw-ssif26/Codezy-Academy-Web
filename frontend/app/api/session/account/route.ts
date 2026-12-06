import {NextRequest,NextResponse} from "next/server";
const api=process.env.API_PROXY_URL??"http://localhost:8000";
export async function GET(req:NextRequest){
 const token=req.cookies.get("codezy_session")?.value;if(!token)return NextResponse.json({error:{message:"Sign in required."}},{status:401});
 try{const r=await fetch(`${api}/api/v1/auth/export`,{headers:{authorization:`Bearer ${token}`},cache:"no-store"});return NextResponse.json(await r.json(),{status:r.status,headers:{"Cache-Control":"no-store"}});}catch{return NextResponse.json({error:{message:"Account service unavailable."}},{status:503});}
}
export async function DELETE(req:NextRequest){
 if(req.headers.get("sec-fetch-site")==="cross-site"||!req.headers.get("content-type")?.startsWith("application/json"))return NextResponse.json({error:{message:"Invalid request."}},{status:403});
 const token=req.cookies.get("codezy_session")?.value;if(!token)return NextResponse.json({error:{message:"Sign in required."}},{status:401});
 try{const body=await req.json();const r=await fetch(`${api}/api/v1/auth/delete-account`,{method:"POST",headers:{authorization:`Bearer ${token}`,"content-type":"application/json"},body:JSON.stringify(body),cache:"no-store"});const response=NextResponse.json(await r.json(),{status:r.status,headers:{"Cache-Control":"no-store"}});if(r.ok)response.cookies.set("codezy_session","",{httpOnly:true,secure:process.env.NODE_ENV==="production",sameSite:"strict",path:"/",maxAge:0});return response;}catch{return NextResponse.json({error:{message:"Account service unavailable."}},{status:503});}
}
