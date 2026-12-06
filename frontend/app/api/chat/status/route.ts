import {NextResponse} from "next/server";
export async function GET(){try{const r=await fetch(`${process.env.API_PROXY_URL??"http://localhost:8000"}/api/v1/chat/status`,{cache:"no-store"});return NextResponse.json(await r.json(),{status:r.status,headers:{"Cache-Control":"no-store"}})}catch{return NextResponse.json({data:{enabled:false}})}}
