"""TOTP secret encryption and replay-resistant code consumption."""
import hashlib
import hmac
import time
from cryptography.fernet import Fernet, InvalidToken
import pyotp
from sqlalchemy import update, delete
from app.core.config import get_settings
from app.core.errors import ApiError
from app.modules.users import AdminMFA, MFARecoveryCode

def cipher():
    try: return Fernet(get_settings().mfa_encryption_key.encode())
    except (ValueError,TypeError): raise ApiError(503,'mfa_unavailable','Administrator MFA is not configured on the server.')

def encrypt(user_id:str,secret:str)->str:
    return cipher().encrypt((user_id+':'+secret).encode()).decode()

def decrypt(user_id:str,value:str)->str:
    try:
        data=cipher().decrypt(value.encode()).decode();prefix,secret=data.split(':',1)
        if not hmac.compare_digest(prefix,user_id): raise ValueError('wrong owner')
        return secret
    except (InvalidToken,ValueError,UnicodeError): raise ApiError(503,'mfa_unavailable','Administrator MFA is unavailable.')

def recovery_hash(user_id:str,code:str)->str:
    return hashlib.sha256((user_id+':'+code.strip().lower()).encode()).hexdigest()

def consume(db, factor:AdminMFA, code:str, *, recovery:bool=True)->bool:
    code=code.strip()
    if code.isascii() and code.isdigit() and len(code)==6:
        secret=decrypt(factor.user_id,factor.secret_cipher);totp=pyotp.TOTP(secret);step=int(time.time())//30
        for candidate in (step,step-1):
            if candidate>factor.last_step and hmac.compare_digest(totp.at(candidate*30),code):
                changed=db.execute(update(AdminMFA).where(AdminMFA.user_id==factor.user_id,AdminMFA.last_step<candidate).values(last_step=candidate)).rowcount
                return changed==1
        return False
    if recovery:
        digest=recovery_hash(factor.user_id,code)
        result=db.execute(delete(MFARecoveryCode).where(MFARecoveryCode.user_id==factor.user_id,MFARecoveryCode.code_hash==digest).returning(MFARecoveryCode.code_hash)).first()
        return result is not None
    return False
