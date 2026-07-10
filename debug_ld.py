import sys, os
sys.path.insert(0, '.')
os.environ['FLASK_ENV'] = 'testing'
from app import create_app
app = create_app('testing')

from app.extensions.database import db as _db
from app.extensions.bcrypt import bcrypt

with app.app_context():
    _db.create_all()

    pw_hash = bcrypt.generate_password_hash('1234').decode('utf-8')
    from app.models.group import Group
    from app.models.leader import Leader
    from app.models.soldier import Soldier

    g = Group(name='DG', description='Debug Group')
    _db.session.add(g)
    _db.session.flush()

    leader = Leader(full_name='Debug Leader', pin_hash=pw_hash, group_id=g.id, is_active=True)
    _db.session.add(leader)
    _db.session.flush()

    s = Soldier(military_number='LDR101', full_name='Leaders Soldier', battalion='1st', company='A', group_id=g.id)
    _db.session.add(s)
    _db.session.flush()

    c = app.test_client()
    c.post('/auth/login/leader', data={'pin': '1234'})

    resp = c.get('/dashboard')
    html = resp.data.decode()
    print('STATUS:', resp.status_code)
    print('HAS Soldier:', 'Leaders Soldier' in html)
    print('HAS role leader:', 'role == leader' in html or 'leader' in html)
    print('HAS group_name DG:', 'DG' in html)
    print('HTML len:', len(html))
    # print first 1000 chars
    print('---')
    print(html[:1500])
