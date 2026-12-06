import {NextRequest,NextResponse} from "next/server";
const api=process.env.API_PROXY_URL??"http://localhost:8000";
export async function DELETE(req:NextRequest,{params}:{params:Promise<{id:string}>}){
 if(req.headers.get("sec-fetch-site")==="cross-site")return NextResponse.json({error:{message:"Invalid request."}},{status:403});
 const token=req.cookies.get("codezy_session")?.value;if(!token)return NextResponse.json({error:{message:"Sign in required."}},{status:401});const {id}=await params;
 if(!/^[a-f0-9-]{36}$/.test(id))return NextResponse.json({error:{message:"Not found."}},{status:404});
 try{const upstream=await fetch(`${api}/api/v1/me/bootcamp-applications/${encodeURIComponent(id)}`,{method:"DELETE",headers:{authorization:`Bearer ${token}`},cache:"no-store"});return NextResponse.json(await upstream.json(),{status:upstream.status,headers:{"Cache-Control":"no-store"}});}catch{return NextResponse.json({error:{message:"Application service unavailable."}},{status:503});}
}
