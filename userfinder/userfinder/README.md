# USERFINDER - MADE BY BOSS

Finds a username on social media sites and prints the profile links.
Needs Python 3.7+ and an internet connection. No pip packages.

## Run
Unzip first, then open a terminal inside the `userfinder` folder.

**Windows:** install Python from python.org, then double-click `run.bat`
or type `.\run.bat`

**Termux:**

    pkg install python unzip
    termux-setup-storage
    cp ~/storage/downloads/userfinder.zip ~
    cd ~ && unzip userfinder.zip && cd userfinder
    sh run.sh

**Kali:**

    unzip userfinder.zip && cd userfinder
    sh run.sh

## Options
    <username>      search once, for example: sh run.sh john_doe
    -s, --save      save results to found_<username>.txt
    -t, --timeout   seconds per request (default 10)
    -w, --threads   parallel checks (default 10)
    --no-color      plain text output
    --no-splash     skip the intro animation
    --theme         cyber (default) or red

## Results
- `[+]` found: the site reports that the account exists
- `NOT SURE`: blocked, timed out or unreliable, so open the link
- `OPEN MANUALLY`: sites that are not checked automatically

A matching username does not prove it is the same person.
Use public information responsibly.

MADE BY BOSS
