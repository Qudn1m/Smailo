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
