// gb16_link_onstepx_glue.cpp -- the other end of the line: OnStepX on the mount computer hands ":XA...#" to the star alignment.
// Install: as the FIRST statement of Telescope::command (OnStepX, src/telescope/Telescope.command.cpp):
//     if (gb16LinkCommand(reply, command, parameter, numericReply)) return true;
// OnStepX (commit 7a73235f, read on 24 December 2026) has dropped spaces, refused more than 79 characters and split the command into two
// letters and the rest.  With numericReply false it sends the text and adds '#'.  Its reply buffer holds 80: 78 characters, '#', end.
// Run on a PC in ../star_align/tests/host/host.cpp; not compiled for the Teensy (H-FM-1).  GPL-3.0-or-later
#include <Arduino.h>
#if GB16_STAR_ALIGN == ON
void gb16AlignCommand(const char *cmd, char *reply, int n);  // gb16_align_onstepx_glue.cpp
bool gb16LinkCommand(char *reply, const char *command, const char *parameter, bool *numericReply) {
  if (command[0] != 'X' || command[1] != 'A') return false;
  gb16AlignCommand(parameter, reply, 79);
  for (char *p = reply; *p; p++) if (*p == '#') *p = ' ';    // it would end the answer
  *numericReply = false; return true;
}
#endif
