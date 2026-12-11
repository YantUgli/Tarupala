#pragma once
#include <string>

namespace trp {

enum class CommandType { Empty, Status, Wifi, Url, Id, Key, Send, Invalid };

struct Command {
  CommandType type = CommandType::Empty;
  std::string arg1;   // ssid / url / id / key
  std::string arg2;   // wifi password (may be empty for an open network)
  std::string error;  // reason (Indonesian, for the Serial user) when Invalid
};

// Parses one Serial line (01 §6 + `send`). Leading/trailing whitespace and
// CR/LF are ignored. Values are validated here so the Arduino glue only stores
// what is returned:
//   status
//   wifi <ssid> [password]  ssid without spaces (limitation), 1..32 chars;
//                           password empty (open network) or 8..63 chars
//   url <http(s)://host...>  trailing slashes removed
//   id <TRP-...>             ^TRP-[A-Z0-9-]{2,32}$, TRP-SIM-* refused (K9)
//   key <key>                1..64 printable chars, no spaces
//   send                     send now (testing)
// There is deliberately no command to change counters or seq.
Command parse_command(const std::string& line);

bool valid_device_id(const std::string& id);

}  // namespace trp
