"""build.py -- joins page.html, catalog.js, engine.js, mount.js and app.js into one file, out/star_align.html, and packs it for the
ESP32 as out/gb16_align_page.h (gzip, in flash).   python build.py"""
import gzip, os, re
H = os.path.dirname(os.path.abspath(__file__)); rd = lambda n: open(os.path.join(H, n), encoding="utf-8").read()
t = re.sub(r"/\*INLINE (\S+)\*/", lambda m: rd(m.group(1)).replace("</script", "<\\/script"), rd("page.html"))
os.makedirs(os.path.join(H, "out"), exist_ok=True)
open(os.path.join(H, "out/star_align.html"), "w", encoding="utf-8", newline="\n").write(t)
z = gzip.compress(t.encode(), 9, mtime=0)
rows = [",".join(str(b) for b in z[i:i + 32]) for i in range(0, len(z), 32)]
open(os.path.join(H, "out/gb16_align_page.h"), "w", newline="\n").write("/* made by firmware/star_align/build.py; do not edit.  Send with Content-Encoding: gzip. */\n#include <stdint.h>\n"
    f"#define GB16_ALIGN_PAGE_LEN {len(z)}\nstatic const uint8_t GB16_ALIGN_PAGE[GB16_ALIGN_PAGE_LEN] = {{\n" + ",\n".join(rows) + "};\n")
print(len(t), "bytes, packed", len(z))
