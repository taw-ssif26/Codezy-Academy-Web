import Link from "next/link";
export function Pagination({base,page,total,pageSize}:{base:string;page:number;total:number;pageSize:number}){
 const pages=Math.max(1,Math.ceil(total/pageSize));
 if(pages<=1&&page===1)return null;
 const href=(n:number)=>n===1?base:`${base}?page=${n}`;
 return <nav className="catalog-pagination" aria-label="Catalog pages"><span>Page {page} of {pages} · {total} {total===1?'item':'items'}</span><div>{page>1&&<Link href={href(Math.min(page-1,pages))} rel="prev">← Previous</Link>}{page<pages&&<Link href={href(page+1)} rel="next">Next →</Link>}</div></nav>;
}
