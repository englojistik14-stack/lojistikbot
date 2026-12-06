"""Offline creative knowledge base (used when no local LLM is available).

Rules baked in:
- No invented statistics, fleet sizes, guarantees or customer counts.
- Lines that describe a service process are listed as `claim` so the user approves them.
"""
from __future__ import annotations

LANGS = ["en", "tr", "de", "fr", "ru"]

NICHES = {
    "logistics": {
        "aliases": ["logistics", "lojistik", "transport", "taşımacılık", "freight", "nakliye", "express", "trucking"],
        "audience": {
            "en": "Manufacturers, importers, exporters and logistics/supply-chain managers in Europe",
            "tr": "Avrupa'daki üreticiler, ithalatçılar, ihracatçılar ve lojistik yöneticileri",
        },
        "pain_points": [
            "Production stoppages caused by late parts",
            "Unclear transit status across borders",
            "Customs paperwork delays at border crossings",
            "Groupage (LTL) consolidation adds waiting time for urgent loads",
        ],
        "buying_triggers": ["Urgent replacement parts", "Line-down situations", "Sample / prototype shipments",
                            "Missed sea/air connection", "Seasonal peaks"],
        "ad_trends": [
            "Story-first B2B ads: show the customer's problem before the provider",
            "Silent-autoplay friendly: burned-in captions from second 0",
            "Real operations footage over glossy CGI to build trust",
            "Short brand reveal at the end (<= 4 s) instead of long logo intros",
        ],
        "competitor_patterns": [
            "Drone shots of trucks on motorways (very common - differentiate with human stakes)",
            "Fleet size / network numbers (avoid unless verified)",
        ],
        "emotional_arc": "tension (a line is waiting) -> motion (loading, road, night) -> relief (delivery, line moves)",
        "palette": {"primary": "#0B1F3A", "accent": "#F2A900", "neutral": "#E8ECF1"},
        "grade": "teal-orange, deep navy shadows, warm sodium highlights, slight film grain",
        "beats": [
            {"id": "hook", "priority": 1, "dur": 4.0, "shot": "slow push-in", "lens": "50mm",
             "light": "cool overhead industrial light", "transition": "cut",
             "stock": ["factory production line", "assembly line workers", "automotive factory"],
             "ai": "a modern European automotive factory assembly line, workers in navy overalls standing beside a "
                   "stopped conveyor, an empty parts bin in the foreground, cool overhead light",
             "sfx": "factory_hum",
             "vo": {"en": "Somewhere in Europe, a production line is waiting.",
                    "tr": "Avrupa'nın bir yerinde, bir üretim hattı bekliyor.",
                    "de": "Irgendwo in Europa wartet eine Produktionslinie.",
                    "fr": "Quelque part en Europe, une ligne de production attend.",
                    "ru": "Где-то в Европе производственная линия ждёт."}},
            {"id": "origin", "priority": 3, "dur": 4.5, "shot": "wide establishing, slow lateral drift", "lens": "35mm",
             "light": "blue hour, city lights", "transition": "dip",
             "stock": ["istanbul bosphorus bridge dawn", "istanbul skyline sunrise", "istanbul traffic night"],
             "ai": "Istanbul at blue hour, Bosphorus bridge with light trails of trucks, soft mist over the water",
             "sfx": "city_ambience",
             "vo": {"en": "The parts it needs are still in Türkiye.",
                    "tr": "İhtiyaç duyduğu parçalar hâlâ Türkiye'de.",
                    "de": "Die Teile, die sie braucht, sind noch in der Türkei.",
                    "fr": "Les pièces dont elle a besoin sont encore en Turquie.",
                    "ru": "Нужные ей детали всё ещё в Турции."}},
            {"id": "loading", "priority": 2, "dur": 5.0, "shot": "low-angle tracking alongside forklift", "lens": "35mm",
             "light": "first light through open warehouse doors", "transition": "cut",
             "stock": ["forklift loading pallet truck", "warehouse forklift pallet", "loading dock forklift"],
             "ai": "a forklift lifting a shrink-wrapped pallet into a white express cargo van at a warehouse dock at "
                   "dawn, correct forklift mast and forks, realistic pallet weight, golden backlight",
             "sfx": "forklift",
             "vo": {"en": "Loaded at first light. Secured. Sealed.",
                    "tr": "Gün ağarırken yüklendi. Sabitlendi. Mühürlendi.",
                    "de": "Im Morgengrauen verladen. Gesichert. Versiegelt.",
                    "fr": "Chargé à l'aube. Arrimé. Scellé.",
                    "ru": "Загружено на рассвете. Закреплено. Опломбировано."}},
            {"id": "departure", "priority": 4, "dur": 4.0, "shot": "static wide, vehicle exits frame", "lens": "24mm",
             "light": "sunrise flare", "transition": "cut",
             "stock": ["van driving sunrise road", "delivery van leaving warehouse", "white van highway"],
             "ai": "a white express cargo van with no logos leaving a logistics yard at sunrise, lens flare, wet asphalt",
             "sfx": "van_pass",
             "vo": {"en": "And straight onto the road.",
                    "tr": "Ve doğrudan yola.",
                    "de": "Und direkt auf die Straße.",
                    "fr": "Et directement sur la route.",
                    "ru": "И сразу в путь."}},
            {"id": "motorway", "priority": 1, "dur": 5.5, "shot": "aerial drone follow, slow descent", "lens": "aerial 24mm",
             "light": "golden morning", "transition": "cut",
             "stock": ["truck highway aerial", "semi truck highway drone", "highway traffic aerial europe"],
             "ai": "aerial drone shot following a European cab-over semi truck with a curtain-side trailer on a "
                   "motorway through green hills, correct 5-axle geometry, lane markings, morning sun",
             "sfx": "road_rumble",
             "claim": True,
             "vo": {"en": "Express road transport, planned around your deadline.",
                    "tr": "Teslim tarihinize göre planlanan ekspres karayolu taşımacılığı.",
                    "de": "Express-Straßentransport, geplant nach Ihrer Deadline.",
                    "fr": "Un transport routier express, planifié selon votre échéance.",
                    "ru": "Экспресс-автоперевозки, спланированные под ваш срок."}},
            {"id": "documents", "priority": 5, "dur": 4.0, "shot": "close-up, shallow depth of field", "lens": "85mm",
             "light": "warm office practicals", "transition": "cut",
             "stock": ["logistics office documents", "shipping documents laptop", "customs documents"],
             "ai": "close-up of hands organising transport documents and a CMR consignment note next to a laptop "
                   "showing a route map, warm office light, shallow depth of field, no readable brand text",
             "sfx": "paper",
             "claim": True,
             "vo": {"en": "Paperwork ready before the border.",
                    "tr": "Evraklar sınırdan önce hazır.",
                    "de": "Die Papiere sind vor der Grenze bereit.",
                    "fr": "Les documents prêts avant la frontière.",
                    "ru": "Документы готовы ещё до границы."}},
            {"id": "night", "priority": 2, "dur": 5.5, "shot": "tracking from side, rain on lens", "lens": "35mm",
             "light": "night, sodium street lights, wet reflections", "transition": "cut",
             "stock": ["truck night rain highway", "highway night rain", "truck driving night"],
             "ai": "a truck driving on a European motorway at night in rain, headlights reflecting on wet asphalt, "
                   "spray from the tyres, correct wheels and axles, cinematic",
             "sfx": "rain_road",
             "vo": {"en": "Through the night. Through the rain. Across Europe.",
                    "tr": "Gece boyunca. Yağmurda. Avrupa'yı boydan boya.",
                    "de": "Durch die Nacht. Durch den Regen. Quer durch Europa.",
                    "fr": "De nuit. Sous la pluie. À travers l'Europe.",
                    "ru": "Сквозь ночь. Сквозь дождь. Через всю Европу."}},
            {"id": "arrival", "priority": 2, "dur": 5.0, "shot": "medium shot, handheld subtle", "lens": "35mm",
             "light": "daylight at loading dock", "transition": "cut",
             "stock": ["truck unloading loading dock", "warehouse unloading pallet", "factory delivery dock"],
             "ai": "a pallet being unloaded at a European factory loading dock, a logistics manager in a hi-vis vest "
                   "signs the delivery on a tablet, realistic hands and anatomy, daylight",
             "sfx": "dock_door",
             "vo": {"en": "Delivered to the dock, ready for the line.",
                    "tr": "Rampaya teslim, hatta hazır.",
                    "de": "Zugestellt an die Rampe, bereit für die Linie.",
                    "fr": "Livré au quai, prêt pour la ligne.",
                    "ru": "Доставлено к рампе, готово для линии."}},
            {"id": "relief", "priority": 3, "dur": 4.5, "shot": "slow pull-back", "lens": "50mm",
             "light": "bright warm factory light", "transition": "dip",
             "stock": ["factory production line running", "robot arm assembly line", "automated factory"],
             "ai": "the same automotive assembly line now running, robot arms moving, workers back at work, warm light",
             "sfx": "factory_run",
             "vo": {"en": "And the line keeps moving.",
                    "tr": "Ve hat çalışmaya devam ediyor.",
                    "de": "Und die Linie läuft weiter.",
                    "fr": "Et la ligne continue de tourner.",
                    "ru": "И линия продолжает работать."}},
            {"id": "tagline", "priority": 1, "dur": 4.5, "shot": "aerial pull-up, sunset", "lens": "aerial",
             "light": "sunset, long shadows", "transition": "dip",
             "stock": ["highway sunset aerial", "road sunset drone", "truck sunset highway"],
             "ai": "aerial shot of a motorway winding through European countryside at sunset, a single truck, long shadows",
             "sfx": "whoosh",
             "vo": {"en": "Because when time matters, every kilometre counts.",
                    "tr": "Çünkü zaman önemliyse, her kilometre önemlidir.",
                    "de": "Denn wenn Zeit zählt, zählt jeder Kilometer.",
                    "fr": "Parce que quand le temps compte, chaque kilomètre compte.",
                    "ru": "Потому что, когда важно время, важен каждый километр."}},
        ],
        "hashtags": ["#Logistics", "#ExpressTransport", "#RoadFreight", "#SupplyChain", "#TurkeyEurope",
                     "#JustInTime", "#Manufacturing", "#B2B"],
    },
    "generic": {
        "aliases": [],
        "audience": {"en": "Decision makers in the target industry", "tr": "Hedef sektördeki karar vericiler"},
        "pain_points": ["Time pressure", "Unreliable suppliers", "Lack of transparency"],
        "buying_triggers": ["New project", "Supplier change", "Growth"],
        "ad_trends": ["Problem-solution storytelling", "Captions for silent autoplay", "Short end card"],
        "competitor_patterns": ["Generic stock montages without a story"],
        "emotional_arc": "problem -> craft -> result",
        "palette": {"primary": "#111827", "accent": "#3B82F6", "neutral": "#F3F4F6"},
        "grade": "clean neutral contrast, soft highlights",
        "beats": [
            {"id": "hook", "priority": 1, "dur": 4.5, "shot": "slow push-in", "lens": "50mm", "light": "moody",
             "transition": "cut", "stock": ["{topic} problem", "{niche} work"], "sfx": "whoosh",
             "ai": "cinematic photo of {topic}, moody light", "vo": {
                 "en": "Every {niche} business knows this moment.",
                 "tr": "Her {niche} işletmesi bu anı bilir."}},
            {"id": "world", "priority": 2, "dur": 5.0, "shot": "wide", "lens": "35mm", "light": "natural",
             "transition": "cut", "stock": ["{niche} industry", "{niche} team"], "sfx": "ambience",
             "ai": "wide establishing shot of a {niche} workplace", "vo": {
                 "en": "Deadlines are tight. Expectations are high.",
                 "tr": "Süreler kısa. Beklentiler yüksek."}},
            {"id": "craft", "priority": 1, "dur": 5.0, "shot": "close-up", "lens": "85mm", "light": "warm",
             "transition": "cut", "stock": ["{topic} close up", "{niche} detail"], "sfx": "ambience",
             "ai": "close-up detail of {topic}", "vo": {
                 "en": "{brand} focuses on what matters: {topic}.",
                 "tr": "{brand} önemli olana odaklanır: {topic}."}},
            {"id": "people", "priority": 2, "dur": 5.0, "shot": "medium tracking", "lens": "35mm", "light": "daylight",
             "transition": "cut", "stock": ["{niche} people working", "team meeting {niche}"], "sfx": "ambience",
             "ai": "professionals working on {topic}", "vo": {
                 "en": "People who take your goals personally.",
                 "tr": "Hedeflerinizi kendi hedefi gibi gören insanlar."}},
            {"id": "result", "priority": 1, "dur": 5.0, "shot": "pull-back", "lens": "35mm", "light": "bright",
             "transition": "dip", "stock": ["{niche} success", "happy client {niche}"], "sfx": "whoosh",
             "ai": "successful outcome of {topic}, bright hopeful light", "vo": {
                 "en": "So you can focus on growing your business.",
                 "tr": "Siz de işinizi büyütmeye odaklanın."}},
            {"id": "tagline", "priority": 1, "dur": 4.5, "shot": "aerial", "lens": "aerial", "light": "sunset",
             "transition": "dip", "stock": ["{niche} aerial", "city sunset aerial"], "sfx": "whoosh",
             "ai": "aerial sunset establishing shot", "vo": {"en": "{tagline}", "tr": "{tagline}"}},
        ],
        "hashtags": ["#Business", "#B2B", "#Innovation"],
    },
}


def detect_niche(text: str) -> str:
    t = (text or "").lower()
    for key, n in NICHES.items():
        if any(a in t for a in n.get("aliases", [])):
            return key
    return "generic"


LINKEDIN_POST = {
    "en": ("{hook}\n\nAt {brand}, we focus on express road transport between Türkiye and Europe - "
           "for the shipments that simply cannot wait.\n\n{tagline}\n\nTalk to us about your next urgent load: {website}"),
    "tr": ("{hook}\n\n{brand} olarak Türkiye ile Avrupa arasında bekleyemeyecek sevkiyatlar için "
           "ekspres karayolu taşımacılığına odaklanıyoruz.\n\n{tagline}\n\nBir sonraki acil yükünüz için: {website}"),
    "de": ("{hook}\n\nBei {brand} konzentrieren wir uns auf Express-Straßentransporte zwischen der Türkei und Europa - "
           "für Sendungen, die nicht warten können.\n\n{tagline}\n\nIhre nächste eilige Sendung: {website}"),
    "fr": ("{hook}\n\nChez {brand}, nous nous concentrons sur le transport routier express entre la Turquie et "
           "l'Europe - pour les envois qui ne peuvent pas attendre.\n\n{tagline}\n\nVotre prochain envoi urgent : {website}"),
    "ru": ("{hook}\n\n{brand} специализируется на экспресс-автоперевозках между Турцией и Европой - "
           "для грузов, которые не могут ждать.\n\n{tagline}\n\nВаш следующий срочный груз: {website}"),
}
GENERIC_POST = {
    "en": "{hook}\n\n{brand}: {topic}.\n\n{tagline}\n\n{website}",
    "tr": "{hook}\n\n{brand}: {topic}.\n\n{tagline}\n\n{website}",
}
