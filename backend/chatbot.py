from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"
load_dotenv(ENV_PATH)

SUPPORTED_LANGUAGES = {"en", "hi", "te"}
SUPPORTED_FRUITS = {
    "banana",
    "apple",
    "mango",
    "orange",
    "grape",
    "papaya",
    "pomegranate",
    "guava",
    "pineapple",
    "watermelon",
    "muskmelon",
    "pear",
    "plum",
    "peach",
    "cherry",
    "kiwi",
    "strawberry",
    "tomato",
    "coconut",
    "lemon",
}

FAQ_BANK = {
    "en": {
        "greeting": "Hello farmer. Ask me about fruit ripening, storage, harvest timing, weather effects, grading, transport, or selling advice.",
        "ripening": "Keep fruit in shade with light air flow. To speed up ripening, use a warm room, paper wrapping, or keep it near ripe bananas for a short time.",
        "storage": "Store fruit in a cool shaded place, keep it dry, avoid stacking soft fruit, and remove spoiled fruit quickly so the rest stays safe.",
        "harvest": "Harvest when color, smell, and firmness match the fruit stage. If the fruit is still hard and green, wait. If it is fully colored and softer, sell soon.",
        "weather": "Warm weather speeds ripening and high humidity increases spoilage risk. In hot weather, keep fruit shaded and ventilated. In humid weather, spread fruit in one layer.",
        "disease": "If fruit shows mold, leaking juice, bad smell, black wet patches, or insect damage, separate it immediately and do not sell spoiled fruit.",
        "transport": "For transport, use shallow crates, avoid pressure on soft fruit, keep airflow, and move semi-ripe fruit carefully to reduce bruising.",
        "selling": "Sell ripe fruit quickly while quality is good. Overripe or spoiled fruit should be removed from market stock.",
        "nutrition": "Ripe fruit is usually safe if it is clean and not spoiled. Avoid fruit with mold, fermentation smell, leakage, or rotten soft spots.",
        "classification": "To know if fruit is ripe, check color, smell, and firmness. For a reliable answer in this app, upload one clear close fruit photo.",
        "market": "For market sale, send fruit when color is good, skin is clean, and firmness matches the selling stage. Sort damaged fruit separately.",
        "quality": "Good fruit quality means clean skin, no cuts, no mold, balanced color, and the right firmness for harvest or sale.",
        "default": "I can help with fruit ripening, storage, harvest timing, transport, market readiness, weather impact, and fruit care. Ask your question in simple words.",
    },
    "hi": {
        "greeting": "नमस्ते किसान। फल पकने, भंडारण, कटाई समय, मौसम, ढुलाई और बिक्री सलाह के बारे में पूछें।",
        "ripening": "फल को छाया और हल्की हवा वाली जगह रखें। जल्दी पकाने के लिए गर्म कमरा, कागज में लपेटना, या पके केले के पास थोड़ी देर रखना मदद करता है।",
        "storage": "फल को ठंडी छाया में सूखा रखें, नरम फल को ढेर में न रखें, और खराब फल तुरंत अलग करें।",
        "harvest": "कटाई तभी करें जब रंग, गंध और सख्ती सही लगे। फल बहुत कड़ा और हरा हो तो थोड़ा इंतजार करें।",
        "weather": "गर्मी में फल जल्दी पकता है और ज्यादा नमी में खराब होने का खतरा बढ़ता है। गर्मी में छाया दें, नमी में हवा चलने दें।",
        "disease": "यदि फल में फफूंदी, रिसाव, बदबू, काले गीले धब्बे या कीट नुकसान दिखे तो उसे तुरंत अलग करें।",
        "transport": "ढुलाई के समय उथले क्रेट इस्तेमाल करें, नरम फल पर दबाव न डालें, और आधा पका फल सावधानी से ले जाएँ।",
        "selling": "पका फल जल्दी बेचें। बहुत ज्यादा पका या खराब फल बाजार स्टॉक से अलग रखें।",
        "nutrition": "सामान्य पका फल अक्सर सुरक्षित होता है। फफूंदी, बदबू, रिसाव या सड़ा हिस्सा हो तो न खाएँ।",
        "classification": "फल पका है या नहीं जानने के लिए रंग, गंध और सख्ती देखें। इस ऐप में बेहतर उत्तर के लिए एक साफ नज़दीकी फल फोटो अपलोड करें।",
        "market": "बाजार के लिए वही फल भेजें जिसका रंग अच्छा हो, छिलका साफ हो और सख्ती बिक्री के चरण के अनुसार हो। खराब फल अलग करें।",
        "quality": "अच्छी गुणवत्ता वाले फल में साफ छिलका, कट नहीं, फफूंदी नहीं, संतुलित रंग और सही सख्ती होती है।",
        "default": "मैं फल पकने, भंडारण, कटाई समय, ढुलाई, बाजार तैयारी, मौसम असर और फल देखभाल पर मदद कर सकता हूँ।",
    },
    "te": {
        "greeting": "నమస్కారం రైతూ. పండు పక్వం, నిల్వ, కోత సమయం, వాతావరణ ప్రభావం, రవాణా, అమ్మకాల సలహాల గురించి అడగండి.",
        "ripening": "పండును నీడలో, కొద్దిగా గాలి వచ్చే చోట ఉంచండి. త్వరగా పండాలంటే వెచ్చని గది, కాగితంలో చుట్టడం, లేదా పండిన అరటిపండ్ల దగ్గర కొంతసేపు ఉంచడం సహాయపడుతుంది.",
        "storage": "పండ్లను చల్లని నీడలో పొడిగా ఉంచండి, మెత్తని పండ్లను ఎత్తుగా గుద్దవద్దు, చెడిన పండ్లను వెంటనే వేరు చేయండి.",
        "harvest": "రంగు, వాసన, గట్టితనం సరైనప్పుడు కోత చేయండి. పండు ఇంకా గట్టిగా పచ్చగా ఉంటే కొంత వేచి ఉండండి.",
        "weather": "వెచ్చని వాతావరణంలో పండు త్వరగా పక్వానికి వస్తుంది. ఎక్కువ ఆర్ద్రతలో చెడిపోవడం పెరుగుతుంది. వేడిలో నీడ, ఆర్ద్రతలో గాలి ప్రసరణ అవసరం.",
        "disease": "పండుపై పూత, కారే రసం, దుర్వాసన, నల్లని తడి మచ్చలు లేదా పురుగు నష్టం ఉంటే వెంటనే వేరు చేయండి.",
        "transport": "రవాణా కోసం తక్కువ లోతు క్రేట్లు వాడండి, మెత్తని పండ్లపై ఒత్తిడి పడనివ్వకండి, సగం పండిన పండ్లను జాగ్రత్తగా తరలించండి.",
        "selling": "పండిన పండ్లను త్వరగా అమ్మండి. చాలా పండిన లేదా చెడిన పండ్లను మార్కెట్ స్టాక్ నుంచి వేరు చేయండి.",
        "nutrition": "సాధారణంగా పండిన పండు సురక్షితమే. పూత, దుర్వాసన, కారే రసం లేదా కుళ్ళిన భాగం ఉంటే తినవద్దు.",
        "classification": "పండు పండిందో లేదో తెలుసుకోవాలంటే రంగు, వాసన, గట్టితనం చూడాలి. ఈ యాప్‌లో మంచి సమాధానం కోసం దగ్గరగా తీసిన స్పష్టమైన ఫోటో అప్లోడ్ చేయండి.",
        "market": "మార్కెట్‌కి పంపే పండు మంచి రంగు, శుభ్రమైన తొక్క, సరైన గట్టితనంతో ఉండాలి. చెడిన పండ్లు వేరు చేయండి.",
        "quality": "మంచి నాణ్యత పండుకు శుభ్రమైన తొక్క, కోతలు లేకపోవడం, పూత లేకపోవడం, సరైన రంగు మరియు సరైన గట్టితనం ఉండాలి.",
        "default": "నేను పండు పక్వం, నిల్వ, కోత సమయం, రవాణా, మార్కెట్ సిద్ధత, వాతావరణ ప్రభావం, పండు సంరక్షణపై సహాయం చేయగలను.",
    },
}

TOPIC_KEYWORDS = {
    "greeting": ["hi", "hello", "hey", "namaste", "నమస్కారం"],
    "transport": ["transport", "ship", "carry", "packing", "bruise", "ढुलाई", "ले जाए", "రవాణా"],
    "storage": ["store", "storage", "shelf life", "cold storage", "भंडारण", "स्टोर", "నిల్వ"],
    "weather": ["weather", "humidity", "temperature", "rain", "heat", "मौसम", "नमी", "ताप", "వాతావరణ", "ఆర్ద్రత", "ఉష్ణోగ్రత"],
    "market": ["market", "buyer", "price", "grade", "grading", "sell today", "बाजार", "खरीदार", "మార్కెట్", "ధర"],
    "selling": ["sell", "selling", "ready to sell", "बेच", "अम्म", "అమ్మ"],
    "disease": ["disease", "mold", "rot", "rotten", "fungus", "pest", "कीट", "खराब", "పూత", "చెడి", "కుళ్ళ"],
    "nutrition": ["eat", "safe", "health", "healthy", "खाना", "स्वास्थ्य", "తిన", "ఆరోగ్య"],
    "quality": ["quality", "fresh", "good fruit", "damaged", "cuts", "न गुणवत्ता", "తాజా", "నాణ్యత"],
    "classification": ["is the fruit ripe", "ripe or not", "ripen or not", "check ripeness", "detect", "classify", "predict", "paka hai", "पका है", "పండిందా"],
    "harvest": ["harvest", "pick", "pluck", "cut today", "कटाई", "कोत", "కోత"],
    "ripening": ["ripen", "ripe", "ripeness", "unripe", "semi ripe", "pake", "पके", "पक", "పండ", "పక్వ"],
}
TOPIC_PRIORITY = [
    "classification",
    "transport",
    "quality",
    "market",
    "selling",
    "storage",
    "weather",
    "disease",
    "nutrition",
    "harvest",
    "ripening",
    "greeting",
    "default",
]


def _normalize_language(language: str | None) -> str:
    code = (language or "en").strip().lower()
    return code if code in SUPPORTED_LANGUAGES else "en"


def _normalize_text(message: str) -> str:
    return re.sub(r"\s+", " ", (message or "").strip()).lower()


def _extract_fruit(message: str, context: dict[str, Any] | None) -> str | None:
    context_fruit = str((context or {}).get("fruit_type") or "").lower().strip()
    if context_fruit in SUPPORTED_FRUITS:
        return context_fruit
    lowered = _normalize_text(message)
    for fruit in SUPPORTED_FRUITS:
        if fruit in lowered:
            return fruit
    return None


def _topic(message: str) -> str:
    lowered = _normalize_text(message)
    if any(token in lowered for token in ["ripe or not", "ripen or not", "is the fruit", "check ripeness", "paka hai", "पका है", "పండిందా"]):
        return "classification"
    if any(token in lowered for token in ["transport", "ship", "carry", "packing", "bruise", "ढुलाई", "రవాణా"]):
        return "transport"
    if any(token in lowered for token in ["quality", "fresh", "good fruit", "damaged", "cuts", "నాణ్యత"]):
        return "quality"
    if any(token in lowered for token in ["market", "buyer", "price", "grade", "grading", "बाजार", "మార్కెట్"]):
        return "market"

    scores: dict[str, int] = {}
    for topic, keywords in TOPIC_KEYWORDS.items():
        scores[topic] = sum(1 for token in keywords if token in lowered)

    ranked = sorted(
        scores.items(),
        key=lambda item: (
            item[1],
            -TOPIC_PRIORITY.index(item[0]) if item[0] in TOPIC_PRIORITY else -999,
        ),
        reverse=True,
    )
    best_topic, best_score = ranked[0]
    if best_score > 0:
        return best_topic
    return "default"


def ask_rule_based(message: str, language: str = "en", context: dict[str, Any] | None = None) -> str:
    lang = _normalize_language(language)
    topic = _topic(message)
    fruit = _extract_fruit(message, context)
    stage = (context or {}).get("stage")
    weather_text = ""
    if context:
        temp_c = context.get("temp_c")
        humidity_pct = context.get("humidity_pct")
        if temp_c is not None and humidity_pct is not None:
            weather_text = f" Current weather is about {temp_c}°C and {humidity_pct}% humidity."
            if lang == "hi":
                weather_text = f" अभी मौसम लगभग {temp_c}°C और {humidity_pct}% नमी है।"
            elif lang == "te":
                weather_text = f" ఇప్పుడు వాతావరణం సుమారు {temp_c}°C మరియు {humidity_pct}% ఆర్ద్రతగా ఉంది."

    if topic == "classification" and stage is not None:
        if int(stage) <= 0:
            base = {
                "en": "The fruit looks unripe in the current result. Wait a little before harvest or sale.",
                "hi": "मौजूदा परिणाम के अनुसार फल अभी कच्चा है। कटाई या बिक्री से पहले थोड़ा इंतजार करें।",
                "te": "ప్రస్తుత ఫలితం ప్రకారం పండు ఇంకా పచ్చిగా ఉంది. కోత లేదా అమ్మకాల ముందు కొంత వేచి ఉండండి.",
            }[lang]
        elif int(stage) == 1:
            base = {
                "en": "The current result shows the fruit is ripe and suitable for market sale if it is clean and not spoiled.",
                "hi": "मौजूदा परिणाम के अनुसार फल पका है और साफ व बिना खराबी के हो तो बिक्री के लिए ठीक है।",
                "te": "ప్రస్తుత ఫలితం ప్రకారం పండు పండింది. శుభ్రంగా ఉండి చెడిపోకపోతే అమ్మకానికి సరిపోతుంది.",
            }[lang]
        else:
            base = {
                "en": "The current result shows the fruit is overripe. Sell only if still sound, and do not use spoiled fruit.",
                "hi": "मौजूदा परिणाम के अनुसार फल बहुत ज्यादा पका है। अच्छा हो तो जल्दी बेचें, खराब हो तो उपयोग न करें।",
                "te": "ప్రస్తుత ఫలితం ప్రకారం పండు చాలా పండింది. బాగుంటే వెంటనే అమ్మండి, చెడితే ఉపయోగించవద్దు.",
            }[lang]
    else:
        base = FAQ_BANK[lang].get(topic, FAQ_BANK[lang]["default"])
    if fruit:
        if lang == "en":
            return f"For {fruit}, {base}{weather_text}".strip()
        if lang == "hi":
            return f"{fruit} के लिए: {base}{weather_text}".strip()
        return f"{fruit} కోసం: {base}{weather_text}".strip()
    return f"{base}{weather_text}".strip()


def _prompt(message: str, language: str, context: dict[str, Any] | None = None) -> str:
    lang = _normalize_language(language)
    lang_name = {"en": "English", "hi": "Hindi", "te": "Telugu"}[lang]
    context = context or {}
    fruit_type = context.get("fruit_type") or "fruit"
    stage = context.get("stage")
    temp_c = context.get("temp_c")
    humidity_pct = context.get("humidity_pct")
    return (
        "You are FruitRipen AI, a farmer-friendly agriculture assistant. "
        f"Reply only in {lang_name}. "
        "Answer any question that is relevant to fruit ripening, fruit quality, storage, harvest timing, transport, selling, weather impact, and basic farmer guidance. "
        "Keep replies practical, short, and easy to understand. "
        "If the question is outside this app's farming scope, gently say you mainly help with fruit and farmer guidance. "
        "Never say a normally ripe fruit is unsafe by default. Only warn against spoiled, rotten, moldy, leaking, or foul-smelling fruit. "
        f"Context fruit: {fruit_type}. Stage id: {stage}. Temperature C: {temp_c}. Humidity percent: {humidity_pct}. "
        f"User question: {message}"
    )


def ask_grok(message: str, language: str = "en", context: dict[str, Any] | None = None) -> dict[str, str]:
    api_key = os.getenv("GROK_API_KEY")
    if not api_key:
        return {"response": ask_rule_based(message, language, context), "source": "rule-based"}

    model_name = os.getenv("GROK_MODEL", "grok-2-latest")
    try:
        response = requests.post(
            "https://api.x.ai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model_name,
                "messages": [
                    {"role": "system", "content": _prompt(message, language, context)},
                    {"role": "user", "content": message},
                ],
                "temperature": 0.3,
                "max_tokens": 220,
            },
            timeout=40,
        )
        response.raise_for_status()
        payload = response.json()
        text = (((payload.get("choices") or [{}])[0]).get("message") or {}).get("content", "").strip()
        if text:
            return {"response": text, "source": model_name}
    except Exception:
        pass

    return {"response": ask_rule_based(message, language, context), "source": "rule-based-local"}
