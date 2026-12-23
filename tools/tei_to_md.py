#!/usr/bin/env python3
from __future__ import annotations
import argparse, html, re, xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

TEI_NS='http://www.tei-c.org/ns/1.0'; NS={'tei':TEI_NS}; XML_ID='{http://www.w3.org/XML/1998/namespace}id'

def local(tag): return tag.rsplit('}',1)[-1] if '}' in tag else tag

def ws(s):
    if not s: return ''
    return re.sub(r'\s+',' ',s.replace('\u00a0',' '))

def src_text(s):
    """Escape literal source characters that Markdown/HTML could reinterpret."""
    if not s: return ''
    s=html.escape(s, quote=False)
    # Literal asterisks and long underscore runs are common editorial/manuscript
    # symbols in the 90-volume text. Escape Markdown-active source characters
    # while preserving their rendered appearance.
    return (s.replace('\\','\\\\').replace('*',r'\*').replace('`',r'\`')
             .replace('_',r'\_').replace('#',r'\#'))

def date_value(e):
    if e is None: return ''
    if e.get('when'): return e.get('when','')
    start=e.get('from') or e.get('notBefore') or ''
    end=e.get('to') or e.get('notAfter') or ''
    if start or end: return f'{start}/{end}'
    return text_of(e)

def yamlq(s): return '"'+str(s).replace('\\','\\\\').replace('"','\\"').replace('\n',' ')+'"'

def text_of(e):
    if e is None: return ''
    return ws(''.join(e.itertext())).strip()

@dataclass
class Ctx:
    volume:str=''; mode:str='reg'; notes:list=field(default_factory=list); note_no:int=0; category:str=''
    def addnote(self,s):
        self.note_no+=1; self.notes.append((str(self.note_no),s)); return str(self.note_no)

def choice_text(e,ctx):
    kids={local(c.tag):c for c in e}
    # Render the selected branch recursively: <corr> can itself contain
    # an orthographic <choice><reg>/<orig>, which a plain itertext() would
    # incorrectly concatenate.
    def branch(tag):
        x=kids.get(tag)
        return inline(x,ctx).strip() if x is not None else ''
    # Orthography choices and editorial correction choices are distinct.
    if 'corr' in kids or 'sic' in kids:
        corr=branch('corr'); sic=branch('sic')
        chosen=corr or sic
        if ctx.mode=='both' and corr and sic and corr!=sic:
            return f'{chosen}<!-- sic: {sic} -->'
        return chosen
    reg=branch('reg'); orig=branch('orig')
    if ctx.mode=='orig': return orig or reg
    chosen=reg or orig
    if ctx.mode=='both' and reg and orig and reg!=orig: return f'{chosen}<!-- orig: {orig} -->'
    return chosen

def inline(e,ctx,in_note=False):
    out=[]
    if e.text: out.append(src_text(e.text))
    for c in e:
        t=local(c.tag)
        if t=='pb':
            n=c.get('n','?'); label=f'vol. {ctx.volume}, p. {n}' if ctx.volume else f'p. {n}'
            out.append(f'<!-- {label} -->')
        elif t in ('lb','br'): out.append('<br>')
        elif t=='choice': out.append(choice_text(c,ctx))
        elif t=='hi':
            x=inline(c,ctx,in_note).strip()
            rend=' '.join((c.get('rend') or '', c.get('style') or '', c.get('class') or '')).lower()
            if 'sup' in rend: out.append(f'<sup>{x}</sup>')
            elif 'sub' in rend: out.append(f'<sub>{x}</sub>')
            elif 'italic' in rend or re.search(r'(^|\s)(em|it)(\s|$)',rend): out.append(f'*{x}*')
            elif 'bold' in rend or 'strong' in rend: out.append(f'**{x}**')
            elif 'underline' in rend: out.append(f'<u>{x}</u>')
            else: out.append(x)
        elif t=='strong': out.append(f'**{inline(c,ctx,in_note).strip()}**')
        elif t=='em': out.append(f'*{inline(c,ctx,in_note).strip()}*')
        elif t=='sup': out.append(f'<sup>{inline(c,ctx,in_note).strip()}</sup>')
        elif t=='sub': out.append(f'<sub>{inline(c,ctx,in_note).strip()}</sub>')
        elif t=='note':
            # Notes inside noteGrp are rendered as blocks elsewhere.
            s=inline(c,ctx,in_note=True).strip()
            s=re.sub(r'^\s*\[(.*)\]\s*$',r'\1',s,flags=re.S).strip()
            k=ctx.addnote(s); out.append(f'[^{k}]')
        elif t in ('ref','a'):
            target=c.get('target') or c.get('href') or ''
            typ=c.get('type','')
            x=inline(c,ctx,in_note).strip()
            if target.startswith('#note') or target.startswith('#backn') or (typ=='note' and target.startswith('#n')):
                pass
            else: out.append(x)
        elif t=='del':
            x=inline(c,ctx,in_note).strip()
            if x: out.append(f'~~{x}~~')
        elif t=='add':
            x=inline(c,ctx,in_note).strip()
            if x: out.append(f'<ins>{x}</ins>')
        elif t=='unclear':
            x=inline(c,ctx,in_note).strip(); out.append(f'[unclear: {x}]' if x else '[unclear]')
        elif t=='gap':
            reason=c.get('reason','gap'); qty=c.get('quantity'); unit=c.get('unit')
            extra=' '.join(x for x in (qty,unit) if x)
            out.append(f'[{reason}{": "+extra if extra else ""}]')
        elif t in ('graphic','img'):
            src=c.get('url') or c.get('src') or ''; alt=c.get('alt') or ''
            label=alt.strip() or src.strip()
            if label: out.append(f'<!-- figure: {label} -->')
        elif t=='metamark':
            fn=c.get('function','')
            if fn=='line': out.append(' — ')
            else:
                x=inline(c,ctx,in_note).strip()
                if x: out.append(x)
        else:
            out.append(inline(c,ctx,in_note))
        if c.tail: out.append(src_text(c.tail))
    s=ws(''.join(out))
    s=re.sub(r'\s+([,.;:!?])', r'\1', s)
    s=re.sub(r'([\(\[«])\s+', r'\1', s)
    s=re.sub(r'\s+([\)\]»])', r'\1', s)
    return s

def heading(e,ctx,explicit=None):
    x=inline(e,ctx).strip().replace('<br>',' '); x=' '.join(x.split())
    if not x:return ''
    if explicit is not None: level=explicit
    else:
        m=re.search(r'(\d+)',e.get('n','')); level=min(6,max(1,int(m.group(1)))) if m else 2
    return '#'*level+' '+x

def table_md(e,ctx):
    rows=[]
    for r in list(e):
        if local(r.tag) not in ('row','tr'): continue
        cells=[]
        for c in list(r):
            if local(c.tag) not in ('cell','td'): continue
            x=inline(c,ctx).strip().replace('|','\\|')
            x=re.sub(r'\s*\n\s*','<br>',x)
            cells.append(x)
        if cells: rows.append(cells)
    if not rows:return ''
    w=max(map(len,rows)); rows=[r+['']*(w-len(r)) for r in rows]
    lines=['| '+' | '.join(['']*w)+' |','| '+' | '.join(['---']*w)+' |']
    lines += ['| '+' | '.join(r)+' |' for r in rows]
    return '\n'.join(lines)

def quote_block(e,ctx):
    # Flatten nested TEI <epigraph>/<cit>/<quote> wrappers to a single
    # Markdown blockquote level. Paragraph elements remain in source order.
    parts=[]
    for d in e.iter():
        if d is e: continue
        t=local(d.tag)
        if t in ('p','head'):
            x=inline(d,ctx).strip()
            if x: parts.append(x)
    if not parts:
        x=inline(e,ctx).strip(); parts=[x] if x else []
    return '\n\n'.join('> '+p.replace('\n','\n> ') for p in parts)

def notegrp_md(e,ctx):
    blocks=[]; numbered=[]
    for c in e:
        t=local(c.tag)
        if t=='note':
            ps=[inline(p,ctx,in_note=True).strip() for p in c.iter() if local(p.tag)=='p']
            ps=[p for p in ps if p]
            x='\n\n'.join(ps) if ps else inline(c,ctx,in_note=True).strip()
            if x: numbered.append(x)
        elif t in ('div','div1'):
            ps=[p for p in c.iter() if local(p.tag)=='p']
            vals=[inline(p,ctx,in_note=True).strip() for p in ps]
            vals=[v for v in vals if v]
            if vals:
                is_poem='poem' in (c.get('rend','')+' '+c.get('class','')).lower() or any('v' in (p.get('rend') or '').split() for p in ps)
                blocks.append(('  \n' if is_poem else '\n\n').join(vals))
        elif t not in ('lb','br'):
            x=inline(c,ctx,in_note=True).strip()
            if x: blocks.append(x)
    if not blocks and not numbered:return ''
    out=['### Editorial notes']
    out.extend(blocks)
    out.extend(f'{i}. {n}' for i,n in enumerate(numbered,1))
    return '\n\n'.join(out)

def render_body(body,ctx):
    blocks=[]
    def add(x):
        x=x.strip()
        if x:blocks.append(x)
    def visit(e):
        t=local(e.tag)
        if t=='p': add(inline(e,ctx)); return
        if t=='head': add(heading(e,ctx)); return
        if re.fullmatch(r'h[1-6]',t): add(heading(e,ctx,int(t[1]))); return
        if t=='table': add(table_md(e,ctx)); return
        if t=='lg':
            candidates=[]
            for c in e.iter():
                ct=local(c.tag)
                if ct=='l' or (ct=='p' and 'v' in (c.get('rend') or '').split()):
                    candidates.append(c)
            lines=[inline(c,ctx).strip() for c in candidates]; lines=[x for x in lines if x]
            add('  \n'.join(lines)); return
        if t in ('epigraph','cit','quote'):
            # Only the outermost quote-like container renders the block.
            add(quote_block(e,ctx)); return
        if t=='bibl':
            x=inline(e,ctx).strip(); add('> — '+x if x else ''); return
        if t=='noteGrp': add(notegrp_md(e,ctx)); return
        if t=='note':
            note_text=inline(e,ctx,in_note=True).strip()
            note_text=re.sub(r'^\s*\[(.*)\]\s*$',r'\1',note_text,flags=re.S).strip()
            if note_text:
                k=ctx.addnote(note_text); add(f'[^{k}]')
            return
        if t in ('ref','a'):
            target=e.get('target') or e.get('href') or ''; typ=e.get('type','')
            if target.startswith('#note') or target.startswith('#backn') or (typ=='note' and target.startswith('#n')):
                return
            add(inline(e,ctx)); return
        if t in ('lb','br'): return
        if t in ('opener','dateline','closer','signed'):
            # These are structural TEI elements, not instructions to italicize.
            # Preserve their source text without inventing presentation styling.
            x=inline(e,ctx).strip()
            if x: add(x)
            return
        if t=='figure':
            labels=[]
            for c in e.iter():
                if local(c.tag) in ('graphic','img'):
                    s=c.get('url') or c.get('src') or c.get('alt') or ''
                    if s: labels.append(s)
            txt=' '.join(x.strip() for x in e.itertext() if x.strip())
            if txt: add(f'[Figure: {txt}]')
            elif labels: add('<!-- figure: '+', '.join(labels)+' -->')
            return
        if t=='del':
            x=inline(e,ctx).strip()
            if x: add(f'~~{x}~~')
            return
        if t=='pb':
            n=e.get('n','?'); add(f'<!-- vol. {ctx.volume}, p. {n} -->' if ctx.volume else f'<!-- p. {n} -->'); return
        if t in ('div','div1','body'):
            if e.text and e.text.strip(): add(src_text(e.text))
            for c in e:
                visit(c)
                if c.tail and c.tail.strip(): add(src_text(c.tail))
            return
        # Standalone inline-ish element carrying direct text: preserve it as a block.
        x=inline(e,ctx).strip()
        if x: add(x)
    if body.text and body.text.strip(): add(src_text(body.text))
    for c in body:
        visit(c)
        if c.tail and c.tail.strip(): add(src_text(c.tail))
    return '\n\n'.join(blocks)

def metadata(root,source_name='',source_path='',category=''):
    def first(path): return text_of(root.find(path,NS))
    def attr(path,key):
        e=root.find(path,NS); return e.get(key,'') if e is not None else ''
    langs=[e.get('ident','') for e in root.findall('.//tei:langUsage/tei:language',NS) if e.get('ident')]
    creation_el=root.find('.//tei:profileDesc/tei:creation/tei:date',NS)
    volume=first('.//tei:sourceDesc//tei:biblScope[@unit="volume"]')
    if not volume:
        vm=re.match(r'^v(\d+)(?:_|$)',source_name)
        if vm: volume=vm.group(1)
    m={
      'author':first('.//tei:titleStmt/tei:author'),
      'title':first('.//tei:titleStmt/tei:title[@type="main"]'),
      'subtitle':first('.//tei:titleStmt/tei:title[@type="sub"]'),
      'category':category,
      'language':', '.join(langs) or 'ru',
      'creation':date_value(creation_el),
      'volume':volume,
      'source_pages':first('.//tei:sourceDesc//tei:biblScope[@unit="page"]'),
      'source_edition':first('.//tei:titleStmt/tei:title[@type="bibl"]'),
      'source_file':source_name,
      'source_path':source_path,
      'source_repository':'tolstoydigital/TEI',
      'license':'CC BY-SA',
    }
    # Correspondence metadata where available. Preserve every named recipient.
    send=root.find('.//tei:correspDesc/tei:correspAction[@type="sending"]',NS)
    recv=root.find('.//tei:correspDesc/tei:correspAction[@type="receiving"]',NS)
    if send is not None:
        senders=[text_of(x) for x in send.findall('tei:persName',NS)]; senders=[x for x in senders if x]
        places=[text_of(x) for x in send.findall('tei:placeName',NS)]; places=[x for x in places if x]
        m['sender']='; '.join(senders); m['sent_from']='; '.join(places)
        m['correspondence_date']=date_value(send.find('tei:date',NS))
    if recv is not None:
        recipients=[text_of(x) for x in recv.findall('tei:persName',NS)]; recipients=[x for x in recipients if x]
        m['recipient']='; '.join(recipients)
    return m

def front(m,mode):
    keys=['author','title','subtitle','category','language','creation','sender','recipient','sent_from','correspondence_date','volume','source_pages','source_edition','source_file','source_path','source_repository','license']
    lines=['---']
    for k in keys:
        if m.get(k):lines.append(f'{k}: {yamlq(m[k])}')
    lines.append(f'orthography_mode: {yamlq(mode)}'); lines.append('---')
    return '\n'.join(lines)

def convert_bytes(data,source_name='',source_path='',category='',mode='reg'):
    root=ET.fromstring(data); m=metadata(root,source_name,source_path,category); ctx=Ctx(m.get('volume',''),mode,[],0,category)
    body=root.find('.//tei:text/tei:body',NS)
    if body is None: raise ValueError('No TEI body')
    pieces=[front(m,mode),'',render_body(body,ctx)]
    if ctx.notes:
        pieces+=['','## Notes','']+[f'[^{k}]: {v}' for k,v in ctx.notes]
    out='\n'.join(pieces).strip()+'\n'; out=re.sub(r'\n{4,}','\n\n\n',out)
    return out

def convert_file(path,mode='reg'):
    p=Path(path); return convert_bytes(p.read_bytes(),p.name,str(p),p.parent.name,mode)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('source',type=Path); ap.add_argument('-o','--output',type=Path); ap.add_argument('--choice-mode',choices=['reg','orig','both'],default='reg')
    a=ap.parse_args(); out=a.output or a.source.with_suffix('.md'); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(convert_file(a.source,a.choice_mode),encoding='utf-8'); print(out)
if __name__=='__main__':main()
