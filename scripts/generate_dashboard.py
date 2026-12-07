import datetime
import html
import json
import os
import urllib.request

USERNAME = "AndrewJ1234"
TOKEN = os.environ.get("METRICS_TOKEN", "")


def fetch_github_stats():
    if not TOKEN:
        return {"contributions": "2,050+", "repos": "20+", "prs": "Active"}

    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
          }
        }
        repositories(ownerAffiliations: OWNER, isFork: false) {
          totalCount
        }
        pullRequests(states: MERGED) {
          totalCount
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": f"{USERNAME}-profile-dashboard",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        user = data["data"]["user"]
        contribs = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
        repos = user["repositories"]["totalCount"]
        prs = user["pullRequests"]["totalCount"]
        return {
            "contributions": f"{contribs:,}",
            "repos": str(repos),
            "prs": f"{prs:,}",
        }
    except Exception:
        return {"contributions": "2,050+", "repos": "20+", "prs": "Active"}


def build_svg(stats):
    updated = datetime.datetime.now(datetime.timezone.utc).strftime("%b %d, %Y")
    c = html.escape(stats["contributions"])
    r = html.escape(stats["repos"])
    p = html.escape(stats["prs"])

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 304" width="100%" role="img" aria-label="Andrew J Engineering Summary">
  <defs>
    <style>
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
    </style>
  </defs>

  <!-- Base Frame -->
  <rect x="0.5" y="0.5" width="839" height="303" rx="10" fill="#0D1117" stroke="#263241" />
  <rect x="28" y="0.5" width="784" height="2" rx="1" fill="#38BDF8" />

  <!-- Left Column: Identity & Shipped Work -->
  <text x="28" y="38" class="sans" font-size="20" font-weight="600" fill="#F0F6FC">Andrew J</text>
  <text x="122" y="38" class="mono" font-size="13" fill="#8B949E">@AndrewJ1234</text>

  <text x="28" y="63" class="sans" font-size="13.5" fill="#C9D1D9">Full-stack engineer building local-first desktop apps,</text>
  <text x="28" y="82" class="sans" font-size="13.5" fill="#C9D1D9">Chrome extensions, and developer tools.</text>

  <circle cx="33" cy="103" r="3.5" fill="#38BDF8" />
  <text x="44" y="107" class="sans" font-size="12.5" fill="#8B949E">Work profile: github.com/aj0000-droid</text>

  <line x1="28" y1="125" x2="500" y2="125" stroke="#263241" />

  <text x="28" y="147" class="sans" font-size="13" font-weight="600" fill="#F0F6FC">Selected work</text>

  <!-- Project 1: local-desk -->
  <rect x="28" y="158" width="472" height="58" rx="6" fill="#141B23" stroke="#263241" />
  <text x="40" y="179" class="sans" font-size="13.5" font-weight="600" fill="#F0F6FC">local-desk</text>
  <rect x="282" y="165" width="54" height="20" rx="4" fill="#0D1117" stroke="#263241" />
  <text x="309" y="179" text-anchor="middle" class="mono" font-size="10.5" fill="#8B949E">Tauri 2</text>
  <rect x="342" y="165" width="48" height="20" rx="4" fill="#0D1117" stroke="#263241" />
  <text x="366" y="179" text-anchor="middle" class="mono" font-size="10.5" fill="#8B949E">React</text>
  <rect x="396" y="165" width="92" height="20" rx="4" fill="#0D1117" stroke="#263241" />
  <text x="442" y="179" text-anchor="middle" class="mono" font-size="10.5" fill="#8B949E">TypeScript</text>
  <text x="40" y="202" class="sans" font-size="12" fill="#8B949E">All-in-one local-first macOS workspace: editor, terminal, notes, finance</text>

  <!-- Project 2: site_blocker -->
  <rect x="28" y="226" width="472" height="56" rx="6" fill="#141B23" stroke="#263241" />
  <text x="40" y="247" class="sans" font-size="13.5" font-weight="600" fill="#F0F6FC">site_blocker</text>
  <rect x="326" y="233" width="76" height="20" rx="4" fill="#0D1117" stroke="#263241" />
  <text x="364" y="247" text-anchor="middle" class="mono" font-size="10.5" fill="#8B949E">JavaScript</text>
  <rect x="408" y="233" width="80" height="20" rx="4" fill="#0D1117" stroke="#263241" />
  <text x="448" y="247" text-anchor="middle" class="mono" font-size="10.5" fill="#8B949E">Chrome Ext</text>
  <text x="40" y="269" class="sans" font-size="12" fill="#8B949E">Browser extension for distraction-free focus and site blocking</text>

  <!-- Column Divider -->
  <line x1="522" y1="24" x2="522" y2="282" stroke="#263241" />

  <!-- Right Column: Verified GitHub Activity & Stack -->
  <text x="544" y="38" class="sans" font-size="13" font-weight="600" fill="#F0F6FC">GitHub activity</text>

  <rect x="544" y="50" width="129" height="62" rx="6" fill="#141B23" stroke="#263241" />
  <text x="556" y="77" class="mono" font-size="18" font-weight="600" fill="#F0F6FC">{c}</text>
  <text x="556" y="98" class="sans" font-size="11.5" fill="#8B949E">Contributions (1y)</text>

  <rect x="683" y="50" width="129" height="62" rx="6" fill="#141B23" stroke="#263241" />
  <text x="695" y="77" class="mono" font-size="18" font-weight="600" fill="#F0F6FC">{r}</text>
  <text x="695" y="98" class="sans" font-size="11.5" fill="#8B949E">Repositories</text>

  <rect x="544" y="120" width="268" height="44" rx="6" fill="#141B23" stroke="#263241" />
  <text x="556" y="146" class="sans" font-size="12" fill="#8B949E">Merged pull requests</text>
  <text x="800" y="147" text-anchor="end" class="mono" font-size="14.5" font-weight="600" fill="#38BDF8">{p}</text>

  <text x="544" y="192" class="sans" font-size="13" font-weight="600" fill="#F0F6FC">Core stack</text>

  <rect x="544" y="204" width="84" height="26" rx="5" fill="#141B23" stroke="#263241" />
  <text x="586" y="221" text-anchor="middle" class="mono" font-size="11.5" fill="#C9D1D9">TypeScript</text>

  <rect x="636" y="204" width="58" height="26" rx="5" fill="#141B23" stroke="#263241" />
  <text x="665" y="221" text-anchor="middle" class="mono" font-size="11.5" fill="#C9D1D9">React</text>

  <rect x="702" y="204" width="66" height="26" rx="5" fill="#141B23" stroke="#263241" />
  <text x="735" y="221" text-anchor="middle" class="mono" font-size="11.5" fill="#C9D1D9">Tauri 2</text>

  <rect x="544" y="238" width="52" height="26" rx="5" fill="#141B23" stroke="#263241" />
  <text x="570" y="255" text-anchor="middle" class="mono" font-size="11.5" fill="#C9D1D9">Rust</text>

  <rect x="604" y="238" width="66" height="26" rx="5" fill="#141B23" stroke="#263241" />
  <text x="637" y="255" text-anchor="middle" class="mono" font-size="11.5" fill="#C9D1D9">Python</text>

  <rect x="678" y="238" width="60" height="26" rx="5" fill="#141B23" stroke="#263241" />
  <text x="708" y="255" text-anchor="middle" class="mono" font-size="11.5" fill="#C9D1D9">macOS</text>

  <text x="812" y="286" text-anchor="end" class="mono" font-size="10" fill="#6E7681">Updated {updated}</text>
</svg>
"""


if __name__ == "__main__":
    svg = build_svg(fetch_github_stats())
    with open("profile-dashboard.svg", "w", encoding="utf-8") as f:
        f.write(svg)
