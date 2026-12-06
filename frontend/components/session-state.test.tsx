import {afterEach,describe,expect,it,vi} from 'vitest';
import {cleanup,render,screen,waitFor} from '@testing-library/react';
import {SessionProvider,useSession} from './session-state';
vi.mock('next/navigation',()=>({usePathname:()=>'/courses'}));
function Status(){const s=useSession();return <p>{s.status}{s.user?`:${s.user.role}`:''}</p>}
afterEach(()=>{cleanup();vi.unstubAllGlobals()});
describe('session display',()=>{
 it('shows the verified session role',async()=>{vi.stubGlobal('fetch',vi.fn().mockResolvedValue({status:200,ok:true,json:async()=>({data:{name:'Admin',role:'admin'}})}));render(<SessionProvider><Status/></SessionProvider>);await screen.findByText('signed-in:admin')});
 it('shows signed out only on 401',async()=>{vi.stubGlobal('fetch',vi.fn().mockResolvedValue({status:401,ok:false}));render(<SessionProvider><Status/></SessionProvider>);await screen.findByText('signed-out')});
 it('does not confuse an outage with a sign-out',async()=>{vi.stubGlobal('fetch',vi.fn().mockResolvedValue({status:503,ok:false}));render(<SessionProvider><Status/></SessionProvider>);await screen.findByText('unavailable')});
 it('keeps the last known session during a temporary failure',async()=>{const f=vi.fn().mockResolvedValueOnce({status:200,ok:true,json:async()=>({data:{name:'Learner',role:'student'}})}).mockResolvedValueOnce({status:503,ok:false});vi.stubGlobal('fetch',f);render(<SessionProvider><Status/></SessionProvider>);await screen.findByText('signed-in:student');document.dispatchEvent(new Event('visibilitychange'));await waitFor(()=>expect(f).toHaveBeenCalledTimes(2));expect(screen.getByText('signed-in:student')).toBeTruthy()});
});
