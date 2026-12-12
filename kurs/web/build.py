"""kurs/*.md файлдарынан курс веб-бетін жинайды: python3 kurs/web/build.py -> kurs/web/index.html"""
import html, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
KURS = os.path.dirname(HERE)
esc = lambda s: html.escape(s, quote=True)

def inline(s):
    out, parts = [], re.split(r'(`[^`]+`)', s)
    for p in parts:
        if p.startswith('`') and p.endswith('`') and len(p) > 1:
            out.append('<code>' + esc(p[1:-1]) + '</code>'); continue
        p = esc(p)
        p = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', lambda m: m.group(1) if not m.group(2).startswith('http')
                   else f'<a href="{m.group(2)}">{m.group(1)}</a>', p)
        p = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', p)
        out.append(p)
    return ''.join(out)

def md(text, sec):
    lines, out, i, n = text.split('\n'), [], 0, 0
    while i < len(lines):
        l = lines[i]
        if l.startswith('# ') or l.startswith('!['):
            i += 1; continue
        if l.startswith('```'):
            j = i + 1
            while not lines[j].startswith('```'): j += 1
            n += 1
            out.append(f'<div class="code"><button class="copy" type="button" id="cp-{sec}-{n}">Көшіру</button>'
                       f'<pre><code>{esc(chr(10).join(lines[i + 1:j]))}</code></pre></div>')
            i = j + 1; continue
        m = re.match(r'(#{2,3}) (.*)', l)
        if m:
            tag = 'h2' if len(m.group(1)) == 2 else 'h3'
            out.append(f'<{tag}>{inline(m.group(2))}</{tag}>'); i += 1; continue
        if l.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')]); i += 1
            head, body = rows[0], [r for r in rows[1:] if not re.match(r'^-+$', r[0].replace(':', '') or '-')]
            cls = 'stack' if len(head) > 4 else ''
            out.append(f'<div class="scroll"><table class="{cls}"><thead><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in head) +
                       '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>' for r in body) +
                       '</tbody></table></div>')
            continue
        if re.match(r'\s*(- |\d+\. )', l):
            ordered = bool(re.match(r'\d+\. ', l)); items = []
            while i < len(lines) and re.match(r'\s*(- |\d+\. )', lines[i]):
                t = re.sub(r'^\s*(- |\d+\. )', '', lines[i]); sub = lines[i].startswith('  ')
                chk = t.startswith('[ ] ')
                if chk: t = t[4:]
                items.append(f'<li class="{"sub" if sub else ""}{" chk" if chk else ""}">{inline(t)}</li>'); i += 1
            tag = 'ol' if ordered else 'ul'
            out.append(f'<{tag}>' + ''.join(items) + f'</{tag}>'); continue
        if l.startswith('>'):
            q = []
            while i < len(lines) and lines[i].startswith('>'):
                q.append(inline(lines[i].lstrip('> '))); i += 1
            out.append('<blockquote>' + '<br>'.join(q) + '</blockquote>'); continue
        if l.strip() == '---' or not l.strip():
            i += 1; continue
        p = []
        while i < len(lines) and lines[i].strip() and not re.match(r'(#|```|\||>|\s*- |\d+\. |---)', lines[i]):
            p.append(inline(lines[i])); i += 1
        out.append('<p>' + ' '.join(p) + '</p>')
    return '\n'.join(out)

secs = [('shablon', '01-shablondar.md'), ('subtitr', '02-subtitr-stilderi.md'), ('prompt', '03-ii-promptar.md')]
body = {k: md(open(os.path.join(KURS, f), encoding='utf-8').read(), k) for k, f in secs}
tpl = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()
for k, v in body.items(): tpl = tpl.replace('{{' + k + '}}', v)
open(os.path.join(HERE, 'index.html'), 'w', encoding='utf-8').write(tpl)
print(os.path.join(HERE, 'index.html'))
