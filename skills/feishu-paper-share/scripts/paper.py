"""PDF coordinates, sharp crops and read-back checks for one Feishu paper."""
import argparse
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET


def pdf(args):
    import pymupdf as fitz
    with fitz.open(args.source) as doc:
        if args.action == 'inspect':
            by_page = {}
            if args.coverage:
                for name, page_num, *box in json.loads(Path(args.coverage).read_text(encoding='utf-8')):
                    by_page.setdefault(page_num, []).append((name, fitz.Rect(box)))
            for i in args.pages or range(1, len(doc) + 1):
                if i < 1 or i > len(doc):
                    raise ValueError(f'page {i} out of range')
                page = doc[i-1]
                print(f'# {i}  {page.rect.width:g} × {page.rect.height:g} pt')
                for block in page.get_text('dict', flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)['blocks']:
                    for line in block.get('lines', []):
                        rect = fitz.Rect(line['bbox']) * page.rotation_matrix
                        txt = ''.join(s['text'] for s in line['spans'])
                        if args.coverage:
                            center = (rect.tl + rect.br) * 0.5
                            names = [nm for nm, area in by_page.get(i, []) if area.contains(center)]
                            if len(names) == 1:
                                continue
                            print('overlap '+','.join(names) if names else 'missing', end=' ')
                        print(' '.join(f'{n:.1f}' for n in rect), txt)
            return
        if not 1 <= args.zoom <= 6:
            raise ValueError('use zoom 1–6')
        plan = json.loads(Path(args.plan).read_text(encoding='utf-8'))
        if not isinstance(plan, list) or not plan:
            raise ValueError('expected a list of crop rows')
        tasks, seen = [], set()
        for name, i, x0, y0, x1, y1 in plan:
            if not re.fullmatch(r'[a-zA-Z0-9_-]+\.png', name) or name.casefold() in seen or Path(name).exists() or Path(name).is_symlink():
                raise ValueError(f'unsafe or duplicate file {name}')
            seen.add(name.casefold())
            if not isinstance(i, int) or not 1 <= i <= len(doc):
                raise ValueError(f'{name}: invalid page')
            box = fitz.Rect(x0, y0, x1, y1)
            if not all(map(math.isfinite, (x0,y0,x1,y1))) or box.is_empty or not doc[i-1].rect.contains(box):
                raise ValueError(f'{name}: invalid box {box}')
            if box.width * box.height * args.zoom**2 > 40000000:
                raise ValueError(f'{name}: split large area or lower zoom')
            tasks.append((name, i, box))
        for name, i, box in tasks:
            pic = doc[i-1].get_pixmap(matrix=fitz.Matrix(args.zoom, args.zoom), clip=box, annots=False, alpha=False)
            with open(name, 'xb') as f:
                f.write(pic.tobytes('png'))
            print(name, pic.width, pic.height)


def readback(args):
    def parse(s):
        return ET.fromstring('<root>'+s+'</root>')
    def txt(node):
        return ''.join(''.join(node.itertext()).split())
    def check(root, online):
        problems = []
        if len(root.findall('title')) != 1 or not txt(root.find('title')):
            problems.append('missing or duplicate title')
        if (len(root) < 2 or root[0].tag != 'title' or root[1].tag != 'callout'
                or len(root[1]) != 1 or root[1][0].tag != 'p' or not txt(root[1])):
            problems.append('put the one-sentence summary in a callout directly after title')
        if not root.findall('grid'):
            problems.append('no comparison grids')
        for i, el in enumerate(root):
            if el.tag == 'grid':
                cols = el.findall('column')
                if len(cols) != 2 or not cols[0].findall('img') or not re.sub(
                        r'^(?:原文翻译|中文翻译|中文译文|译文|白话释读|白话解读|原文释读|释读)[：:｜]*', '', txt(cols[1])):
                    problems.append(f'block {i}: check left crop / right translation')
                tail = []
                for j in range(i+1, len(root)):
                    other = root[j]
                    if other.tag in ('grid','h1','h2'):
                        break
                    if other.tag not in ('h3','img'):
                        tail.append(txt(other))
                if len(''.join(tail)) < 25:
                    problems.append(f'block {i}: no substantial review below')
            if el.tag == 'p' and el.find('latex') is not None and not (el.text or '').strip() and all(k.tag=='latex' and not (k.tail or '').strip() for k in el) and el.get('align') != 'center':
                problems.append(f'block {i}: center display math')
        for im in root.iter('img'):
            path = im.get('path','')
            if online:
                if not im.get('src'):
                    problems.append('missing uploaded image '+im.get('name',''))
            elif not (path.startswith('@./') and Path(path[1:]).is_file()
                      and Path(path[1:]).stat().st_size > 0):
                problems.append('missing local image '+path)
        for e in root.iter():
            if e.tag in ('pre','code','codeblock') or (e.tag=='latex' and not txt(e)):
                problems.append('code or empty equation')
        if any(k in txt(root) for k in ('**','$$','~~~',chr(96)*3,'&#x20;')):
            problems.append('check raw Markdown or HTML entities')
        print('remote' if online else 'local', {k:len(list(root.iter(k))) for k in ('callout','h1','h2','h3','grid','img','latex','table','a')})
        return problems
    doc = parse(Path(args.xml).read_text(encoding='utf-8'))
    errors = check(doc, False)
    if args.remote:
        result = json.loads(Path(args.remote).read_text(encoding='utf-8'))
        remote = parse(result['data']['document']['content'])
        errors.extend(check(remote, True))
        for tag in ('title','callout','h1','h2','h3','grid','latex','table','a','img'):
            def key(el):
                return (txt(el), el.get('href',''))
            if list(map(key,doc.iter(tag))) != list(map(key,remote.iter(tag))):
                errors.append('check content/order/count: '+tag)
        expected = [Path(im.get('path', '')).name for im in doc.iter('img')]
        actual = [im.get('name', '') for im in remote.iter('img')]
        if sorted(expected) == sorted(actual) and expected != actual:
            errors.append('uploaded images out of order')
        if txt(doc) != txt(remote):
            first = next((i for i,(a,b) in enumerate(zip(doc, remote), 1)
                          if txt(a) != txt(b)), min(len(doc), len(remote))+1)
            errors.append(f'check text starting at block {first} (including title)')
    if errors:
        raise SystemExit('\n'.join(errors))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='action',required=True)
    inp = sub.add_parser('inspect', help='display PDF line boxes in points')
    inp.add_argument('source')
    inp.add_argument('pages', nargs='*', type=int)
    inp.add_argument('--coverage', metavar='PLAN', help='only list line centers outside or repeated in crop rectangles')
    crop = sub.add_parser('crop', help='render a JSON list of [name.png,page,x0,y0,x1,y1] in current directory')
    crop.add_argument('source')
    crop.add_argument('plan')
    crop.add_argument('--zoom', type=float, default=3.5)
    ck = sub.add_parser('check', help='check local XML and optionally a docs +fetch response')
    ck.add_argument('xml')
    ck.add_argument('remote', nargs='?')
    args = cli.parse_args()
    (readback if args.action=='check' else pdf)(args)
