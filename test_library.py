import unittest
from datetime import date, timedelta
from flask_login import login_user
from app import create_app
from app.extensions import db, mail
from app.models import User, Book, Loan, Member, Reservation, Verification, Receipt
from app.services.loan_service import LoanService as L
from app.services.member_service import MemberService as M
from app.services.notification_service import NotificationService as N
from app.services.policy import semester_end


class LibraryTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        ctx = self.app.test_request_context('/')
        ctx.push()
        self.addCleanup(ctx.pop)
        db.create_all()
        user = User(username='staff', email='staff@example.org', full_name='Staff', password_hash='-', role='librarian')
        self.today = date.today()
        self.reader = Member(student_id='S1', member_code='M1', full_name='An', phone='0901234567',
                             email='an@example.org', faculty='A', class_name='01',
                             membership_end=self.today + timedelta(days=365),
                             verification=Verification(checked_on=self.today))
        db.session.add_all([user, self.reader] + [
            Book(isbn=str(i), author='A', title='Book', price=100000, department='B') for i in range(4)])
        db.session.commit()
        login_user(user)

    def borrow(self, book=1):
        loan, error = L.create_loan(book, 1, 1)
        self.assertIsNone(error)
        return loan

    def overdue(self, loan, days=10):
        loan.due_date = self.today - timedelta(days=days)
        db.session.commit()

    def test_free_return(self):
        loan = self.borrow()
        self.assertEqual(loan.due_date, self.today + timedelta(days=30))
        self.assertTrue(L.create_loan(1, 1, 1)[1])
        self.assertEqual(L.return_book(loan.id)[1:], (0, None))
        self.assertTrue(L.return_book(loan.id)[2])
        self.assertEqual(loan.book.available_copies, 1)

    def test_term(self):
        db.session.get(Book, 1).department = ' a '
        db.session.commit()
        if semester_end(self.today) == self.today:
            self.assertTrue(L.create_loan(1, 1, 1)[1])
        else:
            self.assertEqual(self.borrow().due_date, semester_end(self.today))
            self.assertTrue(L.renew_loan(1)[1])

    def test_duration(self):
        self.assertTrue(L.create_loan(1, 1, 1, 31)[1])
        self.reader.membership_end = self.today + timedelta(days=2)
        db.session.commit()
        self.assertEqual(self.borrow().due_date, self.reader.membership_end)
        self.assertTrue(L.renew_loan(1)[1])

    def test_identity(self):
        self.reader.verification.checked_on = self.today - timedelta(days=180)
        db.session.commit()
        self.assertTrue(L.create_reservation(1, 1)[1])
        self.assertTrue(M.update_member(1, dict(status='active'))[1])
        self.assertIsNone(M.update_member(1, dict(verified='1'))[1])
        self.reader.phone = None
        db.session.commit()
        self.assertTrue(L.create_loan(1, 1, 1)[1])

    def test_limits(self):
        for i in range(10):
            self.assertIsNone(L.return_book(self.borrow().id)[2])
        self.assertTrue(L.create_loan(1, 1, 1)[1])
        self.assertTrue(L.create_reservation(2, 1)[1])

    def test_debt_and_payment(self):
        loan = self.borrow()
        other = self.borrow(2)
        self.overdue(loan)
        self.assertTrue(L.renew_loan(other.id)[1])
        self.assertTrue(L.create_reservation(3, 1)[1])
        self.assertTrue(L.return_book(loan.id, waive_fine=True)[2])
        self.assertTrue(L.return_book(loan.id, pay_now=True)[2])
        self.assertEqual(L.return_book(loan.id)[1], 20000)
        self.assertTrue(L.create_loan(3, 1, 1)[1])
        for method, ref, amount in [('cash', None, 1), ('transfer', '', 20000), ('other', '', 20000)]:
            self.assertTrue(L.pay_fine(1, method, ref, amount)[1])
        self.assertIsNone(L.pay_fine(1, 'transfer', 'abc123', 20000)[1])
        self.assertTrue(L.pay_fine(1, 'cash', '', 20000)[1])
        self.assertEqual(self.reader.unpaid_fine, 0)
        self.overdue(other)
        L.return_book(other.id)
        self.assertTrue(L.pay_fine(2, 'transfer', 'ABC123', 20000)[1])
        self.assertIsNone(L.pay_fine(2, 'cash', '', 20000)[1])
        self.assertEqual(Receipt.query.count(), 2)
        self.borrow(3)

    def test_damage(self):
        self.overdue(self.borrow())
        self.assertEqual(L.return_book(1, 'damaged')[1], 50000)
        self.assertEqual(db.session.get(Book, 1).available_copies, 0)
        self.assertTrue(M.confirm_graduation_clearance(1)[1])

    def test_withdrawal(self):
        self.borrow()
        L.create_reservation(2, 1)
        self.assertIsNone(M.update_member(1, {'status':'withdrawn'})[1])
        self.assertEqual(Reservation.query.first().status, 'cancelled')
        self.assertEqual(db.session.get(Book, 2).available_copies, 1)
        self.assertTrue(M.renew_card(1)[1])
        self.assertTrue(M.confirm_graduation_clearance(1)[1])
        self.assertTrue(M.delete_member(1)[1])
        self.assertEqual(N.send_overdue_reminders()['planned'], 1)
        self.assertIsNone(L.mark_as_lost(1)[1])
        self.assertEqual(self.reader.unpaid_fine, 100000)
        self.assertIsNone(L.pay_fine(1, 'cash', '', 100000)[1])
        self.assertTrue(L.create_loan(2, 1, 1)[1])

    def test_notifications(self):
        self.overdue(self.borrow(), 15)
        self.app.config.update(MAIL_USERNAME='test', MAIL_PASSWORD='test', SCHOOL_EMAIL='test@example.org')
        with mail.record_messages() as sent:
            self.assertEqual(N.send_overdue_reminders(False)['sent'], 2)
            self.assertEqual(N.send_overdue_reminders(False)['sent'], 0)
            self.assertEqual(len(sent), 2)

    def test_hold(self):
        res, error = L.create_reservation(1, 1)
        self.assertIsNone(error)
        self.assertIsNone(L.fulfill_reservation(res.id, 1)[1])
        self.assertEqual(res.book.available_copies, 0)
        self.assertTrue(L.fulfill_reservation(res.id, 1)[1])

    def test_templates(self):
        for name in self.app.jinja_env.list_templates():
            self.app.jinja_env.get_template(name)

    def test_clearance(self):
        self.borrow()
        self.assertTrue(M.update_member(1, dict(status='graduated'))[1])
        self.assertEqual(self.reader.status, 'active')
        L.return_book(1)
        self.assertIsNone(M.confirm_graduation_clearance(1)[1])
        self.assertTrue(L.create_reservation(2, 1)[1])

    def test_collection_list(self):
        self.borrow()
        M.update_member(1, dict(status='withdrawn'))
        self.assertEqual(L.get_all_loans(status='collection', search='An').total, 1)
        L.mark_as_lost(1)
        self.assertEqual(L.get_all_loans(status='collection').total, 1)
        L.pay_fine(1, 'cash', None, 100000)
        self.assertEqual(L.get_all_loans(status='collection').total, 0)
        self.assertEqual(L.get_statistics()['cash'], 100000)

    def test_active_cap(self):
        db.session.add_all([Book(isbn=str(i), author='A', title='Extra') for i in range(5, 7)])
        db.session.commit()
        for i in range(1, 6):
            self.borrow(i)
        self.assertTrue(L.create_loan(6, 1, 1)[1])
        self.assertIsNone(L.renew_loan(1)[1])

    def test_waiting_list(self):
        self.borrow()
        m, err = M.create_member(dict(student_id='S2', full_name='B', email='b@example.org',
                                      phone='0901234567', faculty='C', class_name='2', verified=1))
        self.assertIsNone(err)
        hold, err = L.create_reservation(1, m.id)
        self.assertIsNone(err)
        self.assertTrue(L.renew_loan(1)[1])
        L.return_book(1)
        self.assertEqual(hold.status, 'ready')
        self.assertEqual(hold.book.available_copies, 0)
        hold.expires_at = self.today - timedelta(days=1)
        db.session.commit()
        self.assertTrue(L.fulfill_reservation(hold.id, 1)[1])
        self.assertEqual(hold.book.available_copies, 1)
