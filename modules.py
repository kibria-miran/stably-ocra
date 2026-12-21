"""Extra learning modules. Entry: German | English | Roman Urdu."""


def _e(block):
    return [("", de, en, "", ur) for de, en, ur in
            (line.split("|") for line in block.strip().splitlines())]


VERBS = _e("""
ich bin müde|I am tired|main thaka hoon
du bist nett|you are nice|tum achay ho
er ist hier|he is here|woh yahan hai
wir sind da|we are there|hum mojood hain
ihr seid laut|you all are loud|tum log shor karte ho
sie sind alt|they are old|woh boorhay hain
ich habe Hunger|I am hungry|mujhe bhook lagi hai
du hast Zeit|you have time|tumhare paas waqt hai
er hat ein Auto|he has a car|us ke paas gaari hai
wir haben Durst|we are thirsty|hamein pyaas lagi hai
ihr habt Glück|you all are lucky|tum log khush qismat ho
sie haben Kinder|they have children|un ke bachay hain
""")

QUESTIONS = _e("""
Wie heißt du|what is your name|tumhara naam kya hai
Wo wohnst du|where do you live|tum kahan rehte ho
Wie alt bist du|how old are you|tumhari umar kya hai
Woher kommst du|where are you from|tum kahan se ho
Was machst du|what are you doing|tum kya kar rahe ho
Wie geht es dir|how are you|tum kaise ho
Wann kommst du|when are you coming|tum kab aa rahe ho
Wer ist das|who is that|woh kaun hai
Warum lachst du|why are you laughing|tum kyun hans rahe ho
Was kostet das|what does that cost|yeh kitne ka hai
Wie spät ist es|what time is it|kya waqt hua hai
Sprichst du Englisch|do you speak English|kya tum English bolte ho
""")

OPPOSITES = _e("""
groß und klein|big and small|bara aur chhota
heiß und kalt|hot and cold|garam aur thanda
alt und neu|old and new|purana aur naya
gut und schlecht|good and bad|acha aur bura
schnell und langsam|fast and slow|tez aur aahista
hell und dunkel|light and dark|roshan aur andhera
teuer und billig|expensive and cheap|mehnga aur sasta
voll und leer|full and empty|bhara aur khali
früh und spät|early and late|jaldi aur der
laut und leise|loud and quiet|oonchi aur dheemi
leicht und schwer|easy and hard|aasaan aur mushkil
offen und zu|open and closed|khula aur band
""")

TRAVEL = _e("""
Wo ist der Bahnhof|where is the station|station kahan hai
Ich brauche Hilfe|I need help|mujhe madad chahiye
Eine Fahrkarte bitte|one ticket please|aik ticket dein
Die Rechnung bitte|the bill please|bill dein
Ich verstehe nicht|I do not understand|mujhe samajh nahin aayi
Bitte langsam sprechen|please speak slowly|aahista bolein
Gehen Sie links|go left|baayen jayein
Gehen Sie rechts|go right|daayen jayein
Immer geradeaus|keep straight on|seedha chaltay jayein
Ich habe mich verlaufen|I am lost|main rasta bhool gaya hoon
Wann fährt der Bus|when does the bus leave|bus kab chalegi
Ich suche ein Hotel|I am looking for a hotel|main hotel dhoond raha hoon
""")

# (level title, description, items)
MODULES = [
    ("Verbs: sein & haben", "I am, you have, we are", VERBS),
    ("Questions", "W-questions and yes/no questions", QUESTIONS),
    ("Opposites", "Adjective pairs", OPPOSITES),
    ("Travel", "Station, directions, help", TRAVEL),
]
