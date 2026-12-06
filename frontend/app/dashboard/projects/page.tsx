import {cookies} from 'next/headers';
import {redirect} from 'next/navigation';
import {ProjectSubmissionManager} from '@/features/project-submission-manager';
export const metadata={title:'Your projects',robots:{index:false,follow:false}};
export const dynamic='force-dynamic';
export default async function Page(){if(!(await cookies()).get('codezy_session')?.value)redirect('/login');return <ProjectSubmissionManager/>;}
