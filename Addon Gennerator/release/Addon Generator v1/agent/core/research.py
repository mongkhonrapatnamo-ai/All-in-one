# -*- coding: utf-8 -*-
"""ค้นคว้า — ออฟไลน์ก่อน (เอกสารทางการจาก bedrock-samples) แล้วค่อยค้นเว็บ

  search(q)        ค้น DuckDuckGo (ไม่ต้องมี API key)
  fetch(url)       ดึงหน้าเว็บเป็นข้อความ
  research(topic)  AI แตกคำค้น → ค้นเอกสารในเครื่อง + เว็บ → AI อีกตัวสรุปเป็นโน้ต
                   → เก็บใน knowledge/notes/ แล้วนักวางแผนจะหยิบไปใช้เองครั้งหน้า
"""
from __future__ import annotations

import html
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

from . import knowledge
from .assets import slug
from .config import KNOWLEDGE

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
PREFER = ("learn.microsoft.com", "wiki.bedrock.dev", "bedrock.dev", "github.com", "jaylydev.github.io", "minecraft.wiki")


def _get(url: str, timeout: int = 20, limit: int = 1_500_000) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read(limit)
        cs = r.headers.get_content_charset() or "utf-8"
    return raw.decode(cs, "replace")


def html_to_text(t: str) -> str:
    t = re.sub(r"<(script|style|nav|header|footer|svg)[^>]*>.*?</\1>", " ", t, flags=re.S | re.I)
    t = re.sub(r"<br\s*/?>|</(p|div|h\d|li|tr|pre)>", "\n", t, flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    t = html.unescape(t)
    t = re.sub(r"[ \t\r]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n", t).strip()


def search(query: str, n: int = 6) -> list[dict]:
    url = "https://html.duckduckgo.com/html/?" + urllib.parse.urlencode({"q": query})
    t = _get(url)
    out = []
    for m in re.finditer(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t, re.S):
        href = html.unescape(m.group(1))
        if "uddg=" in href:
            href = urllib.parse.unquote(re.search(r"uddg=([^&]+)", href).group(1))
        if href.startswith("//"):
            href = "https:" + href
        if "duckduckgo.com" in href:
            continue
        out.append({"url": href, "title": html_to_text(m.group(2))})
    snippets = [html_to_text(s) for s in re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', t, re.S)]
    for r, s in zip(out, snippets):
        r["snippet"] = s
    out.sort(key=lambda r: 0 if any(d in r["url"] for d in PREFER) else 1)
    return out[:n]


def fetch(url: str, max_chars: int = 9000) -> str:
    return html_to_text(_get(url))[:max_chars]


def research(topic: str, llm, cfg: dict, log, allow_web: bool = True) -> str:
    """คืนโน้ตที่สรุปแล้ว (และบันทึกลง knowledge/notes)"""
    log.step(f"ค้นคว้า: {topic}", role="research")
    sources = []
    for name, text in knowledge.search_docs(topic, limit=3):
        sources.append((f"เอกสารทางการ (ออฟไลน์): {name}", text))
        log.info(f"เจอในเอกสารในเครื่อง: {name}", role="research")
    if allow_web:
        try:
            from . import prompts
            q = llm.chat_json(cfg["planner"], [{"role": "system", "content": prompts.research_queries_system()},
                                               {"role": "user", "content": topic}],
                              schema={"type": "object", "properties": {"queries": {"type": "array", "items": {"type": "string"}}},
                                      "required": ["queries"]}, log=log, role="research", num_predict=300, show_tokens=False)
            queries = [x for x in (q.get("queries") or []) if isinstance(x, str)][:3] or [topic]
        except Exception as e:
            log.warn(f"แตกคำค้นไม่ได้ ({e}) ใช้หัวข้อตรง ๆ", role="research")
            queries = [f"minecraft bedrock {topic}"]
        seen = set()
        for qq in queries:
            try:
                results = search(qq)
                log.info(f"ค้นเว็บ: “{qq}” → {len(results)} ลิงก์", role="research")
            except Exception as e:
                log.warn(f"ค้นเว็บไม่ได้: {e}", role="research")
                continue
            for r in results[:2]:
                if r["url"] in seen or len(sources) >= 6:
                    continue
                seen.add(r["url"])
                try:
                    txt = fetch(r["url"])
                    sources.append((r["url"], txt))
                    log.info(f"อ่าน {r['url'][:90]}", role="research")
                except Exception as e:
                    log.warn(f"เปิด {r['url'][:60]} ไม่ได้: {e}", role="research")
    if not sources:
        return ""
    body = "\n\n".join(f"### SOURCE: {name}\n{text[:6000]}" for name, text in sources)
    summary = llm.chat(cfg["reviewer"], [
        {"role": "system", "content": __import__("core.prompts", fromlist=["x"]).research_summary_system()},
        {"role": "user", "content": f"TOPIC: {topic}\n\n{body}\n\nSummarize the useful facts for this topic."}],
        log=log, role="research", num_predict=1200, temperature=0.2)
    ndir = KNOWLEDGE / "notes"
    ndir.mkdir(exist_ok=True)
    note = f"# {topic}\n(ค้นเมื่อ {time.strftime('%Y-%m-%d %H:%M')})\n\n{summary.strip()}\n\nแหล่ง:\n" + \
        "\n".join(f"- {n}" for n, _ in sources)
    path = ndir / f"{slug(topic)[:50] or 'note'}.md"
    path.write_text(note, encoding="utf-8")
    log.ok(f"บันทึกโน้ตแล้ว: knowledge/notes/{path.name}", role="research")
    return note
