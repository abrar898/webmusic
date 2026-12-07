"""Seed the app with demo artists, albums and playable songs.

All audio and artwork is generated here (simple synthesised loops and
gradient covers), so the demo has no licensing concerns and needs no
binary files in git.

Usage:  python manage.py seed_demo          (no-op if songs already exist)
        python manage.py seed_demo --reset  (wipe music data and reseed)
"""
import io
import math
import random
import struct
import wave
from datetime import date

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from music_app.models import Album, Artist, Category
from music_app.models import Song
from playlists.models import Playlist

RATE = 16000
SECONDS = 24

GENRES = {
    # name: (description, bpm, colours)
    "Lo-fi": ("Dusty beats to study and relax to.", 78, ("#7c3aed", "#f472b6")),
    "Electronic": ("Synths, arps and late-night drives.", 118, ("#0ea5e9", "#22d3ee")),
    "Jazz": ("Warm chords and late evenings.", 92, ("#b45309", "#fbbf24")),
    "Ambient": ("Slow textures for deep focus.", 60, ("#0f766e", "#5eead4")),
    "Pop": ("Bright hooks and big choruses.", 108, ("#e11d48", "#fb923c")),
}

ARTISTS = [
    ("Neon Harbor", "Synth duo writing soundtracks for cities that never sleep.", "Electronic"),
    ("Mira Vale", "Bedroom producer blending vinyl crackle with soft keys.", "Lo-fi"),
    ("The Quiet Hours", "A trio playing slow, spacious jazz for the small hours.", "Jazz"),
    ("Static Bloom", "Ambient textures built from field recordings and tape loops.", "Ambient"),
    ("Kofi Lane", "Sunny, hook-heavy pop with a soul undercurrent.", "Pop"),
]

ALBUMS = {
    "Neon Harbor": ("Afterglow Drive", date(2025, 9, 12)),
    "Mira Vale": ("Paper Moons", date(2025, 6, 3)),
    "The Quiet Hours": ("Blue Room Sessions", date(2024, 11, 22)),
    "Static Bloom": ("Low Tide", date(2025, 2, 14)),
    "Kofi Lane": ("Golden Hour", date(2025, 10, 1)),
}

SONGS = [
    ("Midnight Arcade", "Neon Harbor", ["Electronic"]),
    ("Chrome Skyline", "Neon Harbor", ["Electronic", "Pop"]),
    ("Glass Tunnels", "Neon Harbor", ["Electronic"]),
    ("Rainy Window", "Mira Vale", ["Lo-fi"]),
    ("Coffee & Pages", "Mira Vale", ["Lo-fi"]),
    ("Slow Sunday", "Mira Vale", ["Lo-fi", "Ambient"]),
    ("Smoke Rings", "The Quiet Hours", ["Jazz"]),
    ("Last Call Waltz", "The Quiet Hours", ["Jazz"]),
    ("Driftwood", "Static Bloom", ["Ambient"]),
    ("Northern Lights", "Static Bloom", ["Ambient"]),
    ("Sunday Best", "Kofi Lane", ["Pop"]),
    ("Paper Planes", "Kofi Lane", ["Pop", "Lo-fi"]),
]

# Chord progressions as semitone offsets from the root.
PROGRESSIONS = {
    "Lo-fi": [[0, 3, 7, 10], [5, 8, 12, 15], [-2, 2, 5, 9], [3, 7, 10, 14]],
    "Electronic": [[0, 3, 7], [-4, 0, 3], [-7, -3, 0], [-2, 2, 5]],
    "Jazz": [[0, 4, 7, 11], [2, 5, 9, 12], [-5, -1, 2, 5], [0, 4, 7, 9]],
    "Ambient": [[0, 7, 12, 16], [-3, 4, 9, 12], [5, 9, 12, 19], [0, 7, 14, 16]],
    "Pop": [[0, 4, 7], [7, 11, 14], [9, 12, 16], [5, 9, 12]],
}


def _freq(semitone, root=220.0):
    return root * 2 ** (semitone / 12)


def synth(genre, seed):
    """Return a short WAV loop in the style of the genre."""
    rnd = random.Random(seed)
    _, bpm, _ = GENRES[genre]
    prog = PROGRESSIONS[genre]
    root = 220.0 * 2 ** (rnd.choice([-5, -3, 0, 2]) / 12)
    beat = 60.0 / bpm
    total = RATE * SECONDS
    buf = [0.0] * total

    # Pad chords
    bar = beat * 4
    for i in range(int(SECONDS / bar) + 1):
        chord = prog[i % len(prog)]
        start = int(i * bar * RATE)
        length = int(bar * RATE)
        for n in chord:
            f = _freq(n, root)
            w = 2 * math.pi * f / RATE
            for t in range(length):
                idx = start + t
                if idx >= total:
                    break
                env = min(1.0, t / (0.25 * RATE)) * min(1.0, (length - t) / (0.25 * RATE))
                buf[idx] += 0.05 * env * (math.sin(w * t) + 0.3 * math.sin(2 * w * t))

    # Melody / arpeggio
    step = beat / (2 if genre in ("Electronic", "Pop") else 1)
    for i in range(int(SECONDS / step)):
        if genre == "Ambient" and rnd.random() < 0.6:
            continue
        chord = prog[int(i * step / bar) % len(prog)]
        n = rnd.choice(chord) + 12
        f = _freq(n, root)
        w = 2 * math.pi * f / RATE
        start = int(i * step * RATE)
        length = int(step * RATE * (2.5 if genre == "Ambient" else 0.9))
        decay = 4.0 if genre != "Ambient" else 1.2
        for t in range(length):
            idx = start + t
            if idx >= total:
                break
            env = math.exp(-decay * t / RATE) * min(1.0, t / 80)
            buf[idx] += 0.12 * env * math.sin(w * t)

    # Drums (kick + hat) for rhythmic genres
    if genre != "Ambient":
        for i in range(int(SECONDS / beat)):
            start = int(i * beat * RATE)
            if genre != "Jazz" or i % 2 == 0:
                for t in range(int(0.15 * RATE)):
                    idx = start + t
                    if idx >= total:
                        break
                    f = 50 + 80 * math.exp(-30 * t / RATE)
                    buf[idx] += 0.35 * math.exp(-18 * t / RATE) * math.sin(2 * math.pi * f * t / RATE)
            hat_start = start + int(beat * RATE / 2)
            for t in range(int(0.04 * RATE)):
                idx = hat_start + t
                if idx >= total:
                    break
                buf[idx] += 0.04 * math.exp(-80 * t / RATE) * (rnd.random() * 2 - 1)

    # Fade in/out and normalise
    fade = int(1.5 * RATE)
    for t in range(fade):
        buf[t] *= t / fade
        buf[total - 1 - t] *= t / fade
    peak = max(abs(s) for s in buf) or 1.0
    frames = b"".join(struct.pack("<h", int(32767 * 0.8 * s / peak)) for s in buf)

    out = io.BytesIO()
    with wave.open(out, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(RATE)
        wf.writeframes(frames)
    return out.getvalue()


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _font(size):
    for name in ("arialbd.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def cover(title, colours, seed, size=600, circle=False):
    """Gradient artwork with soft shapes and the title."""
    rnd = random.Random(seed)
    a, b = _hex(colours[0]), _hex(colours[1])
    img = Image.new("RGB", (size, size))
    px = img.load()
    for y in range(size):
        for x in range(size):
            t = (x + y) / (2 * size)
            px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(5):
        r = rnd.randint(size // 8, size // 2)
        cx, cy = rnd.randint(0, size), rnd.randint(0, size)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255, rnd.randint(25, 70)))
    layer = layer.filter(ImageFilter.GaussianBlur(size // 30))
    img = Image.alpha_composite(img.convert("RGBA"), layer)
    d = ImageDraw.Draw(img)
    if circle:
        initials = "".join(w[0] for w in title.split()[:2]).upper()
        f = _font(size // 3)
        bbox = d.textbbox((0, 0), initials, font=f)
        d.text(((size - bbox[2]) / 2, (size - bbox[3]) / 2 - bbox[1] / 2), initials, font=f, fill="white")
    else:
        f = _font(size // 11)
        d.text((size // 14, size - size // 14 - size // 11), title, font=f, fill="white")
    out = io.BytesIO()
    img.convert("RGB").save(out, "JPEG", quality=85)
    return out.getvalue()


class Command(BaseCommand):
    help = "Populate the app with demo music (generated audio and artwork)"

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true")

    def handle(self, *args, **opts):
        if opts["reset"]:
            Song.objects.all().delete()
            Album.objects.all().delete()
            Artist.objects.all().delete()
            Category.objects.all().delete()
            Playlist.objects.filter(user__username="demo").delete()
        elif Song.objects.exists():
            self.stdout.write("Songs already exist; skipping (use --reset to reseed).")
            return

        cats = {}
        for name, (desc, _, _) in GENRES.items():
            cats[name] = Category.objects.get_or_create(name=name, defaults={"description": desc})[0]

        artists, albums = {}, {}
        for i, (name, bio, genre) in enumerate(ARTISTS):
            art = Artist.objects.create(name=name, bio=bio)
            art.image.save(f"artist-{i}.jpg", ContentFile(cover(name, GENRES[genre][2], i, 400, circle=True)))
            artists[name] = art
            alb_name, rel = ALBUMS[name]
            alb = Album(name=alb_name, release_date=rel, artist=art)
            alb.cover_image.save(f"album-{i}.jpg", ContentFile(cover(alb_name, GENRES[genre][2], 100 + i)), save=False)
            alb.save()
            albums[name] = alb

        songs = []
        for i, (title, artist, genres) in enumerate(SONGS):
            g = genres[0]
            song = Song(title=title, artist=artists[artist], album=albums[artist], play_count=random.Random(i).randint(1200, 98000))
            song.image.save(f"song-{i}.jpg", ContentFile(cover(title, GENRES[g][2], 200 + i)), save=False)
            song.audio_file.save(f"song-{i}.wav", ContentFile(synth(g, i)), save=False)
            song.save()
            song.categories.set([cats[x] for x in genres])
            songs.append(song)
            self.stdout.write(f"  generated {title}")

        demo, created = User.objects.get_or_create(username="demo", defaults={"email": "demo@example.com"})
        if created:
            demo.set_unusable_password()
            demo.save()
        for name, desc, picks in [
            ("Focus Flow", "Low-key tracks for deep work.", [3, 4, 5, 8, 9]),
            ("Night Drive", "Synths for the open road.", [0, 1, 2, 10]),
            ("Sunday Morning", "Easy listening to start the day.", [6, 7, 10, 11]),
        ]:
            pl = Playlist.objects.create(name=name, description=desc, user=demo)
            pl.songs.set([songs[i] for i in picks])

        self.stdout.write(self.style.SUCCESS(f"Seeded {len(songs)} songs, {len(artists)} artists, 3 playlists."))
