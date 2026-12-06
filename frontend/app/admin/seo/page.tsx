import type {Metadata} from 'next';
import {SeoManager} from '@/features/seo-manager';
export const metadata:Metadata={title:'SEO & search',robots:{index:false,follow:false}};
export default function Page(){return <SeoManager/>}
