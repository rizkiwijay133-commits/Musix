"""Huruf besar (font 5x7) dan pemenggalan suku kata."""
import re, unicodedata

# 5x7, tiap huruf 7 baris (2 digit hex per baris)
FONT = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789,.'!?- ", """0E11111F111111 1E11111E11111E 0E11101010110E 1E11111111111E 1F10101E10101F 1F10101E101010 0E11101711110F
1111111F111111 0E04040404040E 0702020202120C 11121418141211 1010101010101F 111B1515111111 11111915131111 0E11111111110E
1E11111E101010 0E11111115120D 1E11111E141211 0F10100E01011E 1F040404040404 1111111111110E 11111111110A04 1111111515150A
11110A040A1111 11110A04040404 1F01020408101F
0E11131519110E 040C040404040E 0E11010204081F 1F02040201110E 02060A121F0202 1F101E0101110E 0608101E11110E 1F010204080808
0E11110E11110E 0E11110F01020C
000000000C0408 00000000000C0C 04040800000000 04040404040004 0E110102040004 0000001F000000 00000000000000""".split()))

def plain(text):
    text = unicodedata.normalize("NFKD", text.replace("’", "'"))
    return "".join(c for c in text if not unicodedata.combining(c)).upper()

def supported(text):
    return all(c in FONT for c in plain(text))

def render(text, scale):
    """7 baris teks. Lebar tiap huruf = 6 * scale kolom."""
    return ["".join("".join("█" * scale if int(FONT[c][r * 2:r * 2 + 2], 16) & (16 >> x) else " " * scale
                            for x in range(5)) + " " * scale
                    for c in plain(text)) for r in range(7)]

def syllables(word):
    """Pemenggalan perkiraan (pola Indonesia: wa-jah-mu, ha-ti)."""
    v = "[aiueoAIUEO]"
    c = "(?:ng|ny|sy|kh|[b-df-hj-np-tv-zB-DF-HJ-NP-TV-Z])"
    cut = re.sub(f"({v}{c}*?)(?={c}?{v})", r"\1|", word)
    return [p for p in cut.split("|") if p]
