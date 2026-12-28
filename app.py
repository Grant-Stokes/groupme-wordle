import datetime
import hashlib
import json
import os
import random
import sys
from pathlib import Path
from typing import Any

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

BOT_ID = os.environ.get("GROUPME_BOT_ID", "").strip()
STATE_PATH = Path(os.environ.get("WORDLE_STATE_PATH", "wordle_state.json"))
MAX_GUESSES = 6

WORDS = [
    # A
    "ABODE", "ABOVE", "ABUSE", "ACTOR", "ACUTE", "ADAPT", "ADMIT", "ADOPT", "ADULT", "AFTER",
    "AGAIN", "AGREE", "AHEAD", "ALARM", "ALBUM", "ALERT", "ALIEN", "ALIGN", "ALIKE", "ALIVE",
    "ALLOW", "ALONE", "ALONG", "ALTER", "AMBER", "AMONG", "ANGEL", "ANGER", "ANGLE", "ANGRY",
    "APART", "APPLE", "APPLY", "ARENA", "ARGUE", "ARISE", "ARMOR", "ARRAY", "ASIDE", "ASSET",
    "AUDIO", "AUDIT", "AVOID", "AWAKE", "AWARD", "AWARE",

    # B
    "BADGE", "BAKER", "BASIC", "BASIS", "BATCH", "BEACH", "BEARD", "BEAST", "BEGAN", "BEGIN",
    "BEING", "BELOW", "BENCH", "BIRTH", "BLACK", "BLADE", "BLAME", "BLANK", "BLAST", "BLAZE",
    "BLEED", "BLEND", "BLESS", "BLIND", "BLOCK", "BLOOD", "BLOOM", "BOARD", "BOAST", "BONUS",
    "BOOST", "BOUND", "BRAIN", "BRAND", "BRAVE", "BREAD", "BREAK", "BREED", "BRICK", "BRIDE",
    "BRIEF", "BRING", "BROAD", "BROKE", "BROWN", "BRUSH", "BUILD", "BUILT", "BUNCH", "BURST",
    "BUYER",

    # C
    "CABIN", "CABLE", "CAMEL", "CANDY", "CARGO", "CARRY", "CARVE", "CATCH", "CAUSE", "CEASE",
    "CHAIN", "CHAIR", "CHALK", "CHARM", "CHART", "CHASE", "CHEAP", "CHECK", "CHEEK", "CHEER",
    "CHESS", "CHEST", "CHIEF", "CHILD", "CHILL", "CHINA", "CHOIR", "CHORD", "CHOSE", "CIVIC",
    "CIVIL", "CLAIM", "CLAMP", "CLASH", "CLASS", "CLEAN", "CLEAR", "CLERK", "CLICK", "CLIFF",
    "CLIMB", "CLING", "CLOCK", "CLONE", "CLOSE", "CLOTH", "CLOUD", "COACH", "COAST", "COBRA",
    "COCOA", "COLON", "COLOR", "COMET", "COMIC", "CORAL", "COUNT", "COURT", "COVER", "CRACK",
    "CRAFT", "CRANE", "CRASH", "CRAWL", "CRAZY", "CREAM", "CREED", "CREEK", "CREEP", "CREST",
    "CRISP", "CROSS", "CROWD", "CROWN", "CRUDE", "CRUEL", "CRUSH", "CURVE", "CYCLE",

    # D
    "DAILY", "DAIRY", "DANCE", "DATED", "DEALT", "DEATH", "DEBUT", "DECAY", "DECOR", "DELAY",
    "DELTA", "DENSE", "DEPOT", "DEPTH", "DERBY", "DETER", "DEVIL", "DIARY", "DIGIT", "DIRTY",
    "DISCO", "DITCH", "DIVER", "DOING", "DONOR", "DOUBT", "DOZEN", "DRAFT", "DRAIN", "DRAMA",
    "DRANK", "DRAWN", "DREAM", "DRESS", "DRIED", "DRIFT", "DRILL", "DRINK", "DRIVE", "DROVE",
    "DYING",

    # E
    "EAGER", "EAGLE", "EARLY", "EARTH", "EATEN", "EBONY", "EIGHT", "ELBOW", "ELDER", "ELECT",
    "ELITE", "EMBER", "EMPTY", "ENEMY", "ENJOY", "ENTER", "ENTRY", "EQUAL", "EQUIP", "ERROR",
    "EVENT", "EVERY", "EXACT", "EXIST", "EXTRA",

    # F
    "FABLE", "FACET", "FAITH", "FALSE", "FANCY", "FATAL", "FAULT", "FAVOR", "FEAST", "FIBER",
    "FIELD", "FIERY", "FIFTH", "FIFTY", "FIGHT", "FINAL", "FIRST", "FIXED", "FLAME", "FLANK",
    "FLARE", "FLASH", "FLASK", "FLEET", "FLESH", "FLICK", "FLING", "FLINT", "FLOAT", "FLOCK",
    "FLOOD", "FLOOR", "FLORA", "FLOSS", "FLOUR", "FLOWN", "FLUID", "FLUNG", "FLUTE", "FOCAL",
    "FOCUS", "FOGGY", "FORCE", "FORGE", "FORTH", "FORTY", "FORUM", "FOUND", "FRAME", "FRANK",
    "FRAUD", "FRESH", "FRONT", "FROST", "FROWN", "FROZE", "FRUIT", "FULLY", "FUNNY",

    # G
    "GIANT", "GIVEN", "GLASS", "GLAZE", "GLEAM", "GLIDE", "GLOBE", "GLOOM", "GLORY", "GLOSS",
    "GLOVE", "GOING", "GRACE", "GRADE", "GRAIN", "GRAND", "GRANT", "GRAPE", "GRAPH", "GRASP",
    "GRASS", "GRAVE", "GRAVY", "GREAT", "GREED", "GREEN", "GREET", "GRIEF", "GRILL", "GRIND",
    "GRIPE", "GROAN", "GROOM", "GROSS", "GROUP", "GROVE", "GROWN", "GUARD", "GUESS", "GUEST",
    "GUIDE", "GUILD", "GUILT",

    # H
    "HABIT", "HANDY", "HAPPY", "HARDY", "HARSH", "HAVEN", "HEART", "HEAVY", "HEDGE", "HEIST",
    "HELLO", "HENCE", "HERON", "HINGE", "HOBBY", "HOIST", "HOLLY", "HOMER", "HONEY", "HONOR",
    "HORDE", "HORSE", "HOTEL", "HOUND", "HOUSE", "HUMAN", "HUMID", "HUMOR", "HURRY", "HYENA",

    # I
    "IDEAL", "IMAGE", "IMPLY", "INDEX", "INERT", "INFER", "INNER", "INPUT", "INSET", "IONIC",
    "IRONY", "ISSUE", "IVORY",

    # J
    "JELLY", "JEWEL", "JOINT", "JOKER", "JOLLY", "JUDGE", "JUICE", "JUICY", "JUMBO", "JUNTA",
    "JUROR",

    # K
    "KARMA", "KAYAK", "KEBAB", "KHAKI", "KIOSK", "KNACK", "KNEAD", "KNEEL", "KNELT", "KNIFE",
    "KNOCK", "KNOLL", "KNOWN",

    # L
    "LABEL", "LABOR", "LANCE", "LARGE", "LASER", "LATCH", "LATER", "LAUGH", "LAYER", "LEACH",
    "LEARN", "LEASE", "LEASH", "LEAST", "LEAVE", "LEDGE", "LEECH", "LEGAL", "LEMON", "LEMUR",
    "LEVEL", "LEVER", "LIGHT", "LILAC", "LIMIT", "LINEN", "LINER", "LINGO", "LINKS", "LIONS",
    "LISTS", "LIVER", "LLAMA", "LOBBY", "LOCAL", "LODGE", "LOGIC", "LOGIN", "LOOPY", "LOOSE",
    "LORRY", "LOSER", "LOTUS", "LOUSE", "LOVER", "LOWER", "LOYAL", "LUCID", "LUCKY", "LUMEN",
    "LUMPY", "LUNAR", "LUNCH", "LUNGE", "LUSTY", "LYING",

    # M
    "MACAW", "MACRO", "MADAM", "MAGIC", "MAGMA", "MAIZE", "MAJOR", "MAKER", "MANGO", "MANIA",
    "MANIC", "MANOR", "MAPLE", "MARCH", "MARSH", "MATCH", "MAYOR", "MEALY", "MEANT", "MEDAL",
    "MEDIA", "MEDIC", "MELON", "MERCY", "MERGE", "MERIT", "MERRY", "METAL", "METER", "METRO",
    "MICRO", "MIDST", "MIGHT", "MILKY", "MIMIC", "MINCE", "MINER", "MINOR", "MINUS", "MIRTH",
    "MISTY", "MIXED", "MODEL", "MODEM", "MOGUL", "MOIST", "MOLAR", "MONEY", "MONTH", "MOODY",
    "MOOSE", "MORAL", "MORON", "MORPH", "MOTEL", "MOTIF", "MOTOR", "MOTTO", "MOULD", "MOUNT",
    "MOUSE", "MOUTH", "MOVED", "MOVER", "MOVIE", "MOWER", "MUCKY", "MULCH", "MUMMY", "MURAL",
    "MUSHY", "MUSIC", "MUSKY", "MUSTY",

    # N
    "NAIVE", "NAKED", "NAVAL", "NAVEL", "NEEDY", "NEIGH", "NERVE", "NEVER", "NEWER", "NEWLY",
    "NEXUS", "NICER", "NICHE", "NIECE", "NIGHT", "NINJA", "NINTH", "NOBLE", "NOISE", "NOISY",
    "NOMAD", "NOOSE", "NORTH", "NOTCH", "NOTED", "NOVEL", "NUDGE", "NURSE", "NYLON", "NYMPH",

    # O
    "OAKEN", "OASIS", "OCCUR", "OCEAN", "OCTET", "ODDER", "ODDLY", "OFFAL", "OFFER", "OFTEN",
    "OILED", "OLDEN", "OLDER", "OLIVE", "OMEGA", "ONION", "ONSET", "OPERA", "OPTIC", "ORBIT",
    "ORDER", "ORGAN", "OTHER", "OUGHT", "OUNCE", "OUTER", "OUTGO", "OVARY", "OVATE", "OVERT",
    "OWNER", "OXIDE", "OZONE",

    # P
    "PADDY", "PAGAN", "PAINT", "PALER", "PALSY", "PANEL", "PANIC", "PANSY", "PAPAL", "PAPER",
    "PARER", "PARKA", "PARRY", "PARSE", "PARTY", "PASTA", "PASTE", "PASTY", "PATCH", "PATIO",
    "PATSY", "PATTY", "PAUSE", "PAYEE", "PAYER", "PEACE", "PEACH", "PEARL", "PECAN", "PEDAL",
    "PENAL", "PENCE", "PENNE", "PENNY", "PERCH", "PERIL", "PERKY", "PESKY", "PESTO", "PETAL",
    "PETTY", "PHASE", "PHONE", "PHONY", "PHOTO", "PIANO", "PICKY", "PIECE", "PIETY", "PIGGY",
    "PILOT", "PINCH", "PINEY", "PINKY", "PINTO", "PIOUS", "PIPER", "PIQUE", "PITCH", "PITHY",
    "PIVOT", "PIXEL", "PIXIE", "PIZZA", "PLACE", "PLAID", "PLAIN", "PLAIT", "PLANE", "PLANK",
    "PLANT", "PLATE", "PLAZA", "PLEAD", "PLEAT", "PLIED", "PLIER", "PLUCK", "PLUMB", "PLUME",
    "PLUMP", "PLUNK", "PLUSH", "POACH", "POEMS", "POETS", "POINT", "POISE", "POKER", "POLAR",
    "POLKA", "POLYP", "POOCH", "POPPY", "PORCH", "POSER", "POSIT", "POSSE", "POUCH", "POUND",
    "POUTY", "POWER", "PRANK", "PRAWN", "PREEN", "PRESS", "PRICE", "PRICK", "PRIDE", "PRIED",
    "PRIME", "PRIMO", "PRIMP", "PRINT", "PRIOR", "PRISM", "PRIVY", "PRIZE", "PROBE", "PRONE",
    "PRONG", "PROOF", "PROSE", "PROUD", "PROVE", "PROWL", "PROXY", "PRUDE", "PRUNE", "PSALM",
    "PUBIC", "PUDGY", "PUFFY", "PULPY", "PULSE", "PUNCH", "PUPIL", "PUPPY", "PUREE", "PURER",
    "PURGE", "PURSE", "PUSHY", "PUTTY", "PYGMY",

    # Q
    "QUACK", "QUAFF", "QUAIL", "QUAKE", "QUALM", "QUART", "QUASH", "QUASI", "QUEEN", "QUEER",
    "QUELL", "QUERY", "QUEST", "QUEUE", "QUICK", "QUIET", "QUILL", "QUILT", "QUIRK", "QUITE",
    "QUOTA", "QUOTE", "QUOTH",

    # R
    "RABBI", "RABID", "RACER", "RADAR", "RADII", "RADIO", "RAINY", "RAISE", "RAJAH", "RALLY",
    "RALPH", "RAMEN", "RANCH", "RANDY", "RANGE", "RAPID", "RARER", "RASPY", "RATIO", "RATTY",
    "RAVEN", "RAYON", "RAZOR", "REACH", "REACT", "READY", "REALM", "REARM", "REBAR", "REBEL",
    "REBUS", "REBUT", "RECAP", "RECUR", "RECUT", "REEDY", "REFER", "REFIT", "REGAL", "REHAB",
    "REIGN", "RELAX", "RELAY", "RELIC", "REMIT", "REMIX", "RENAL", "RENEW", "REPAY", "REPEL",
    "REPLY", "RERUN", "RESET", "RESIN", "RETCH", "RETRO", "RETRY", "REUSE", "REVEL", "REVUE",
    "RHINO", "RHYME", "RIDER", "RIDGE", "RIFLE", "RIGHT", "RIGID", "RIGOR", "RINSE", "RIPEN",
    "RIPER", "RISEN", "RISER", "RISKY", "RIVAL", "RIVER", "RIVET", "ROACH", "ROAST", "ROBIN",
    "ROBOT", "ROCKY", "RODEO", "ROGER", "ROGUE", "ROOMY", "ROOST", "ROTOR", "ROUGE", "ROUGH",
    "ROUND", "ROUSE", "ROUTE", "ROVER", "ROWDY", "ROWER", "ROYAL", "RUDDY", "RUDER", "RUGBY",
    "RULER", "RUMBA", "RUMOR", "RUPEE", "RURAL", "RUSTY",

    # S
    "SADLY", "SAFER", "SAINT", "SALAD", "SALON", "SALSA", "SALTY", "SALVE", "SALVO", "SANDY",
    "SANER", "SAPPY", "SASSY", "SATIN", "SATYR", "SAUCE", "SAUCY", "SAUNA", "SAUTE", "SAVOR",
    "SAVOY", "SAVVY", "SCALD", "SCALE", "SCALP", "SCALY", "SCAMP", "SCANT", "SCARE", "SCARF",
    "SCARY", "SCENE", "SCENT", "SCION", "SCOFF", "SCOLD", "SCONE", "SCOOP", "SCOPE", "SCORE",
    "SCORN", "SCOUR", "SCOUT", "SCOWL", "SCRAM", "SCRAP", "SCREE", "SCREW", "SCRUB", "SCRUM",
    "SCUBA", "SEDAN", "SEEDY", "SEGUE", "SEIZE", "SEMEN", "SENSE", "SEPIA", "SERIF", "SERUM",
    "SERVE", "SETUP", "SEVEN", "SEVER", "SEWER", "SHACK", "SHADE", "SHADY", "SHAFT", "SHAKE",
    "SHAKY", "SHALE", "SHALL", "SHALT", "SHAME", "SHANK", "SHAPE", "SHARD", "SHARE", "SHARK",
    "SHARP", "SHAVE", "SHAWL", "SHEAR", "SHEEN", "SHEEP", "SHEER", "SHEET", "SHEIK", "SHELF",
    "SHELL", "SHIED", "SHIFT", "SHINE", "SHINY", "SHIRE", "SHIRK", "SHIRT", "SHOAL", "SHOCK",
    "SHONE", "SHOOK", "SHOOT", "SHORE", "SHORN", "SHORT", "SHOUT", "SHOVE", "SHOWN", "SHOWY",
    "SHREW", "SHRUB", "SHRUG", "SHUCK", "SHUNT", "SHUSH", "SHYLY", "SIEGE", "SIEVE", "SIGHT",
    "SIGMA", "SILKY", "SILLY", "SINCE", "SINEW", "SINGE", "SINUS", "SIREN", "SISSY", "SIXTH",
    "SIXTY", "SKATE", "SKIER", "SKIFF", "SKILL", "SKIMP", "SKIRT", "SKULK", "SKULL", "SKUNK",
    "SLACK", "SLAIN", "SLANG", "SLANT", "SLASH", "SLATE", "SLEEK", "SLEEP", "SLEET", "SLEPT",
    "SLICE", "SLICK", "SLIDE", "SLIME", "SLIMY", "SLING", "SLINK", "SLOOP", "SLOPE", "SLOSH",
    "SLOTH", "SLUMP", "SLUNG", "SLUNK", "SLURP", "SLUSH", "SLYLY", "SMACK", "SMALL", "SMART",
    "SMASH", "SMEAR", "SMELL", "SMELT", "SMILE", "SMIRK", "SMITE", "SMITH", "SMOCK", "SMOKE",
    "SMOKY", "SMOTE", "SNACK", "SNAFU", "SNAIL", "SNAKE", "SNAKY", "SNARE", "SNARL", "SNEAK",
    "SNEER", "SNIDE", "SNIFF", "SNIPE", "SNOOP", "SNORE", "SNORT", "SNOUT", "SNOWY", "SNUCK",
    "SNUFF", "SOAPY", "SOBER", "SOGGY", "SOLAR", "SOLID", "SOLVE", "SONAR", "SONIC", "SOOTH",
    "SOOTY", "SORRY", "SOUND", "SOUTH", "SOWER", "SPACE", "SPADE", "SPANK", "SPARE", "SPARK",
    "SPASM", "SPAWN", "SPEAK", "SPEAR", "SPECK", "SPEED", "SPELL", "SPELT", "SPEND", "SPENT",
    "SPERM", "SPICE", "SPICY", "SPIED", "SPIEL", "SPIKE", "SPIKY", "SPILL", "SPILT", "SPINE",
    "SPINY", "SPIRE", "SPITE", "SPLAT", "SPLIT", "SPOIL", "SPOKE", "SPOOF", "SPOOK", "SPOOL",
    "SPOON", "SPORE", "SPORT", "SPOUT", "SPRAY", "SPREE", "SPRIG", "SPUNK", "SPURN", "SPURT",
    "SQUAD", "SQUAT", "SQUIB", "STACK", "STAFF", "STAGE", "STAID", "STAIN", "STAIR", "STAKE",
    "STALE", "STALK", "STALL", "STAMP", "STAND", "STANK", "STARE", "STARK", "START", "STASH",
    "STATE", "STAVE", "STEAD", "STEAK", "STEAL", "STEAM", "STEED", "STEEL", "STEEP", "STEER",
    "STEIN", "STERN", "STICK", "STIFF", "STILL", "STILT", "STING", "STINK", "STINT", "STOCK",
    "STOIC", "STOKE", "STOLE", "STOMP", "STONE", "STONY", "STOOD", "STOOL", "STOOP", "STORE",
    "STORK", "STORM", "STORY", "STOUT", "STOVE", "STRAP", "STRAW", "STRAY", "STRIP", "STRUT",
    "STUCK", "STUDY", "STUFF", "STUMP", "STUNG", "STUNK", "STUNT", "STYLE", "SUAVE", "SUGAR",
    "SUING", "SUITE", "SULKY", "SULLY", "SUMAC", "SUNNY", "SUPER", "SURER", "SURGE", "SURLY",
    "SUSHI", "SWAMI", "SWAMP", "SWARM", "SWASH", "SWATH", "SWEAR", "SWEAT", "SWEEP", "SWEET",
    "SWELL", "SWEPT", "SWIFT", "SWILL", "SWINE", "SWING", "SWIRL", "SWISH", "SWOON", "SWOOP",
    "SWORD", "SWORE", "SWORN", "SWUNG", "SYNOD", "SYRUP",

    # T
    "TABBY", "TABLE", "TABOO", "TACIT", "TACKY", "TAFFY", "TAINT", "TAKEN", "TAKER", "TALLY",
    "TALON", "TAMER", "TANGO", "TANGY", "TAPER", "TAPIR", "TARDY", "TAROT", "TASTE", "TASTY",
    "TATTY", "TAUNT", "TAWNY", "TEACH", "TEARY", "TEASE", "TEDDY", "TEETH", "TEMPO", "TENET",
    "TENOR", "TENSE", "TENTH", "TEPEE", "TEPID", "TERRA", "TERSE", "TESTY", "THANK", "THEFT",
    "THEIR", "THEME", "THERE", "THESE", "THETA", "THICK", "THIEF", "THIGH", "THING", "THINK",
    "THIRD", "THONG", "THORN", "THOSE", "THREE", "THREW", "THROB", "THROW", "THRUM", "THUMB",
    "THUMP", "THYME", "TIARA", "TIBIA", "TIDAL", "TIGER", "TIGHT", "TILDE", "TIMER", "TIMID",
    "TIPSY", "TITAN", "TITHE", "TITLE", "TOAST", "TODAY", "TODDY", "TOKEN", "TONAL", "TONGA",
    "TONIC", "TOOTH", "TOPAZ", "TOPIC", "TORCH", "TORSO", "TORUS", "TOTAL", "TOTEM", "TOUCH",
    "TOUGH", "TOWEL", "TOWER", "TOXIC", "TOXIN", "TRACE", "TRACK", "TRACT", "TRADE", "TRAIL",
    "TRAIN", "TRAIT", "TRAMP", "TRASH", "TRAWL", "TREAD", "TREAT", "TREND", "TRIAD", "TRIAL",
    "TRIBE", "TRICE", "TRICK", "TRIED", "TRIPE", "TRITE", "TROLL", "TROOP", "TROPE", "TROUT",
    "TROVE", "TRUCE", "TRUCK", "TRUER", "TRULY", "TRUMP", "TRUNK", "TRUSS", "TRUST", "TRUTH",
    "TRYST", "TUBAL", "TUBER", "TULIP", "TULLE", "TUMOR", "TUNIC", "TURBO", "TURFS", "TUTOR",
    "TWANG", "TWEAK", "TWEED", "TWEET", "TWICE", "TWIGS", "TWINE", "TWIRL", "TWIST", "TYING",

    # U
    "UDDER", "ULCER", "ULTRA", "UMBRA", "UNCLE", "UNCUT", "UNDER", "UNDID", "UNDUE", "UNFED",
    "UNFIT", "UNIFY", "UNION", "UNITE", "UNITY", "UNLIT", "UNMET", "UNSET", "UNTIE", "UNTIL",
    "UNWED", "UNZIP", "UPPER", "UPSET", "URBAN", "URINE", "USAGE", "USHER", "USING", "USUAL",
    "USURP", "UTILE", "UTTER",

    # V
    "VAGUE", "VALET", "VALID", "VALOR", "VALUE", "VALVE", "VAPID", "VAPOR", "VAULT", "VAUNT",
    "VEGAN", "VENOM", "VENUE", "VERGE", "VERSE", "VERVE", "VIDEO", "VIGOR", "VILLA", "VINYL",
    "VIOLA", "VIPER", "VIRAL", "VIRUS", "VISIT", "VISOR", "VISTA", "VITAL", "VIVID", "VIXEN",
    "VOCAL", "VODKA", "VOGUE", "VOICE", "VOILA", "VOMIT", "VOTER", "VOUCH", "VOWEL", "VYING",

    # W
    "WACKY", "WAFER", "WAGER", "WAGON", "WAIST", "WAIVE", "WALTZ", "WARTY", "WASTE", "WATCH",
    "WATER", "WAVER", "WAXEN", "WEARY", "WEAVE", "WEDGE", "WEEDY", "WEIGH", "WEIRD", "WELCH",
    "WELSH", "WENCH", "WHACK", "WHALE", "WHARF", "WHEAT", "WHEEL", "WHELP", "WHERE", "WHICH",
    "WHIFF", "WHILE", "WHINE", "WHINY", "WHIRL", "WHISK", "WHITE", "WHOLE", "WHOOP", "WHOSE",
    "WIDEN", "WIDER", "WIDOW", "WIDTH", "WIELD", "WIGHT", "WILLY", "WIMPY", "WINCH", "WINDY",
    "WISER", "WISPY", "WITCH", "WITTY", "WOKEN", "WOMAN", "WOMEN", "WOODY", "WOOER", "WOOLY",
    "WOOZY", "WORDY", "WORLD", "WORRY", "WORSE", "WORST", "WORTH", "WOULD", "WOUND", "WOVEN",
    "WRACK", "WRATH", "WREAK", "WRECK", "WREST", "WRING", "WRIST", "WRITE", "WRONG", "WROTE",
    "WRUNG", "WRYLY",

    # Y
    "YACHT", "YEARN", "YEAST", "YIELD", "YOUNG", "YOUTH",

    # Z
    "ZEBRA", "ZESTY", "ZONAL",
]


def log(msg: str) -> None:
    print(msg, file=sys.stdout, flush=True)


def today_str() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")


def target_for_date(date_str: str) -> str:
    digest = hashlib.sha256(date_str.encode("utf-8")).hexdigest()
    idx = int(digest, 16) % len(WORDS)
    return WORDS[idx]


def pick_new_target(exclude: str | None = None) -> str:
    choices = [w for w in WORDS if w != exclude] if exclude else WORDS
    return random.choice(choices)


def default_state(date_str: str, round_num: int = 1, target: str | None = None) -> dict[str, Any]:
    return {
        "date": date_str,
        "round": round_num,
        "target": target or target_for_date(date_str),
        "guesses": [],  # list of {"player": str, "guess": str, "tiles": str}
        "solved_by": None,
        "game_over": False,
    }


def load_state() -> dict[str, Any]:
    today = today_str()
    if not STATE_PATH.exists():
        state = default_state(today)
        save_state(state)
        return state

    try:
        raw = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        log(f"[STATE READ ERROR] {exc!r} — resetting state")
        state = default_state(today)
        save_state(state)
        return state

    if raw.get("date") != today:
        state = default_state(today)
        save_state(state)
        return state

    raw.setdefault("round", 1)
    return raw


def save_state(state: dict[str, Any]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = STATE_PATH.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    tmp_path.replace(STATE_PATH)


def score_guess(guess: str, target: str) -> str:
    """Two-pass Wordle scoring so duplicate letters are counted accurately."""
    result = ["⬜"] * 5
    remaining: dict[str, int] = {}

    # Pass 1: exact matches (greens)
    for i in range(5):
        if guess[i] == target[i]:
            result[i] = "🟩"
        else:
            ch = target[i]
            remaining[ch] = remaining.get(ch, 0) + 1

    # Pass 2: misplaced matches (yellows)
    for i in range(5):
        if result[i] == "🟩":
            continue
        ch = guess[i]
        if remaining.get(ch, 0) > 0:
            result[i] = "🟨"
            remaining[ch] -= 1

    return "".join(result)


def letter_summary(guesses: list[dict[str, Any]]) -> dict[str, list[str]]:
    status: dict[str, str] = {}
    priority = {"⬜": 1, "🟨": 2, "🟩": 3}

    for entry in guesses:
        word = entry.get("guess", "")
        tiles = list(entry.get("tiles", ""))
        for ch, tile in zip(word, tiles):
            if tile not in priority:
                continue
            if priority[tile] > priority.get(status.get(ch, ""), 0):
                status[ch] = tile

    return {
        "greens": sorted(k for k, v in status.items() if v == "🟩"),
        "yellows": sorted(k for k, v in status.items() if v == "🟨"),
        "ruled_out": sorted(k for k, v in status.items() if v == "⬜"),
        "all_used": sorted(status.keys()),
    }


def format_letters(guesses: list[dict[str, Any]]) -> str:
    if not guesses:
        return "No letters used yet this round."

    summary = letter_summary(guesses)
    parts = ["Letters used:"]
    if summary["greens"]:
        parts.append("🟩 " + ", ".join(summary["greens"]))
    if summary["yellows"]:
        parts.append("🟨 " + ", ".join(summary["yellows"]))
    if summary["ruled_out"]:
        parts.append("⬜ " + ", ".join(summary["ruled_out"]))
    return "\n".join(parts)


def format_board(state: dict[str, Any]) -> str:
    guesses = state["guesses"]
    round_num = state.get("round", 1)
    header = f"Wordle ({state['date']} • Round {round_num}) — {len(guesses)}/{MAX_GUESSES}"
    if not guesses:
        return header

    lines = [header]
    for i, entry in enumerate(guesses, start=1):
        lines.append(f"{i}. {entry['tiles']}  {entry['guess']} ({entry['player']})")

    summary = letter_summary(guesses)
    if summary["all_used"]:
        lines.append("Used: " + " ".join(summary["all_used"]))

    if state["solved_by"]:
        lines.append(f"Solved by {state['solved_by']}! Send !newword to start the next round.")
    elif state["game_over"]:
        lines.append(f"Out of guesses! Word was {state['target']}. Send !newword to start the next round.")

    return "\n".join(lines)


def start_new_round(player: str) -> str:
    current = load_state()
    next_round = current.get("round", 1) + 1
    new_target = pick_new_target(exclude=current.get("target"))
    state = default_state(today_str(), round_num=next_round, target=new_target)
    save_state(state)
    return f"{player} started a new word!\n" + format_board(state)


def handle_guess(player: str, guess: str) -> str:
    state = load_state()
    clean = "".join(ch for ch in guess.upper() if ch.isalpha())

    if len(clean) != 5:
        return "Guesses must be exactly 5 letters (example: !guess CRANE)."

    if state["game_over"]:
        return (
            f"Round {state.get('round', 1)} is already finished! "
            f"Send !newword to start a fresh word.\n" + format_board(state)
        )

    tiles = score_guess(clean, state["target"])
    state["guesses"].append({"player": player, "guess": clean, "tiles": tiles})

    if clean == state["target"]:
        state["solved_by"] = player
        state["game_over"] = True
    elif len(state["guesses"]) >= MAX_GUESSES:
        state["game_over"] = True

    save_state(state)
    return format_board(state)


def post_to_groupme(text: str) -> None:
    if not BOT_ID or BOT_ID == "YOUR_BOT_ID_HERE":
        log(f"[DRY RUN] {text}")
        return

    try:
        resp = requests.post(
            "https://api.groupme.com/v3/bots/post",
            json={"bot_id": BOT_ID, "text": text},
            timeout=10,
        )
        log(f"[GROUPME POST] status={resp.status_code} body={resp.text}")
    except Exception as exc:
        log(f"[GROUPME POST ERROR] {exc!r}")


@app.get("/")
def index():
    return jsonify({"ok": True, "service": "groupme-wordle"}), 200


@app.get("/health")
def health():
    return jsonify({"ok": True}), 200


@app.post("/webhook")
def webhook():
    data = request.get_json(silent=True) or {}
    sender_type = data.get("sender_type")
    sender_name = (data.get("name") or "Player").strip()
    text = (data.get("text") or "").strip()

    log(f"[WEBHOOK] sender_type={sender_type!r} name={sender_name!r} text={text!r}")

    if sender_type == "bot":
        log("[WEBHOOK] Ignored bot message")
        return jsonify({"ok": True}), 200

    try:
        lower = text.lower()
        if lower == "!wordle":
            state = load_state()
            post_to_groupme(format_board(state))
        elif lower == "!letters":
            state = load_state()
            post_to_groupme(format_letters(state["guesses"]))
        elif lower == "!newword":
            post_to_groupme(start_new_round(sender_name))
        elif lower.startswith("!guess"):
            parts = text.split(maxsplit=1)
            guess = parts[1].strip() if len(parts) > 1 else ""
            post_to_groupme(handle_guess(sender_name, guess))
    except Exception as exc:
        log(f"[WEBHOOK ERROR] {exc!r}")

    return jsonify({"ok": True}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)