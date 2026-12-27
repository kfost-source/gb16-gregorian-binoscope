"""
apply_gb16_sws.py -- puts the GB-16's own code into a checked-out copy of the Smart Web Server and installs the calls to it.

    python apply_gb16_sws.py --sws <folder>            make the changes
    python apply_gb16_sws.py --sws <folder> --check    only say what would change

Written against Smart Web Server 2.11d (commit 8954eb74), as apply_gb16.py is for OnStepX.  Each change looks for text it expects to find exactly once; if a
later version has moved or changed it, the script stops without writing anything.  A tree that already has the changes gets the present files and is
otherwise left as it is.  The settings of config/SmartWebServer.Config.gb16.h have to be in the tree's Config.h already; apply_incoder.py is separate.

What it does:
  1  copies the files for the web server from firmware/gb16, the star alignment page and the partition table (partitions.csv) to the sketch's folder
  2  SmartWebServer.ino     gb16WifiStart() in place of wifiManager.init(); the star page; the event log; after www.begin() the login and the network page
  3  CmdServer.cpp          who may use the command ports
  4  Page.h, Page.cpp       the event log in the menu
"""
import argparse
import glob
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
MARK = "// GB-16"
EDITS = {
    "SmartWebServer.ino": [
        ('#include "src/pages/Pages.h"\n',
         '#include "src/pages/Pages.h"\n\n' + MARK + '\nbool gb16WifiStart(); void gb16LoginStart(); void gb16NetworkStart(); void gb16AlignWebStart(); bool gb16EventsStart(); void gb16EventsPoll();\n'),
        ('    wifiManager.init();\n', '    gb16WifiStart();                                       // GB-16: in place of wifiManager.init()\n'),
        ('  www.on("/net.htm", handleNetwork);\n',
         '  www.on("/net.htm", handleNetwork);\n  gb16AlignWebStart();                                     // GB-16\n'
         '  if (!gb16EventsStart()) { VLF("WRN: GB-16 event log partition not found"); }\n'
         '  else if (!tasks.add(1000, 0, true, 6, gb16EventsPoll, "gb16ev")) { VLF("WRN: GB-16 event log task not started"); }\n'),
        ('  www.begin();\n', '  www.begin();\n  gb16LoginStart(); gb16NetworkStart();                    // GB-16: only after www.begin()\n'),
    ],
    "src/lib/wifi/cmdServer/CmdServer.cpp": [
        ('  void CmdServer::handleClient() {\n', '  void CmdServer::handleClient() {\n    extern bool gb16CmdClientAllowed(WiFiClient &c);      // GB-16, gb16_sws_glue.cpp\n'),
        ('      cmdSvrClient = cmdSvr->available();\n',
         '      cmdSvrClient = cmdSvr->available();\n      if (cmdSvrClient && !gb16CmdClientAllowed(cmdSvrClient)) { cmdSvrClient.stop(); cmdSvrClient = WiFiClient(); }   // GB-16\n'),
    ],
    "src/pages/Page.h": [
        ('const char html_links_net_end[] PROGMEM = ">" L_PAGE_NETWORK "</a>";\n',
         'const char html_links_net_end[] PROGMEM = ">" L_PAGE_NETWORK "</a>";\nconst char html_links_gb16_log[] PROGMEM = "<a href=\'/log.htm\'>Log</a>";      // GB-16\n'),
    ],
    "src/pages/Page.cpp": [
        ('    data.concat(FPSTR(html_links_net_end));\n', '    data.concat(FPSTR(html_links_net_end));\n    data.concat(FPSTR(html_links_gb16_log));      // GB-16\n'),
    ],
}


class Stop(Exception):
    pass


def files():
    g = lambda *n: os.path.join(HERE, *n)
    r = sorted(glob.glob(g("gb16", "*_sws_glue.cpp"))) + [g("gb16", n) for n in ("gb16_misc.c", "gb16_evlog.c", "gb16_msg.c", "gb16_login.c", "gb16_core.h", "gb16_login.h")]
    return [(f, os.path.basename(f)) for f in r + [g("star_align", "out", "gb16_align_page.h")]] + [(g("config", "partitions_gb16.csv"), "partitions.csv")]


def apply(root, check=False):
    """Returns what was (or would be) done; raises Stop before anything is written."""
    config = os.path.join(root, "Config.h")
    if not os.path.isfile(config) or "GB16_EVLOG_PARTITION" not in open(config, encoding="utf-8", errors="replace").read():
        raise Stop("the settings of config/SmartWebServer.Config.gb16.h are not in the tree's Config.h")
    text, new = {}, {}
    for name in EDITS:
        path = os.path.join(root, name)
        if not os.path.isfile(path):
            raise Stop(f"{name}: not found")
        with open(path, encoding="utf-8", newline="") as f:
            text[name] = f.read()
    have = [MARK in t for t in text.values()]
    if any(have) and not all(have):
        raise Stop("some files are changed already and others are not: start from a fresh copy")
    if not all(have):
        for name, t in text.items():
            crlf = "\r\n" in t
            t = t.replace("\r\n", "\n")
            for old, put in EDITS[name]:
                if t.count(old) != 1:
                    raise Stop(f"{name}: expected exactly one {old.strip()!r}, found {t.count(old)}")
                t = t.replace(old, put)
            new[name] = t.replace("\n", "\r\n") if crlf else t
    elif "gb16EventsStart" not in text["SmartWebServer.ino"]:
        raise Stop("the tree has the calls of an earlier version, without the event log: start from a fresh copy")
    if not check:
        for name, t in new.items():
            with open(os.path.join(root, name), "w", encoding="utf-8", newline="") as f:
                f.write(t)
        for source, name in files():
            shutil.copyfile(source, os.path.join(root, name))
    return [f"changed {n}" for n in new] + [f"copied {len(files())} files"]


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--sws", required=True)
    a.add_argument("--check", action="store_true")
    a = a.parse_args()
    try:
        print("\n".join(("would have " if a.check else "") + x for x in apply(a.sws, a.check)))
    except Stop as e:
        raise SystemExit(f"nothing written: {e}")
