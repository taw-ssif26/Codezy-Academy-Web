"""Offline TOTP-key rotation. Stop every API worker before running this tool.

Read keys from environment, never CLI arguments. After successful commit, update
all server secret stores to the new key before restarting workers. Keep a backup.
"""
import hmac
import os
import sys
from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import select, delete
from app.core.database import SessionLocal
from app.modules.users import AdminMFA, PendingMFAReplacement


def rotate(db, old_key: str, new_key: str) -> int:
    if not old_key or not new_key or hmac.compare_digest(old_key, new_key):
        raise ValueError('Two different Fernet keys are required.')
    old, new = Fernet(old_key.encode()), Fernet(new_key.encode())
    rows = db.scalars(select(AdminMFA).with_for_update()).all()
    # Decrypt and validate everything before applying any changes.
    updates = []
    for row in rows:
        plain = old.decrypt(row.secret_cipher.encode())
        prefix, sep, secret = plain.partition(b':')
        if not sep or not secret or not hmac.compare_digest(prefix, row.user_id.encode()):
            raise ValueError('Invalid encrypted MFA record; no changes saved.')
        updates.append((row, new.encrypt(plain).decode()))
    for row, ciphertext in updates:
        row.secret_cipher = ciphertext
    # Pending replacement secrets use the old key; discard incomplete attempts.
    db.execute(delete(PendingMFAReplacement))
    db.commit()
    return len(updates)


def main():
    try:
        with SessionLocal() as db:
            count = rotate(db, os.environ.get('OLD_MFA_ENCRYPTION_KEY',''), os.environ.get('NEW_MFA_ENCRYPTION_KEY',''))
        print(f'Rotated {count} MFA records. Update the configured key before starting any API workers.')
    except (ValueError, InvalidToken):
        print('Rotation failed; no changes saved. Check both keys and encrypted records.', file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()
