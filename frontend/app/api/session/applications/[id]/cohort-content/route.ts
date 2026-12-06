import {NextRequest,NextResponse} from 'next/server';
export async function GET(req:NextRequest,{params}:{params:Promise<{id:string}>}){
 const token=req.cookies.get('codezy_session')?.value;if(!token)return NextResponse.json({error:{message:'Sign in required.'}},{status:401});const {id}=await params;if(!/^[a-f0-9-]{36}$/.test(id))return NextResponse.json({error:{message:'Not found.'}},{status:404});
 try{const r=await fetch(`${process.env.API_PROXY_URL??'http://localhost:8000'}/api/v1/me/bootcamp-applications/${id}/cohort-content`,{headers:{authorization:`Bearer ${token}`},cache:'no-store'});return NextResponse.json(await r.json(),{status:r.status,headers:{'Cache-Control':'no-store'}});}catch{return NextResponse.json({error:{message:'Cohort service unavailable.'}},{status:503});}
}
