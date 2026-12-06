import type {Metadata} from "next";
import {ChatSettings} from "@/features/chat-settings";
export const metadata:Metadata={title:"AI assistant",robots:{index:false,follow:false}};
export default function Page(){return <ChatSettings/>}
