import type {Metadata} from "next";
import {MFASetup} from "@/features/mfa-setup";
export const metadata:Metadata={title:"Set up two-factor authentication",robots:{index:false,follow:false}};
export default function Page(){return <MFASetup/>;}
