"""Provider validation primitives. Not wired to checkout, webhooks, or enrollment.

This module cannot by itself accept money or grant entitlements. The payment
transaction lifecycle and provider token cache remain to be implemented.
"""
import hashlib
import hmac
from decimal import Decimal, InvalidOperation
from typing import Mapping
import httpx

class VerificationError(Exception):
    pass

def _amount_matches(value, expected_cents:int)->bool:
    try:
        amount=Decimal(str(value))
        return amount.is_finite() and amount == Decimal(expected_cents)/100
    except (InvalidOperation, ValueError, TypeError):
        return False

def ssl_signature_valid(form:Mapping[str,str],store_password:str)->bool:
    """Provider-mandated MD5 checksum; signature is not a substitute for validation API."""
    keys=form.get('verify_key','').split(',')
    signature=form.get('verify_sign','')
    if not signature or not keys or not all(keys) or len(keys)!=len(set(keys)) or 'store_passwd' in keys:
        return False
    # Require all fields used for routing and validation to be signed.
    if not {'tran_id','val_id','status'}.issubset(set(keys)) or any(key not in form for key in keys): return False
    values={key:form[key] for key in keys}
    values['store_passwd']=hashlib.md5(store_password.encode(),usedforsecurity=False).hexdigest()
    raw='&'.join(f'{k}={values[k]}' for k in sorted(values))
    expected=hashlib.md5(raw.encode(),usedforsecurity=False).hexdigest()
    return hmac.compare_digest(expected,signature.lower())

def validate_ssl_result(result:Mapping,transaction_id:str,validation_id:str,amount_cents:int)->bool:
    return (result.get('status') in ('VALID','VALIDATED') and result.get('tran_id')==transaction_id
            and result.get('val_id')==validation_id and result.get('currency_type')=='BDT'
            and _amount_matches(result.get('currency_amount'),amount_cents)
            and str(result.get('risk_level'))=='0')

def validate_bkash_result(result:Mapping,payment_id:str,invoice_id:str,amount_cents:int)->bool:
    invoice=result.get('merchantInvoiceNumber',result.get('merchantInvoice'))
    return (result.get('transactionStatus')=='Completed' and result.get('paymentId')==payment_id
            and invoice==invoice_id and result.get('currency')=='BDT' and result.get('intent')=='sale'
            and bool(result.get('trxId')) and _amount_matches(result.get('amount'),amount_cents))

def ssl_validate_remote(*,sandbox:bool,store_id:str,store_password:str,validation_id:str,client:httpx.Client)->dict:
    """Call only official hard-coded gateway hosts. Never log URL or credentials."""
    host='https://sandbox.sslcommerz.com' if sandbox else 'https://securepay.sslcommerz.com'
    try:
        response=client.get(host+'/validator/api/validationserverAPI.php',params={'val_id':validation_id,'store_id':store_id,'store_passwd':store_password,'format':'json','v':'1'},timeout=15.0)
        response.raise_for_status();data=response.json()
        if not isinstance(data,dict):raise ValueError('Invalid response')
        return data
    except (httpx.HTTPError,ValueError) as exc:
        raise VerificationError('Provider verification unavailable') from exc
