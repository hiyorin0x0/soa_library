import os,tempfile,logging,threading
from pathlib import Path
from werkzeug.serving import make_server
from contextlib import ExitStack
with tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
    os.environ['DEV_DATABASE_URL']='sqlite:///'+str(Path(temp)/'test.db')
    from app import create_app
    from app.extensions import db
    from app.service_app import create_service_app
    from app.models import Loan,Member,Receipt
    from run import seed_db
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    app=create_app('development', role='gateway')
    app.config.update(TESTING=True,WTF_CSRF_ENABLED=False,BANK_NAME='Test',BANK_ACCOUNT='123',BANK_OWNER='ABC')
    def cleanup(a):
        with a.app_context():
            db.engine.dispose()
    stack.callback(cleanup,app)
    with app.app_context():
        db.create_all()
        seed_db()
        unpaid=Loan.query.filter(Loan.fine_amount>0,Loan.fine_paid.is_(False)).first()
        uid,amt,ident,email=unpaid.id,int(unpaid.fine_amount),unpaid.member.student_id,unpaid.member.email
    for name in ('books','members','loans','reports'):
        service=create_service_app(name,'development')
        server=make_server('127.0.0.1',0,service)
        stack.callback(cleanup,service)
        stack.callback(server.server_close)
        stack.callback(server.shutdown)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        app.config['SERVICE_URLS'][name]='http://127.0.0.1:'+str(server.server_port)
    c=app.test_client()
    assert c.post('/login',data=dict(username='librarian',password='Lib@123')).status_code==302
    for path in ['/','/catalog','/members/','/members/1','/members/1/edit','/members/create','/members/clearance','/loans/','/loans/create','/loans/overdue','/loans/reservations','/loans/reports','/books/','/books/categories','/loans/export','/members/clearance/export','/loans/?status=collection&search=PM','/loans/1/return','/loans/'+str(uid)]:
        response=c.get(path,follow_redirects=True)
        print(path,response.status_code)
        assert response.status_code==200
    c2=app.test_client()
    r=c2.post('/catalog/reader',data=dict(identifier=ident,verify=email))
    assert b'ABC' in r.data
    r=c.post('/loans/%s/pay-fine'%uid,data=dict(method='transfer',reference='ABC987',amount=amt),follow_redirects=True)
    assert b'ABC987' in r.data
    assert b'ABC987' in c.get('/loans/%s/print' % uid).data
    assert b'ABC987' in c.get('/loans/export').data
    assert c2.post('/loans/%s/pay-fine' % uid).status_code in (302,401)
    assert c.post('/books/categories/create',data={'name':'Test'}).status_code==403
    r=c.post('/members/create',data=dict(student_id='ZZ001',full_name='Test',faculty='A',class_name='C',phone='0912345897',email='z@example.org',verified='1'),follow_redirects=True)
    with app.app_context():
        assert Member.query.filter_by(student_id='ZZ001').one().verification.staff_id==2
        assert Receipt.query.one().staff_id==2
    print('SOA OK')
