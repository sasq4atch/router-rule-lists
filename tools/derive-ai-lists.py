#!/usr/bin/env python3
"""Regenerate the non-Google lists; review Google AI allowlist explicitly."""
import ipaddress
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
def lines(path):
    return [s.strip() for s in (ROOT/path).read_text().splitlines() if s.strip() and not s.startswith("#")]
def write(path, items):
    (ROOT/path).write_text("\n".join(items)+"\n")

source = lines("germany-ai/ai-domains.txt")
google = set(lines("google-ai/google-ai-domains.txt"))
skip = {"clients6.google.com", "speechs3proto2-pa.googleapis.com", "eth0.me"}
if not google <= set(source):
    raise SystemExit("Curated Google AI list differs from source; review before regenerating.")
# Never automatically classify new Google infrastructure names as other AI.
google_suffixes = ("google.com", "googleapis.com", "gstatic.com", "google.dev",
                   "google", "goog", "googleusercontent.com", "withgoogle.com",
                   "googlevideo.com", "youtube.com", "ytimg.com")
unknown_google = [s for s in source if s not in google|skip and
                  any(s == suffix or s.endswith("."+suffix) for suffix in google_suffixes)]
if unknown_google:
    raise SystemExit("Review unclassified Google names: " + ", ".join(unknown_google))
domains = sorted(set(source)-google-skip)
with urlopen("https://www.gstatic.com/ipranges/goog.json", timeout=20) as r:
    prefixes = json.load(r)["prefixes"]
nets = [ipaddress.ip_network(x.get("ipv4Prefix") or x["ipv6Prefix"]) for x in prefixes]
# Preserve the known YouTube shared IP exceptions even if Google later changes
# the published ranges.
known = {f"172.217.{i}.4/32" for i in range(112,120)}
known |= {f"2001:4860:{i:x}:400::/128" for i in range(0x4840,0x4848)}
retain = []
shared = []
for item in lines("germany-ai/ai-ips.txt"):
    n = ipaddress.ip_network(item)
    if item in known or any(n.version == g.version and n.overlaps(g) for g in nets):
        shared.append(item)
        continue
    retain.append(item)
if not domains or not retain:
    raise SystemExit("Empty result; not writing.")
write("germany-ai/other-ai-domains.txt", domains)
write("germany-ai/other-ai-ips.txt", retain)
write("google-ai/shared-google-ips.txt", shared)
print(f"Google AI domains: {len(google)}, other AI domains: {len(domains)}, non-Google AI IPs: {len(retain)}")
