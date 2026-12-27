"""Offline import boundary. No HTTP requests, service credentials or raw note persistence."""
import base64,csv,io,re,statistics
from .inputs import check,read,instant,identifier,parse_json,MAX_ROWS,MAX_BYTES,COLUMNS,Invalid

def decode(part):
    check(0<len(part)<=(MAX_BYTES+2)//3*4,'file_size')
    raw=base64.b64decode(part,validate=True)
    check(len(raw)<=MAX_BYTES,'file_size')
    return raw

def jira(data,scope,at,event_field,due_field):
    identifier(scope)
    for field in [event_field,due_field]:
        check(re.fullmatch(r'customfield_[0-9]{1,10}',field),'jira_mapping')
    check(event_field!=due_field,'jira_mapping')
    root=parse_json(read(data)[0])
    pages=root.get('pages',[root]) if type(root) is dict else []
    check(type(pages) is list and 0<len(pages)<=500,'jira_page')
    dst=io.StringIO()
    writer=csv.writer(dst,lineterminator='\n')
    writer.writerow(COLUMNS)
    ids=set()
    keys=set()
    cursors=set()
    cursor=None
    for i,page in enumerate(pages):
        check(type(page) is dict and type(page.get('issues')) is list and not page.get('errorMessages'),'jira_page')
        check(page.get('requestToken')==cursor,'jira_cursor')
        cursor=page.get('nextPageToken')
        final=i==len(pages)-1
        check(page.get('isLast') is final,'jira_incomplete')
        if not final:
            check(isinstance(cursor,str) and cursor and cursor not in cursors,'jira_cursor')
            cursors.add(cursor)
        else:check(not cursor,'jira_incomplete')
        for item in page['issues']:
            check(type(item) is dict and type(item.get('fields')) is dict,'jira_shape')
            k=identifier(item.get('key'))
            uid=identifier(item.get('id'))
            check(k not in keys and uid not in ids,'duplicate_ticket')
            ids.add(uid)
            keys.add(k)
            check(len(keys)<=MAX_ROWS,'source_rows')
            fields=item['fields']
            check(set(('assignee','updated','status',event_field,due_field))<=fields.keys(),'jira_mapping')
            def stamp(s):
                check(isinstance(s,str),'jira_time')
                return instant(re.sub(r'([+-]\d{2})(\d{2})$',r'\1:\2',s))
            check(stamp(fields['updated'])<=instant(at),'future_update')
            st=fields['status']
            check(isinstance(st,dict) and type(st.get('statusCategory')) is dict,'jira_status')
            category=st['statusCategory'].get('key')
            check(category in ('new','indeterminate','done'),'jira_status')
            user=fields['assignee']
            check(user is None or isinstance(user,dict),'jira_owner')
            owner=identifier(user.get('accountId')) if user is not None else ''
            event=identifier(fields[event_field])
            due=fields[due_field]
            writer.writerow((scope,event,k,'closed' if category=='done' else 'open',owner,
                             stamp(due).isoformat() if due is not None else ''))
    raw=dst.getvalue().encode()
    check(len(raw)<=MAX_BYTES,'file_size')
    return raw

def pilot(data):
    reader=csv.reader(io.StringIO(read(data)[0]),strict=True)
    expected='ma_cap,tuan,kip,nhom_dich_vu,do_lon_hang_doi,so_ngoai_le,phut_doi_soat,so_viec_quen,lan_hoi_lai,ca_hop_le,chan_nham,thieu_du_lieu,ma_ly_do_loai'
    check(next(reader,[])==expected.split(','),'pilot_header')
    pairs={}
    for n,row in enumerate(reader):
        check(n<10000 and len(row)==13,'pilot_row')
        key=identifier(row[0])
        check(row[1] in ('1','2'),'pilot_week')
        group=pairs.setdefault(key,{})
        check(row[1] not in group,'pilot_duplicate')
        group[row[1]]=row
    stats=[]
    missing=excluded=mismatch=0
    for group in pairs.values():
        if any(r[12] for r in group.values()):
            excluded+=1
            continue
        if len(group)<2 or not all(all(r[2:12]) for r in group.values()):
            missing+=1
            continue
        a,b=group['1'],group['2']
        if a[2:6]!=b[2:6]:
            mismatch+=1
            continue
        for r in (a,b):
            check(all(re.fullmatch(r'[0-9]{1,7}',r[i]) for i in [4,5,7,8,9,10,11]) and
                  all(r[i] in ('0','1') for i in (9,10,11)) and int(r[5])<=int(r[4]) and
                  int(r[7])<=int(r[4]) and int(r[10])<=int(r[9]) and
                  re.fullmatch(r'[0-9]{1,4}(\.[0-9]{1,3})?',r[6]) and 0<float(r[6])<=1440,'pilot_value')
        stats.append((a,b))
    def summary(k):
        rows=[p[k] for p in stats]
        return dict(minutes=round(statistics.median(float(r[6]) for r in rows),2),
                    missed=sum(int(r[7]) for r in rows),questions=sum(int(r[8]) for r in rows),
                    valid=sum(int(r[9]) for r in rows),blocked=sum(int(r[10]) for r in rows),
                    gaps=sum(int(r[11]) for r in rows))
    return dict(pairs=len(stats),missing=missing,excluded=excluded,mismatch=mismatch,
                baseline=summary(0) if stats else None,trial=summary(1) if stats else None,
                paired_minutes=round(statistics.median(float(a[6])-float(b[6]) for a,b in stats),2) if stats else None)
