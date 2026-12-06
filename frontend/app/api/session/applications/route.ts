import {NextRequest,NextResponse} from "next/server";
const api=process.env.API_PROXY_URL??"http://localhost:8000";
export async function GET(req:NextRequest){
 const token=req.cookies.get("codezy_session")?.value;if(!token)return NextResponse.json({error:{message:"Sign in required."}},{status:401});
 try{const upstream=await fetch(`${api}/api/v1/me/bootcamp-applications${req.nextUrl.search}`,{headers:{authorization:`Bearer ${token}`},cache:"no-store"});return NextResponse.json(await upstream.json(),{status:upstream.status,headers:{"Cache-Control":"no-store"}});}catch{return NextResponse.json({error:{message:"Application service unavailable."}},{status:503});}
}
