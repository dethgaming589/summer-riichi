"""The outfits and colours everybody can wear.  The pictures are in outfits/."""
# id, name on screen, its usual colour
OUTFITS = [
    ("bomber", "Bomber Jacket", "#2f83b8"), ("dress", "Evening Dress", "#1f9a84"),
    ("aloha", "Aloha Shirt", "#d2433a"), ("sailor", "Sailor Uniform", "#2c958f"),
    ("hoodie", "Hoodie", "#7a58c8"), ("kimono", "Kimono", "#c83a5c"),
    ("suit", "Business Suit", "#2c3f78"), ("tee", "Star T-shirt", "#e86a2c"),
    ("turtle", "Turtleneck", "#3a7a58"), ("leather", "Leather Jacket", "#34323e"),
    ("varsity", "Varsity Jacket", "#a82434"), ("jersey", "Basketball Jersey", "#e8a020"),
    ("dashiki", "Dashiki", "#2458a8"), ("overalls", "Overalls", "#3c68a8"),
    ("track", "Tracksuit", "#1f9a5c"), ("tux", "Tuxedo", "#2a2834"),
    ("happi", "Festival Happi", "#2a5cb8"), ("puffer", "Puffer Jacket", "#e0582c"),
    ("flannel", "Flannel Shirt", "#b83434"), ("royal", "Royal Robe", "#8a2a8c"),
    ("barong", "Barong", "#efe0bc"), ("terno", "Terno Gown", "#d84a86"),
]
USUAL = {o[0]: o[2] for o in OUTFITS}
# the first choice means "the outfit's usual colour"
COLOURS = [None, "#d8323c", "#f07a28", "#f2c23c", "#3fae5a", "#22a0a0", "#3a78e0", "#8a50d8",
           "#f078b0", "#4a4654", "#f4f1ec", "#8a5a34"]
# what each character wears until you change it: (outfit, colour number)
DEFAULTS = {"you": ("bomber", 0), "reika": ("dress", 0), "goro": ("aloha", 0), "kaede": ("sailor", 0),
            "julian": ("varsity", 0), "maya": ("overalls", 0),
            "terrence": ("track", 0), "imani": ("dashiki", 0), "andre": ("hoodie", 0), "nia": ("jersey", 0),
            "dante": ("puffer", 0), "simone": ("turtle", 0), "miguel": ("leather", 0), "amihan": ("terno", 0),
            "ramon": ("barong", 0), "ligaya": ("tee", 0), "paolo": ("flannel", 0), "tala": ("happi", 0)}
WOMEN = "reika", "kaede", "maya", "imani", "nia", "simone", "amihan", "ligaya", "tala"
BODY = {name: "slim" if name in WOMEN else "wide" for name in DEFAULTS}
# everyone who can sit at the table: name and card colour
PEOPLE = {"you": ("Marcus", "#2c7fb0"), "reika": ("Reika", "#7d4fa8"), "goro": ("Goro", "#c2453a"),
          "kaede": ("Kaede", "#e07a2c"), "julian": ("Julian", "#2f8f5f"), "maya": ("Maya", "#c23f7c"),
          "terrence": ("Terrence", "#b8862c"), "imani": ("Imani", "#c8582c"), "andre": ("Andre", "#3f6ab8"),
          "nia": ("Nia", "#2c9a9a"), "dante": ("Dante", "#5a7a34"), "simone": ("Simone", "#a83c6c"),
          "miguel": ("Miguel", "#3858a8"), "amihan": ("Amihan", "#2f9a7c"), "ramon": ("Ramon", "#8a5a34"),
          "ligaya": ("Ligaya", "#d8703c"), "paolo": ("Paolo", "#4c8a4c"), "tala": ("Tala", "#6a4cb8")}
SEATS = ["you", "reika", "goro", "kaede"]     # who sits where to begin with


def colour_of(outfit, number):
    return COLOURS[number] or USUAL[outfit]


def seated(saved):
    """Turns a saved seating plan back into four different people."""
    if isinstance(saved, list) and len(saved) == 4 and all(isinstance(n, str) and n in PEOPLE for n in saved) \
            and len(set(saved)) == 4:
        return list(saved)
    return list(SEATS)


def checked(saved):
    """Turns saved choices back into a full, safe set."""
    out = dict(DEFAULTS)
    if isinstance(saved, dict):
        for name in out:
            pick = saved.get(name)
            if isinstance(pick, (list, tuple)) and len(pick) == 2 and pick[0] in USUAL \
                    and isinstance(pick[1], int) and 0 <= pick[1] < len(COLOURS):
                out[name] = (pick[0], pick[1])
    return out
