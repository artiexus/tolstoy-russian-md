#!/usr/bin/env python3
"""Build the Tolstoy Russian Markdown corpus from a Tolstoy Digital TEI ZIP."""
from __future__ import annotations
import argparse, importlib.util, json, os, re, sys, zipfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('tei_to_md', HERE/'tei_to_md.py')
conv=importlib.util.module_from_spec(spec); sys.modules['tei_to_md']=conv; spec.loader.exec_module(conv)

PRIMARY={'works','letters','diaries','notes','azbuka','krug_chtenija'}
ALL=PRIMARY|{'comments'}

def parse_front(md:str):
    meta={}
    if not md.startswith('---\n'): return meta
    end=md.find('\n---\n',4)
    if end<0:return meta
    for line in md[4:end].splitlines():
        if ': ' not in line:continue
        k,v=line.split(': ',1)
        if v.startswith('"'):
            try: v=json.loads(v)
            except Exception: pass
        meta[k]=v
    return meta

def detect_prefix(names):
    hits=[n for n in names if '/texts/works/' in n and n.endswith('.xml')]
    if not hits: raise SystemExit('Could not find texts/works/*.xml in ZIP')
    return hits[0].split('/texts/',1)[0]

def output_rel(category, basename):
    mdname=Path(basename).with_suffix('.md').name
    if category=='comments': return Path('editorial/comments')/mdname
    return Path('corpus')/category/mdname

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('zipfile',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--choice-mode',choices=['reg','orig','both'],default='reg')
    ap.add_argument('--category',action='append',choices=sorted(ALL),help='Repeat to build selected categories only')
    args=ap.parse_args()
    cats=set(args.category or ALL)
    args.output.mkdir(parents=True,exist_ok=True)
    records=[]
    with zipfile.ZipFile(args.zipfile) as z:
        prefix=detect_prefix(z.namelist())
        names=sorted(n for n in z.namelist() if n.startswith(prefix+'/texts/') and n.endswith('.xml'))
        names=[n for n in names if n.split('/')[2] in cats]
        for i,n in enumerate(names,1):
            category=n.split('/')[2]; base=Path(n).name
            source_path=f'texts/{category}/{base}'
            md=conv.convert_bytes(z.read(n),base,source_path,category,args.choice_mode)
            rel=output_rel(category,base); dest=args.output/rel
            dest.parent.mkdir(parents=True,exist_ok=True); dest.write_text(md,encoding='utf-8')
            meta=parse_front(md)
            records.append({
                'output_path':rel.as_posix(), 'source_path':source_path,
                'category':category, 'title':meta.get('title',''),
                'subtitle':meta.get('subtitle',''), 'language':meta.get('language',''),
                'volume':meta.get('volume',''), 'source_pages':meta.get('source_pages',''),
                'creation':meta.get('creation',''), 'sender':meta.get('sender',''),
                'correspondence_date':meta.get('correspondence_date',''),
                'recipient':meta.get('recipient','')
            })
            if i%1000==0: print(i,'/',len(names),flush=True)
    manifest=args.output/'manifest.jsonl'
    manifest.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records),encoding='utf-8')
    print(f'Wrote {len(records)} Markdown files and {manifest}')
if __name__=='__main__': main()
