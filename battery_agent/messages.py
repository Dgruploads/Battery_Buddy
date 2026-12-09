"""Pre-written cheeky messages. {pct} is replaced with the battery percentage."""
import random

WARNING = [
    "Hey, {pct}% left. Your laptop is running on hopes and dreams. Find a charger.",
    "Battery at {pct}%. Remember when you promised to charge it earlier? Yeah. Me neither.",
    "{pct}% battery. Friendly reminder: chargers exist, and they are not shy.",
    "Your laptop is at {pct}% and starting to sweat. Plug it in before it gets dramatic.",
    "{pct}% left. Not an emergency yet, but your battery is giving main-character-in-a-thriller energy.",
    "Psst. {pct}% battery. Future you will thank present you for walking to the charger.",
    "Battery: {pct}%. I'd say 'I told you so', but it's too early. Give it a few more minutes.",
    "{pct}%! Your laptop wants me to tell you it's feeling a little peckish. Feed it electrons.",
    "Low battery: {pct}%. Your laptop would like a word, and by 'word' it means a cable.",
    "{pct}% left. Charge it now and you get to be the smug person who never panics. Tempting, right?",
]

FINAL = [
    "{pct}%. This is it. The final countdown. Plug in NOW or say goodbye to your unsaved work.",
    "Battery at {pct}%. Your laptop is writing its will. Save your files and find a charger.",
    "{pct}%!! Last call. Please charge it before everything goes dark.",
    "Final warning: {pct}% left. Your laptop is one deep breath from going dark. Plug in!",
    "{pct}% battery. Plot twist: the ending is a black screen. Prevent it. Charger. Now.",
    "{pct}%. I warned you at 30%. I'm not mad, just disappointed. And a little panicked. Charge it!",
    "Code red: {pct}%. Save your work, then plug in. Dramatic music is playing.",
    "{pct}% left. Your laptop says it enjoyed the time you spent together. Please don't make this goodbye.",
    "Rest in peace in {pct} percent, unless you plug in right now. Save your work!",
    "{pct}%. Even your laptop is begging at this point. Be a hero: plug it in.",
]


class MessagePicker:
    """Random messages without repeating the previous one for the same level."""

    def __init__(self, rng=None):
        self._rng = rng or random.Random()
        self._last = {}

    def pick(self, kind, percent):
        pool = WARNING if kind == "warning" else FINAL
        choices = [m for m in pool if m != self._last.get(kind)] or pool
        msg = self._rng.choice(choices)
        self._last[kind] = msg
        return msg.format(pct=int(round(percent)))
