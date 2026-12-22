"""build_catalog.py -- makes catalog.js for the star alignment page from two public star lists in data/.

  data/hipparcos2_hp48.csv   Hipparcos, the new reduction (van Leeuwen 2007), Hp < 4.8, ICRS, epoch J1991.25 (ESA Gaia archive)
  data/bayer_IV27A.tsv       Bayer letters and constellations (Kostjuk 2002, VizieR IV/27A)

Positions are moved to epoch J2000.0 with the catalogue's proper motions.  Plain Python, no packages.   python build_catalog.py
"""
import json, math, os, re
H = os.path.dirname(os.path.abspath(__file__))

stars = {}
for l in open(os.path.join(H, "data/hipparcos2_hp48.csv")).read().split()[1:]:
    p = l.split(",")
    ra, de, pr, pd = map(float, p[1:5])
    k = 8.75 / 3.6e6                                                     # J1991.25 -> J2000.0, mas -> deg
    stars[int(p[0])] = dict(ra=(ra + pr * k / math.cos(math.radians(de))) % 360, de=de + pd * k, pr=pr, pd=pd, m=float(p[5]))
bay = {}
for l in open(os.path.join(H, "data/bayer_IV27A.tsv"), encoding="utf-8"):
    p = [x.strip() for x in l.rstrip("\n").split("\t")]
    if len(p) >= 5 and p[0].isdigit() and int(p[0]) in stars and p[2] and p[3]:
        h = int(p[0])
        key = re.sub(r"[ .]", "", p[2]) + " " + p[3]
        stars[h]["b"] = key
        for k in (key, re.sub(r"0?\d+ ", " ", key)):                     # 'the02 Tau' is also reachable as 'the Tau': the brightest wins
            if k not in bay or stars[h]["m"] < stars[bay[k]]["m"]:
                bay[k] = h

NAMES = """alf CMa:Sirius;alf Car:Canopus;alf Boo:Arcturus;alf Lyr:Vega;alf Aur:Capella;bet Ori:Rigel;alf CMi:Procyon;alf Eri:Achernar;alf Ori:Betelgeuse
bet Cen:Hadar;alf Aql:Altair;alf Cru:Acrux;alf Tau:Aldebaran;alf Vir:Spica;alf Sco:Antares;bet Gem:Pollux;alf PsA:Fomalhaut;alf Cyg:Deneb;bet Cru:Mimosa
alf Leo:Regulus;eps CMa:Adhara;alf Gem:Castor;gam Cru:Gacrux;lam Sco:Shaula;gam Ori:Bellatrix;bet Tau:Elnath;bet Car:Miaplacidus;eps Ori:Alnilam;alf Gru:Alnair
zet Ori:Alnitak;eps UMa:Alioth;alf Per:Mirfak;alf UMa:Dubhe;del CMa:Wezen;eps Sgr:Kaus Australis;eta UMa:Alkaid;the Sco:Sargas;bet Aur:Menkalinan;alf TrA:Atria
gam Gem:Alhena;alf Pav:Peacock;bet CMa:Mirzam;alf Hya:Alphard;alf Ari:Hamal;alf UMi:Polaris;bet Cet:Diphda;zet UMa:Mizar;bet And:Mirach;alf And:Alpheratz
kap Ori:Saiph;sig Sgr:Nunki;bet UMi:Kochab;alf Oph:Rasalhague;bet Per:Algol;gam And:Almach;bet Leo:Denebola;gam Cas:Navi;gam Cyg:Sadr;alf CrB:Alphecca
del Ori:Mintaka;gam Dra:Eltanin;alf Cas:Schedar;bet Cas:Caph;bet UMa:Merak;eps Boo:Izar;eps Peg:Enif;gam UMa:Phecda;bet Peg:Scheat;alf Cep:Alderamin
alf Peg:Markab;alf Cet:Menkar;gam Leo:Algieba;del Leo:Zosma;del Sco:Dschubba;gam Crv:Gienah;zet Sgr:Ascella;alf Ser:Unukalhai;bet Ari:Sheratan;gam Aql:Tarazed
del Cas:Ruchbah;gam Peg:Algenib;gam Vir:Porrima;bet Oph:Cebalrai;eps Vir:Vindemiatrix;eta Boo:Muphrid;alf Lep:Arneb;bet Crv:Kraz;del Crv:Algorab;bet Lib:Zubeneschamali
alf Lib:Zubenelgenubi;bet Dra:Rastaban;eta Tau:Alcyone;del UMa:Megrez;bet Cyg:Albireo;bet Her:Kornephoros;gam UMi:Pherkad;eps Leo:Algenubi;alf Phe:Ankaa;eta Oph:Sabik
lam Sgr:Kaus Borealis;del Sgr:Kaus Media;gam Sgr:Alnasl;ups Sco:Lesath;eps Cyg:Aljanah;bet Eri:Cursa;bet Lep:Nihal;alf Col:Phact;zet Pup:Naos;lam Vel:Suhail
eps Car:Avior;gam Vel:Regor;iot Car:Aspidiske;bet Sco:Acrab;del Cap:Deneb Algedi;bet Aqr:Sadalsuud;alf Aqr:Sadalmelik;zet Leo:Adhafera;eps Gem:Mebsuta;mu Gem:Tejat
eps Cas:Segin;gam Boo:Seginus;bet Boo:Nekkar;zet Her:Rutilicus;gam Per:Gamma Persei;bet CMi:Gomeisa;eta CMa:Aludra;zet CMa:Furud;alf Mus:Alpha Muscae"""
name = {}
for e in re.split(r"[;\n]", NAMES):
    k, v = e.split(":")
    if k not in bay: raise SystemExit("no star for " + e)
    name[bay[k]] = v

# groups: what people see and call by name.  Lines are chains of Bayer letters, stars of other constellations carry theirs.
GROUPS = """The Big Dipper|UMa|eta-zet-eps-del-gam-bet-alf-del
Cassiopeia, the W|Cas|bet-alf-gam-del-eps
The Little Dipper|UMi|alf-del-eps-zet-bet-gam-eta-zet
Cepheus, the House|Cep|alf-bet-gam-iot-del-zet-alf,bet-iot
Head of the Dragon|Dra|bet-gam-ksi-nu-bet
Perseus|Per|eta-gam-alf-del-eps-zet,alf-kap-bet-rho
Auriga, the Pentagon|Aur|alf-bet-the-bet Tau-iot-alf
Taurus and the Hyades|Tau|bet-eps-del-gam-the-alf-zet,gam-lam
The Pleiades, Seven Sisters|Tau|17-20-eta-27-23-17
Orion|Ori|alf-gam-del-eps-zet-alf,del-bet-kap-zet
Gemini, the Twins|Gem|alf-tau-eps-mu-eta,bet-del-zet-gam,alf-bet
The Great Dog, with Sirius|CMa|bet-alf-omi02-del-eps,del-eta,eps-zet
The Little Dog, with Procyon|CMi|alf-bet
Leo and the Sickle|Leo|eps-mu-zet-gam-eta-alf-the-bet-del-gam
Virgo, with Spica|Vir|alf-the-gam-eta-bet,gam-del-eps
Bootes, the Kite|Boo|alf-eps-del-bet-gam-rho-alf-eta
The Northern Crown|CrB|the-bet-alf-gam-eps
Hercules, the Keystone|Her|pi-eta-zet-eps-pi,zet-bet,eps-del
Lyra, with Vega|Lyr|alf-zet-bet-gam-del-zet
Cygnus, the Northern Cross|Cyg|alf-gam-eta-bet,del-gam-eps-zet
Aquila, with Altair|Aql|gam-alf-bet,alf-del-zet,del-lam
Scorpius|Sco|bet-del-pi,del-sig-alf-tau-eps-mu01-eta-the-iot-kap-lam-ups
Sagittarius, the Teapot|Sgr|gam-del-eps-gam,del-lam-phi-sig-tau-zet-phi,zet-eps
The Great Square of Pegasus|Peg|alf-bet-alf And-gam-alf-zet-the-eps,bet-eta
Andromeda|And|alf-del-bet-gam,bet-mu-nu
Aries, the Ram|Ari|alf-bet-gam
Corvus, the Crow|Crv|gam-del-bet-eps-gam
Head and heart of Hydra|Hya|alf-iot-the-zet-eps-del-eta-sig
Libra, the Scales|Lib|sig-alf-bet-gam-alf
Ophiuchus|Oph|alf-bet-eta-zet-del-kap-alf
Capricornus|Cap|alf02-bet-ome-zet-del-gam-the-bet
Aquarius|Aqr|eps-bet-alf-gam-zet-eta,alf-lam-del
Fomalhaut|PsA|alf-eps
Cetus, the Whale|Cet|alf-gam-omi-zet-tau-bet-iot-eta-the-zet
Lepus, the Hare|Lep|alf-bet-eps-mu-alf,bet-gam-del-alf
Eridanus, the River|Eri|bet-nu-gam-del-eps-eta
Triangulum|Tri|alf-bet-gam-alf
Delphinus, the Dolphin|Del|eps-bet-alf-gam-del-bet
Southern Cross|Cru|alf-gam,bet-del
Centaurus and the Pointers|Cen|alf-bet-eps-gam-del,eps-zet-the,zet-eta
Carina, with Canopus|Car|alf-bet-ome-the-iot-eps
The False Cross|Vel|del-eps Car,kap-iot Car,del-kap
Grus, the Crane|Gru|gam-alf-bet-eps
Achernar and the south of the River|Eri|alf-chi-phi-kap
Phoenix|Phe|alf-bet-gam,bet-eps-alf
Southern Triangle|TrA|alf-bet-gam-alf
Pavo, the Peacock|Pav|alf-bet-del
Puppis, the Stern|Pup|zet-rho-ksi,zet-pi-nu,pi-sig
Lupus, the Wolf|Lup|alf-bet-del-gam-eta,alf-zet"""
flam = {}
for l in open(os.path.join(H, "data/bayer_IV27A.tsv"), encoding="utf-8"):
    p = [x.strip() for x in l.rstrip("\n").split("\t")]
    if len(p) >= 5 and p[0].isdigit() and int(p[0]) in stars and p[1]: flam[p[1] + " " + p[3]] = int(p[0])
groups, missing = [], []
order = sorted(stars, key=lambda h: stars[h]["m"])
idx = {h: i for i, h in enumerate(order)}
for g in GROUPS.split("\n"):
    n, c, chains = g.split("|")
    lines = []
    for ch in chains.split(","):
        row = []
        for s in ch.split("-"):
            k = s if " " in s else s + " " + c
            h = bay.get(k) or flam.get(k)
            if h is None: missing.append(k); continue
            row.append(idx[h])
        lines.append(row)
    groups.append([n, lines])
print("stars", len(order), "groups", len(groups), "not in the list (fainter than Hp 4.8):", missing)


def sep(a, b):
    r = math.radians
    return math.degrees(2 * math.asin(math.sqrt(math.sin(r(a["de"] - b["de"]) / 2) ** 2 + math.cos(r(a["de"])) * math.cos(r(b["de"])) * math.sin(r(a["ra"] - b["ra"]) / 2) ** 2)))


# alignment stars: named, brighter than Hp 3.1, nothing comparable within half a degree; alpha Centauri is left out (its orbit moves it)
targets = []
for h in order:
    s = stars[h]
    if h in name and s["m"] < 3.1 and not any(o != h and stars[o]["m"] < s["m"] + 3 and sep(s, stars[o]) < 0.5 for o in order):
        targets.append(idx[h])
rows = [[round(stars[h]["ra"], 6), round(stars[h]["de"], 6), round(stars[h]["pr"]), round(stars[h]["pd"]), round(stars[h]["m"], 2)] for h in order]
out = dict(epoch="J2000", stars=rows, names={idx[h]: v for h, v in name.items()}, groups=groups, targets=targets)
js = "/* made by build_catalog.py; do not edit.  Star positions: Hipparcos, the new reduction (van Leeuwen 2007, ESA). */\nvar GB16_CATALOG=" + json.dumps(out, separators=(",", ":")) + ";\n"
open(os.path.join(H, "catalog.js"), "w", encoding="ascii", newline="\n").write(js)
print("alignment stars", len(targets), "bytes", len(js))
