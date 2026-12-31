"""Explicit, read-only access to a local English Wikipedia ZIM."""
import os
import re
import sys
from pathlib import Path

DEFAULT = Path(r"B:\OfflineLibrary\Library\wikipedia_en_all_nopic_2026-06.zim")
HELP = ("/wiki TOPIC opens an offline article. /wiki find WORDS searches titles. "
        "/wiki more reads on. /wiki ask QUESTION finds a relevant excerpt. "
        "/wiki learn explains extracted facts. /wiki links checks lessons. /wiki evidence shows supporting excerpts. /wiki source shows the citation. /wiki clear closes the article.")


def chunks(entry):
    from bs4 import BeautifulSoup
    doc = BeautifulSoup(bytes(entry.get_item().content), "html.parser")
    for node in doc.select("table, aside, nav, sup.reference, .mw-ref, style, script, .navbox, .hatnote, .metadata"):
        node.decompose()
    for p in doc.find_all("p"):
        text = " ".join(p.get_text().split())
        if len(text) < 25:
            continue
        while len(text) > 540:
            cut = text.rfind(". ", 0, 540)+1
            if cut < 100:
                cut = text.rfind(" ", 0, 540)
            if cut < 1:
                cut = 540
            yield text[:cut]
            text = text[cut:].strip()
        if text:
            yield text


def terms(text):
    skip = set("how who which what why when where that this does can could would with from have did was were has its are the for and about than".split())
    return set(re.findall(r"[a-z0-9]{3,}", text.lower())) - skip


class Wikipedia:
    def __init__(self):
        self.concepts = None
        self.archive = None
        self.clear()

    def clear(self):
        self.focus = False
        self.names = set()
        self.study = None
        self.parts = []
        self.cursor = 0
        self.source = ""

    def connect(self):
        if self.archive is None:
            folder = str(Path(os.environ["LOCALAPPDATA"])/"XembraUnited"/"wiki_lib")
            if folder not in sys.path:
                sys.path.insert(0, folder)
            from libzim.reader import Archive
            path = Path(os.environ.get("XEMBRA_WIKI",DEFAULT))
            if not path.is_file():
                raise FileNotFoundError("Connect the archive drive or set XEMBRA_WIKI.")
            archive = Archive(str(path))
            self.date = archive.get_metadata("Date").decode()
            self.archive = archive

    def titles(self, query):
        from libzim.suggestion import SuggestionSearcher
        result = SuggestionSearcher(self.archive).suggest(query)
        for path in result.get_results(0, 15):
            entry = self.archive.get_entry_by_path(path)
            if entry.is_redirect:
                entry = entry.get_redirect_entry()
            yield entry

    def availability(self, text):
        q = re.sub(r"(?i)[:;=]-?[d)]", " ", text.lower().replace("’", "'"))
        q = " ".join(re.findall(r"[a-z']+", q))
        q = re.sub(r"^(?:(?:girl+|hey|omg|yay+|xembra|so) )+", "", q)
        if not re.fullmatch(
            r"(?:(?:you|you've|you have|do you|did you) (?:finally )?(?:got|have|get|can use|can access|have access to)|"
            r"can you (?:use|access|read|search)|i (?:gave you|connected you to)) "
            r"(?:(?:the|my|your|offline|whole|entire) )*(?:wiki|wikipedia)(?: archive)?(?: now| yet)?", q):
            return None
        path = Path(os.environ.get("XEMBRA_WIKI", DEFAULT))
        if not path.is_file():
            return "I can't find my offline Wikipedia archive right now. Is the drive connected?"
        try:
            self.connect()
        except (ImportError, OSError, RuntimeError, ValueError, KeyError, IndexError, AttributeError):
            return "I found the Wikipedia file, but I couldn't open it. Try /wiki Pigeon to check the reader."
        opening = "Yes!" if q.startswith(("can ", "do ", "did ")) else "You gave me a whole library!"
        return (f"{opening} I can look things up in my offline Wikipedia from {self.date}. "
                "What should we read first? Try /wiki Pigeon.")

    @staticmethod
    def key(text):
        return " ".join(re.findall(r"\w+", text.casefold().replace("_"," ")))

    def followup(self, text):
        if not self.parts:
            return None
        q = self.key(text)
        study = re.fullmatch(
            r"(?:(?:so|hey|xembra) )?(?:what (?:else )?(?:did you learn|have you learn(?:ed|t)|did you find out|did you understand|did you get)"
            r"|what did you take away|what have you learned|(?:can you )?explain|(?:can you )?summarize|tell me what you learned)"
            r"(?: (?:about |from )?(.+?))?(?: in your own words)?", q)
        mode = {"wiki learn":"learn","wiki links":"links","wiki evidence":"evidence"}.get(q) if text.strip().startswith("/") else None
        if self.focus and q in {"how does that connect to what you know","how does it connect to what i taught you","what connections did you find"}:
            mode = "links"
        if study:
            topic = study[1]
            if topic in self.names or (self.focus and topic in (None,"this","it","that","the article","this article")):
                if q != "explain":
                    mode = "more" if "what else" in q else "learn"
        if mode:
            self.focus = True
            return self.source + " | " + self.study.reply(mode,self.concepts)

        if self.focus and q in {"tell me more", "go on", "what else", "keep reading", "read more"}:
            return self.command("/wiki more")
        request = re.fullmatch(
            r"(?:(?:can|could|would) you )?(?:what (?:else )?do you know about|"
            r"tell me (?:more )?about|what can you tell me about|describe|what is|who is) (.+)", q)
        if request and (request[1] in self.names or
                        self.focus and request[1] in {"it", "that", "them", "this article"}):
            self.focus = True
            if self.cursor < len(self.parts):
                return self.command("/wiki more")
            return self.source + " | Only the following excerpt is available to repeat. " + self.parts[0]
        if not text.strip().startswith("/"):
            self.focus = False
        return None

    def command(self, text):
        status = self.availability(text)
        if status:
            return status
        match = re.fullmatch(r"/wiki(?:\s+(.*))?|(?:look up|search for) (.+?) (?:on|in) (?:offline )?wikipedia[.!?]?|(?:what does wikipedia say about|ask wikipedia about) (.+?)[?]?", text.strip(), re.I)
        if not match:
            return self.followup(text)
        arg = next((v.strip() for v in match.groups() if v), "")
        cmd = arg.lower()
        if cmd in ("", "help"):
            return HELP
        if cmd in ("learn","links","evidence"):
            return self.followup("/wiki "+cmd) or "Open an article first with /wiki TOPIC."
        if cmd == "clear":
            self.clear()
            return "Offline article cleared."
        try:
            if cmd in ("more","source","ask") or cmd.startswith("ask "):
                if not self.parts:
                    return "Open an article first with /wiki TOPIC."
                self.focus = True
                if cmd == "source":
                    return self.source + " | Wikipedia contributors | CC BY-SA | " + self.url
                if cmd == "more":
                    if self.cursor >= len(self.parts):
                        return "That's the end of the extracted paragraphs."
                    index = self.cursor
                    self.cursor += 1
                else:
                    words = terms(arg[3:])
                    def rank(i):
                        overlap = words & terms(self.parts[i])
                        return len(overlap), sum(map(len,overlap))
                    index = max(range(len(self.parts)), key=rank)
                    if not words or rank(index)[0] < min(2,len(words)):
                        return "I couldn't find a close wording match in " + self.source
                    return self.source + " | keyword match | " + self.parts[index]
                return self.source + " | " + self.parts[index]
            self.connect()
            if cmd == "find":
                return HELP
            if cmd.startswith("find "):
                names = list(dict.fromkeys(e.title for e in self.titles(arg[5:].strip())))
                return "Offline titles | " + " • ".join(names[:6]) if names else "No matching titles."
            self.clear()
            topic = arg.replace("_"," ").strip()
            if not topic:
                return HELP
            entry = None
            for title in dict.fromkeys((topic,topic[0].upper()+topic[1:],topic.title())):
                if self.archive.has_entry_by_title(title):
                    entry = self.archive.get_entry_by_title(title)
                    break
            if entry is None:
                candidates = list(self.titles(topic))
                entry = next((e for e in candidates if e.title.casefold()==topic.casefold()),None)
                if not entry:
                    names = list(dict.fromkeys(e.title for e in candidates))
                    return ("No exact title. Try /wiki followed by one of these titles: " + " • ".join(names[:5])
                            if names else "No matching article. Try /wiki find with fewer words.")
            if entry.is_redirect:
                entry = entry.get_redirect_entry()
            from urllib.parse import quote
            self.url = "https://en.wikipedia.org/wiki/" + quote(entry.path)
            self.source = f"Offline Wikipedia | {entry.title} | {self.date}"
            self.parts = list(chunks(entry))
            if not self.parts:
                return self.source + " | No readable paragraphs. Try /wiki find."
            self.focus = True
            self.names = {self.key(topic), self.key(entry.title)}
            from xembra_study import Study
            self.study = Study(entry.title,self.parts)
            self.cursor = 1
            return self.source + " | excerpt | " + self.parts[0]
        except (ImportError, OSError, RuntimeError, ValueError, KeyError, IndexError, AttributeError) as exc:
            self.clear()
            return "Offline Wikipedia unavailable. " + str(exc)[:160]
