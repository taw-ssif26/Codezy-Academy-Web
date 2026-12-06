// @vitest-environment jsdom
import React from 'react';
import {render,screen} from '@testing-library/react';
import {describe,it,expect,vi} from 'vitest';
import {MfaQr} from './mfa-qr';
vi.mock('qrcode.react',()=>({QRCodeSVG:({value}:{value:string})=><span data-testid="qr-value">{value}</span>}));
describe('MFA provisioning QR',()=>{it('uses a local standards-compatible URI and safely encodes the account',()=>{
 render(<MfaQr secret="JBSWY3DPEHPK3PXP" account="user+admin@example.com"/>);
 const value=screen.getByTestId('qr-value').textContent!;const uri=new URL(value);
 expect(uri.protocol).toBe('otpauth:');expect(uri.hostname).toBe('totp');
 expect(decodeURIComponent(uri.pathname.slice(1))).toBe('Codezy Academy:user+admin@example.com');
 expect(uri.searchParams.get('issuer')).toBe('Codezy Academy');expect(uri.searchParams.get('secret')).toBe('JBSWY3DPEHPK3PXP');expect(uri.searchParams.get('digits')).toBe('6');expect(uri.searchParams.get('period')).toBe('30');expect(uri.searchParams.get('algorithm')).toBe('SHA1');
});});
