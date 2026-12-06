"""Encrypted provider configuration. Encryption key is supplied separately from the database."""
import json
from cryptography.fernet import Fernet, InvalidToken
from app.core.config import get_settings
from app.core.errors import ApiError

def _fernet():
    key=get_settings().payment_credential_key
    if not key:
        raise ApiError(503,'vault_unconfigured','Payment credential vault is not configured on the server.')
    try: return Fernet(key.encode())
    except (ValueError,TypeError): raise ApiError(503,'vault_unconfigured','Payment credential vault is not configured on the server.')

def encrypt_config(provider:str,config:dict)->str:
    return _fernet().encrypt(json.dumps({'provider':provider,'config':config},separators=(',',':')).encode()).decode()

def decrypt_config(provider:str,ciphertext:str)->dict:
    try:
        data=json.loads(_fernet().decrypt(ciphertext.encode()))
        if data.get('provider')!=provider or not isinstance(data.get('config'),dict): raise ValueError('Provider mismatch')
        return data['config']
    except (InvalidToken,ValueError,TypeError,KeyError):
        raise ApiError(503,'vault_unavailable','Payment credential vault cannot decrypt this configuration.')
