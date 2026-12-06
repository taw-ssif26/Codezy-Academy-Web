"""Authentication, one-use email verification, and self-owned profiles."""
import hashlib
import hmac
import time
import logging
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Request
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.email import EmailDeliveryError, send_verification, send_password_reset
from app.core.errors import ApiError
from app.core.turnstile import verify_turnstile
from app.core.rate_limit import limit_auth
from app.core import mfa
import pyotp
from app.core.security import create_access_token, get_current_user, hash_password, verify_password, decode_token, _bearer_token, require_admin
from app.modules.project_reports import ProjectReport
from app.modules.notifications import Notification
from app.modules.project_submissions import ProjectSubmission
from app.modules.learning import Enrollment, EventRegistration, BootcampApplication, EventWaitlist, EventAttendance, BootcampCourse, LessonCompletion, Lesson
from app.modules.users import (AuthResponse, AuthSession, EmailVerification, LoginRequest, ProfileUpdate,
                               RegisterRequest, ResendRequest, User, UserOut, VerifyRequest, PasswordReset, PasswordResetConfirm, DeleteAccountRequest, AdminMFA, MFARecoveryCode, MFASetupRequest, MFAConfirmRequest, MFAReplaceStart, PendingMFAReplacement)

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger("codezy.auth")


def _issue_verification(db: Session, user: User) -> str | None:
    token = secrets.token_urlsafe(32)
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    db.execute(delete(EmailVerification).where(EmailVerification.user_id == user.id))
    db.add(EmailVerification(token_hash=digest, user_id=user.id,
                             expires_at=datetime.now(timezone.utc) + timedelta(hours=24)))
    db.commit()
    url = f"{get_settings().frontend_url.rstrip('/')}/verify-email#token={token}"
    try:
        sent = send_verification(user.email, user.name, url)
    except EmailDeliveryError as exc:
        raise ApiError(503, "email_unavailable", "Email delivery is unavailable. Please request another verification email later.") from exc
    return None if sent else url


@router.get("/turnstile")
def turnstile_config() -> dict:
    settings=get_settings()
    return {"data":{"enabled":settings.turnstile_enabled,"site_key":settings.turnstile_site_key if settings.turnstile_enabled else ""}}


@router.post("/register", response_model=dict, status_code=202)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)) -> dict:
    limit_auth(request, db, "register", payload.email)
    verify_turnstile(db,payload.turnstile_token,"register")
    email = payload.email.lower()
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        return {"data": {"verification_required": True, "email": email}}
    user = User(email=email, name=payload.name, password_hash=hash_password(payload.password),
                role="student", email_verified=False, location=payload.location.strip(),
                interests=payload.interests.strip(), bio="")
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return {"data": {"verification_required": True, "email": email}}
    db.refresh(user)
    try:
        preview = _issue_verification(db, user)
    except ApiError:
        logger.warning("Verification email delivery unavailable")
        preview = None
    data = {"verification_required": True, "email": user.email}
    if preview is not None:  # Only available with no provider in development.
        data["development_verification_url"] = preview
    return {"data": data}


@router.post("/verify-email", response_model=dict)
def verify_email(payload: VerifyRequest, request: Request, db: Session = Depends(get_db)) -> dict:
    limit_auth(request, db, "verify")
    digest = hashlib.sha256(payload.token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc)
    row = db.execute(update(EmailVerification).where(
        EmailVerification.token_hash == digest,
        EmailVerification.used_at.is_(None),
        EmailVerification.expires_at > now,
    ).values(used_at=now).returning(EmailVerification.user_id)).first()
    if row is None:
        db.rollback()
        raise ApiError(400, "invalid_verification", "This verification link is invalid or expired. Request a new one.")
    user = db.get(User, row[0])
    if user is None or not user.is_active:
        db.rollback()
        raise ApiError(400, "invalid_verification", "This verification link is invalid or expired. Request a new one.")
    user.email_verified = True
    db.commit()
    return {"data": {"verified": True}}


@router.post("/resend-verification", response_model=dict)
def resend_verification(payload: ResendRequest, request: Request, db: Session = Depends(get_db)) -> dict:
    limit_auth(request, db, "resend", payload.email)
    verify_turnstile(db,payload.turnstile_token,"resend")
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    preview = None
    if user and user.is_active and not user.email_verified:
        try:
            preview = _issue_verification(db, user)
        except ApiError:
            logger.warning("Verification email delivery unavailable")
    data = {"message": "If an unverified account exists, check your inbox for a verification link."}
    if preview is not None:
        data["development_verification_url"] = preview
    return {"data": data}


@router.post("/login", response_model=dict)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> dict:
    limit_auth(request, db, "login", payload.email)
    verify_turnstile(db,payload.turnstile_token,"login")
    user = db.scalar(select(User).where(User.email == payload.email.lower()).with_for_update())
    # A fixed bcrypt hash equalizes the expensive check for unknown accounts.
    valid = verify_password(payload.password, user.password_hash if user else "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxH5PXDvrIj7T6Ahx9L6RXSy2pW")
    if user is None or not valid:
        raise ApiError(401, "invalid_credentials", "Invalid email or password.")
    if not user.is_active:
        raise ApiError(403, "account_disabled", "This account is disabled. Contact support.")
    if not user.email_verified:
        raise ApiError(403, "email_unverified", "Verify your email before signing in.")
    mfa_verified = False
    if user.role == "admin":
        factor = db.get(AdminMFA, user.id)
        if factor and factor.enabled:
            if not payload.mfa_code:
                raise ApiError(403, "mfa_required", "Enter your authenticator or recovery code.")
            if not mfa.consume(db, factor, payload.mfa_code):
                db.rollback()
                raise ApiError(401, "invalid_mfa", "Invalid or already used authentication code.")
            mfa_verified = True
    session_id = str(uuid.uuid4())
    db.add(AuthSession(id=session_id, user_id=user.id, expires_at=datetime.now(timezone.utc) + timedelta(hours=12), mfa_verified=mfa_verified))
    db.commit()
    token = create_access_token(user.id, user.role, session_id)
    return {"data": AuthResponse(access_token=token, user=UserOut.model_validate(user)).model_dump()}


@router.get("/me", response_model=dict)
def me(user=Depends(get_current_user)) -> dict:
    return {"data": UserOut.model_validate(user).model_dump()}


@router.patch("/me", response_model=dict)
def update_me(payload: ProfileUpdate, user=Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    user.name = payload.name
    user.bio = payload.bio.strip()
    user.location = payload.location.strip()
    user.interests = payload.interests.strip()
    db.commit()
    db.refresh(user)
    return {"data": UserOut.model_validate(user).model_dump()}


@router.post("/logout", response_model=dict)
def logout(request: Request, user=Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    payload = decode_token(_bearer_token(request))
    session = db.get(AuthSession, payload.get("jti"))
    if session and session.user_id == user.id and session.revoked_at is None:
        session.revoked_at = datetime.now(timezone.utc)
        db.commit()
    return {"data": {"signed_out": True}}


@router.post("/request-password-reset", status_code=202)
def request_password_reset(payload: ResendRequest, request: Request, db: Session = Depends(get_db)) -> dict:
    limit_auth(request, db, "reset_request", payload.email)
    verify_turnstile(db,payload.turnstile_token,"reset_request")
    user = db.scalar(select(User).where(User.email == payload.email.lower()).with_for_update())
    preview = None
    if user and user.is_active and user.email_verified:
        token = secrets.token_urlsafe(32)
        digest = hashlib.sha256(token.encode()).hexdigest()
        db.execute(delete(PasswordReset).where(PasswordReset.user_id == user.id))
        db.add(PasswordReset(token_hash=digest, user_id=user.id, expires_at=datetime.now(timezone.utc)+timedelta(minutes=30)))
        db.commit()
        url = f"{get_settings().frontend_url.rstrip('/')}/reset-password#token={token}"
        try:
            if not send_password_reset(user.email, user.name, url):
                preview = url
        except EmailDeliveryError:
            logger.warning("Password reset email delivery unavailable")
    data = {"message": "If an eligible account exists, check your inbox for a reset link."}
    if preview is not None:
        data["development_reset_url"] = preview
    return {"data": data}


@router.post("/reset-password")
def reset_password(payload: PasswordResetConfirm, request: Request, db: Session = Depends(get_db)) -> dict:
    limit_auth(request, db, "reset_confirm")
    digest = hashlib.sha256(payload.token.encode()).hexdigest()
    now = datetime.now(timezone.utc)
    # Atomically consume a single-use token; password and session updates share the transaction.
    row = db.execute(update(PasswordReset).where(PasswordReset.token_hash == digest,
        PasswordReset.used_at.is_(None), PasswordReset.expires_at > now).values(used_at=now).returning(PasswordReset.user_id)).first()
    if row is None:
        db.rollback()
        raise ApiError(400, "invalid_reset", "This reset link is invalid or expired. Request a new one.")
    user = db.scalar(select(User).where(User.id == row[0]).with_for_update())
    if not user or not user.is_active or not user.email_verified:
        db.rollback()
        raise ApiError(400, "invalid_reset", "This reset link is invalid or expired. Request a new one.")
    user.password_hash = hash_password(payload.password)
    db.execute(update(AuthSession).where(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None)).values(revoked_at=now))
    db.commit()
    return {"data": {"password_reset": True}}


@router.get("/export")
def export_account(user=Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    from app.api.avatar import UserAvatar
    import base64
    avatar=db.get(UserAvatar,user.id)
    courses=db.scalars(select(Enrollment.course_slug).where(Enrollment.user_id==user.id).order_by(Enrollment.course_slug)).all()
    from app.modules.admin_mail import AdminMailCampaign, AdminMailDelivery
    mail=db.execute(select(AdminMailDelivery,AdminMailCampaign).join(AdminMailCampaign,AdminMailCampaign.id==AdminMailDelivery.campaign_id).where(AdminMailDelivery.user_id==user.id).order_by(AdminMailCampaign.created_at)).all()
    progress=db.execute(select(Lesson.course_slug,Lesson.slug,LessonCompletion.completed_at).join(LessonCompletion,LessonCompletion.lesson_id==Lesson.id).where(LessonCompletion.user_id==user.id)).all()
    registrations=db.scalars(select(EventRegistration).where(EventRegistration.user_id==user.id).order_by(EventRegistration.event_slug)).all()
    events=[r.event_slug for r in registrations]
    waitlist=db.scalars(select(EventWaitlist).where(EventWaitlist.user_id==user.id).order_by(EventWaitlist.event_slug)).all()
    attendance=db.scalars(select(EventAttendance).where(EventAttendance.user_id==user.id).order_by(EventAttendance.event_slug)).all()
    applications=db.scalars(select(BootcampApplication).where(BootcampApplication.user_id==user.id).order_by(BootcampApplication.created_at)).all()
    access=db.execute(select(BootcampCourse.bootcamp_slug,BootcampCourse.course_slug,BootcampApplication.cohort_at).join(BootcampApplication,BootcampApplication.bootcamp_slug==BootcampCourse.bootcamp_slug).where(BootcampApplication.user_id==user.id,BootcampApplication.status=='admitted',BootcampApplication.admission_basis=='free')).all()
    from app.api.project_reports import output as report_data
    reports=db.scalars(select(ProjectReport).where(ProjectReport.reporter_id==user.id).order_by(ProjectReport.created_at)).all()
    from app.api.notifications import output as notification_data
    notifications=db.scalars(select(Notification).where(Notification.user_id==user.id).order_by(Notification.created_at)).all()
    from app.api.project_submissions import data as project_data
    projects=db.scalars(select(ProjectSubmission).where(ProjectSubmission.user_id==user.id).order_by(ProjectSubmission.created_at)).all()
    from app.api.bootcamp_applications import own_data
    return {"data":{"profile":UserOut.model_validate(user).model_dump(),"avatar":({"content_type":"image/webp","base64":base64.b64encode(avatar.image).decode("ascii")} if avatar else None),"enrolled_course_slugs":list(courses),"admin_email_records":[{"subject":c.subject,"body":c.body,"status":d.status,"created_at":c.created_at.isoformat()} for d,c in mail],"lesson_completions":[{"course_slug":c,"lesson_slug":l,"completed_at":t.isoformat()} for c,l,t in progress],"registered_event_slugs":list(events),"event_registrations":[{"event_slug":r.event_slug,"registered_at":r.created_at.isoformat()} for r in registrations],"event_waitlist":[{"event_slug":w.event_slug,"joined_at":w.joined_at.isoformat()} for w in waitlist],"event_attendance":[{"event_slug":a.event_slug,"attended_at":a.attended_at.isoformat()} for a in attendance],"project_reports":[report_data(r) for r in reports],"notifications":[notification_data(n) for n in notifications],"project_submissions":[project_data(p) for p in projects],"bootcamp_applications":[own_data(a) for a in applications],"bootcamp_course_access":[{"bootcamp_slug":b,"course_slug":c,"cohort_at":t.isoformat()} for b,c,t in access]}}


@router.post("/delete-account")
def delete_account(payload: DeleteAccountRequest, request: Request, current=Depends(get_current_user), db: Session=Depends(get_db)) -> dict:
    limit_auth(request, db, "delete_account", current.id)
    user=db.scalar(select(User).where(User.id==current.id).with_for_update())
    if not user or not verify_password(payload.password,user.password_hash):
        raise ApiError(401,"invalid_credentials","Incorrect password.")
    # Administrative records require a separate retention and offboarding process.
    if user.role != "student":
        raise ApiError(403,"admin_deletion_unavailable","Administrator accounts require manual offboarding.")
    # Lock events in a deterministic order, then remove reservations and release seats.
    from app.modules.catalog import Event
    event_slugs=db.scalars(select(EventRegistration.event_slug).where(EventRegistration.user_id==user.id).order_by(EventRegistration.event_slug)).all()
    for slug in event_slugs:
        db.execute(update(Event).where(Event.slug==slug).values(registered=Event.registered))
        removed=db.execute(delete(EventRegistration).where(EventRegistration.user_id==user.id,EventRegistration.event_slug==slug).returning(EventRegistration.user_id)).first()
        if removed:
            db.execute(update(Event).where(Event.slug==slug,Event.registered>0).values(registered=Event.registered-1))
            from app.services.waitlist_worker import enqueue
            enqueue(db,slug)
    db.execute(delete(ProjectReport).where(ProjectReport.reporter_id==user.id))
    db.execute(delete(Notification).where(Notification.user_id==user.id))
    db.execute(delete(EventWaitlist).where(EventWaitlist.user_id==user.id))
    db.execute(delete(EventAttendance).where(EventAttendance.user_id==user.id))
    from app.modules.catalog import Project
    project_slugs=db.scalars(select(ProjectSubmission.project_slug).where(ProjectSubmission.user_id==user.id,ProjectSubmission.project_slug.is_not(None))).all()
    db.execute(delete(ProjectSubmission).where(ProjectSubmission.user_id==user.id))
    if project_slugs:
        for project_slug in sorted(project_slugs):
            db.execute(update(Project).where(Project.slug==project_slug).values(published=Project.published))
        db.execute(delete(ProjectReport).where(ProjectReport.project_slug.in_(project_slugs)))
        db.execute(delete(Project).where(Project.slug.in_(project_slugs)))
    db.execute(delete(BootcampApplication).where(BootcampApplication.user_id==user.id))
    from app.modules.admin_mail import AdminMailDelivery
    db.execute(delete(AdminMailDelivery).where(AdminMailDelivery.user_id==user.id))
    db.execute(delete(LessonCompletion).where(LessonCompletion.user_id==user.id))
    db.execute(delete(Enrollment).where(Enrollment.user_id==user.id))
    db.execute(delete(PasswordReset).where(PasswordReset.user_id==user.id))
    db.execute(delete(EmailVerification).where(EmailVerification.user_id==user.id))
    db.execute(delete(AuthSession).where(AuthSession.user_id==user.id))
    from app.api.avatar import UserAvatar
    db.execute(delete(UserAvatar).where(UserAvatar.user_id==user.id))
    db.delete(user);db.commit()
    return {"data":{"deleted":True}}


@router.post("/mfa/setup")
def setup_mfa(payload:MFASetupRequest,request:Request,user=Depends(get_current_user),db:Session=Depends(get_db)):
    if user.role != "admin": raise ApiError(403,"forbidden","Admin access required.")
    limit_auth(request,db,"mfa_setup",user.id)
    user=db.scalar(select(User).where(User.id==user.id).with_for_update())
    if not verify_password(payload.password,user.password_hash): raise ApiError(401,"invalid_credentials","Incorrect password.")
    factor=db.get(AdminMFA,user.id)
    if factor and factor.enabled: raise ApiError(409,"already_enabled","Two-factor authentication is already enabled. Contact an administrator for recovery.")
    secret=pyotp.random_base32();ciphertext=mfa.encrypt(user.id,secret)
    expires=datetime.now(timezone.utc)+timedelta(minutes=10)
    if factor: factor.secret_cipher=ciphertext;factor.setup_expires_at=expires;factor.last_step=-1
    else: db.add(AdminMFA(user_id=user.id,secret_cipher=ciphertext,enabled=False,setup_expires_at=expires,last_step=-1))
    db.commit()
    return {"data":{"secret":secret,"issuer":"Codezy Academy","account":user.email,"expires_in_seconds":600}}

@router.post("/mfa/confirm")
def confirm_mfa(payload:MFAConfirmRequest,request:Request,user=Depends(get_current_user),db:Session=Depends(get_db)):
    if user.role != "admin": raise ApiError(403,"forbidden","Admin access required.")
    limit_auth(request,db,"mfa_confirm",user.id)
    factor=db.scalar(select(AdminMFA).where(AdminMFA.user_id==user.id).with_for_update())
    now=datetime.now(timezone.utc)
    if not factor or factor.enabled or not factor.setup_expires_at:
        raise ApiError(409,"setup_unavailable","Start MFA setup again.")
    expiry=factor.setup_expires_at
    if expiry.tzinfo is None: expiry=expiry.replace(tzinfo=timezone.utc)
    if expiry<=now: raise ApiError(409,"setup_expired","Setup expired. Start again.")
    if not mfa.consume(db,factor,payload.code,recovery=False):
        db.rollback();raise ApiError(400,"invalid_mfa","Invalid or already used authentication code.")
    # Never log or return recovery codes again. 128-bit random codes are hashed.
    codes=[secrets.token_hex(16) for _ in range(10)]
    db.execute(delete(MFARecoveryCode).where(MFARecoveryCode.user_id==user.id))
    db.add_all([MFARecoveryCode(user_id=user.id,code_hash=mfa.recovery_hash(user.id,c)) for c in codes])
    factor.enabled=True;factor.setup_expires_at=None
    db.execute(update(AuthSession).where(AuthSession.user_id==user.id,AuthSession.revoked_at.is_(None)).values(revoked_at=now))
    db.commit()
    return {"data":{"enabled":True,"recovery_codes":codes}}


def _check_replacement_session(db:Session,request:Request,user_id:str):
    session_id=decode_token(_bearer_token(request)).get("jti")
    session=db.scalar(select(AuthSession).where(AuthSession.id==session_id).with_for_update().execution_options(populate_existing=True))
    now=datetime.now(timezone.utc)
    expiry=session.expires_at if session else None
    if expiry and expiry.tzinfo is None: expiry=expiry.replace(tzinfo=timezone.utc)
    if not session or session.user_id!=user_id or session.revoked_at or not session.mfa_verified or not expiry or expiry<=now:
        raise ApiError(401,"unauthorized","Sign in required.")
    return session_id

@router.post("/mfa/replace-start")
def start_mfa_replacement(payload:MFAReplaceStart,request:Request,user=Depends(require_admin),db:Session=Depends(get_db)):
    from app.modules.admin import AdminAudit
    limit_auth(request,db,"mfa_replace",user.id)
    user=db.scalar(select(User).where(User.id==user.id).with_for_update())
    session_id=_check_replacement_session(db,request,user.id)
    factor=db.scalar(select(AdminMFA).where(AdminMFA.user_id==user.id).with_for_update())
    if not verify_password(payload.password,user.password_hash):
        raise ApiError(401,"invalid_credentials","Incorrect password or authentication code.")
    if not factor or not factor.enabled or not mfa.consume(db,factor,payload.code):
        db.rollback();raise ApiError(401,"invalid_credentials","Incorrect password or authentication code.")
    secret=pyotp.random_base32(); encrypted=mfa.encrypt(user.id,secret)
    pending=db.get(PendingMFAReplacement,user.id)
    expires=datetime.now(timezone.utc)+timedelta(minutes=10)
    if pending:
        pending.secret_cipher=encrypted;pending.expires_at=expires;pending.session_id=session_id
    else: db.add(PendingMFAReplacement(user_id=user.id,session_id=session_id,secret_cipher=encrypted,expires_at=expires))
    db.add(AdminAudit(actor_id=user.id,action="mfa_replacement_started",target=user.id));db.commit()
    return {"data":{"secret":secret,"account":user.email,"issuer":"Codezy Academy","expires_in_seconds":600}}

@router.post("/mfa/replace-confirm")
def confirm_mfa_replacement(payload:MFAConfirmRequest,request:Request,user=Depends(require_admin),db:Session=Depends(get_db)):
    from app.modules.admin import AdminAudit
    limit_auth(request,db,"mfa_replace_confirm",user.id)
    db.scalar(select(User).where(User.id==user.id).with_for_update())
    session_id=_check_replacement_session(db,request,user.id)
    factor=db.scalar(select(AdminMFA).where(AdminMFA.user_id==user.id).with_for_update())
    pending=db.scalar(select(PendingMFAReplacement).where(PendingMFAReplacement.user_id==user.id).with_for_update())
    now=datetime.now(timezone.utc)
    if not pending or pending.session_id!=session_id or not factor or not factor.enabled:
        raise ApiError(409,"setup_unavailable","Start the replacement again in this session.")
    expiry=pending.expires_at
    if expiry.tzinfo is None: expiry=expiry.replace(tzinfo=timezone.utc)
    if expiry<=now: raise ApiError(409,"setup_expired","Replacement expired. Start again.")
    secret=mfa.decrypt(user.id,pending.secret_cipher);totp=pyotp.TOTP(secret);step=int(time.time())//30
    matched=next((candidate for candidate in (step,step-1) if hmac.compare_digest(totp.at(candidate*30),payload.code)),None)
    if matched is None: raise ApiError(400,"invalid_mfa","Invalid authentication code.")
    codes=[secrets.token_hex(16) for _ in range(10)]
    factor.secret_cipher=pending.secret_cipher;factor.last_step=matched
    db.execute(delete(MFARecoveryCode).where(MFARecoveryCode.user_id==user.id))
    db.add_all([MFARecoveryCode(user_id=user.id,code_hash=mfa.recovery_hash(user.id,c)) for c in codes])
    db.delete(pending)
    db.execute(update(AuthSession).where(AuthSession.user_id==user.id,AuthSession.revoked_at.is_(None)).values(revoked_at=now))
    db.add(AdminAudit(actor_id=user.id,action="mfa_replaced",target=user.id));db.commit()
    return {"data":{"enabled":True,"recovery_codes":codes}}
