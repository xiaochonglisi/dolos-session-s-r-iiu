from __future__ import annotations

import csv
import json
import re
import unicodedata
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path


ROOT = Path(__file__).resolve().parent
INVENTORY = ROOT / "dolos_video_inventory.json"
OUT_CSV = ROOT / "dolos_episode_mapping_draft.csv"
OUT_JSON = ROOT / "wilty_official_episode_registry.json"


RAW = r"""
01x01|Duncan Bannatyne;Frankie Boyle;Natalie Cassidy;Dom Joly
01x02|Patrick McGuinness;Fay Ripley;John Barrowman;Dominic Wood
01x03|Eamonn Holmes;Dara O Briain;Jimmy Carr;Ulrika Jonsson
01x04|Myleene Klass;Jason Manford;Leslie Ash;Neil Morrissey
01x05|Russell Howard;Wendy Richard;Len Goodman;Vic Reeves
01x06|Harry Enfield;Claudia Winkleman;Tara Palmer-Tomkinson;Dave Spikey
02x01|Rob Brydon;Krishnan Guru-Murthy;Gabby Logan;Robert Webb
02x02|Trisha Goddard;Rich Hall;Frankie Boyle;Ben Shephard
02x03|David Baddiel;Maureen Lipman;Jimmy Carr;Richard Wilson
02x04|Michael Aspel;Dara O Briain;Jason Manford;Davina McCall
02x05|Olivia Colman;Peter Serafinowicz;Hugh Dennis;Eamonn Holmes
02x06|Danny Baker;Anton Du Beke;Michael Buerk;Russell Howard
02x07|Vic Reeves;Shane Richie;Tara Palmer-Tomkinson;Rhys Thomas
02x08|Phil Daniels;Michael McIntyre;Graeme Garden;Lauren Laverne
03x01|Jo Brand;Larry Lamb;Russell Howard;Carol Vorderman
03x02|Fern Britton;Stephen Mangan;Reginald D Hunter;Ken Livingstone
03x03|Marcus Brigstocke;Jamelia;Jimmy Carr;Terry Christian
03x04|Jason Manford;Claudia Winkleman;Clive Anderson;Miranda Hart
03x05|Kelvin MacKenzie;Jack Whitehall;Christine Bleakley;Frankie Boyle
03x06|Dave Gorman;Davina McCall;Omid Djalili;Janet Street-Porter
03x07|Ronni Ancona;Chris Hoy;Gabby Logan;Danny Wallace
03x08|Reece Shearsmith;Trinny Woodall;Michael Ball;Charlie Brooker
04x01|Fern Britton;Richard E Grant;Sanjeev Bhaskar;Martin Clunes
04x02|Ruth Jones;Jason Manford;Jack Dee;Peter Serafinowicz
04x03|Keeley Hawes;Stephen Mangan;Kevin Bridges;Brian Cox
04x04|Ben Fogle;Craig Revel Horwood;Hugh Dennis;Kate Silverton
04x05|Ronnie Corbett;Sarah Millican;Julian Clary;Holly Walsh
04x06|Rhod Gilbert;Miranda Hart;Hugh Fearnley-Whittingstall;Rufus Hound
04x07|Bernard Cribbins;Patrick Kielty;Deborah Meaden;Mark Watson
04x08|John Bishop;Joanna Page;Chris Addison;Patsy Palmer
04x09|Fern Britton;Richard E Grant;Sanjeev Bhaskar;Martin Clunes;Ruth Jones;Jason Manford;Jack Dee;Peter Serafinowicz;Keeley Hawes;Stephen Mangan;Kevin Bridges;Brian Cox;Ben Fogle;Craig Revel Horwood;Hugh Dennis;Kate Silverton;Ronnie Corbett;Sarah Millican;Julian Clary;Holly Walsh;Rhod Gilbert;Miranda Hart;Hugh Fearnley-Whittingstall;Rufus Hound;Bernard Cribbins;Patrick Kielty;Deborah Meaden;Mark Watson;John Bishop;Joanna Page;Chris Addison;Patsy Palmer
05x01|Rebecca Front;Jack Whitehall;Miranda Hart;Nick Hewer
05x02|Robert Webb;Terry Wogan;Kevin Bridges;Katy Wix
05x03|David O'Doherty;Katherine Parkinson;Louie Spence;Bill Turnbull
05x04|Nigel Havers;Gregg Wallace;Charlie Brooker;Nina Wadia
05x05|Greg Davies;Konnie Huq;Marcus Brigstocke;Phil Tufnell
05x06|Bill Oddie;Frank Skinner;Sarah Millican;Jon Richardson
05x07|Mackenzie Crook;Chris Packham;Victoria Coren;Rhod Gilbert
05x08|Lorraine Kelly;Dara O Briain;Barry Cryer;Sue Perkins
06x01|Mel Giedroyc;Chris Tarrant;Alexander Armstrong;Alex Jones
06x02|Sanjeev Bhaskar;Richard Madeley;Kate Humble;Miles Jupp
06x03|Richard Bacon;Dale Winton;Clare Balding;Miranda Hart
06x04|Rhod Gilbert;Sally Phillips;Tess Daly;Des O'Connor
06x05|Andy Hamilton;Gabby Logan;Christian Jessen;Diane Parish
06x06|Greg Davies;Richard Osman;Patsy Kensit;Bob Mortimer
06x07|Huw Edwards;Sarah Millican;Josie Lawrence;Bradley Walsh
06x08|Emily Maitlis;Jack Whitehall;Jim Carter;Armando Iannucci
07x01|Vernon Kay;Dara O Briain;Rhod Gilbert;Denise van Outen
07x02|Stephen Mangan;Isy Suttie;Charles Dance;Gok Wan
07x03|Joan Bakewell;Jason Manford;Warwick Davis;Paul Hollywood
07x04|Mel Giedroyc;Dermot O'Leary;Matt Dawson;Josh Widdicombe
07x05|Susan Calman;Richard Osman;Carol Kirkwood;David O'Doherty
07x06|Sarah Millican;Jon Richardson;David Harewood;Bob Mortimer
07x07|Greg Rutherford;Kirsty Young;Joanna Scanlan;Henning Wehn
07x08|Jimmy Carr;Griff Rhys Jones;Dave Myers;Susanna Reid
07xSP|Miranda Hart;Stephen Mangan;Barry Cryer;Miles Jupp
08x01|Fiona Bruce;Micky Flanagan;Steve Jones;Claudia Winkleman
08x02|Rob Beckett;Kirsty Wark;Adam Buxton;Bruno Tonioli
08x03|Kian Egan;Adil Ray;Mel Giedroyc;Bob Mortimer
08x04|Heston Blumenthal;Miles Jupp;Ed Byrne;Emilia Fox
08x05|Rhod Gilbert;Carol Vorderman;Hal Cruttenden;Kelly Hoppen
08x06|Amanda Abbington;Phill Jupitus;Greg Davies;Gareth Malone;Richard Osman
08x07|Jo Brand;Paul Foot;Roisin Conaty;Ray Mears
08xSP|Josh Widdicombe;Ray Winstone;Rachel Riley;Ricky Tomlinson
08x08|Adrian Chiles;Seann Walsh;Aisling Bea;June Brown
09x01|Danny Dyer;Jon Richardson;Joe Lycett;Moira Stuart
09x02|Steve Backshall;Gabby Logan;Bob Mortimer;Katherine Parkinson
09x03|Greg Davies;Rick Edwards;John Cooper Clarke;Alex Jones
09x04|Alan Davies;Germaine Greer;Jermaine Jenas;Richard Osman
09x05|Rhod Gilbert;Nick Grimshaw;Clare Balding;Rob Delaney
09x06|Richard Hammond;Sean Lock;Judy Murray;Trevor Noah
09x07|Jack Dee;Tinchy Stryder;Romesh Ranganathan;Gaby Roslin
09xSP|Bill Bailey;Ruth Jones;Jo Brand;Kelly Holmes
09x08|Alex Brooker;Doon Mackichan;Ben Miller;Henning Wehn
10x01|David Haye;Romesh Ranganathan;Mel Giedroyc;Martin Kemp
10x02|Nadiya Hussain;Michael Smiley;Diane Morgan;Bob Mortimer
10x03|Jason Manford;Nick Robinson;Sara Cox;Harry Shearer
10x04|Katherine Ryan;John Simpson;Warwick Davis;Hugh Dennis
10x05|Josh Widdicombe;Kate Williams;Kevin Bishop;Brian Blessed
10x06|Rhod Gilbert;Claudia Winkleman;Jamie Laing;Tracy-Ann Oberman
10x07|Tom Davis;Shaun Ryder;Clara Amfo;Henning Wehn
10x08|Jason Watkins;Adam Woodyatt;Maggie Aderin-Pocock;Phil Wang
10x09|David Haye;Romesh Ranganathan;Mel Giedroyc;Martin Kemp;Nadiya Hussain;Michael Smiley;Diane Morgan;Bob Mortimer;Jason Manford;Nick Robinson;Sara Cox;Harry Shearer;Katherine Ryan;John Simpson;Warwick Davis;Hugh Dennis;Josh Widdicombe;Kate Williams;Kevin Bishop;Brian Blessed;Rhod Gilbert;Claudia Winkleman;Jamie Laing;Tracy-Ann Oberman;Tom Davis;Shaun Ryder;Clara Amfo;Henning Wehn;Jason Watkins;Adam Woodyatt;Maggie Aderin-Pocock;Phil Wang
10xSP|Tom Courtenay;Richard Osman;Chris Kamara;Sara Pascoe
""".strip()


ALIASES = {
    "david": "david mitchell",
    "lee": "lee mack",
    "rod": "rhod gilbert",
    "claire": "clare balding",
    "xander": "alexander armstrong",
    "christian": "christian jessen",
    "greg": "greg davies",
    "bob": "bob mortimer",
    "gabby": "gabby logan",
    "gabbie": "gabby logan",
    "catherine": "katherine parkinson",
    "katherine": "katherine parkinson",
    "jon": "jon richardson",
    "alex": "alex jones",
    "carol voderman": "carol vorderman",
    "russel howard": "russell howard",
    "ronnie corbert": "ronnie corbett",
    "mckinsey": "mackenzie crook",
    "dara": "dara o briain",
    "frank": "frank skinner",
    "bill": "bill oddie",
    "sarah": "sarah millican",
    "barry": "barry cryer",
    "lorraine": "lorraine kelly",
    "sue": "sue perkins",
    "richard": "richard osman",
    "miles": "miles jupp",
    "kate": "kate humble",
    "dale": "dale winton",
    "miranda": "miranda hart",
    "des": "des o'connor",
    "sally": "sally phillips",
    "andy": "andy hamilton",
    "diane": "diane parish",
    "patsy": "patsy kensit",
    "bradley": "bradley walsh",
    "josie": "josie lawrence",
    "emily": "emily maitlis",
    "jack": "jack whitehall",
    "jim": "jim carter",
}

MANUAL_OVERRIDES = {
    "7AYOdlw5Gg4": ("04x01", "high", "guest overlap; partial DOLOS speaker set"),
    "Af5tAj0w2Ig": ("04x01", "low", "sequence-only; DOLOS lists captains only"),
    "HpM8HbO6KVQ": ("04x09", "high", "YouTube title identifies Series 4 Episode 9 Part 1"),
    "7aahLFGgU4s": ("04x09", "medium", "compilation participant mixture and adjacent Part 1 upload"),
    "E0g49dh14S8": ("05x04", "high", "Nigel Havers, Gregg Wallace, Charlie Brooker, Nina Wadia"),
    "r_EYquoGsK0": ("08x08", "high", "Adrian Chiles, Aisling Bea, June Brown; partial/variant names"),
    "CHT1ESSpKQU": ("09x03", "high", "Greg Davies, Rick Edwards, John Cooper Clarke, Alex Jones; first-name variants"),
    "xmNBmKCGZXY": ("10x07", "high", "Clara Amfo, Shaun Ryder, Henning Wehn; verified external episode listing"),
    "zeY-HNXhvrg": ("10x02", "low", "tentative: Bob Mortimer plus noisy first-name labels"),
}


def norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    value = value.lower().replace("obe", "")
    value = re.sub(r"[^a-z0-9]+", " ", value).strip()
    return ALIASES.get(value, value)


def episode_people(guests: list[str], code: str) -> set[str]:
    series = int(code[:2])
    people = {norm(x) for x in guests}
    people.update({"david mitchell", "lee mack"})
    people.add("angus deayton" if series <= 2 else "rob brydon")
    if code == "08x06":
        people.discard("lee mack")
    return people


registry = []
for line in RAW.splitlines():
    code, names = line.split("|", 1)
    guests = names.split(";")
    registry.append(
        {
            "episode_code": code,
            "series": int(code[:2]),
            "episode": code[3:],
            "guests": guests,
            "people_norm": sorted(episode_people(guests, code)),
            "wikipedia_url": "https://en.wikipedia.org/wiki/List_of_Would_I_Lie_to_You%3F_episodes",
            "subsaga_url": f"https://subsaga.com/bbc/comedy/would-i-lie-to-you/series-{int(code[:2])}/episode-{code[3:].lower()}.html" if code[3:].isdigit() else "",
            "wiki_transcript_url": f"https://wilty.fandom.com/wiki/Series_{int(code[:2])}%2C_Episode_{int(code[3:])}_Transcript" if code[3:].isdigit() else "",
        }
    )

OUT_JSON.write_text(json.dumps(registry, ensure_ascii=False, indent=2), encoding="utf-8")

inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))
by_video = defaultdict(lambda: {"ep_tokens": set(), "urls": set(), "participants": set(), "samples": 0})
for group in inventory["episode_groups"]:
    v = by_video[group["youtube_id"]]
    v["ep_tokens"].add(group["ep_token"])
    v["urls"].add(group["youtube_url"])
    v["participants"].update(group["participants"])
    v["samples"] += group["sample_count"]


def score_video(participants: set[str], episode: dict) -> tuple[float, list[str], list[str]]:
    pnorm = {norm(x) for x in participants if norm(x)}
    official = set(episode["people_norm"])
    exact = sorted(pnorm & official)
    fuzzy = []
    unmatched = []
    for person in sorted(pnorm - official):
        best = max((SequenceMatcher(None, person, candidate).ratio(), candidate) for candidate in official)
        if best[0] >= 0.86:
            fuzzy.append(f"{person}~{best[1]}")
        else:
            unmatched.append(person)
    score = len(exact) * 2.0 + len(fuzzy) * 1.25 - len(unmatched) * 0.35
    if episode["episode_code"] in {"04x09", "10x09"}:
        score -= 3.0
    return score, exact + fuzzy, unmatched


rows = []
for ytid, info in by_video.items():
    ranked = []
    for episode in registry:
        score, matched, unmatched = score_video(info["participants"], episode)
        ranked.append((score, episode, matched, unmatched))
    ranked.sort(key=lambda x: (-x[0], x[1]["episode_code"]))
    best, second = ranked[0], ranked[1]
    margin = best[0] - second[0]
    confidence = "high" if best[0] >= 5 and margin >= 2 else "medium" if best[0] >= 3 and margin >= 0.75 else "low"
    method_note = "automatic normalized participant overlap"
    if ytid in MANUAL_OVERRIDES:
        code, confidence, method_note = MANUAL_OVERRIDES[ytid]
        selected = next(ep for ep in registry if ep["episode_code"] == code)
        best_score, best_people, best_unmatched = score_video(info["participants"], selected)
        best = (best_score, selected, best_people, best_unmatched)
    rows.append(
        {
            "ep_tokens": ";".join(str(x) for x in sorted(info["ep_tokens"])),
            "youtube_id": ytid,
            "youtube_urls": " | ".join(sorted(info["urls"])),
            "sample_count": info["samples"],
            "dolos_participants": "; ".join(sorted(info["participants"])),
            "matched_episode": best[1]["episode_code"],
            "match_score": round(best[0], 2),
            "score_margin": round(margin, 2),
            "confidence": confidence,
            "match_method": method_note,
            "matched_people": "; ".join(best[2]),
            "unmatched_people": "; ".join(best[3]),
            "second_candidate": second[1]["episode_code"],
            "subsaga_url": best[1]["subsaga_url"],
            "wiki_transcript_url": best[1]["wiki_transcript_url"],
            "official_list_url": best[1]["wikipedia_url"],
        }
    )
rows.sort(key=lambda r: (int(r["ep_tokens"].split(";")[0]), r["youtube_id"]))

with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

print(json.dumps({
    "videos": len(rows),
    "confidence": dict((k, sum(r["confidence"] == k for r in rows)) for k in ["high", "medium", "low"]),
    "low_or_ambiguous": [
        {k: r[k] for k in ["ep_tokens", "youtube_id", "dolos_participants", "matched_episode", "second_candidate", "match_score", "score_margin", "confidence"]}
        for r in rows if r["confidence"] != "high"
    ],
}, ensure_ascii=False, indent=2))
