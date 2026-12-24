"""
Notification Service - SOA Service Layer
Handles in-app notifications and email alerts
"""
from datetime import datetime, date
from app.extensions import db


class NotificationService:
    """
    Service for sending notifications about overdue books, 
    membership expiry, and other library events.
    """

    _notifications = []  # In-memory store for demo

    @staticmethod
    def get_system_alerts():
        """Get system-wide alerts for the dashboard"""
        from app.models.loan import Loan
        from app.models.member import Member

        alerts = []

        # Overdue books alert
        overdue_count = Loan.query.filter(
            Loan.status == 'borrowed',
            Loan.due_date < date.today()
        ).count()
        if overdue_count > 0:
            alerts.append({
                'type': 'danger',
                'icon': 'exclamation-triangle',
                'message': f'{overdue_count} phiếu mượn đang quá hạn',
                'link': '/loans?status=overdue',
            })

        # Due today
        due_today = Loan.query.filter(
            Loan.status == 'borrowed',
            Loan.due_date == date.today()
        ).count()
        if due_today > 0:
            alerts.append({
                'type': 'warning',
                'icon': 'clock',
                'message': f'{due_today} sách đến hạn trả hôm nay',
                'link': '/loans?status=due_today',
            })

        # Expiring memberships (within 14 days)
        from sqlalchemy import and_
        from datetime import timedelta
        expiring = Member.query.filter(
            and_(
                Member.membership_end >= date.today(),
                Member.membership_end <= date.today() + timedelta(days=14),
                Member.status == 'active',
            )
        ).count()
        if expiring > 0:
            alerts.append({
                'type': 'info',
                'icon': 'id-card',
                'message': f'{expiring} thẻ sinh viên / độc giả sắp hết hạn trong 14 ngày',
                'link': '/members',
            })

        # Ready reservations waiting pickup at circulation desk
        from app.models.reservation import Reservation
        ready_holds = Reservation.query.filter_by(status='ready').count()
        if ready_holds > 0:
            alerts.append({
                'type': 'info',
                'icon': 'bookmark',
                'message': f'{ready_holds} sách đặt trước đang giữ tại quầy chờ sinh viên đến nhận',
                'link': '/loans/reservations?status=ready',
            })

        # Graduating students blocked from clearance
        graduating_students = Member.query.filter(
            Member.member_type.in_(['student', 'postgrad']),
            Member.status == 'active',
            Member.graduation_year.isnot(None),
            Member.graduation_year <= date.today().year,
        ).all()
        blocked_count = sum(1 for m in graduating_students if not m.can_graduate)
        if blocked_count > 0:
            alerts.append({
                'type': 'warning',
                'icon': 'graduation-cap',
                'message': f'{blocked_count} sinh viên khóa cuối chưa trả hết sách / chưa đóng phạt để thanh lý thẻ',
                'link': '/members/clearance?state=blocked',
            })

        return alerts

    @staticmethod
    def send_overdue_reminders(dry_run=True):
        """Process outstanding items only. A successful stage is never intentionally repeated."""
        from flask import current_app
        from flask_mail import Message
        from app.extensions import db, mail
        from app.models.control import Notice
        from app.models.loan import Loan
        from app.services.policy import collection_stage

        cfg = current_app.config
        totals = dict(planned=0, sent=0, failed=0)
        items = Loan.query.filter((Loan.status == 'borrowed') |
                                  ((Loan.fine_amount > 0) & Loan.fine_paid.is_(False))).all()
        for loan in items:
            member = loan.member
            phase, age, escalate = collection_stage(loan)
            if not phase:
                continue
            stages = []
            if age >= 0:
                stages.append(('reader7' if age >= 7 else 'reader1', member.email))
            if escalate:
                stages.append(('school', cfg['SCHOOL_EMAIL']))
            for stage, recipient in stages:
                key = dict(loan_id=loan.id, stage=phase + '-' + stage)
                if Notice.query.filter_by(**key).first():
                    continue
                totals['planned'] += 1
                if dry_run:
                    continue
                if not recipient or not cfg['MAIL_USERNAME'] or not cfg['MAIL_PASSWORD']:
                    totals['failed'] += 1
                    continue
                try:
                    intro = 'Kính đề nghị nhà trường phối hợp xử lý' if stage == 'school' else 'Thư viện nhắc bạn'
                    amount = loan.days_overdue * cfg['FINE_PER_DAY'] if phase == 'book' else loan.fine_amount
                    reason = (f'Chưa trả sách, hạn {loan.due_date:%d/%m/%Y}. Phạt tạm tính'
                              if phase == 'book' else 'Tiền phạt hoặc bồi thường chưa thu')
                    body = (f'{intro} · {loan.loan_code}\n{member.full_name} ({member.student_id}) · '
                            f'{member.faculty}\n{reason} {amount:,.0f} đồng.\n'
                            'Trả sách tại thư viện. Nộp tiền tại quầy hoặc tra cứu thẻ để chuyển khoản. '
                            'Nếu đã xử lý, vui lòng liên hệ thủ thư để đối chiếu.')
                    db.session.add(Notice(**key))
                    db.session.flush()
                    mail.send(Message('Nghĩa vụ thư viện · ' + loan.loan_code, recipients=[recipient], body=body))
                    db.session.commit()
                    totals['sent'] += 1
                except Exception:
                    db.session.rollback()
                    current_app.logger.exception('Không gửi được thông báo phiếu %s', loan.id)
                    totals['failed'] += 1
        return totals
