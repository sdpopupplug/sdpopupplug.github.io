# SD Pop-Up Plug

A free, phone-first weekly calendar of Black-owned pop-ups, makers markets and vendor events in San Diego. Every listing links to its host.

- `index.html`: the site (self-contained)
- `og-image.png`: social share image
- `tools/`: `events.json` plus `make_site.py`, which rebuilds `index.html`

Event submissions go through FormSubmit.

## events.json fields (the weekly refresh fills these for every new event)

Required: group, start, end, label, dow, mon, day, tag, tagClass, name, time, venue, hood, desc, host, url.
Also fill in for each event:
- `cats`: list from `Food`, `Fashion & Beauty`, `Art & Makers`, `Wellness`, `Family`. Use `[]` when none truly fit. Never guess.
- `free`: `true` only when the host's page says entry is free. Leave the key out when unsure.
- `startTime`: "HH:MM" 24h San Diego time, for the calendar buttons. Leave out for all-day or unknown start.
- `calEnd`: optional "YYYY-MM-DDTHH:MM" when the calendar entry should end at a different time than `end`.

Filter chips, the "Free" badge, and "This Weekend" come from these fields. Chips with no matching events hide themselves.
`python3 tools/make_site.py` prints a WARNING for any event missing `cats` or using an unknown category.
Copy lives in `tools/make_site.py`, so rebuilds keep it.
