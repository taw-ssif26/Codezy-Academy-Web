import {NextRequest,NextResponse} from "next/server";
export async function POST(req:NextRequest){
 if(req.headers.get("sec-fetch-site")==="cross-site" || !req.headers.get("content-type")?.startsWith("application/json"))return NextResponse.json({error:{message:"Invalid request."}},{status:403});
 if(Number(req.headers.get("content-length")??0)>50000)return NextResponse.json({error:{message:"Message too large."}},{status:413});
 try{const body=await req.text();if(body.length>50000)return NextResponse.json({error:{message:"Message too large."}},{status:413});const r=await fetch(`${process.env.API_PROXY_URL??"http://localhost:8000"}/api/v1/chat`,{method:"POST",headers:{"content-type":"application/json"},body,cache:"no-store"});return NextResponse.json(await r.json(),{status:r.status,headers:{"Cache-Control":"no-store"}})}catch{return NextResponse.json({error:{message:"Assistant unavailable."}},{status:503})}
}
