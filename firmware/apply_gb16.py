"""
apply_gb16.py -- puts the GB-16's own code into a checked-out copy of OnStepX and installs the calls to it.

    python apply_gb16.py --onstepx <folder>            make the changes
    python apply_gb16.py --onstepx <folder> --check    only say what would change

Written against OnStepX 10.30b (commit 7a73235f).  Each change looks for a line it expects to find exactly once; if a later version has moved or changed
it, the script stops without writing anything.  A tree that already has the changes gets the present files and is otherwise left as it is.

The settings of config/OnStepX.Config.gb16.h have to be in the tree's Config.h already.  The script checks that they are, and that the ten values which also
stand in gb16_core.h are the same in both (the plain C files see only gb16_core.h).

What it does:
  1  copies firmware/gb16 (without the files for the Smart Web Server) to src/gb16
  2  OnStepX.ino                      gb16Begin() before "telescope.ready = true"
  3  Telescope.command.cpp            the commands :XA (star alignment), :XM (last message), :XE (messages for the event log), :XD (bench diagnosis)
  4  Mount.cpp                        no motor on without gb16MotorsMayRun(); tracking rates through gb16RateHook()
  5  StepDir.cpp, StepDir.h           the same veto where the enable pin is written, and before the driver calibration at start
  6  Goto.cpp, Park.cpp, Home.cpp     every go-to and park from every source goes through gb16GotoRequest(); homing is refused; unpark takes the position from the encoders
  7  Goto.cpp                         no slew above SLEW_RATE_BASE_DESIRED (OnStepX lets the user double it)
  8  Guide.cpp, Guide.command.cpp     handset and guide commands ask first; :Q# also drops a go-to that waits for its warning
  9  Transform.cpp                    the star alignment's pointing model in place of OnStepX's
"""
import argparse
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "gb16")
TWICE = ["GB16_TL_KP", "GB16_TL_KI", "GB16_DEW_MARGIN_K", "GB16_DEW_OVER_K", "GB16_DEW_KP", "GB16_DEW_KI", "GB16_DEW_FAILSAFE_DUTY", "GB16_DEW_PERIOD_S",
         "GB16_FS_T_MIN_C", "GB16_FS_T_STEP_C"]


class Stop(Exception):
    pass


def after(text, path, line, add, count=1):
    """Insert 'add' after the only match of a whole line."""
    n = len(re.findall(line, text, flags=re.M))
    if n != count:
        raise Stop(f"{path}: expected {count} line(s) matching /{line}/, found {n}")
    return re.sub(line, lambda m: m.group(0) + "\n" + add, text, flags=re.M)


def swap(text, path, pattern, new, count=1):
    n = len(re.findall(pattern, text, flags=re.M))
    if n != count:
        raise Stop(f"{path}: expected {count} match(es) of /{pattern}/, found {n}")
    return re.sub(pattern, new, text, flags=re.M)


def include(text, path, inc):
    m = re.search(r'^#include .*$', text, flags=re.M)
    if not m:
        raise Stop(f"{path}: no #include found")
    return text[:m.end()] + f'\n#include "{inc}"      // GB-16' + text[m.end():]


def ino(t, p):
    t = include(t, p, "src/gb16/gb16_hooks.h")
    return swap(t, p, r"^( *)telescope\.ready = true;", r"\1gb16Begin();      // GB-16\n\1telescope.ready = true;")


def telescope_command(t, p):
    t = include(t, p, "../gb16/gb16_hooks.h")
    return after(t, p, r"^bool Telescope::command\([^)]*\) *\{ *$", "  if (gb16LinkCommand(reply, command, parameter, numericReply)) return true;      // GB-16")


def mount(t, p):
    t = include(t, p, "../../gb16/gb16_hooks.h")
    t = after(t, p, r"^ *if \(trackerFailed\) state = false; *$", "  if (state && !gb16MotorsMayRun()) state = false;      // GB-16: safety loop, stall stop, driver fault")
    for n in (1, 2):
        t = swap(t, p, rf"axis{n}\.setSynchronizedFrequency\((siderealToRadF\(f{n}\)\*SIDEREAL_RATIO_F\*site\.getSiderealRatio\(\))\);",
                 rf"axis{n}.setSynchronizedFrequency(gb16RateHook({n}, \1));      // GB-16")
    return t


def stepdir_cpp(t, p):
    t = include(t, p, "../../../../gb16/gb16_hooks.h")
    return after(t, p, r"^void StepDirMotor::enable\(bool state\) *\{ *$", "  if (state && axisNumber <= 2 && !gb16MotorsMayRun()) state = false;      // GB-16")


def stepdir_h(t, p):
    t = include(t, p, "../../../../gb16/gb16_hooks.h")
    return after(t, p, r"^ *if \(!ready \|\| driverEnableInhibited\) return; *$", "      if (axisNumber <= 2 && !gb16MotorsMayRun()) return;      // GB-16: it would switch the motor on for a second at every start")


def goto(t, p):
    t = include(t, p, "../../../gb16/gb16_hooks.h")
    # the first of the two definitions is the one for GOTO_FEATURE ON
    line = r"^CommandError Goto::request\(Coordinate coords, PierSideSelect pierSideSelect, bool native\) *\{ *$"
    m = re.search(line, t, flags=re.M)
    if not m or len(re.findall(line, t, flags=re.M)) != 2:
        raise Stop(f"{p}: Goto::request not found as expected")
    t = t[:m.end()] + """
  { // GB-16: Sun, limits, safety loop, anvil and the 2 s warning; then gb16_board_glue.cpp calls this function again, with -1 as the answer
    int g = native ? gb16GotoHook(coords.r, coords.d) : gb16HomeHook();
    if (g == 0) return CE_NONE;
    if (g > 0) return (CommandError)gb16HookError(g);
  }""" + t[m.end():]
    for n in (1, 2):
        t = swap(t, p, rf"(axis{n}\.setFrequencyMax\(\(\(1000000\.0F/usPerStepBase\)/axis{n}\.getStepsPerMeasure\(\)\))\*2\.0F\);", r"\1);      // GB-16: 2 deg/s at most (D-031), was twice the base rate")
    return t


def hook(cls, call):
    def f(t, p):
        t = include(t, p, "../../../gb16/gb16_hooks.h")
        return after(t, p, rf"^CommandError {cls}::request\(\) *\{{ *$", f"    {{ int g = {call}(); if (g == 0) return CE_NONE; if (g > 0) return (CommandError)gb16HookError(g); }}      // GB-16")
    return f


def park(t, p):
    t = hook("Park", "gb16ParkHook")(t, p)
    return after(t, p, r"^CommandError Park::restore\(bool withTrackingOn\) *\{ *$",
                 "    return gb16UnparkHook(withTrackingOn) ? CE_NONE : CE_SLEW_ERR_IN_STANDBY;      // GB-16")


def guide(t, p):
    t = include(t, p, "../../../gb16/gb16_hooks.h")
    return after(t, p, r"^CommandError Guide::validate\(int axis, GuideAction guideAction, bool pulseGuide\) *\{ *$",
                 "  if (guideAction == GA_HOME) return CE_SLEW_ERR_UNSPECIFIED;      // GB-16: no home switches\n"
                 "  { const int dir = guideAction == GA_FORWARD ? 1 : (guideAction == GA_REVERSE ? -1 : 0);\n"
                 "    if (!gb16GuideHook(axis, dir) || (guideAction == GA_SPIRAL && !gb16GuideHook(3 - axis, 0))) return CE_SLEW_ERR_IN_STANDBY; }      // GB-16")


def guide_command(t, p):
    t = include(t, p, "../../../gb16/gb16_hooks.h")
    return swap(t, p, r"^( *)if \(command\[0\] == 'Q'\) \{\n( *)if \(command\[1\] == 0\) \{", r"\1if (command[0] == 'Q') {\n\2if (command[1] == 0) {\n\2    gb16StopHook();      // GB-16")


def transform(t, p):
    t = include(t, p, "../../../gb16/gb16_hooks.h")
    for fn, call in (("observedPlaceToMount", "gb16ObservedToMount"), ("mountToObservedPlace", "gb16MountToObserved")):
        t = swap(t, p, rf"^(void Transform::{fn}\(Coordinate \*coord\) *\{{\n  #if ALIGN_MAX_NUM_STARS > 1\n    )if \(", rf"\1if (!{call}(&coord->z, &coord->a) && ")
        t = swap(t, p, rf"(!{call}\(&coord->z, &coord->a\) && )(coord->pierSide != PIER_SIDE_NONE)\) (.*)$", r"\1\2) \3      // GB-16")
        t = swap(t, p, rf"(!{call}\(&coord->z, &coord->a\) && .*\n  #else\n)    \(void\)\(\*coord\);", rf"\1    (void){call}(&coord->z, &coord->a);      // GB-16")
    return t


M = "src/telescope/mount/"
EDITS = [("OnStepX.ino", ino), ("src/telescope/Telescope.command.cpp", telescope_command), (M + "Mount.cpp", mount),
         ("src/lib/axis/motor/stepDir/StepDir.cpp", stepdir_cpp), ("src/lib/axis/motor/stepDir/StepDir.h", stepdir_h), (M + "goto/Goto.cpp", goto),
         (M + "park/Park.cpp", park), (M + "home/Home.cpp", hook("Home", "gb16HomeHook")), (M + "guide/Guide.cpp", guide),
         (M + "guide/Guide.command.cpp", guide_command), (M + "coordinates/Transform.cpp", transform)]


def values(text):
    return {n: float(v.rstrip("fF").strip("()").rstrip("fF")) for n, v in re.findall(r"^#define\s+(\w+)\s+(\(?-?[0-9.]+[fF]?\)?)(?=\s|$)", text, flags=re.M)}


def settings(config):
    """The settings must be in Config.h, and those that stand twice must agree."""
    core = values(open(os.path.join(SRC, "gb16_core.h"), encoding="utf-8").read())
    mine = values(config)
    for need in ("GB16_TRACK_LOOP", "GB16_SAFETY_LOOP", "GB16_STAR_ALIGN", "GB16_AZ_EN_PIN"):
        if not re.search(rf"^#define\s+{need}\b", config, flags=re.M):
            raise Stop(f"Config.h: {need} is missing: put in the settings of config/OnStepX.Config.gb16.h first")
    if re.search(r"^#define\s+AXIS[12]_COUNTS_PER_DEGREE\b", config, flags=re.M):
        raise Stop("Config.h: AXISn_COUNTS_PER_DEGREE is the MOTOR's steps per degree for OnStepX: take it out")
    for n in TWICE:
        if n not in core or n not in mine or abs(core[n] - mine[n]) > 1e-6:
            raise Stop(f"{n}: {mine.get(n)} in Config.h, {core.get(n)} in gb16_core.h: they must be the same")


def run(root, check=False, say=print):
    config = os.path.join(root, "Config.h")
    if not os.path.isfile(config):
        raise Stop(f"{root}: no Config.h: not an OnStepX tree")
    settings(open(config, encoding="utf-8", errors="surrogateescape").read())
    new = {}
    for rel, fn in EDITS:
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            raise Stop(f"{rel}: not found")
        raw = open(path, encoding="utf-8", errors="surrogateescape", newline="").read()
        text = raw.replace("\r\n", "\n")
        if "gb16_hooks.h" in text:
            say(f"  {rel}: already done"); continue
        out = fn(text, rel)
        new[path] = out.replace("\n", "\r\n") if "\r\n" in raw else out
        say(f"  {rel}: {'would change' if check else 'changed'}")
    files = sorted(f for f in os.listdir(SRC) if f.endswith((".c", ".cpp", ".h")) and "_sws_" not in f and not f.startswith("gb16_login"))
    if not check:                                             # nothing is written until every change has been found possible
        for path, text in new.items():
            with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
                f.write(text)
        os.makedirs(os.path.join(root, "src/gb16"), exist_ok=True)
        for f in files:
            shutil.copyfile(os.path.join(SRC, f), os.path.join(root, "src/gb16", f))
    say(f"  src/gb16: {len(files)} files")
    return files


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--onstepx", required=True); a.add_argument("--check", action="store_true"); a = a.parse_args()
    try:
        run(a.onstepx, a.check)
    except Stop as e:
        sys.exit(f"stopped, nothing written: {e}")
