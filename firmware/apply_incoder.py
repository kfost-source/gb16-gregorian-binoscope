"""
apply_incoder.py -- adds the IncOder BiSS-C encoder type to a checked-out copy of OnStepX and of the OnStep Smart Web Server.

    python apply_incoder.py --onstepx <folder> --sws <folder>            make the changes
    python apply_incoder.py --onstepx <folder> --sws <folder> --check    only say what would change

Written against OnStepX 10.30b (commit 7a73235f) and SmartWebServer 2.11d (commit 8954eb74), both of 13 December 2026.
Each change looks for one line it expects to find exactly once.  If a later version of the firmware has moved or
changed that line, the script stops without writing anything, and the change has to be made by hand (they are listed
in README.md).  A tree that already has the changes is left as it is.

What it does, in both trees unless marked:
  1  copies incoder/IncOder.h and IncOder.cpp to src/lib/encoder/bissc/
  2  src/lib/Constants.h          new encoder type INCODER_BIS3 = 13, ENC_LAST 12 -> 13
  3  src/lib/encoder/EncoderBase.h  HAS_INCODER_BIS3, and that it is a BiSS-C encoder
  4  src/lib/encoder/Encoder.h    includes the new header
  5  OnStepX  src/telescope/mount/Mount.axis.cpp   creates the encoder object for axis 1 and 2 (servo axes)
  6  OnStepX  src/Config.defaults.h                counts it among the absolute encoders
  7  SWS      src/libApp/encoders/Encoders.h       counts it among the absolute encoders
  8  SWS      src/libApp/encoders/Encoders.cpp     includes the header, creates the encoder object for axis 1 and 2
"""
import argparse
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NEW = "INCODER_BIS3"


class Stop(Exception):
    pass


def edit(text, path, what, pattern, repl, count=1):
    """Replace the single match of a line pattern (or 'count' matches).  The replacement may use \\g<0>."""
    found = re.findall(pattern, text, flags=re.M)
    if len(found) != count:
        raise Stop(f"{path}: {what}: expected {count} line(s) matching /{pattern}/, found {len(found)}")
    return re.sub(pattern, repl, text, flags=re.M)


def constants(t, p):
    if re.search(r"^#define\s+" + NEW + r"\b", t, flags=re.M):
        return t
    if not re.search(r"^#define\s+ENC_LAST\s+12\b", t, flags=re.M):
        raise Stop(f"{p}: ENC_LAST is not 12: this version has other encoder types; give {NEW} the next free number by hand")
    t = edit(t, p, "the last encoder type", r"^#define\s+SERIAL_BRIDGE\s+12\b.*$",
             r"\g<0>\n#define INCODER_BIS3                13     // Celera Motion (Zettlex) IncOder, BiSS-C single turn (option BIS3)")
    return edit(t, p, "ENC_LAST", r"^(#define\s+ENC_LAST\s+)12\b", r"\g<1>13")


def encoder_base(t, p):
    if "HAS_INCODER_BIS3" in t:
        return t
    return edit(t, p, "the list of BiSS-C encoders", r"^#if defined\(HAS_AS37_H39B_B\) \|\| defined\(HAS_LIKA_ASC85\) \|\| defined\(HAS_JTW_24BIT\) \|\| defined\(HAS_JTW_26BIT\)[ \t]*$",
                "#if AXIS1_ENCODER == INCODER_BIS3 || AXIS2_ENCODER == INCODER_BIS3\n  #define HAS_INCODER_BIS3\n#endif\n\n"
                "#if defined(HAS_AS37_H39B_B) || defined(HAS_LIKA_ASC85) || defined(HAS_JTW_24BIT) || defined(HAS_JTW_26BIT) || defined(HAS_INCODER_BIS3)")


def encoder_h(t, p):
    if "bissc/IncOder.h" in t:
        return t
    return edit(t, p, "the include of the last BiSS-C driver", r'^#include "bissc/Asc85\.h"[ \t]*$', '\\g<0>\n#include "bissc/IncOder.h"')


def objects(t, p):
    """After the line that creates the Lika encoder object of an axis, the same for the IncOder."""
    if "IncOderBis3 encAxis1" in t:
        return t
    for n in (1, 2):
        t = edit(t, p, f"the encoder object of axis {n}", rf"^([ \t]*)LikaAsc85 encAxis{n}\(({n}), (AXIS{n}_ENCODER_A_PIN), (AXIS{n}_ENCODER_B_PIN)\);[ \t]*$",
                 rf"\g<0>\n  #elif AXIS{n}_ENCODER == INCODER_BIS3\n\g<1>IncOderBis3 encAxis{n}(\g<2>, \g<3>, \g<4>);")
    return t


def onstepx_defaults(t, p):
    if f"AXIS1_ENCODER == {NEW}" in t:
        return t
    for n in (1, 2):
        t = edit(t, p, f"the absolute encoders of axis {n}", rf"(AXIS{n}_ENCODER == JTW_26BIT \|\| AXIS{n}_ENCODER == LIKA_ASC85)( \|\| \\)[ \t]*$",
                 rf"\g<1> || AXIS{n}_ENCODER == INCODER_BIS3\g<2>")
    return t


def sws_encoders_h(t, p):
    if f"AXIS1_ENCODER == {NEW}" in t:
        return t
    for n in (1, 2):
        t = edit(t, p, f"the absolute encoders of axis {n}", rf"^([ \t]*AXIS{n}_ENCODER == LIKA_ASC85)[ \t]*$", rf"\g<1> || AXIS{n}_ENCODER == INCODER_BIS3")
    return t


def sws_encoders_cpp(t, p):
    if "bissc/IncOder.h" not in t:
        t = edit(t, p, "the include of the last BiSS-C driver", r'^([ \t]*)#include "\.\./\.\./lib/encoder/bissc/Jtw26\.h"[ \t]*$',
                 '\\g<0>\n\\g<1>#include "../../lib/encoder/bissc/IncOder.h"')
    return objects(t, p)


PLAN = {"onstepx": [("src/lib/Constants.h", constants), ("src/lib/encoder/EncoderBase.h", encoder_base), ("src/lib/encoder/Encoder.h", encoder_h),
                    ("src/telescope/mount/Mount.axis.cpp", objects), ("src/Config.defaults.h", onstepx_defaults)],
        "sws": [("src/lib/Constants.h", constants), ("src/lib/encoder/EncoderBase.h", encoder_base), ("src/lib/encoder/Encoder.h", encoder_h),
                ("src/libApp/encoders/Encoders.h", sws_encoders_h), ("src/libApp/encoders/Encoders.cpp", sws_encoders_cpp)]}


def apply(root, which, check=False, say=print):
    """Returns the list of files changed (or that would change).  Nothing is written unless every change can be made."""
    todo = []
    for rel, fn in PLAN[which]:
        path = os.path.join(root, *rel.split("/"))
        if not os.path.isfile(path):
            raise Stop(f"{path}: not found (is this the top folder of the {which} tree?)")
        raw = open(path, "rb").read()
        text = raw.decode("utf-8")
        nl = "\r\n" if "\r\n" in text else "\n"
        new = fn(text.replace("\r\n", "\n"), rel).replace("\n", nl)
        if new != text:
            todo.append((path, new, rel))
    dst = os.path.join(root, "src", "lib", "encoder", "bissc")
    if not os.path.isdir(dst):
        raise Stop(f"{dst}: not found")
    copies = [(os.path.join(HERE, "incoder", f), os.path.join(dst, f)) for f in ("IncOder.h", "IncOder.cpp")]
    copies = [(a, b) for a, b in copies if not os.path.isfile(b) or open(a, "rb").read() != open(b, "rb").read()]
    for path, new, rel in todo:
        say(("would change " if check else "changed ") + rel)
        if not check:
            open(path, "wb").write(new.encode("utf-8"))
    for a, b in copies:
        say(("would copy " if check else "copied ") + os.path.basename(a) + " to src/lib/encoder/bissc/")
        if not check:
            shutil.copyfile(a, b)
    if not todo and not copies:
        say(f"{which}: nothing to do, the changes are already there")
    return [rel for _, _, rel in todo] + [os.path.basename(a) for a, _ in copies]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--onstepx")
    ap.add_argument("--sws")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if not (a.onstepx or a.sws):
        ap.error("give --onstepx and/or --sws")
    try:
        for which, root in (("onstepx", a.onstepx), ("sws", a.sws)):
            if root:
                print(f"== {which}: {root}")
                apply(root, which, check=True, say=lambda s: None)          # first make sure every change can be made
                apply(root, which, check=a.check)
    except Stop as e:
        print("STOPPED, nothing written for this tree: " + str(e))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
