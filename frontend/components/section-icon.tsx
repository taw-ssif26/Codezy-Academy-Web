import type {ReactNode} from "react";

/* Small inline line icons: no icon font, downloads or additional dependency. */
const icons:Record<string,ReactNode>={
 home:<><path d="M3 10.5 12 3l9 7.5"/><path d="M5.5 9.5V21h13V9.5M9.5 21v-7h5v7"/></>,
 courses:<><path d="M3 5.5c3.5-1.4 6.4-.8 9 1v13c-2.6-1.8-5.5-2.4-9-1zM21 5.5c-3.5-1.4-6.4-.8-9 1v13c2.6-1.8 5.5-2.4 9-1z"/></>,
 bootcamps:<><path d="m12 3 2.6 5.3L20.5 9l-4.3 4.2 1 5.8-5.2-2.7L6.8 19l1-5.8L3.5 9l5.9-.7z"/><path d="M9 20.5 8 22m7-1.5 1 1.5"/></>,
 events:<><rect x="3.5" y="5" width="17" height="15.5" rx="2"/><path d="M7.5 3v4M16.5 3v4M3.5 9.5h17M8 13h2M14 13h2M8 16.5h2"/></>,
 projects:<><path d="M3.5 5.5h6l2 2h9v11.5a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/><path d="m9 12-2 2 2 2m6-4 2 2-2 2m-2-5-2 6"/></>,
 team:<><circle cx="9" cy="8" r="3"/><path d="M3.5 20v-1.5a5.5 5.5 0 0 1 11 0V20M16 5.5a3 3 0 0 1 0 5.9M17 13a5 5 0 0 1 3.5 4.8V20"/></>,
 about:<><circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-8h.01"/></>,
 pricing:<><path d="M4 12V5h7l9 9-6 6z"/><circle cx="8" cy="8.5" r="1"/></>,
 login:<><path d="M13 4h6v16h-6M3 12h12m-4-4 4 4-4 4"/></>,
 register:<><circle cx="9" cy="8" r="3"/><path d="M3 20v-1.5a6 6 0 0 1 12 0V20M18 8v6m-3-3h6"/></>,
 search:<><circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 4.5 4.5"/></>,
 community:<><path d="M4 5h16v11H9l-5 4z"/><path d="M8 9h8M8 12h5"/></>,
 overview:<><rect x="3.5" y="3.5" width="7" height="7" rx="1"/><rect x="13.5" y="3.5" width="7" height="7" rx="1"/><rect x="3.5" y="13.5" width="7" height="7" rx="1"/><rect x="13.5" y="13.5" width="7" height="7" rx="1"/></>,
 reports:<><path d="M5 21V4m0 1h13l-2.5 4L18 13H5"/></>,
 media:<><rect x="3.5" y="4.5" width="17" height="15" rx="2"/><circle cx="8.5" cy="9" r="1.5"/><path d="m4 17 4.5-4 3 2 3.5-4 5 5"/></>,
 mail:<><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m4 7 8 6 8-6"/></>,
 analytics:<><path d="M4 20V4M4 20h16M8 16v-4M12 16V8M16 16V5"/></>,
 audit:<><path d="M7 3.5h10l3 3v14H7zM17 3.5V7h3M10 11h7m-7 4h7"/><path d="M4 7v13"/></>,
 security:<><path d="M12 3 4.5 6v5c0 5 3 8.2 7.5 10 4.5-1.8 7.5-5 7.5-10V6z"/><path d="m9 12 2 2 4-4"/></>,
};
const keys:Record<string,string>={"/":"home","/courses":"courses","/bootcamps":"bootcamps","/events":"events","/projects":"projects","/team":"team","/about":"about","/pricing":"pricing","/login":"login","/register":"register","/search":"search","/community":"community","/dashboard":"overview","/admin":"overview","/admin/learners":"team","/admin/content":"courses","/admin/catalog":"events","/admin/project-submissions":"projects","/admin/project-reports":"reports","/admin/team":"team","/admin/media":"media","/admin/seo":"search","/admin/chat":"community","/admin/mail":"mail","/admin/analytics":"analytics","/admin/audit-log":"audit","/admin/security":"security"};
export function SectionIcon({href}:{href:string}){
 const key=keys[href]??'overview';
 return <svg className="section-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">{icons[key]}</svg>;
}
