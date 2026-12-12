import json, hashlib, os, mimetypes, configparser
import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def get_db_url():
    for key in ('DATABASE_URL', 'POSTGRES_URL', 'NEON_DATABASE_URL', 'DB_URL'):
        val = os.environ.get(key, '').strip()
        if val:
            if val.startswith('psql '):
                val = val[5:].strip()
            return val.strip("'\"")
    return ''


DATABASE_URL = get_db_url()

PG = {}
if (ROOT / 'config.ini').is_file():
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read(ROOT / 'config.ini', encoding='utf-8-sig')
    if 'database' in cfg:
        PG.update(dict(cfg['database']))

for env_key, pg_key in [
    ('PGHOST', 'host'),
    ('PGPORT', 'port'),
    ('PGUSER', 'user'),
    ('PGPASSWORD', 'password'),
    ('PGDATABASE', 'dbname'),
]:
    if os.environ.get(env_key):
        PG[pg_key] = os.environ[env_key]


def db_connect(dbname_override=None, autocommit=False, row_factory=None):
    if DATABASE_URL and not dbname_override:
        return psycopg.connect(DATABASE_URL, autocommit=autocommit, row_factory=row_factory)
    if not PG.get('host'):
        found = [k for k in os.environ if any(w in k.upper() for w in ('DB', 'PG', 'SQL', 'NEON', 'URL'))]
        raise RuntimeError(f'DATABASE_URL belum terbaca di container. Env terkait yang ada: {found}')
    params = {**PG}
    if dbname_override:
        params['dbname'] = dbname_override
    return psycopg.connect(**params, autocommit=autocommit, row_factory=row_factory)


def h(p, s=None):
    s = s or os.urandom(8).hex()
    return s + '$' + hashlib.pbkdf2_hmac('sha256', p.encode(), s.encode(), 100000).hex()


class con:
    def __init__(self):
        self.c = db_connect(row_factory=dict_row)

    def execute(self, q, v=None):
        return self.c.execute(q.replace('?', '%s'), v)

    def close(self):
        self.c.close()

    def __enter__(self):
        return self

    def __exit__(self, t, *x):
        self.c.rollback() if t else self.c.commit()


def notif(c, title, desc, screen, role):
    c.execute('INSERT INTO notifikasi(title,"desc","targetScreen",role) VALUES(?,?,?,?)', (title, desc, screen, role))


def init():
    if not DATABASE_URL and PG.get('host') in ('localhost', '127.0.0.1'):
        with db_connect(dbname_override='postgres', autocommit=True) as a:
            if not a.execute('SELECT 1 FROM pg_database WHERE datname=%s', (PG['dbname'],)).fetchone():
                a.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(PG['dbname'])))

    c = con()
    with c:
        c.c.execute((ROOT / 'schema.sql').read_text(encoding='utf-8'))
        if not c.execute('SELECT 1 FROM "user" LIMIT 1').fetchone():
            for e, n, u, r in [
                ('pegawai', 'Pengguna A', 'Bagian Umum', 'Pegawai'),
                ('tu', 'Pengguna B', 'Tata Usaha', 'Tata Usaha'),
                ('wadir', 'Pengguna C', 'Wadir Umum', 'Verifikator'),
                ('admin', 'Pengguna D', 'Teknologi Informasi', 'Super Admin'),
            ]:
                c.execute(
                    'INSERT INTO "user"(name,unit,email,password,role) VALUES(?,?,?,?,?)',
                    (n, u, e + '@rsud.example', h('smailo123'), r),
                )
            isi = (
                'Dalam rangka mendukung pelayanan administrasi, kami mengajukan penyediaan perangkat kerja '
                'untuk unit pelayanan.\n\nDemikian disampaikan. Atas perhatian dan kerja samanya, kami mengucapkan terima kasih.'
            )
            for arah, jenis, no, per, st in [
                ('masuk', 'NOTA DINAS', 'SM/RSUD/00001', 'Permohonan data anggaran', 'Perlu tindak lanjut'),
                ('masuk', 'UNDANGAN', 'SM/RSUD/00002', 'Undangan rapat evaluasi layanan', 'Selesai'),
                ('keluar', 'NOTA DINAS', 'DRAF/RSUD/00003', 'Permohonan penyediaan perangkat', 'Menunggu persetujuan Wadir'),
            ]:
                c.execute(
                    'INSERT INTO mail(arah,jenis,nomor,tanggal,perihal,dari,kepada,isi,lampiran,status) VALUES(?,?,?,?,?,?,?,?,?,?)',
                    (arah, jenis, no, '12 Desember 2026', per, 'Bagian Umum', 'Wakil Direktur Umum', isi, '', st),
                )
            notif(c, 'Surat membutuhkan verifikasi Wadir', 'Permohonan penyediaan perangkat', 13, 'verifikator')
    c.close()


def state(c):
    q = lambda s: [dict(r) for r in c.execute(s)]
    return {
        'mails': q('SELECT * FROM mail ORDER BY id DESC'),
        'disposisi': q('SELECT * FROM mail_to ORDER BY id DESC'),
        'notifications': q('SELECT * FROM notifikasi ORDER BY id DESC LIMIT 30'),
        'users': q('SELECT id,name,unit,email,role,status FROM "user" ORDER BY id'),
    }


F = ['arah', 'jenis', 'nomor', 'tanggal', 'perihal', 'dari', 'kepada', 'isi', 'lampiran', 'status']


def act(c, a, d):
    if a == 'login':
        u = c.execute('SELECT * FROM "user" WHERE email=?', (d['email'],)).fetchone()
        if not u or h(d['password'], u['password'].split('$')[0]) != u['password']:
            raise ValueError('Email atau kata sandi salah')
        if u['status'] != 'Aktif':
            raise ValueError('Akun dinonaktifkan')
        return {'role': u['role']}
    if a == 'mail':
        v = [d.get(k, '') for k in F]
        i = d.get('id')
        if i:
            c.execute('UPDATE mail SET ' + ','.join(k + '=?' for k in F) + ' WHERE id=?', v + [i])
        else:
            i = c.execute(
                'INSERT INTO mail(%s) VALUES(%s)' % (','.join(F), ','.join('?' * len(F))) + ' RETURNING id', v
            ).fetchone()['id']
            if not d.get('nomor'):
                c.execute('UPDATE mail SET nomor=? WHERE id=?', ('DRAF/RSUD/%05d' % i, i))
        if d['arah'] == 'keluar':
            notif(c, 'Surat membutuhkan verifikasi Wadir', d['perihal'], 13, 'verifikator')
        return {'id': i}
    if a == 'status':
        c.execute('UPDATE mail SET status=?,catatan=? WHERE id=?', (d['status'], d.get('catatan', ''), d['id']))
        if d.get('nomor'):
            c.execute('UPDATE mail SET nomor=?,tanggal=? WHERE id=?', (d['nomor'], d['tanggal'], d['id']))
        notif(
            c,
            d['status'],
            d.get('catatan') or d.get('perihal', ''),
            9 if 'revisi' in d['status'] else 16,
            'pegawai' if 'revisi' in d['status'] else 'tata_usaha',
        )
