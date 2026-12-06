"use client";
import {QRCodeSVG} from "qrcode.react";

/** Generate the provisioning code locally: the secret never goes to a QR service. */
export function MfaQr({secret,account}:{secret:string;account:string}) {
 const issuer="Codezy Academy";
 const label=`${issuer}:${account}`;
 const params=new URLSearchParams({secret,issuer,algorithm:"SHA1",digits:"6",period:"30"});
 const uri=`otpauth://totp/${encodeURIComponent(label)}?${params.toString()}`;
 return <div className="mfa-qr" role="img" aria-label={`Authenticator setup QR code for ${account}. The manual setup key is below.`}><QRCodeSVG value={uri} size={224} level="M" marginSize={4} title="Scan with your authenticator app" /></div>;
}
