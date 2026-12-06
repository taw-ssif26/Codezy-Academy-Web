import {cookies} from 'next/headers';
import {redirect} from 'next/navigation';
import Link from 'next/link';
import {ProjectSubmissionManager} from '@/features/project-submission-manager';
export const metadata={title:'Project moderation',robots:{index:false,follow:false}};
export const dynamic='force-dynamic';
export default async function Page(){const token=(await cookies()).get('codezy_session')?.value;if(!token)redirect('/login');let r:Response;try{r=await fetch(`${process.env.API_PROXY_URL??'http://localhost:8000'}/api/v1/admin/overview`,{headers:{authorization:`Bearer ${token}`},cache:'no-store'});}catch{return <p className="p-8">Admin service unavailable.</p>;}if(r.status===401)redirect('/login');if(!r.ok)return <div className="p-8"><h1>Admin access and two-factor authentication required.</h1><Link href="/admin" className="underline">Admin dashboard</Link></div>;return <ProjectSubmissionManager admin/>;}
