"""Append-only local triage for update candidates; never accepts source data."""
import argparse
from datetime import datetime, timezone
import re
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / '.local' / 'watch' / 'events.sqlite'
ID_PATTERN = re.compile(r'^[0-9a-f]{64}$')
STATES = {'open', 'acknowledged', 'deferred'}


class QueueError(ValueError):
    pass


def connect(path):
    path = Path(path)
    if not path.is_file():
        raise QueueError(f'candidate database does not exist: {path}')
    db = sqlite3.connect(path, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    tables = {row['name'] for row in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    if 'queue' not in tables:
        db.close()
        raise QueueError('candidate queue table is missing')
    columns = {row['name'] for row in db.execute('PRAGMA table_info(queue)')}
    if not {'id', 'source', 'seen', 'payload'} <= columns:
        db.close()
        raise QueueError('candidate queue schema is not recognized')
    db.execute('''CREATE TABLE IF NOT EXISTS queue_actions(
        seq INTEGER PRIMARY KEY AUTOINCREMENT,
        candidate_id TEXT NOT NULL REFERENCES queue(id),
        at TEXT NOT NULL,
        action TEXT NOT NULL CHECK(action IN ('acknowledged','deferred','reopened')),
        note TEXT NOT NULL CHECK(length(trim(note)) > 0)
    )''')
    return db


def current_state(db, candidate_id):
    row = db.execute('''SELECT action FROM queue_actions WHERE candidate_id=?
        ORDER BY seq DESC LIMIT 1''', (candidate_id,)).fetchone()
    if row is None or row['action'] == 'reopened':
        return 'open'
    return row['action']


def list_candidates(db, state=None):
    if state is not None and state not in STATES:
        raise QueueError(f'unknown state: {state}')
    rows = db.execute('''SELECT q.id,q.source,q.seen,
        (SELECT a.at FROM queue_actions a WHERE a.candidate_id=q.id
         ORDER BY a.seq DESC LIMIT 1) AS last_action_at,
        (SELECT a.action FROM queue_actions a WHERE a.candidate_id=q.id
         ORDER BY a.seq DESC LIMIT 1) AS last_action,
        (SELECT a.note FROM queue_actions a WHERE a.candidate_id=q.id
         ORDER BY a.seq DESC LIMIT 1) AS last_note
        FROM queue q ORDER BY q.seen,q.source,q.id''').fetchall()
    candidates = []
    for row in rows:
        action = row['last_action']
        status = 'open' if action in (None, 'reopened') else action
        if state is not None and status != state:
            continue
        candidates.append({
            'id': row['id'], 'source': row['source'], 'firstSeen': row['seen'],
            'status': status, 'lastActionAt': row['last_action_at'],
            'lastNote': row['last_note'],
        })
    return candidates


def record_action(db, candidate_id, action, note, now=None):
    if not ID_PATTERN.fullmatch(candidate_id):
        raise QueueError('candidate ID must be the full 64-character SHA-256')
    if action not in {'acknowledged', 'deferred', 'reopened'}:
        raise QueueError(f'unsupported action: {action}')
    note = note.strip() if isinstance(note, str) else ''
    if not note or len(note) > 1000:
        raise QueueError('a note of 1 to 1000 characters is required')
    timestamp = now or datetime.now(timezone.utc).isoformat(timespec='seconds')
    db.execute('BEGIN IMMEDIATE')
    try:
        if db.execute('SELECT 1 FROM queue WHERE id=?', (candidate_id,)).fetchone() is None:
            raise QueueError('candidate ID was not found')
        old = current_state(db, candidate_id)
        if action == 'reopened' and old == 'open':
            raise QueueError('candidate is already open')
        db.execute('INSERT INTO queue_actions(candidate_id,at,action,note) VALUES(?,?,?,?)',
                   (candidate_id, timestamp, action, note))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {'id': candidate_id, 'previous': old,
            'status': 'open' if action == 'reopened' else action,
            'action': action, 'at': timestamp, 'note': note}


def history(db, candidate_id):
    if not ID_PATTERN.fullmatch(candidate_id):
        raise QueueError('candidate ID must be the full 64-character SHA-256')
    if db.execute('SELECT 1 FROM queue WHERE id=?', (candidate_id,)).fetchone() is None:
        raise QueueError('candidate ID was not found')
    return [dict(row) for row in db.execute('''SELECT seq,at,action,note
        FROM queue_actions WHERE candidate_id=? ORDER BY seq''', (candidate_id,))]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=DEFAULT_DB,
                        help='local watcher database (defaults to .local/watch/events.sqlite)')
    commands = parser.add_subparsers(dest='command', required=True)
    show = commands.add_parser('list', help='list candidates without payload text')
    show.add_argument('--state', choices=sorted(STATES))
    for name in ('ack', 'defer', 'reopen'):
        command = commands.add_parser(name)
        command.add_argument('candidate_id')
        command.add_argument('--note', required=True,
                             help='short audit note; this never accepts source data')
    log = commands.add_parser('history', help='show append-only triage history')
    log.add_argument('candidate_id')
    args = parser.parse_args(argv)
    db = None
    try:
        db = connect(args.db)
        if args.command == 'list':
            result = list_candidates(db, args.state)
        elif args.command == 'history':
            result = history(db, args.candidate_id)
        else:
            action = {'ack': 'acknowledged', 'defer': 'deferred',
                      'reopen': 'reopened'}[args.command]
            result = record_action(db, args.candidate_id, action, args.note)
    except (QueueError, sqlite3.Error) as exc:
        parser.error(str(exc))
    finally:
        if db is not None:
            db.close()
    import json
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
