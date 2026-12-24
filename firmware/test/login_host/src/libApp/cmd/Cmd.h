// a stand-in for Smart Web Server 2.11d, see ../../../../Arduino.h.  processCommand behaves as its source was read: old input is thrown away, at most 79
// characters are kept, the '#' stays, and it is true only when the last character is '#'.
#pragma once
#include "Arduino.h"
struct OnStepCmd { bool processCommand(const char *cmd, char *response, long timeOutMs); };
extern OnStepCmd onStep;
