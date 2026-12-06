import {NextRequest,NextResponse} from "next/server";
const api=process.env.API_PROXY_URL??"http://localhost:8000";
async function forward(req:NextRequest,method:"GET"|"POST"){
 if(method==="POST"&&(req.headers.get("sec-fetch-site")==="cross-site"||!req.headers.get("content-type")?.startsWith("application/json")))return NextResponse.json({error:{message:"Invalid request."}},{status:403});
 const token=req.cookies.get("codezy_session")?.value;if(!token)return NextResponse.json({error:{message:"Sign in required."}},{status:401});
 try{const res=await fetch(`${api}/api/v1/me/project-submissions${method==="GET"?req.nextUrl.search:""}`,{method,headers:{authorization:`Bearer ${token}`,"content-type":"application/json"},body:method==="POST"?JSON.stringify(await req.json()):undefined,cache:"no-store"});return NextResponse.json(await res.json(),{status:res.status,headers:{"Cache-Control":"no-store"}});}catch{return NextResponse.json({error:{message:"Project service unavailable."}},{status:503});}
}
export async function GET(r:NextRequest){return forward(r,"GET");}
export async function POST(r:NextRequest){return forward(r,"POST");}
