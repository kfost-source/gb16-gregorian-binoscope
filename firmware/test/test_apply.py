"""
test_apply.py -- checks apply_incoder.py on small stand-ins for the firmware files.

The stand-ins hold the lines the script looks for, as they stood in OnStepX 10.30b and SmartWebServer 2.11d
(13 December 2026).  This shows that the script finds and changes those lines, changes nothing twice, and refuses a tree
it does not recognise.  It does not show that the changed firmware compiles: that needs the real trees and a compiler.

    python test_apply.py
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import apply_incoder as AP

CONSTANTS = """// servo encoder (must match Encoder library)
#define ENC_FIRST                   1
#define AB                          1      // AB quadrature encoder
#define LIKA_ASC85                  10     // Lika ASC85 BISS-C interface 25bit encoder (experimental)
#define KTECH_IME                   11     // KTech in motor encoder
#define SERIAL_BRIDGE               12     // serial bridge to encoders
#define ENC_LAST                    12
"""
ENCODER_BASE = """#if AXIS1_ENCODER == JTW_26BIT || AXIS2_ENCODER == JTW_26BIT
  #define HAS_JTW_26BIT
#endif

#if defined(HAS_AS37_H39B_B) || defined(HAS_LIKA_ASC85) || defined(HAS_JTW_24BIT) || defined(HAS_JTW_26BIT)
  #define HAS_BISS_C
#endif
"""
ENCODER_H = """// general purpose encoder class
#pragma once

#include "bissc/As37h39bb.h"
#include "bissc/Jtw24.h"
#include "bissc/Jtw26.h"
#include "bissc/Asc85.h"
#include "ktech/KTech.h"
"""
MOUNT_AXIS = """  #elif AXIS1_ENCODER == JTW_26BIT
    Jtw26 encAxis1(1, AXIS1_ENCODER_A_PIN, AXIS1_ENCODER_B_PIN);
  #elif AXIS1_ENCODER == LIKA_ASC85
    LikaAsc85 encAxis1(1, AXIS1_ENCODER_A_PIN, AXIS1_ENCODER_B_PIN);
  #elif AXIS1_ENCODER == KTECH_IME
    KTechIME encAxis1(1);
  #endif
  #elif AXIS2_ENCODER == LIKA_ASC85
    LikaAsc85 encAxis2(2, AXIS2_ENCODER_A_PIN, AXIS2_ENCODER_B_PIN);
  #elif AXIS2_ENCODER == KTECH_IME
    KTechIME encAxis2(2);
  #endif
"""
DEFAULTS = """#if defined(AXIS1_SERVO_PRESENT) && \\
    (AXIS1_ENCODER == AS37_H39B_B || AXIS1_ENCODER == JTW_24BIT || AXIS1_ENCODER == JTW_26BIT || AXIS1_ENCODER == LIKA_ASC85 || \\
     (AXIS1_ENCODER == SERIAL_BRIDGE && SERIAL_ENCODER_ABSOLUTE == ON))
  #define HAS_ABSOLUTE_ENCODER_SERVO_AXIS1
#endif

#if defined(AXIS2_SERVO_PRESENT) && \\
    (AXIS2_ENCODER == AS37_H39B_B || AXIS2_ENCODER == JTW_24BIT || AXIS2_ENCODER == JTW_26BIT || AXIS2_ENCODER == LIKA_ASC85 || \\
     (AXIS2_ENCODER == SERIAL_BRIDGE && SERIAL_ENCODER_ABSOLUTE == ON))
  #define HAS_ABSOLUTE_ENCODER_SERVO_AXIS2
#endif
"""
SWS_ENC_H = """#if AXIS1_ENCODER == AS37_H39B_B || AXIS1_ENCODER == JTW_24BIT || AXIS1_ENCODER == JTW_26BIT || \\
    AXIS1_ENCODER == LIKA_ASC85
  #define AXIS1_ENCODER_ABSOLUTE
#endif
#if AXIS2_ENCODER == AS37_H39B_B || AXIS2_ENCODER == JTW_24BIT || AXIS2_ENCODER == JTW_26BIT || \\
    AXIS2_ENCODER == LIKA_ASC85
  #define AXIS2_ENCODER_ABSOLUTE
#endif
"""
SWS_ENC_CPP = """  #include "../../lib/encoder/bissc/Asc85.h"
  #include "../../lib/encoder/bissc/Jtw24.h"
  #include "../../lib/encoder/bissc/Jtw26.h"

  #elif AXIS1_ENCODER == LIKA_ASC85
    LikaAsc85 encAxis1(1, AXIS1_ENCODER_A_PIN, AXIS1_ENCODER_B_PIN);
  #endif
  #elif AXIS2_ENCODER == LIKA_ASC85
    LikaAsc85 encAxis2(2, AXIS2_ENCODER_A_PIN, AXIS2_ENCODER_B_PIN);
  #endif
"""
TREES = {"onstepx": {"src/lib/Constants.h": CONSTANTS, "src/lib/encoder/EncoderBase.h": ENCODER_BASE, "src/lib/encoder/Encoder.h": ENCODER_H,
                     "src/telescope/mount/Mount.axis.cpp": MOUNT_AXIS, "src/Config.defaults.h": DEFAULTS},
         "sws": {"src/lib/Constants.h": CONSTANTS, "src/lib/encoder/EncoderBase.h": ENCODER_BASE, "src/lib/encoder/Encoder.h": ENCODER_H,
                 "src/libApp/encoders/Encoders.h": SWS_ENC_H, "src/libApp/encoders/Encoders.cpp": SWS_ENC_CPP}}
EXPECT = {"src/lib/Constants.h": ["#define INCODER_BIS3                13", "#define ENC_LAST                    13"],
          "src/lib/encoder/EncoderBase.h": ["#if AXIS1_ENCODER == INCODER_BIS3 || AXIS2_ENCODER == INCODER_BIS3\n  #define HAS_INCODER_BIS3\n#endif",
                                            "defined(HAS_JTW_26BIT) || defined(HAS_INCODER_BIS3)\n  #define HAS_BISS_C"],
          "src/lib/encoder/Encoder.h": ['#include "bissc/Asc85.h"\n#include "bissc/IncOder.h"\n#include "ktech/KTech.h"'],
          "src/telescope/mount/Mount.axis.cpp": ["  #elif AXIS1_ENCODER == INCODER_BIS3\n    IncOderBis3 encAxis1(1, AXIS1_ENCODER_A_PIN, AXIS1_ENCODER_B_PIN);\n  #elif AXIS1_ENCODER == KTECH_IME",
                                                 "  #elif AXIS2_ENCODER == INCODER_BIS3\n    IncOderBis3 encAxis2(2, AXIS2_ENCODER_A_PIN, AXIS2_ENCODER_B_PIN);\n  #elif AXIS2_ENCODER == KTECH_IME"],
          "src/Config.defaults.h": ["AXIS1_ENCODER == LIKA_ASC85 || AXIS1_ENCODER == INCODER_BIS3 || \\\n", "AXIS2_ENCODER == LIKA_ASC85 || AXIS2_ENCODER == INCODER_BIS3 || \\\n"],
          "src/libApp/encoders/Encoders.h": ["    AXIS1_ENCODER == LIKA_ASC85 || AXIS1_ENCODER == INCODER_BIS3\n  #define AXIS1_ENCODER_ABSOLUTE",
                                             "    AXIS2_ENCODER == LIKA_ASC85 || AXIS2_ENCODER == INCODER_BIS3\n  #define AXIS2_ENCODER_ABSOLUTE"],
          "src/libApp/encoders/Encoders.cpp": ['  #include "../../lib/encoder/bissc/Jtw26.h"\n  #include "../../lib/encoder/bissc/IncOder.h"\n',
                                               "  #elif AXIS1_ENCODER == INCODER_BIS3\n    IncOderBis3 encAxis1(1, AXIS1_ENCODER_A_PIN, AXIS1_ENCODER_B_PIN);\n  #endif",
                                               "  #elif AXIS2_ENCODER == INCODER_BIS3\n    IncOderBis3 encAxis2(2, AXIS2_ENCODER_A_PIN, AXIS2_ENCODER_B_PIN);\n  #endif"]}


def make(root, files, crlf=False):
    for rel, text in files.items():
        p = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))
    os.makedirs(os.path.join(root, "src", "lib", "encoder", "bissc"), exist_ok=True)


def main():
    results = []

    def check(name, ok):
        results.append(ok)
        print(("pass  " if ok else "FAIL  ") + name)
    quiet = lambda s: None
    with tempfile.TemporaryDirectory() as tmp:
        for which in ("onstepx", "sws"):
            for crlf in (False, True):
                root = os.path.join(tmp, which + ("_crlf" if crlf else ""))
                make(root, TREES[which], crlf)
                before = {rel: open(os.path.join(root, *rel.split("/")), "rb").read() for rel in TREES[which]}
                AP.apply(root, which, check=True, say=quiet)
                check(f"{which}{' (CR LF)' if crlf else ''}: --check writes nothing",
                      all(open(os.path.join(root, *rel.split("/")), "rb").read() == b for rel, b in before.items()))
                changed = AP.apply(root, which, say=quiet)
                ok = True
                for rel in TREES[which]:
                    t = open(os.path.join(root, *rel.split("/")), "rb").read().decode()
                    if crlf:
                        ok &= "\r\n" in t and "\n" not in t.replace("\r\n", "")
                        t = t.replace("\r\n", "\n")
                    ok &= all(e in t for e in EXPECT[rel])
                check(f"{which}{' (CR LF)' if crlf else ''}: every expected line is there, line ends kept", ok and len(changed) == len(TREES[which]) + 2)
                check(f"{which}{' (CR LF)' if crlf else ''}: driver files copied",
                      all(os.path.isfile(os.path.join(root, "src", "lib", "encoder", "bissc", f)) for f in ("IncOder.h", "IncOder.cpp")))
                check(f"{which}{' (CR LF)' if crlf else ''}: a second run changes nothing", AP.apply(root, which, say=quiet) == [])
        # a tree the script does not recognise: nothing may be written
        root = os.path.join(tmp, "newer")
        files = dict(TREES["onstepx"])
        files["src/lib/Constants.h"] = CONSTANTS.replace("#define ENC_LAST                    12", "#define OTHER_ENC                   13\n#define ENC_LAST                    13")
        make(root, files)
        before = {rel: open(os.path.join(root, *rel.split("/")), "rb").read() for rel in files}
        try:
            AP.apply(root, "onstepx", check=True, say=quiet)
            stopped = False
        except AP.Stop:
            stopped = True
        check("a newer tree with another encoder numbered 13 is refused, untouched",
              stopped and all(open(os.path.join(root, *rel.split("/")), "rb").read() == b for rel, b in before.items()))
        root = os.path.join(tmp, "moved")
        files = dict(TREES["sws"])
        files["src/libApp/encoders/Encoders.cpp"] = SWS_ENC_CPP.replace("LikaAsc85 encAxis2(2,", "LikaAsc85 encAxis2( 2,")
        make(root, files)
        try:
            AP.apply(root, "sws", check=True, say=quiet)
            stopped = False
        except AP.Stop:
            stopped = True
        check("a tree in which an expected line has changed is refused", stopped)
    print(f"\n{sum(results)} of {len(results)} checks pass")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
