"""Read an existing P4 shift without migrating or changing the database."""
import argparse,json,sqlite3
from pathlib import Path
from .store import Store

def inspect(path,sid):
    db=sqlite3.connect(path.resolve(strict=True).as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    try:
        db.execute('BEGIN')
        if db.execute('PRAGMA user_version').fetchone()[0]!=4:
            raise ValueError('Use a migrated copy')
        r=Store.info(db,sid)
        return {k:r.get(k) for k in ('policy','sources_present','coverage_reasons','evidence_complete',
            'gate_blocks','submitted','verified','pending','receiver_state','can_assume','can_confirm','responsibility','ack')}
    finally:db.close()

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--store',type=Path,required=True)
    parser.add_argument('--sid',type=int,required=True)
    a=parser.parse_args()
    print(json.dumps(inspect(a.store,a.sid)))
