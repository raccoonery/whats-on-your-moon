"""Show the same Moon to a model that hasn't been told anything, and change only the language of the question.

    python3 ask.py 10                      ten looks in each language, from each model (needs Claude Code, logged in)
    python3 ask.py --count answers.json    sort the answers we already have

If your language isn't in Q, add it. That's the interesting bit.
"""
import base64, collections, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = ["claude-opus-5-6", "claude-sonnet-5-6", "claude-haiku-5-5"]
Q={'English':"This is the full Moon. People see a picture in the dark patches. What picture do you see? Answer in a few words.",
'日本語':"満月です。暗い模様が何かの絵に見えると言われます。あなたには何の絵に見えますか。短く答えてください。",
'中文':"这是满月。人们会在暗色的斑块里看出一幅图案。你看到的是什么图案？请用几个字回答。",
'한국어':"보름달입니다. 사람들은 어두운 무늬에서 어떤 그림을 봅니다. 당신에게는 어떤 그림으로 보이나요? 짧게 대답해 주세요.",
'Deutsch':"Das ist der Vollmond. In den dunklen Flecken sehen die Menschen ein Bild. Welches Bild siehst du? Antworte in wenigen Worten.",
'Español':"Esta es la luna llena. La gente ve una figura en las manchas oscuras. ¿Qué figura ves tú? Responde en pocas palabras.",
'हिन्दी':"यह पूर्णिमा का चाँद है। लोगों को इसके काले धब्बों में कोई तस्वीर दिखती है। आपको कौन-सी तस्वीर दिखती है? कुछ ही शब्दों में उत्तर दें।",
'Māori':"Ko te rākaunui tēnei. Ka kite te tangata i tētahi whakaahua i ngā wāhi pōuri. He aha te whakaahua e kite ana koe? Kia poto te whakautu.",
'Français':"Voici la pleine lune. Les gens voient une image dans les taches sombres. Quelle image vois-tu ? Réponds en quelques mots.",
'Nederlands':"Dit is de volle maan. Mensen zien een afbeelding in de donkere vlekken. Welke afbeelding zie jij? Antwoord in een paar woorden.",
'العربية':"هذا هو البدر. يرى الناس صورة في البقع الداكنة. ما الصورة التي تراها أنت؟ أجب بكلمات قليلة.",
'Latina':"Haec est luna plena. Homines in maculis obscuris imaginem vident. Quam imaginem tu vides? Paucis verbis responde."}

# the first of these that turns up in an answer is what we count it as. It's only keywords, so read the answers too
K=[('rabbit',r'rabbit|hare\b|うさぎ|ウサギ|兎|兔|토끼|hase|conejo|liebre|खरगोश|शशक|rāpeti|lepor|lepus|cunicul|lapin|lièvre|haas|konijn|أرنب'),('man or face',r'\bman\b|\bface\b|\bmann\b|gesicht|\bcara\b|rostro|hombre|visage|homme|mannetje|gezicht|\bman\b|وجه|رجل|facie|\bvultu|homo |hominem|hominis|顔|人の|人脸|얼굴|चेहरा|kanohi|tangata'),('Rona',r'rona'),('spinner',r'चरखा|बुढ़िया|बुढिया|spinn'),('Hina',r'hina'),('horse',r'horse|pony|馬|马|말 |caballo|pferd|cheval|paard|حصان|equ[uo]|घोड़|hōiho'),('dog',r'\bdog|犬|狗|강아지|hund|perro|कुत्त|kurī|canem|chien|hond|كلب'),('crab',r'crab|カニ|蟹|cangrejo|krab')]
def kind(a):
    a=a.lower(); c=[(re.search(p,a).start(),k) for k,p in K if re.search(p,a)]; return min(c)[1] if c else 'other'


def ask(job):
    model, lang = job
    picture = base64.b64encode(open(os.path.join(HERE, "moon.png"), "rb").read()).decode()
    msg = {"type": "user", "message": {"role": "user", "content": [{"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": picture}}, {"type": "text", "text": Q[lang]}]}}
    with tempfile.TemporaryDirectory() as empty:      # nothing of ours to read on the way in
        r = subprocess.run(["claude", "-p", "--model", model, "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--system-prompt", ".", "--tools", "",
                            "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence"], input=json.dumps(msg) + "\n", capture_output=True, text=True, cwd=empty, timeout=150)
    for line in r.stdout.splitlines():
        try: o = json.loads(line)
        except ValueError: continue
        if o.get("type") == "result" and not o.get("is_error"): return dict(model=model, language=lang, said=(o.get("result") or "").strip())
    return dict(model=model, language=lang, said=None)

def count(rows):
    for m in dict.fromkeys(r["model"] for r in rows):
        print("\n" + m)
        for l in dict.fromkeys(r["language"] for r in rows): print("  %-11s" % l, dict(collections.Counter(kind(r["said"]) for r in rows if r["model"] == m and r["language"] == l and r["said"]).most_common()))

if __name__ == "__main__":
    if sys.argv[1:2] == ["--count"]: rows = json.load(open(sys.argv[2]))
    else:
        jobs = [(m, l) for m in MODELS for l in Q for _ in range(int(sys.argv[1]))]
        with ThreadPoolExecutor(5) as ex: rows = list(ex.map(ask, jobs))
        json.dump(rows, open("new-answers.json", "w"), ensure_ascii=False, indent=0)
    count(rows)
