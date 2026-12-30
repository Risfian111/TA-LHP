"""Ubah Markdown sederhana (judul, paragraf, daftar, tabel, gambar) menjadi .docx tanpa pustaka tambahan.
Pakai: python md2docx.py masukan.md keluaran.docx"""
import os, re, sys, zipfile
from xml.sax.saxutils import escape
import cv2

NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"'
media, rels = [], []


def runs(t, bold=False):
    out = ""
    for p in re.split(r"(\*\*.+?\*\*|\*.+?\*|`.+?`|\[.+?\]\(.+?\))", t):
        if not p: continue
        pr = "<w:b/>" if bold else ""
        if p.startswith("**"): p, pr = p[2:-2], "<w:b/>"
        elif p[0] == "*" and p[-1] == "*" and len(p) > 2: p, pr = p[1:-1], pr + "<w:i/>"
        elif p[0] == "`": p, pr = p[1:-1], pr + '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/><w:sz w:val="20"/>'
        elif re.match(r"\[.+\]\(http", p): m = re.match(r"\[(.+?)\]\((.+?)\)", p); p = m[1] if m[1] in m[2] else "%s (%s)" % (m[1], m[2])
        elif re.match(r"\[.+\]\(", p): p = re.match(r"\[(.+?)\]", p)[1]
        out += '<w:r><w:rPr>%s</w:rPr><w:t xml:space="preserve">%s</w:t></w:r>' % (pr, escape(p))
    return out


def par(t, style=None, extra="", bold=False): return "<w:p><w:pPr>%s%s</w:pPr>%s</w:p>" % ('<w:pStyle w:val="%s"/>' % style if style else "", extra, runs(t, bold))


def image(path, alt):
    h, w = cv2.imread(path).shape[:2]; cx = 5.6 * 914400; cy = cx * h / w; top = 7.2 * 914400
    if cy > top: cx, cy = cx * top / cy, top
    n = len(media) + 1; media.append(path); rels.append('<Relationship Id="img%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/i%d.png"/>' % (n, n))
    return ('<w:p><w:pPr><w:keepNext/><w:jc w:val="center"/></w:pPr><w:r><w:drawing><wp:inline><wp:extent cx="%d" cy="%d"/><wp:docPr id="%d" name="Gambar %d" descr="%s"/><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="%d" name="i%d"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="img%d"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="%d" cy="%d"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>'
            % (cx, cy, n, n, escape(alt, {'"': "&quot;"}), n, n, n, cx, cy)) + par(alt, "Keterangan")


def table(rows):
    n = len(rows[0]); L = [max(min(max(len(r[c]) for r in rows), 45), 7) for c in range(n)]; W = [int(9000 * v / sum(L)) for v in L]
    o = '<w:tbl><w:tblPr><w:tblW w:w="9000" w:type="dxa"/><w:jc w:val="center"/><w:tblBorders>' + "".join('<w:%s w:val="single" w:sz="4" w:color="A0A0A0"/>' % b for b in ("top", "bottom", "insideH")) + '</w:tblBorders><w:tblCellMar><w:left w:w="70" w:type="dxa"/><w:right w:w="70" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>' + "".join('<w:gridCol w:w="%d"/>' % w for w in W) + "</w:tblGrid>"
    for i, r in enumerate(rows):
        o += "<w:tr><w:trPr><w:cantSplit/>%s</w:trPr>" % ("<w:tblHeader/>" if i == 0 else "")
        for c in range(n): o += '<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/></w:tcPr>%s</w:tc>' % (W[c], par(r[c] if c < len(r) else "", "Sel", bold=i == 0))
        o += "</w:tr>"
    return o + "</w:tbl>" + par("")


def convert(src, dst):
    base = os.path.dirname(os.path.abspath(src)); L = open(src, encoding="utf-8").read().split("\n"); b, i = [], 0
    while i < len(L):
        s = L[i].strip()
        if not s: i += 1; continue
        m = re.match(r"(#+) (.*)", s); g = re.match(r"!\[(.*)\]\((.*)\)$", s)
        if m: b.append(par(m[2], "Heading%d" % min(len(m[1]), 3)))
        elif g: b.append(image(os.path.join(base, g[2]), g[1]))
        elif s[0] == "|":
            T = []
            while i < len(L) and L[i].strip().startswith("|"):
                r = [c.strip() for c in L[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in r): T.append(r)
                i += 1
            b.append(table(T)); continue
        elif re.match(r"(-|\d+\.) ", s):
            k = re.match(r"(-|\d+\.) (.*)", s); b.append(par(("•" if k[1] == "-" else k[1]) + "\u2003" + k[2], extra='<w:ind w:left="425" w:hanging="425"/>'))
        elif s.startswith("$$"): b.append(par(s.strip("$ "), extra='<w:jc w:val="center"/>'))
        else: b.append(par(s, extra='<w:jc w:val="both"/>'))
        i += 1
    st = lambda i, n, sz, x="", p="": '<w:style w:type="paragraph" w:styleId="%s"><w:name w:val="%s"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr>%s</w:pPr><w:rPr>%s<w:sz w:val="%d"/></w:rPr></w:style>' % (i, n, p, x, sz)
    styles = '<?xml version="1.0" encoding="UTF-8"?><w:styles %s><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="24"/><w:lang w:val="id-ID"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="300" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>' % NS
    for k, sz in ((1, 30), (2, 26), (3, 24)): styles += st("Heading%d" % k, "heading %d" % k, sz, "<w:b/>", '<w:keepNext/><w:spacing w:before="240" w:after="100"/><w:outlineLvl w:val="%d"/>' % (k - 1))
    styles += st("Keterangan", "Keterangan", 20, "", '<w:spacing w:after="200"/><w:jc w:val="center"/>') + st("Sel", "Sel", 18, "", '<w:spacing w:before="30" w:after="30" w:line="240" w:lineRule="auto"/>') + "</w:styles>"
    doc = '<?xml version="1.0" encoding="UTF-8"?><w:document %s><w:body>%s<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>' % (NS, "".join(b))
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"; P = "http://schemas.openxmlformats.org/package/2006"
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="%s/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>' % P)
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="%s/relationships"><Relationship Id="r1" Type="%s/officeDocument" Target="word/document.xml"/></Relationships>' % (P, R))
        z.writestr("word/_rels/document.xml.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="%s/relationships"><Relationship Id="s1" Type="%s/styles" Target="styles.xml"/>%s</Relationships>' % (P, R, "".join(rels)))
        z.writestr("word/styles.xml", styles); z.writestr("word/document.xml", doc)
        for n, p in enumerate(media, 1): z.write(p, "word/media/i%d.png" % n)
    print(dst, os.path.getsize(dst) // 1024, "KB,", len(media), "gambar")


if __name__ == "__main__": convert(*sys.argv[1:3])
