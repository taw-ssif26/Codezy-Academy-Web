import type {Metadata} from "next";
import {MFAReplacement} from "@/features/mfa-replacement";
export const metadata:Metadata={title:"Administrator security",robots:{index:false,follow:false}};
export default function Page(){return <MFAReplacement/>;}
