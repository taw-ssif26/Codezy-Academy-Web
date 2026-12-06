import pytest
from cryptography.fernet import Fernet, InvalidToken
from app.core.database import SessionLocal
from app.modules.users import AdminMFA, User
from app.operations.rotate_mfa_key import rotate
from sqlalchemy import select

def test_offline_rotation_atomic_failure_and_success(client,admin_token):
    old=Fernet.generate_key().decode(); new=Fernet.generate_key().decode(); wrong=Fernet.generate_key().decode()
    with SessionLocal() as db:
        admin=db.scalar(select(User).where(User.email=='admin@codezy.dev'))
        factor=db.get(AdminMFA,admin.id)
        for row in db.scalars(select(AdminMFA)).all():
            row.secret_cipher=Fernet(old.encode()).encrypt((row.user_id+':TESTSECRET').encode()).decode()
        db.commit()
        before=factor.secret_cipher
        with pytest.raises(InvalidToken): rotate(db,wrong,new)
        db.rollback()
        assert db.get(AdminMFA,admin.id).secret_cipher==before
        assert rotate(db,old,new)>=1
        assert Fernet(new.encode()).decrypt(db.get(AdminMFA,admin.id).secret_cipher.encode())==(admin.id+':TESTSECRET').encode()
        with pytest.raises(InvalidToken): Fernet(old.encode()).decrypt(db.get(AdminMFA,admin.id).secret_cipher.encode())
