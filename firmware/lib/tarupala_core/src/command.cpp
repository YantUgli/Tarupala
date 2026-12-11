#include "command.h"

namespace trp {

namespace {

bool is_space(char c) { return c == ' ' || c == '\t' || c == '\r' || c == '\n'; }

std::string trim(const std::string& s) {
  size_t b = 0, e = s.size();
  while (b < e && is_space(s[b])) ++b;
  while (e > b && is_space(s[e - 1])) --e;
  return s.substr(b, e - b);
}

bool starts_with(const std::string& s, const char* prefix) {
  return s.rfind(prefix, 0) == 0;
}

bool has_space(const std::string& s) {
  for (char c : s)
    if (is_space(c)) return true;
  return false;
}

bool printable(const std::string& s) {
  for (char c : s)
    if ((unsigned char)c < 0x20 || (unsigned char)c > 0x7e) return false;
  return true;
}

Command invalid(const std::string& why) {
  Command c;
  c.type = CommandType::Invalid;
  c.error = why;
  return c;
}

}  // namespace

bool valid_device_id(const std::string& id) {
  if (!starts_with(id, "TRP-")) return false;
  const size_t rest = id.size() - 4;
  if (rest < 2 || rest > 32) return false;
  for (size_t i = 4; i < id.size(); ++i) {
    const char c = id[i];
    if (!((c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '-')) return false;
  }
  return true;
}

Command parse_command(const std::string& raw) {
  const std::string line = trim(raw);
  if (line.empty()) return Command{};

  const size_t sp = line.find_first_of(" \t");
  const std::string name = line.substr(0, sp);
  const std::string args = sp == std::string::npos ? "" : trim(line.substr(sp));

  Command c;
  if (name == "status" || name == "send") {
    if (!args.empty()) return invalid(name + " tidak memakai argumen");
    c.type = name == "status" ? CommandType::Status : CommandType::Send;
    return c;
  }

  if (name == "wifi") {
    if (args.empty()) return invalid("pakai: wifi <ssid> <password>");
    const size_t s2 = args.find_first_of(" \t");
    std::string ssid = args.substr(0, s2);
    std::string pass = s2 == std::string::npos ? "" : trim(args.substr(s2));
    if (ssid.size() > 32 || !printable(ssid)) return invalid("ssid harus 1-32 karakter");
    // A password may contain spaces; everything after the ssid is the password.
    if (!pass.empty() && (pass.size() < 8 || pass.size() > 63))
      return invalid("password Wi-Fi harus 8-63 karakter (kosong untuk jaringan terbuka)");
    if (!printable(pass)) return invalid("password berisi karakter tidak sah");
    c.type = CommandType::Wifi;
    c.arg1 = ssid;
    c.arg2 = pass;
    return c;
  }

  if (name == "url") {
    std::string url = args;
    if (!(starts_with(url, "http://") || starts_with(url, "https://")))
      return invalid("url harus diawali http:// atau https://");
    if (has_space(url) || !printable(url)) return invalid("url tidak boleh berisi spasi");
    const size_t host_at = url.find("://") + 3;
    while (url.size() > host_at && url.back() == '/') url.pop_back();
    if (url.size() <= host_at || url[host_at] == '/') return invalid("url tanpa alamat server");
    if (url.size() > 128) return invalid("url terlalu panjang (maks 128)");
    c.type = CommandType::Url;
    c.arg1 = url;
    return c;
  }

  if (name == "id") {
    if (!valid_device_id(args)) return invalid("id harus cocok ^TRP-[A-Z0-9-]{2,32}$");
    if (starts_with(args, "TRP-SIM-"))
      return invalid("TRP-SIM-* khusus perangkat simulasi; papan fisik tidak boleh memakainya");
    c.type = CommandType::Id;
    c.arg1 = args;
    return c;
  }

  if (name == "key") {
    if (args.empty() || args.size() > 64 || has_space(args) || !printable(args))
      return invalid("key harus 1-64 karakter tanpa spasi");
    c.type = CommandType::Key;
    c.arg1 = args;
    return c;
  }

  return invalid("perintah tidak dikenal: " + name + " (status, wifi, url, id, key, send)");
}

}  // namespace trp
