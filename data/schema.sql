PRAGMA foreign_keys = ON;
CREATE TABLE wiki_index (title TEXT PRIMARY KEY, url TEXT NOT NULL, revisions TEXT NOT NULL, sections TEXT NOT NULL);
CREATE TABLE sources (id TEXT PRIMARY KEY, uri TEXT NOT NULL, revision TEXT, license_review TEXT NOT NULL);
CREATE TABLE terms (id TEXT PRIMARY KEY, en TEXT NOT NULL, zh TEXT NOT NULL, category TEXT NOT NULL,
 provenance TEXT NOT NULL, comparison TEXT NOT NULL, alternate TEXT);
CREATE INDEX by_en ON terms(en);
CREATE INDEX by_zh ON terms(zh);
CREATE TABLE review (id TEXT, reason TEXT, evidence TEXT);
CREATE TABLE recipes (id TEXT PRIMARY KEY, product TEXT NOT NULL, ingredients TEXT NOT NULL);
CREATE INDEX by_product ON recipes(product);
CREATE TABLE rewards (block INTEGER NOT NULL, pos INTEGER NOT NULL, section TEXT NOT NULL,
 origin TEXT NOT NULL, stage TEXT NOT NULL, gate TEXT, reward TEXT NOT NULL,
 percent TEXT NOT NULL, PRIMARY KEY(block,pos));
CREATE INDEX by_what ON rewards(reward);
CREATE INDEX by_where ON rewards(section,origin,stage);
CREATE TABLE articles (id TEXT PRIMARY KEY, kind TEXT NOT NULL, zh TEXT NOT NULL, en TEXT NOT NULL,
 summary TEXT NOT NULL, body TEXT NOT NULL, reviewed TEXT NOT NULL);
CREATE TABLE aliases (label TEXT NOT NULL, article TEXT REFERENCES articles, PRIMARY KEY(label,article));
CREATE TABLE citations (article TEXT REFERENCES articles, field TEXT NOT NULL,
 source TEXT REFERENCES sources, PRIMARY KEY(article,field,source));
CREATE INDEX reverse_citations ON citations(source);
CREATE TABLE facts (id TEXT PRIMARY KEY, section TEXT, origin TEXT, stage TEXT,
 reward TEXT, quantity INTEGER CHECK(quantity>0), percent TEXT, source TEXT REFERENCES sources,
 UNIQUE(section,origin,stage,reward));
CREATE TABLE fact_rows (fact TEXT REFERENCES facts, block INTEGER, pos INTEGER,
 PRIMARY KEY(fact,block,pos), FOREIGN KEY(block,pos) REFERENCES rewards);
CREATE TABLE fields (article TEXT REFERENCES articles, id TEXT, title TEXT, pattern TEXT,
 rendered TEXT, PRIMARY KEY(article,id), UNIQUE(article,title));
CREATE TABLE field_sources (article TEXT, field TEXT, source TEXT REFERENCES sources,
 PRIMARY KEY(article,field,source), FOREIGN KEY(article,field) REFERENCES fields);
CREATE TABLE field_facts (article TEXT, field TEXT, fact TEXT REFERENCES facts, ordinal INTEGER,
 PRIMARY KEY(article,field,ordinal), FOREIGN KEY(article,field) REFERENCES fields);
CREATE INDEX affected_by_fact ON field_facts(fact);
CREATE INDEX affected_by_source ON field_sources(source);
CREATE TABLE edges (article TEXT REFERENCES articles, related TEXT REFERENCES articles,
 PRIMARY KEY(article,related), CHECK(article <> related));
CREATE TABLE identities (article TEXT REFERENCES articles, game_id TEXT NOT NULL,
 PRIMARY KEY(article,game_id));
CREATE TABLE revisions (site TEXT, page_id INTEGER, rev INTEGER, title TEXT NOT NULL, fingerprint TEXT,
 status TEXT NOT NULL, proof TEXT NOT NULL, PRIMARY KEY(site,page_id,rev));
CREATE TABLE dependencies (site TEXT, page_id INTEGER, rev INTEGER, dependency INTEGER,
 PRIMARY KEY(site,page_id,rev,dependency), FOREIGN KEY(site,page_id,rev) REFERENCES revisions);
CREATE TABLE translations (segment TEXT, language TEXT, source_hash TEXT, original TEXT, draft TEXT,
 review_state TEXT NOT NULL CHECK(review_state IN ('candidate','blocked','reviewed')),
 PRIMARY KEY(segment,language,source_hash));
