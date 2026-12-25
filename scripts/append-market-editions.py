"""Refresh active PDFs from paired snapshots, preserving the designed opening pages."""
import hashlib
import json
import re
import subprocess
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path

import pymupdf as pdf

ROOT = Path(__file__).resolve().parents[1]
REF = "origin/market-archive"
LIMIT = datetime.now(timezone(timedelta(hours=8))).date().isoformat()
PAPER = (0.98, 0.965, 0.925)
RED = (0.42, 0.12, 0.19)
INK = "#271c1a"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def head(doc, title):
    page = doc.new_page(width=540, height=720)
    page.draw_rect(page.rect, color=None, fill=PAPER)
    page.insert_text((34, 32), "MAHAYANA MONTHLY", fontname="hebo", fontsize=11, color=RED)
    page.insert_text((34, 696), f"Mahayana Capital  /  {title}", fontsize=9, color=RED)
    page.insert_text((481, 696), f"{page.number + 1:02}", fontsize=10, color=RED)
    for y in (44, 676):
        page.draw_line((34, y), (506, y), color=RED, width=0.5)
    return page


def html_box(page, box, markup, css="", scale_low=1):
    spare, scale = page.insert_htmlbox(
        pdf.Rect(*box), markup,
        css=f"body {{color:{INK}; font-family:serif;}} " + css,
        scale_low=scale_low,
    )
    if spare < 0:
        raise ValueError(f"Content overflow on page {page.number + 1}")


def append(doc, date, data, zh):
    article = data["article"]
    page = head(doc, date)
    brief_page = page.number + 1
    title = "每日市場簡報" if zh else "DAILY MARKET BRIEF"
    issue = f"{date} · {title} · {data['edition']['issue']:02}"
    notes = "".join(f"<p>{escape(s)}</p>" for s in article["paras"])
    disclaimer = ("來源：Mahayana 全球金融市場簡報。部分市場可能休市；行情為歸檔時最新可得數據，僅供參考。"
                  if zh else "Source: Mahayana Global Markets Brief. Some markets may be closed. Quotes are the latest available at archive time and are for information only.")
    html_box(page, (34, 61, 506, 653),
             f"<small>{issue}</small><h1>{escape(article['headline'])}</h1>"
             f"<h3>{escape(article['dek'])}</h3>{notes}<small>{disclaimer}</small>",
             "h1{font-size:29pt;line-height:1.16;margin:11pt 0;} h3{font-size:14pt;} "
             "p{font-size:11pt;line-height:1.5;margin:10pt 0;} small{font-size:9pt;color:#752536;}", 0.75)
    page = head(doc, date)
    snapshot_page = page.number + 1
    title = "行情快照" if zh else "MARKET SNAPSHOT"
    labels = ("資產", "報價", "變動") if zh else ("Asset", "Quote", "Change")
    headings = "".join(f"<th>{s}</th>" for s in labels)
    rows = "".join(
        f"<tr><td>{escape(q['name'])}</td><td>{q['price']:,.4f}</td><td>{q['pct']:+.2f}%</td></tr>"
        for q in data["quotes"]
    )
    html_box(page, (34, 55, 506, 655),
             f"<h2>{date} · {title}</h2><table><tr>{headings}</tr>{rows}</table>",
             "h2{font-size:16pt;margin:4pt 0 8pt;} table{width:100%;border-collapse:collapse;font-size:9pt;} "
             "td,th{padding:2pt 6pt;border-bottom:0.3pt solid #c8b9a6;text-align:left;} th{color:#752536;}", 0.78)
    assert date in doc[brief_page - 1].get_text() and date in doc[snapshot_page - 1].get_text()
    return [[2, f"{date} — {'市場簡報' if zh else 'Market Brief'}", brief_page],
            [2, f"{date} — {'行情快照' if zh else 'Market Snapshot'}", snapshot_page]]


def refresh(month, config):
    listing = git("ls-tree", "-r", "--name-only", REF, "--", month).decode().splitlines()
    candidates = {}
    for path in listing:
        match = re.fullmatch(rf"{month}/({month}-\d{{2}})-(en|zh)\.json", path)
        if match and config["base_through"] < match[1] <= LIMIT:
            candidates.setdefault(match[1], {})[match[2]] = path
    dates = sorted(d for d, langs in candidates.items() if langs.keys() == {"en", "zh"})
    if not dates:
        return
    raw = {date: {lang: git("show", f"{REF}:{path}") for lang, path in candidates[date].items()} for date in dates}
    version = dates[-1].replace("-", "") + "-" + hashlib.sha256(
        b"".join(raw[d][lang] for d in dates for lang in ("en", "zh"))
    ).hexdigest()[:10]
    for edition, lang, page_path in (
        ("en", "en", "markets/index.html"), ("zh-tw", "zh", "zh-tw/markets/index.html")
    ):
        zh = lang == "zh"
        file = ROOT / f"markets/monthly/{month}-{edition}.pdf"
        web_page = ROOT / page_path
        html = web_page.read_text(encoding="utf-8")
        if f"{file.name}?v={version}" in html:
            continue
        with pdf.open(file) as doc:
            n = config["base_pages"][edition]
            assert len(doc) >= n
            toc = [entry for entry in doc.get_toc() if 0 < entry[2] <= n]
            if len(doc) > n:
                doc.delete_pages(n, len(doc) - 1)
            toc.append([1, "每日市場簡報與行情" if zh else "Daily briefs and market snapshots", n + 1])
            for date in dates:
                data = json.loads(raw[date][lang])
                assert data["edition"]["date"] == date and data["article"]["paras"] and data["quotes"]
                toc.extend(append(doc, date, data, zh))
            doc.set_toc(toc)
            num_pages = len(doc)
            assert num_pages == n + 2 * len(dates)
            output = doc.tobytes(garbage=4, deflate=True)
        pattern = rf'{re.escape(file.name)}(?:\?v=[^"\s]+)?'
        html, links = re.subn(pattern, f"{file.name}?v={version}", html)
        assert links >= 2
        count_pattern = r"(繁體中文版 · )\d+( 頁)" if zh else r"(English edition · )\d+( pages)"
        html, changed = re.subn(count_pattern, rf"\g<1>{num_pages}\g<2>", html, count=1)
        assert changed == 1
        status = (f"每日市場簡報已收錄至 {dates[-1]}。"
                  if zh else f"Daily market briefs included through {dates[-1]}.")
        html = re.sub(r'\n\s*<p class="monthly-coverage">[^<]*</p>', '', html)
        anchor = html.index(f"{file.name}?v={version}", re.search(count_pattern, html).end())
        before = html.rfind('<div>', 0, anchor)
        html = html[:before] + f'<p class="monthly-coverage">{status}</p>\n          ' + html[before:]
        file.write_bytes(output)
        web_page.write_text(html, encoding="utf-8", newline="\n")
        print(f"{edition}: {month}, {num_pages} pages, archived through {dates[-1]}")


if __name__ == "__main__":
    configs = json.loads(Path(__file__).with_name("monthly-editions.json").read_text())
    # Pages point to the latest configured issue; older issues stay intact.
    month = max(configs)
    refresh(month, configs[month])
