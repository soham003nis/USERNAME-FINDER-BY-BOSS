
import argparse, json, os, random, re, shutil, string, sys, textwrap, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib import error, request

VALID = re.compile(r"^[A-Za-z0-9_.-]{2,30}$")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126.0 Safari/537.36"
FOUND, MISSING, UNSURE = "found", "missing", "unsure"


SITES = {
    "GitHub":     ("https://github.com/{}", None, "status"),
    "GitLab":     ("https://gitlab.com/{}", "https://gitlab.com/api/v4/users?username={}", "nonempty"),
    "Codeberg":   ("https://codeberg.org/{}", None, "status"),
    "Docker Hub": ("https://hub.docker.com/u/{}", "https://hub.docker.com/v2/users/{}/", "status"),
    "Dev.to":     ("https://dev.to/{}", "https://dev.to/api/users/by_username?url={}", "status"),
    "HackerNews": ("https://news.ycombinator.com/user?id={}", "https://hacker-news.firebaseio.com/v0/user/{}.json", "notnull"),
    "Keybase":    ("https://keybase.io/{}", None, "status"),
    "Reddit":     ("https://www.reddit.com/user/{}", "https://www.reddit.com/user/{}/about.json", "status"),
    "Mastodon":   ("https://mastodon.social/@{}", "https://mastodon.social/api/v1/accounts/lookup?acct={}", "status"),
    "Bluesky":    ("https://bsky.app/profile/{}.bsky.social", "https://public.api.bsky.app/xrpc/com.atproto.identity.resolveHandle?handle={}.bsky.social", "status"),
    "Telegram":   ("https://t.me/{}", None, "has:tgme_page_title"),
    "YouTube":    ("https://www.youtube.com/@{}", None, "status"),
    "Steam":      ("https://steamcommunity.com/id/{}", None, "has:actual_persona_name"),
    "Chess.com":  ("https://www.chess.com/member/{}", "https://api.chess.com/pub/player/{}", "status"),
    "Lichess":    ("https://lichess.org/@/{}", "https://lichess.org/api/user/{}", "status"),
    "Scratch":    ("https://scratch.mit.edu/users/{}", "https://api.scratch.mit.edu/users/{}", "status"),
    "SoundCloud": ("https://soundcloud.com/{}", None, "status"),
    "Vimeo":      ("https://vimeo.com/{}", None, "status"),
    "Flickr":     ("https://www.flickr.com/people/{}", None, "status"),
    "DeviantArt": ("https://www.deviantart.com/{}", None, "status"),
    "Behance":    ("https://www.behance.net/{}", None, "status"),
    "Dribbble":   ("https://dribbble.com/{}", None, "status"),
    "Linktree":   ("https://linktr.ee/{}", None, "status"),
    "About.me":   ("https://about.me/{}", None, "status"),
    "Last.fm":    ("https://www.last.fm/user/{}", None, "status"),
    "MyAnimeList":("https://myanimelist.net/profile/{}", None, "status"),
}

MORE = {
    "Medium": "https://medium.com/@{}", "Substack": "https://{}.substack.com",
    "Tumblr": "https://{}.tumblr.com", "Blogger": "https://{}.blogspot.com",
    "WordPress": "https://{}.wordpress.com", "Hashnode": "https://hashnode.com/@{}",
    "Replit": "https://replit.com/@{}", "Kaggle": "https://www.kaggle.com/{}",
    "HuggingFace": "https://huggingface.co/{}", "SourceForge": "https://sourceforge.net/u/{}/profile/",
    "ProductHunt": "https://www.producthunt.com/@{}", "Wattpad": "https://www.wattpad.com/user/{}",
    "Patreon": "https://www.patreon.com/{}", "Ko-fi": "https://ko-fi.com/{}",
    "BuyMeCoffee": "https://buymeacoffee.com/{}", "Gravatar": "https://gravatar.com/{}",
    "Letterboxd": "https://letterboxd.com/{}/", "Unsplash": "https://unsplash.com/@{}",
    "500px": "https://500px.com/p/{}", "Bandcamp": "https://{}.bandcamp.com",
    "Mixcloud": "https://www.mixcloud.com/{}/", "Itch.io": "https://{}.itch.io",
    "Newgrounds": "https://{}.newgrounds.com", "Instructables": "https://www.instructables.com/member/{}/",
    "Roblox": "https://www.roblox.com/user.aspx?username={}", "Speedrun": "https://www.speedrun.com/users/{}",
    "OpenCollective": "https://opencollective.com/{}", "Liberapay": "https://liberapay.com/{}",
    "Carrd": "https://{}.carrd.co", "LiveJournal": "https://{}.livejournal.com",
    "Pastebin": "https://pastebin.com/u/{}", "Disqus": "https://disqus.com/by/{}/",
    "SlideShare": "https://www.slideshare.net/{}", "Issuu": "https://issuu.com/{}",
    "Scribd": "https://www.scribd.com/{}", "ReverbNation": "https://www.reverbnation.com/{}",
    "Audiomack": "https://audiomack.com/{}", "Smule": "https://www.smule.com/{}",
    "Dailymotion": "https://www.dailymotion.com/{}", "Giphy": "https://giphy.com/{}",
    "Imgur": "https://imgur.com/user/{}", "ArtStation": "https://www.artstation.com/{}",
    "Trakt": "https://trakt.tv/users/{}", "AniList": "https://anilist.co/user/{}",
    "HackerRank": "https://www.hackerrank.com/profile/{}", "LeetCode": "https://leetcode.com/u/{}/",
    "TryHackMe": "https://tryhackme.com/p/{}", "Wikipedia": "https://en.wikipedia.org/wiki/User:{}",
}
SITES.update({name: (url, None, "status") for name, url in MORE.items()})

MANUAL = {
    "Instagram": "https://www.instagram.com/{}/",
    "Facebook":  "https://www.facebook.com/{}",
    "X/Twitter": "https://x.com/{}",
    "TikTok":    "https://www.tiktok.com/@{}",
    "Snapchat":  "https://www.snapchat.com/add/{}",
    "Threads":   "https://www.threads.net/@{}",
    "Pinterest": "https://www.pinterest.com/{}/",
    "LinkedIn":  "https://www.linkedin.com/in/{}",
    "Twitch":    "https://www.twitch.tv/{}",
    "VK":        "https://vk.com/{}",
    "Quora":     "https://www.quora.com/profile/{}",
    "Kick":      "https://kick.com/{}",
    "Rumble":    "https://rumble.com/user/{}",
    "ShareChat": "https://sharechat.com/profile/{}",
    "OK.ru":     "https://ok.ru/{}",
    "Weibo":     "https://weibo.com/n/{}",
    "Bilibili":  "https://search.bilibili.com/upuser?keyword={}",
    "Truth":     "https://truthsocial.com/@{}",
    "Gab":       "https://gab.com/{}",
    "Clubhouse": "https://www.clubhouse.com/@{}",
    "Likee":     "https://likee.video/@{}",
}

def _c(n):
    return "\033[38;5;%dm" % n


C = dict(f=_c(51), g=_c(46), y=_c(220), r=_c(196), b=_c(75), m=_c(201), c=_c(51),
         w=_c(231), d=_c(244), B="\033[1m", x="\033[0m")
RED_THEME = dict(f=_c(196), g=_c(231), y=_c(203), b=_c(167), m=_c(197), c=_c(196))
GRADIENT = [51, 45, 39, 33, 63, 99, 135, 171, 201]  
RED_GRADIENT = [196, 196, 160, 160, 124, 124, 160, 196, 196]
FANCY = False  

def setup_terminal(no_color):
    global FANCY
    try:
        "\u2588\u2550\u2554\u2591".encode(sys.stdout.encoding or "ascii")
        FANCY = True
    except (UnicodeError, LookupError):
        FANCY = False
    if os.name == "nt":
        os.system("")  
    try:
        sys.stdout.reconfigure(errors="replace")
    except AttributeError:
        pass
    if no_color or not sys.stdout.isatty():
        for k in C:
            C[k] = ""

def width():
    return max(20, min(shutil.get_terminal_size((60, 20)).columns - 1, 70))

LETTERS = {  
    "M": ("#   #", "## ##", "# # #", "#   #", "#   #"),
    "A": (" ### ", "#   #", "#####", "#   #", "#   #"),
    "D": ("#### ", "#   #", "#   #", "#   #", "#### "),
    "E": ("#####", "#    ", "#### ", "#    ", "#####"),
    "B": ("#### ", "#   #", "#### ", "#   #", "#### "),
    "Y": ("#   #", " # # ", "  #  ", "  #  ", "  #  "),
    "O": (" ### ", "#   #", "#   #", "#   #", " ### "),
    "S": (" ####", "#    ", " ### ", "    #", "#### "),
    " ": ("  ",) * 5,
          }

def big_text(cols, rows):
   
    def render(word):
        ink = "\u2588" if FANCY else "#"
        return [" ".join(LETTERS[ch][r] for ch in word).replace("#", ink) for r in range(5)]

    one = render("MADE BY BOSS")
    if cols > len(one[0]) and rows >= 5:
        return one
    words = [render(w) for w in ("MADE", "BY", "BOSS")]
    wide = max(len(w[0]) for w in words)
    if cols > wide and rows >= 17:
        stacked = []
        for w in words:
            stacked += ([" " * wide] if stacked else []) + [line.center(wide) for line in w]
        return stacked
    return ["MADE BY BOSS"]

def splash():
    if not sys.stdout.isatty():
        return
    cols, rows = shutil.get_terminal_size((60, 20))
    cols, rows = max(20, cols - 1), max(8, rows - 1)
    out = sys.stdout.write
    chars = "01ABCDEF#$%&@*<>/\\|=+"
    drops = [random.randint(-rows, 0) for _ in range(cols)]
    try:
        out("\033[?1049h\033[?25l\033[2J")
        end = time.time() + 3
        while time.time() < end:
            frame = []
            for x in range(0, cols, 2):
                y = drops[x]
                for dy, color in ((0, C["w"]), (1, C["c"]), (4, C["g"])):
                    if 0 <= y - dy < rows:
                        frame.append("\033[%d;%dH%s%s%s" % (y - dy + 1, x + 1, color, random.choice(chars), C["x"]))
                if 0 <= y - 9 < rows:
                    frame.append("\033[%d;%dH " % (y - 8, x + 1))
                drops[x] = y + 1 if y - 9 < rows else random.randint(-rows, 0)
            out("".join(frame))
            sys.stdout.flush()
            time.sleep(0.05)
        out("\033[2J")
        lines = big_text(cols, rows)
        wide = max(len(line) for line in lines)
        left = max(1, (cols - wide) // 2 + 1)
        top = max(1, (rows - len(lines)) // 2 + 1)
        for i in range(10):  
            for n, line in enumerate(lines):
                shown = line if i % 2 == 0 else " " * len(line)
                out("\033[%d;%dH%s%s%s" % (top + n, left, C["r"] + C["B"], shown, C["x"]))
            sys.stdout.flush()
            time.sleep(0.25)
    except KeyboardInterrupt:
        pass
    finally:
        out(C["x"] + "\033[?25h\033[?1049l")
        sys.stdout.flush()

CUSTOM_ART = [
    r"▀█▄▄▄▀█",
    r"  █   █",
    r"  █ ░ █            ▀▄▄▄▄▄▄▄▀     ▄▀▀█▀▀█▀▄▄     ▄▀▀█▀▀█▀▄▄          ▀▄▄▄ ▄▄▄▀   ▄▄▄▀    ▀▄▄▄",
    r"  █░▒░█           ██▓██▀██▓██   █ ░▒█  ▒█▓█░   █ ░▒█  ▒█▓█░        ██▓██ ██▓██  ██▓██  ██▓██",
    r"  █▒▓▒█░▀▀▀▀■▄   █▓▒▓     ▓▒▓█ █▒░▒░░  ▀░▀▀▀  █▒░▒░░  ▀░▀▀▀       █▓▒▓     ▓▒▓█   ▓▒▓▌▐▓▒▓",
    r"  █▓█▓█   ░░▒ ░  █▒░▒▓   ▓▒░▒█   ▀▀▀▀▀▄▄▄▄▄     ▀▀▀▀▀▄▄▄▄▄        █▒░▒▓   ▓▒░▒█   ▀░▒░▀▒░▀",
    r"  ██░█░   ▐▒▓░▌▌ █░ ░▓   ▓░ ░█  ▄▄▄▄▄  ▐░▓█▓█  ▄▄▄▄▄  ▐░▓█▓█      █░ ░▓   ▓░ ░█  ▓░ ░▌▐░ ░▓",
    r" ▄█░▒░▒   ▓▓ ▓▓   █ ░▒ ▄ ▒░ █  ▐▓▒░░▒▄ ▄▒░ █▀ ▐▓▒░░▒▄ ▄▒░ █▀       █ ░▒▄ ▄▒░ █  ▄▒░ ■  ■ ░▒▄",
    r" ▀▀▀▀▄▄▄▀▀▀▀▄     ▀▄▄▄■▄▄▄▀     ▀▀▀▀▄▄▄▄▀      ▀▀▀▀▄▄▄▄▀           ▀▄▄▄▄▄▄▄▀   ▄▄▄▀    ▀▄▄▄▄",
]

def box(lines, color):
    
    w = width()
    tl, tr, bl, br, h, v = "\u2554\u2557\u255a\u255d\u2550\u2551" if FANCY else "++++=|"
    print(C["f"] + tl + h * (w - 2) + tr)
    for line in lines:
        print(C["f"] + v + color + line[:w - 2].center(w - 2) + C["x"] + C["f"] + v)
    print(C["f"] + bl + h * (w - 2) + br + C["x"])

def banner():
    w = width()
  
    cols = shutil.get_terminal_size((60, 20)).columns - 1
    size = max(len(line) for line in CUSTOM_ART)
    print()
    if FANCY and cols >= size:
        pad = " " * max(0, (w - size) // 2)
        for i, line in enumerate(CUSTOM_ART):
            shade = _c(GRADIENT[i % len(GRADIENT)]) if C["x"] else ""
            print(pad + shade + C["B"] + line + C["x"])
    box(["USERNAME FINDER" if w >= 24 else "FINDER",
         "*** BOSS CREATION ***" if w >= 24 else "BY BOSS"], C["w"] + C["B"])

def fetch(url, timeout):
    """Return (status, body, final_url). status 0 means a network error."""
    req = request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    try:
        with request.urlopen(req, timeout=timeout) as res:
            return res.status, res.read(600000).decode("utf-8", "replace"), res.geturl()
    except error.HTTPError as e:
        return e.code, "", url
    except error.URLError as e:
        return 0, str(e.reason), url
    except Exception as e:
        return 0, str(e) or type(e).__name__, url

def probe(site, user, timeout):
    profile, api, rule = SITES[site]
    if "://{}." in profile and ("." in user or "_" in user):
        return MISSING, ""  
    status, body, final = fetch((api or profile).format(user), timeout)
    if status in (404, 410) or (site == "Bluesky" and status == 400):
        return MISSING, ""
    if status == 0:
        return UNSURE, "network: " + body[:40]
    if status != 200:
        return UNSURE, "blocked or limited (HTTP %d)" % status
    if re.search(r"/(login|signin|signup|challenge|consent)\b|consent\.", final):
        return UNSURE, "redirected to login/consent"
    if rule == "nonempty" or rule == "notnull":
        try:
            data = json.loads(body)
        except ValueError:
            return UNSURE, "unexpected reply"
        return (FOUND if data else MISSING), ""
    if rule.startswith("has:"):
        return (FOUND if rule[4:] in body else MISSING), ""
    if rule.startswith("lacks:"):
        return (MISSING if rule[6:] in body else FOUND), ""
    return FOUND, ""

def check(site, user, timeout):
    result, note = probe(site, user, timeout)
    if result == FOUND:
       
        fake = "zq" + "".join(random.choices(string.ascii_lowercase + string.digits, k=10))
        if probe(site, fake, timeout)[0] != MISSING:
            result, note = UNSURE, "could not confirm, open the link"
    return result, note

def progress(done, total):
    if not sys.stdout.isatty():
        return
    size = max(3, width() - 17)
    fill = size * done // total
    bar = C["g"] + ("\u2588" if FANCY else "#") * fill + C["d"] + ("\u2591" if FANCY else "-") * (size - fill)
    spin = "|/-\\"[done % 4]
    sys.stdout.write("\r%s%s %s %s%3d%% %d/%d%s " % (C["m"], spin, bar, C["c"], 100 * done // total, done, total, C["x"]))
    sys.stdout.flush()

def clear_line():
    if sys.stdout.isatty():
        sys.stdout.write("\r" + " " * (width() - 1) + "\r")

def scan(user, timeout, threads):
    print()
    say("[!] LOCKING ON TARGET / SCANNING: " + user, C["B"] + C["w"])
    print()
    say("[*] SCANNED BY BOSS", C["m"])
    results, start, total = {}, time.time(), len(SITES)
    pool = ThreadPoolExecutor(max_workers=threads)
    jobs = {pool.submit(check, s, user, timeout): s for s in SITES}
    try:
        progress(0, total)
        for n, job in enumerate(as_completed(jobs), 1):
            site = jobs[job]
            try:
                results[site] = job.result()
            except Exception as e:
                results[site] = (UNSURE, "error: %s" % e)
            clear_line()
            if results[site][0] == FOUND:
                entry("[+]", site, SITES[site][0].format(user), C["g"] + C["B"])
            progress(n, total)
    except KeyboardInterrupt:
        for job in jobs:
            job.cancel()
        raise
    finally:
        pool.shutdown(wait=False)
    clear_line()
    return results, time.time() - start

def discord_tip(user):
    return "In Discord: Friends > Add Friend > type: " + user.lower()

def say(text, color="", indent=""):
    """Print a message wrapped to the screen width."""
    for line in textwrap.wrap(text, width(), initial_indent=indent, subsequent_indent=indent):
        print(color + line + C["x"])

def header(title, color):
    print()
    box([title, "MADE BY BOSS"], color + C["B"])

def entry(mark, name, url, color):
    """One line if it fits, otherwise the link goes on its own line (never cut)."""
    left = "%s %-15s" % (mark, name)
    if len(left) + 1 + len(url) <= width():
        print(color + left + C["x"] + " " + url)
    else:
        print(color + "%s %s" % (mark, name) + C["x"])
        print("    " + url)

def report(user, results, secs):
    found = [s for s in SITES if results[s][0] == FOUND]
    unsure = [s for s in SITES if results[s][0] == UNSURE]
    if unsure:
        header("NOT SURE", C["y"])
        for s in unsure:
            entry("[?]", s, SITES[s][0].format(user), C["y"])
            say(results[s][1], C["d"], "    ")
    header("OPEN MANUALLY", C["b"])
    for s, url in MANUAL.items():
        entry("[>]", s, url.format(user), C["b"])
    header("DISCORD", C["m"])
    say(discord_tip(user), "", "  ")
    header("PROFILES FOUND: %d" % len(found), C["g"])
    for i, s in enumerate(found, 1):
        entry("%2d." % i, s, SITES[s][0].format(user), C["g"])
    if not found:
        say("No profile confirmed.", "", "  ")
    header("SUMMARY", C["r"])
    missing = len(SITES) - len(found) - len(unsure)
    for label, value, color in (("Found", len(found), C["g"] + C["B"]), ("Not sure", len(unsure), C["y"]),
                                ("Not found", missing, C["r"]), ("Seconds", round(secs, 1), C["w"])):
        print("  %s%-10s: %s%s" % (color, label, value, C["x"]))
    if len(unsure) == len(SITES):
        say("[!] Every check failed. Check your internet connection.", C["r"])
    say("Same username does not always mean same person.", C["d"])
    box(["MADE BY BOSS"], C["r"] + C["B"])

def save(user, results):
    name = "found_%s.txt" % user
    try:
        with open(name, "w", encoding="utf-8") as f:
            f.write("Username: %s\nMADE BY BOSS\n\n" % user)
            for s in SITES:
                if results[s][0] != MISSING:
                    f.write("[%s] %s: %s\n" % (results[s][0], s, SITES[s][0].format(user)))
            f.write("[manual] Discord: %s\n" % discord_tip(user))
            for s, url in MANUAL.items():
                f.write("[manual] %s: %s\n" % (s, url.format(user)))
            f.write("\nMADE BY BOSS\n")
        print("%s[+] Saved to %s%s" % (C["g"], os.path.abspath(name), C["x"]))
        say("MADE BY BOSS", C["m"])
    except OSError as e:
        print("%s[!] Could not save: %s%s" % (C["r"], e, C["x"]))

def run(user, args):
    user = user.strip().lstrip("@")
    if not VALID.match(user) or not any(ch.isalnum() for ch in user):
        say("[!] Use 2-30 characters: letters, numbers, _ . - (no spaces)", C["r"])
        return False
    results, secs = scan(user, args.timeout, args.threads)
    report(user, results, secs)
    if args.save:
        save(user, results)
    return True

def main():
    p = argparse.ArgumentParser(description="Find a username on social sites. MADE BY BOSS")
    p.add_argument("username", nargs="?", help="leave empty for interactive mode")
    p.add_argument("-s", "--save", action="store_true", help="save results to a text file")
    p.add_argument("-t", "--timeout", type=float, default=10, help="seconds per request (default 10)")
    p.add_argument("-w", "--threads", type=int, default=10, help="parallel checks (default 10)")
    p.add_argument("--no-color", action="store_true")
    p.add_argument("--theme", choices=["cyber", "red"], default="cyber", help="color theme")
    p.add_argument("--no-splash", action="store_true", help="skip the intro animation")
    args = p.parse_args()
    if args.timeout <= 0 or args.threads < 1:
        p.error("timeout and threads must be positive")
    if args.theme == "red":
        C.update(RED_THEME)
        GRADIENT[:] = RED_GRADIENT
    setup_terminal(args.no_color)
    if not args.no_splash:
        splash()
    banner()
    box(["AUTO SCAN : %d" % len(SITES), "MANUAL    : %d" % len(MANUAL),
         "SAVE      : %s" % ("ON " if args.save else "OFF"),
         "MADE BY BOSS"], C["c"])
    try:
        if args.username:
            sys.exit(0 if run(args.username, args) else 2)
        while True:
            user = input("\n%sBOSS@CREATION %s %s" % (C["m"] + C["B"], "[MADE BY BOSS]\nusername (q=quit) >", C["x"])).strip()
            if user.lower() in ("q", "quit", "exit"):
                break
            if user:
                run(user, args)
    except (KeyboardInterrupt, EOFError):
        print("\n" + C["y"] + "[!] Stopped." + C["x"])
        print(C["m"] + "Bye! - MADE BY BOSS" + C["x"])
        sys.stdout.flush()
        os._exit(130)  
    print(C["m"] + "Bye! - MADE BY BOSS" + C["x"])

if __name__ == "__main__":
    main()
