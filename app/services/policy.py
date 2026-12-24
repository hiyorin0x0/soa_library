"""Shared reader and circulation rules for the web gateway and services."""
import re
from datetime import date, timedelta
from flask import current_app, g, has_request_context
from flask_login import current_user
from sqlalchemy import text
from app.extensions import db
from app.models.user import User


def actor_id():
    if not has_request_context():
        return None
    if current_app.config.get('APP_ROLE') == 'monolith':
        return current_user.id if current_user.is_authenticated else None
    return getattr(g, 'staff_id', None)


def staff():
    uid = actor_id()
    user = db.session.get(User, uid) if uid else None
    return user if user and user.is_active and user.is_librarian else None


def lock_writes():
    # SQLite uses a single writer. Acquire it before reading limits or stock.
    if db.engine.dialect.name == 'sqlite':
        db.session.execute(text('UPDATE members SET id=id WHERE 0'))
        db.session.expire_all()


def contact_error(member):
    if not all((x or '').strip() for x in (member.student_id, member.full_name, member.faculty)):
        return 'Cần mã trường, họ tên và khoa hoặc đơn vị công tác.'
    if member.is_student_group and not (member.class_name or '').strip():
        return 'Sinh viên và học viên cần có lớp để liên hệ.'
    if not re.fullmatch(r'\+?[0-9]{9,15}', member.phone or ''):
        return 'Cần số điện thoại liên hệ từ 9 đến 15 chữ số.'
    if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', member.email or ''):
        return 'Cần email hợp lệ.'


def verified_until(member):
    check = member.verification
    if check:
        return check.checked_on + timedelta(days=current_app.config['VERIFICATION_DAYS'] - 1)


def eligibility(member, new=True):
    if not member or member.status != 'active':
        return 'Thẻ chưa hoạt động, bị khóa hoặc độc giả đã rời trường.'
    if not member.is_membership_valid:
        return 'Thẻ chưa có hiệu lực, thiếu hạn thẻ hoặc đã hết hạn.'
    error = contact_error(member)
    if error:
        return error
    until = verified_until(member)
    if not until or until < date.today():
        return 'Cần đối chiếu lại tình trạng học tập hoặc công tác với nhà trường.'
    if member.overdue_loans_count:
        return 'Phải trả hoặc xử lý toàn bộ sách quá hạn trước.'
    if member.unpaid_fine:
        return 'Cần thanh toán hết tiền phạt và bồi thường.'
    if new:
        if member.membership_end <= date.today():
            return 'Không đủ thời hạn thẻ để mượn qua ngày hôm nay.'
        if member.active_loans_count >= member.max_loans_allowed:
            return 'Đã đạt giới hạn số sách đang giữ.'
        if member.monthly_count >= member.monthly_limit:
            return 'Đã đạt giới hạn lượt mượn trong tháng.'


def semester_end(day):
    return date(day.year, 6, 30) if day.month <= 6 else date(day.year, 12, 31)


def same_faculty(member, book):
    def normalize(s):
        return ' '.join((s or '').casefold().split())
    return bool(normalize(book.department)) and normalize(member.faculty) == normalize(book.department)


def collection_stage(loan):
    left = loan.member.status in ('withdrawn', 'inactive')
    if loan.status == 'borrowed' and (loan.is_overdue or left):
        phase, age = 'book', (date.today() - loan.due_date).days
    elif loan.fine_amount and not loan.fine_paid:
        phase, age = 'debt', (date.today() - (loan.return_date or loan.due_date)).days
    else:
        return None, 0, False
    return phase, age, left or age >= current_app.config['ESCALATION_DAYS']
