"""Non-executing MediaWiki parse and revision-scoped translation memory. Local inputs only."""
import hashlib
import json
import re
import sqlite3
import sys
from concurrent.futures import ProcessPoolExecutor
from archive import INDEX
from wiki import LOCAL, DB, data, require

STORE=LOCAL/'passages.sqlite'
PARSE_VERSION='mwparser-nested-table-grid-v1'
sys.path.insert(0,str(LOCAL/'lingua'))


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def names(db):
    # A label is only a reading aid. Do not infer the identity of the referred object.
    terms=dict(db.execute("""select en,min(zh) from terms group by en
        having count(distinct zh)=1 and length(en)>=3 and en!=min(zh)"""))
    return {k:v for k,v in terms.items() if k[0].isupper() and not re.search(r'[\r\n<>|{}]',k+v)}


def render_nodes(nodes,mw):
    rendered=[]
    for n in nodes:
        if isinstance(n,mw.nodes.Template):
            kind=str(n.name).strip().lower()
            if kind in ['d','e','m','w','warframe','weapon','resource','mod','faction','ability','relic','arcane','quote'] and n.has(1):
                arg=str(n.get(1).value).strip()
                rendered.append(arg if len(arg)<700 and '{' not in arg else '〔模板〕')
            else:
                rendered.append('〔模板〕')
        elif isinstance(n,mw.nodes.Wikilink) and str(n.title).lower().startswith(('file:','category:','image:')):
            continue
        elif isinstance(n,mw.nodes.Tag) and str(n.tag).lower() in ('script','style','gallery','ref','references'):
            continue
        elif isinstance(n,mw.nodes.Tag) and str(n.tag).lower()=='tr' and n.contents is not None:
            cells=[]
            for cell in n.contents.nodes:
                if isinstance(cell,mw.nodes.Tag) and str(cell.tag).lower() in ('th','td') and cell.contents is not None:
                    cells.append(render_nodes(cell.contents.nodes,mw).strip())
                elif str(cell).strip():
                    cells.append(render_nodes([cell],mw).strip())
            rendered.append('\n〔表格行〕'+' | '.join(cells)+'\n')
        elif isinstance(n,mw.nodes.Tag) and str(n.tag).lower() in ('th','td') and n.contents is not None:
            rendered.append('\n〔表格行〕'+render_nodes(n.contents.nodes,mw).strip()+'\n')
        elif isinstance(n,mw.nodes.Tag) and n.contents is not None:
            # Keep table descendants. Dropping an inner table here silently erased
            # prose and item rows nested inside onlyinclude/div containers.
            rendered.append(render_nodes(n.contents.nodes,mw))
        else:
            rendered.append(str(n))
    return ''.join(rendered)


def extract_tables(nodes,mw):
    tables=[]

    def find_tables(children,parent=None):
        for node in children:
            if isinstance(node,mw.nodes.Tag) and str(node.tag).lower()=='table':
                index=len(tables)
                table={'index':index,'parent':parent,'raw':str(node),'rows':[]}
                tables.append(table)
                if node.contents is not None:
                    read_rows(node.contents.nodes,table)
            elif isinstance(node,mw.nodes.Tag) and node.contents is not None:
                find_tables(node.contents.nodes,parent)
            elif isinstance(node,mw.nodes.Template):
                for param in node.params:
                    find_tables(param.value.nodes,parent)
            elif isinstance(node,mw.nodes.Wikilink) and node.text is not None:
                find_tables(node.text.nodes,parent)

    def read_rows(children,table):
        for node in children:
            if isinstance(node,mw.nodes.Tag) and str(node.tag).lower()=='table':
                find_tables([node],table['index'])
            elif isinstance(node,mw.nodes.Tag) and str(node.tag).lower()=='tr' and node.contents is not None:
                cells=[]
                for cell in node.contents.nodes:
                    if isinstance(cell,mw.nodes.Tag) and str(cell.tag).lower() in ('th','td'):
                        cell_text=mw.parse(render_nodes(cell.contents.nodes,mw)).strip_code(
                            keep_template_params=False,collapse=True).strip()
                        cells.append({'header':str(cell.tag).lower()=='th','raw':str(cell),'text':cell_text})
                        find_tables(cell.contents.nodes,table['index'])
                    elif str(cell).strip():
                        cell_text=mw.parse(render_nodes([cell],mw)).strip_code(
                            keep_template_params=False,collapse=True).strip()
                        cells.append({'header':False,'raw':str(cell),'text':cell_text})
                if cells:
                    table['rows'].append({'raw':str(node),'cells':cells})
            elif isinstance(node,mw.nodes.Tag) and str(node.tag).lower() in ('th','td') and node.contents is not None:
                cell_text=mw.parse(render_nodes(node.contents.nodes,mw)).strip_code(
                    keep_template_params=False,collapse=True).strip()
                table['rows'].append({'raw':str(node),'cells':[
                    {'header':str(node.tag).lower()=='th','raw':str(node),'text':cell_text}]})
                find_tables(node.contents.nodes,table['index'])
            elif isinstance(node,mw.nodes.Tag) and node.contents is not None:
                read_rows(node.contents.nodes,table)
            elif isinstance(node,mw.nodes.Template):
                for param in node.params:
                    find_tables(param.value.nodes,table['index'])
            elif isinstance(node,mw.nodes.Wikilink) and node.text is not None:
                find_tables(node.text.nodes,table['index'])

    find_tables(nodes)
    return tables


def parse(row):
    import mwparserfromhell as mw
    pid,rev,title,raw=row
    if title.endswith('.json'):
        try:
            json.loads(raw)
            return pid,rev,title,[('JSON',0,raw,'',[],[],0,[])],'data'
        except ValueError:
            pass
    doc=mw.parse(raw)
    require(str(doc)==raw,'non-lossless parse '+str(pid))
    out=[]
    for block in doc.get_sections(flat=True,include_lead=True,include_headings=True):
        heads=block.filter_headings(recursive=False)
        header=str(heads[0].title).strip() if heads else ''
        depth=heads[0].level if heads else 0
        calls=[str(t.name).strip() for t in block.ifilter_templates()]
        links=[str(t.title).strip() for t in block.ifilter_wikilinks()]
        # Keep raw syntax intact separately. Read only explicit, simple labels in prose.
        raw_block=str(block)
        tables=sum(t.tag=="table" for t in block.ifilter_tags())
        table_data=extract_tables(block.nodes,mw)
        plain=mw.parse(render_nodes(block.nodes,mw)).strip_code(keep_template_params=False,collapse=True)
        if header and plain.strip().startswith(header):
            plain=plain.strip()[len(header):]
        plain='\n'.join(s.strip() for s in plain.splitlines() if s.strip() not in ('','〔模板〕'))
        out.append((header,depth,raw_block,plain,calls,links,tables,table_data))
    require(''.join(b[2] for b in out)==raw,'incomplete sections '+str(pid))
    return pid,rev,title,out,'article'


def build():
    tmp=STORE.with_suffix('.building')
    src=sqlite3.connect(INDEX.as_uri()+'?mode=ro',uri=True)
    version=src.execute('select revision from snapshot').fetchone()[0]
    require(version==data('archive.json')['revision'],'archive')
    db=sqlite3.connect(tmp)
    db.executescript("""
        drop table if exists source; drop table if exists section; drop table if exists lemma;
        drop table if exists html_table_row; drop table if exists html_table;
        create table source(revision text);
        create table section(id integer,rev integer,part integer,heading text,depth integer,raw text,
            plain text,calls text,links text,tables integer,signature text,kind text,primary key(id,part));
        create table html_table(id integer,rev integer,part integer,table_index integer,parent_table integer,raw text,
            primary key(id,part,table_index));
        create table html_table_row(id integer,rev integer,part integer,table_index integer,row_index integer,
            row_raw text,cells text,primary key(id,part,table_index,row_index));
        create table lemma(en text primary key,zh text);""")
    db.execute('insert into source values(?)',(version,))
    terms=sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True)
    db.executemany('insert into lemma values(?,?)',names(terms).items())
    terms.close()
    rows=src.execute('select p.id,p.rev,p.title,b.wikitext from pages p join body b on p.id=b.rowid order by p.id')
    count=0
    with ProcessPoolExecutor(max_workers=4) as pool:
        while batch:=rows.fetchmany(160):
            for pid,rev,title,blocks,kind in pool.map(parse,batch,chunksize=3):
                for i,(h,depth,raw,plain,calls,links,tables,table_data) in enumerate(blocks):
                    db.execute('insert into section values(?,?,?,?,?,?,?,?,?,?,?,?)',(pid,rev,i,h,depth,raw,plain,
                        json.dumps(calls,ensure_ascii=False),json.dumps(links,ensure_ascii=False),tables,digest(raw),kind))
                    for table in table_data:
                        db.execute('insert into html_table values(?,?,?,?,?,?)',(
                            pid,rev,i,table['index'],table['parent'],table['raw']))
                        for row_index,table_row in enumerate(table['rows']):
                            db.execute('insert into html_table_row values(?,?,?,?,?,?,?)',(
                                pid,rev,i,table['index'],row_index,table_row['raw'],
                                json.dumps(table_row['cells'],ensure_ascii=False)))
                count+=1
            db.commit()
            if count%1600==0:
                print('parsed',count,flush=True)
    stats=db.execute("""select count(distinct id),count(*),sum(length(raw)),sum(length(plain)),
      sum(json_array_length(calls)),sum(json_array_length(links)),sum(tables) from section""").fetchone()
    require(stats[0]==count and (count,stats[2])==src.execute('select count(*),sum(length(wikitext)) from body').fetchone(),
        'coverage')
    require(db.execute('pragma integrity_check').fetchone()==('ok',),'integrity')
    table_stats=db.execute('select count(*) from html_table').fetchone()[0],db.execute(
        'select count(*) from html_table_row').fetchone()[0]
    db.close()
    src.close()
    tmp.replace(STORE)
    print('pages, sections, characters, plain characters, template calls, links, tables, table records, table rows',stats,table_stats)


if __name__=='__main__':
    build()
