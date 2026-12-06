import type {Metadata} from 'next';
export const siteUrl=(process.env.NEXT_PUBLIC_SITE_URL??'http://localhost:3000').replace(/\/$/,'');
const api=(process.env.API_PROXY_URL??process.env.NEXT_PUBLIC_API_URL??'http://localhost:8000').replace(/\/$/,'');
export async function seoMetadata(path:string,title:string,description:string,canonicalPath=path):Promise<Metadata>{
 let data:{title:string;description:string;og_image:string;noindex:boolean}|null=null;
 try{const r=await fetch(`${api}/api/v1/seo/resolve?path=${encodeURIComponent(path)}`,{cache:'no-store',signal:AbortSignal.timeout(4000)});if(r.ok)data=(await r.json()).data}catch{/* Fail closed for indexing during outages. */}
 const finalTitle=data?.title || (path==='/'?title:`${title} · Codezy Academy`),finalDescription=data?.description||description;
 const canonical=new URL(canonicalPath,siteUrl).toString();
 return {title:{absolute:finalTitle},description:finalDescription,alternates:{canonical},robots:{index:!!data&&!data.noindex,follow:true},openGraph:{type:'website',url:canonical,title:finalTitle,description:finalDescription,...(data?.og_image?{images:[data.og_image]}:{})},twitter:{card:data?.og_image?'summary_large_image':'summary',title:finalTitle,description:finalDescription,...(data?.og_image?{images:[data.og_image]}:{})}};
}
export async function sitemapPaths():Promise<string[]>{
 const r=await fetch(`${api}/api/v1/seo/sitemap`,{cache:'no-store',signal:AbortSignal.timeout(10000)});
 if(!r.ok)throw new Error('Sitemap data unavailable');
 const data=(await r.json()).data;
 if(!Array.isArray(data)||data.some(p=>typeof p!=='string'||!/^\/(?:[a-z0-9-]+(?:\/[a-z0-9-]+)?)?$/.test(p)))throw new Error('Invalid sitemap data');
 return data;
}
export function xmlEscape(s:string){return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&apos;')}
