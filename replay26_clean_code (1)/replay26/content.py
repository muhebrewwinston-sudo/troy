"""Everything the film says. Edit this file to personalise the video.

Changing values here never requires touching animation code. After editing,
check a few frames with:  python3 render.py --stills
"""

BRAND = 'BitChord'
TITLE = 'Replay 26'
YEAR = '2026'

MINUTES = 48213
BIGGEST_DAY = '14 August'
BIGGEST_DAY_MONTH = 8          # 1-12
BIGGEST_DAY_NUMBER = 14
BIGGEST_DAY_MINUTES = 612
PEAK_HOUR = 23                 # 0-23

# Relative listening for each hour of the day (midnight first).
HOURS = [78, 56, 36, 20, 12, 10, 18, 40, 52, 46, 40, 42,
         55, 50, 44, 46, 55, 66, 70, 72, 78, 86, 94, 100]

# (name, percent, colour) - largest first.
GENRES = [('Indie Pop', 34, '#ff4d6d'), ('Afrobeats', 24, '#2f5bff'), ('Electronic', 18, '#ffc400'),
          ('R&B', 14, '#00b978'), ('Amapiano', 10, '#1c1b2e')]

# Number one first. "key" picks assets/artist_<key>.png.
ARTISTS = [('mara', 'Mara Vale', '#ed2c1b'), ('kofi', 'Kofi Lumen', '#08a69d'),
           ('ferries', 'The Night Ferries', '#2852df'), ('aya', 'Aya Sol', '#f5c400'),
           ('juno', 'Juno Park', '#09a85b')]
TOP_ARTIST_MINUTES = 6904

# Number one first. (title, artist, plays, cover key -> assets/cover_<key>.png)
SONGS = [('Glass Hours', 'Kofi Lumen', 212, 'glass'), ('Neon Tide', 'Mara Vale', 188, 'wave'),
         ('Monsoon', 'Aya Sol', 171, 'monsoon'), ('Ember', 'The Night Ferries', 154, 'ember'),
         ('Velvet', 'Juno Park', 139, 'velvet')]

# (short, long, song on repeat, colour)
MONTHS = [
    ('JAN', 'January', 'Neon Tide', '#ae0036'), ('FEB', 'February', 'Glass Hours', '#08a69d'),
    ('MAR', 'March', 'Ember', '#ed6508'), ('APR', 'April', 'Low Orbit', '#2a1a63'),
    ('MAY', 'May', 'Salt & Sun', '#f5c400'), ('JUN', 'June', 'Velvet', '#710044'),
    ('JUL', 'July', 'Monsoon', '#329bd4'), ('AUG', 'August', 'Paper Moon', '#eee9dc'),
    ('SEP', 'September', 'Wildfire', '#e82916'), ('OCT', 'October', 'Jade', '#54b900'),
    ('NOV', 'November', 'Afterglow', '#df5e91'), ('DEC', 'December', 'Static', '#12131c'),
]

TOTAL_SONGS = 1284
TOTAL_ALBUMS = 476
TOTAL_ARTISTS = 312
TOP_ALBUM = 'Low Orbit'
LISTENER_TYPE = 'Night owl'

CALL_TO_ACTION = 'Drop your #1 artist below'

# Derived values - no need to edit.
DAYS_NONSTOP = MINUTES / 1440
DAILY_AVERAGE = round(MINUTES / 365)
