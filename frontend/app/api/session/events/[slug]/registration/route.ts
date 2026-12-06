import {NextRequest,NextResponse} from "next/server";
const api=process.env.API_PROXY_URL??"http://localhost:8000";
async function forward(request:NextRequest,{params}:{params:Promise<{slug:string}>},method:"GET"|"POST"|"DELETE"){
 if(method!=="GET"&&request.headers.get("sec-fetch-site")==="cross-site")return NextResponse.json({error:{message:"Invalid request."}},{status:403});
 const token=request.cookies.get("codezy_session")?.value;if(!token)return NextResponse.json({error:{message:"Sign in required."}},{status:401});
 const {slug}=await params;if(!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug))return NextResponse.json({error:{message:"Not found."}},{status:404});
 try{const upstream=await fetch(`${api}/api/v1/events/${encodeURIComponent(slug)}/registration`,{method,headers:{authorization:`Bearer ${token}`},cache:"no-store"});return NextResponse.json(await upstream.json(),{status:upstream.status,headers:{"Cache-Control":"no-store"}});}catch{return NextResponse.json({error:{message:"Registration service unavailable."}},{status:503});}
}
export async function GET(r:NextRequest,c:{params:Promise<{slug:string}>}){return forward(r,c,"GET");}
export async function POST(r:NextRequest,c:{params:Promise<{slug:string}>}){return forward(r,c,"POST");}
export async function DELETE(r:NextRequest,c:{params:Promise<{slug:string}>}){return forward(r,c,"DELETE");}
