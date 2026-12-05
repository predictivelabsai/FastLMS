"""English, Estonian, Lithuanian, Spanish and Russian localisation for FastLearn.

Russian is machine-translated and pending native review. See docs/ru_locale.md.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit


DEFAULT_LANG = "en"
SUPPORTED_LANGS = ("en", "et", "lt", "es", "ru")
LANG_META = {
    "en": {"flag": "🇬🇧", "name": "English"},
    "et": {"flag": "🇪🇪", "name": "Eesti"},
    "lt": {"flag": "🇱🇹", "name": "Lietuvių"},
    "es": {"flag": "🇪🇸", "name": "Español"},
    "ru": {"flag": "🇷🇺", "name": "Русский (машинный перевод)"},
}
FASTLEARN_HOSTS = {
    "fastlearn.school", "www.fastlearn.school",
    "fastlearn.fun", "www.fastlearn.fun",
}


TEXT = {
    # Shared navigation and authentication.
    "overview": {"en": "Overview", "et": "Ülevaade", "lt": "Apžvalga"},
    "open_source": {"en": "Open source", "et": "Avatud lähtekood", "lt": "Atvirasis kodas"},
    "demo": {"en": "Demo", "et": "Demo", "lt": "Demo"},
    "developers": {"en": "Developers", "et": "Arendajatele", "lt": "Kūrėjams"},
    "partners": {"en": "Partners", "et": "Partnerid", "lt": "Partneriai"},
    "sign_in": {"en": "Sign in", "et": "Logi sisse", "lt": "Prisijungti"},
    "sign_out": {"en": "Sign out", "et": "Logi välja", "lt": "Atsijungti"},
    "open_menu": {"en": "Open navigation menu", "et": "Ava navigatsioonimenüü", "lt": "Atidaryti naršymo meniu", "es": "Abrir menú de navegación"},
    "close_menu": {"en": "Close navigation menu", "et": "Sulge navigatsioonimenüü", "lt": "Uždaryti naršymo meniu", "es": "Cerrar menú de navegación"},
    "expand_menu": {"en": "Expand navigation menu", "et": "Laienda navigatsioonimenüüd", "lt": "Išskleisti naršymo meniu", "es": "Expandir menú de navegación"},
    "collapse_menu": {"en": "Collapse navigation menu", "et": "Ahenda navigatsioonimenüü", "lt": "Suskleisti naršymo meniu", "es": "Contraer menú de navegación"},
    "learning_nav": {"en": "Learning", "et": "Õppimine", "lt": "Mokymasis", "es": "Aprendizaje"},
    "teaching_nav": {"en": "Teaching", "et": "Õpetamine", "lt": "Mokymas", "es": "Docencia"},
    "school_nav": {"en": "School", "et": "Kool", "lt": "Mokykla", "es": "Escuela"},
    "admin_nav": {"en": "Admin", "et": "Haldus", "lt": "Administravimas", "es": "Administración"},
    "resources_nav": {"en": "Resources", "et": "Ressursid", "lt": "Ištekliai", "es": "Recursos"},
    "evaluation_reports": {"en": "Evaluation reports", "et": "Hindamisaruanded", "lt": "Vertinimo ataskaitos", "es": "Informes de evaluación"},
    "evaluation_reports_help": {"en": "Review the measured quality of FastLearn's AI and deterministic learning checks.", "et": "Vaata FastLearni tehisintellekti ja deterministlike õppekontrollide mõõdetud kvaliteeti.", "lt": "Peržiūrėkite išmatuotą „FastLearn“ DI ir deterministinių mokymosi patikrų kokybę.", "es": "Consulta la calidad medida de la IA de FastLearn y de las comprobaciones deterministas."},
    "evaluation_reports_empty": {"en": "No evaluation report has been generated yet.", "et": "Ühtegi hindamisaruannet pole veel loodud.", "lt": "Dar nesukurta nė viena vertinimo ataskaita.", "es": "Todavía no se ha generado ningún informe de evaluación."},
    "evaluation_run": {"en": "Evaluation run", "et": "Hindamiskäik", "lt": "Vertinimo vykdymas", "es": "Ejecución de evaluación"},
    "evaluation_student_summary": {"en": "Student view", "et": "Õpilase vaade", "lt": "Mokinio rodinys", "es": "Vista del estudiante"},
    "evaluation_student_redaction": {"en": "Students can see quality summaries and course coverage. Prompts, expected answers, model outputs and failure evidence are restricted to teachers and administrators.", "et": "Õpilased näevad kvaliteedi kokkuvõtteid ja kursuste katvust. Küsimused, oodatud vastused, mudeli väljundid ja tõrketeave on nähtavad ainult õpetajatele ning administraatoritele.", "lt": "Mokiniai mato kokybės suvestines ir kursų aprėptį. Užklausos, laukiami atsakymai, modelio išvestys ir klaidų įrodymai rodomi tik mokytojams ir administratoriams.", "es": "Los estudiantes ven resúmenes de calidad y cobertura. Las instrucciones, respuestas esperadas, salidas del modelo y evidencias de fallos se restringen a docentes y administradores."},
    "register": {"en": "Register", "et": "Registreeru", "lt": "Registruotis"},
    "language": {"en": "Language", "et": "Keel", "lt": "Kalba"},
    "view_github": {"en": "View on GitHub", "et": "Vaata GitHubis", "lt": "Peržiūrėti GitHub"},
    "email": {"en": "Email", "et": "E-post", "lt": "El. paštas"},
    "password": {"en": "Password", "et": "Parool", "lt": "Slaptažodis"},
    "forgot_password": {"en": "Forgot password?", "et": "Unustasid parooli?", "lt": "Pamiršote slaptažodį?"},
    "continue_google": {"en": "Continue with Google", "et": "Jätka Google'iga", "lt": "Tęsti su Google"},
    "create_account": {"en": "Create your account", "et": "Loo konto", "lt": "Sukurti paskyrą"},
    "reset_password": {"en": "Reset your password", "et": "Lähtesta parool", "lt": "Atkurti slaptažodį"},

    # Open-source FastLMS landing.
    "oss_eyebrow": {"en": "Open learning infrastructure", "et": "Avatud õppeplatvorm", "lt": "Atvira mokymosi infrastruktūra"},
    "oss_headline": {"en": "Build a learning platform learners actually want to use.", "et": "Loo õppeplatvorm, mida õppijad päriselt kasutada tahavad.", "lt": "Kurkite mokymosi platformą, kuria besimokantieji iš tiesų nori naudotis."},
    "oss_description": {"en": "FastLMS is an open-source foundation for courses, lessons, quizzes, AI tutoring, progress, and school operations.", "et": "FastLMS on avatud lähtekoodiga alus kursuste, tundide, testide, tehisintellekti juhendamise, edenemise ja koolitöö jaoks.", "lt": "FastLMS yra atvirojo kodo pagrindas kursams, pamokoms, testams, DI mokymui, pažangai ir mokyklos veiklai."},
    "explore_demo": {"en": "Explore the FastLearn demo →", "et": "Ava FastLearni demo →", "lt": "Išbandyti FastLearn demo →"},
    "read_source": {"en": "Read the source →", "et": "Vaata lähtekoodi →", "lt": "Peržiūrėti kodą →"},
    "oss_courses_title": {"en": "Courses and assessments", "et": "Kursused ja hindamine", "lt": "Kursai ir vertinimas"},
    "oss_courses_body": {"en": "Structure rich lessons, quizzes, enrolment, progress, and achievements in one focused workspace.", "et": "Koonda sisukad tunnid, testid, registreerumine, edenemine ja saavutused ühte selgesse tööruumi.", "lt": "Valdykite turiningas pamokas, testus, registraciją, pažangą ir pasiekimus vienoje aiškioje erdvėje."},
    "oss_ai_title": {"en": "AI tutoring", "et": "Tehisintellekti juhendaja", "lt": "DI mokytojas"},
    "oss_ai_body": {"en": "Give every learner contextual help grounded in the lesson they are studying.", "et": "Paku igale õppijale abi, mis tugineb parasjagu õpitava tunni sisule.", "lt": "Suteikite kiekvienam besimokančiajam pagalbą, paremtą jo studijuojamos pamokos turiniu."},
    "oss_control_title": {"en": "Deployment control", "et": "Juurutuse kontroll", "lt": "Diegimo kontrolė"},
    "oss_control_body": {"en": "Self-host the FastHTML application, connect PostgreSQL, and adapt the curriculum to your organisation.", "et": "Majuta FastHTMLi rakendus ise, ühenda PostgreSQL ja kohanda õppekava oma organisatsioonile.", "lt": "Savarankiškai talpinkite FastHTML programą, prijunkite PostgreSQL ir pritaikykite mokymo turinį savo organizacijai."},
    "reference_eyebrow": {"en": "Reference implementation", "et": "Näidisrakendus", "lt": "Etaloninis sprendimas"},
    "reference_title": {"en": "See FastLMS running as FastLearn.", "et": "Vaata FastLMS-i FastLearni rakendusena.", "lt": "Pamatykite FastLMS veikiantį kaip FastLearn."},
    "reference_body": {"en": "FastLearn is the production-shaped learning experience built from this repository, with a multilingual catalogue and AI tutor.", "et": "FastLearn on selle hoidla põhjal loodud tootmisvalmis õpikeskkond mitmekeelse kataloogi ja tehisintellekti juhendajaga.", "lt": "FastLearn yra šios saugyklos pagrindu sukurta produkcinė mokymosi aplinka su daugiakalbiu katalogu ir DI mokytoju."},

    # FastLearn product landing.
    "learn_eyebrow": {"en": "Learning that keeps moving", "et": "Õppimine, mis liigub edasi", "lt": "Mokymasis, kuris juda pirmyn"},
    "learn_headline": {"en": "Learn useful skills, one clear step at a time.", "et": "Õpi kasulikke oskusi üks selge samm korraga.", "lt": "Mokykitės naudingų įgūdžių po vieną aiškų žingsnį."},
    "learn_description": {"en": "Explore practical courses across technology, science, language, and creativity—with quizzes, visible progress, and an AI tutor beside you.", "et": "Avasta praktilisi kursusi tehnoloogia, loodusteaduste, keele ja loovuse vallas koos testide, nähtava edenemise ja tehisintellekti juhendajaga.", "lt": "Atraskite praktinius technologijų, gamtos mokslų, kalbų ir kūrybos kursus su testais, matoma pažanga ir DI mokytoju."},
    "start_learning": {"en": "Start learning →", "et": "Alusta õppimist →", "lt": "Pradėti mokytis →"},
    "browse_courses": {"en": "Browse courses →", "et": "Sirvi kursusi →", "lt": "Naršyti kursus →"},
    "android_app": {"en": "Android app", "et": "Androidi rakendus", "lt": "Android programėlė", "es": "Aplicación Android"},
    "download_android": {"en": "Download Android app →", "et": "Laadi Androidi rakendus alla →", "lt": "Atsisiųsti Android programėlę →", "es": "Descargar para Android →"},
    "get_mobile_app": {"en": "Get the mobile app", "et": "Hangi mobiilirakendus", "lt": "Gaukite mobiliąją programėlę", "es": "Descarga la aplicación móvil"},
    "get_install": {"en": "GET & INSTALL", "et": "LAADI JA PAIGALDA", "lt": "ATSISIŲSTI IR ĮDIEGTI", "es": "DESCARGAR E INSTALAR"},
    "apk_for_android": {"en": "APK for Android", "et": "Androidi APK", "lt": "APK Android", "es": "APK para Android"},
    "mobile_eyebrow": {"en": "Early access for Android", "et": "Androidi varajane ligipääs", "lt": "Ankstyvoji prieiga Android", "es": "Acceso anticipado para Android"},
    "mobile_title": {"en": "Take your next lesson with you.", "et": "Võta järgmine tund endaga kaasa.", "lt": "Pasiimkite kitą pamoką su savimi.", "es": "Lleva tu próxima lección contigo."},
    "mobile_body": {"en": "Browse the live catalogue, read focused lessons, and keep track of what you complete. Secure account and AI tutor features continue on FastLearn.", "et": "Sirvi reaalajas kataloogi, loe keskendunud tunde ja jälgi läbitut. Turvaline konto ja AI-juhendaja jätkuvad FastLearnis.", "lt": "Naršykite tiesioginį katalogą, skaitykite aiškias pamokas ir sekite, ką baigėte. Saugi paskyra ir DI mokytojas veikia FastLearn.", "es": "Explora el catálogo, estudia lecciones claras y registra lo que completas. La cuenta segura y el tutor de IA continúan en FastLearn."},
    "mobile_note": {"en": "Early-access APK for Android 7.0 and newer. Android may ask you to allow installation from your browser.", "et": "Varajase ligipääsu APK Android 7.0 ja uuematele. Android võib paluda lubada brauserist paigaldamise.", "lt": "Ankstyvosios prieigos APK skirta Android 7.0 ir naujesnėms versijoms. Android gali paprašyti leisti diegti iš naršyklės.", "es": "APK de acceso anticipado para Android 7.0 o posterior. Android puede pedir permiso para instalar desde el navegador."},
    "mobile_card": {"en": "Native course browsing and lesson reading, powered by the live FastLMS curriculum API.", "et": "Rakendusesisene kursuste sirvimine ja tundide lugemine FastLMS-i reaalajas õppekava API kaudu.", "lt": "Kursų naršymas ir pamokų skaitymas naudojant tiesioginę FastLMS mokymo programos API.", "es": "Cursos y lecciones nativas con la API de currículo en vivo de FastLMS."},
    "metric_courses": {"en": "published courses", "et": "avaldatud kursust", "lt": "paskelbtų kursų"},
    "metric_languages": {"en": "target languages", "et": "sihtkeelt", "lt": "tikslinių kalbų"},
    "metric_subjects": {"en": "subject areas", "et": "ainevaldkonda", "lt": "dalykų sritys"},
    "metric_tutor": {"en": "AI tutor, always ready", "et": "AI-juhendaja on alati valmis", "lt": "DI mokytojas visada pasirengęs"},
    "inside_eyebrow": {"en": "A look inside", "et": "Pilk sisse", "lt": "Žvilgsnis į vidų"},
    "inside_title": {"en": "One place for lessons, practice, and progress.", "et": "Üks koht tundideks, harjutamiseks ja edenemiseks.", "lt": "Viena vieta pamokoms, praktikai ir pažangai."},
    "inside_body": {"en": "Choose a course, learn in focused lessons, check your understanding, and ask for help without losing context.", "et": "Vali kursus, õpi keskendunud tundides, kontrolli teadmisi ja küsi abi ilma konteksti kaotamata.", "lt": "Pasirinkite kursą, mokykitės aiškiose pamokose, pasitikrinkite žinias ir prašykite pagalbos neprarasdami konteksto."},
    "how_eyebrow": {"en": "How it works", "et": "Kuidas see töötab", "lt": "Kaip tai veikia"},
    "how_title": {"en": "From curiosity to confidence in four steps.", "et": "Uudishimust enesekindluseni nelja sammuga.", "lt": "Nuo smalsumo iki pasitikėjimo keturiais žingsniais."},
    "step_1_title": {"en": "Choose your course", "et": "Vali kursus", "lt": "Pasirinkite kursą"},
    "step_1_body": {"en": "Start with programming, science, mathematics, language, geography, creative writing, art, music, or chess.", "et": "Alusta programmeerimisest, loodusteadustest, matemaatikast, keelest, geograafiast, loovkirjutamisest, kunstist, muusikast või malest.", "lt": "Pradėkite nuo programavimo, gamtos mokslų, matematikos, kalbų, geografijos, kūrybinio rašymo, meno, muzikos ar šachmatų.", "es": "Empieza con programación, ciencias, matemáticas, idiomas, geografía, escritura creativa, arte, música o ajedrez."},
    "step_2_title": {"en": "Learn in focused lessons", "et": "Õpi keskendunud tundides", "lt": "Mokykitės aiškiose pamokose"},
    "step_2_body": {"en": "Move through concise explanations, examples, and practical material at your own pace.", "et": "Läbi lühikesed selgitused, näited ja praktiline materjal omas tempos.", "lt": "Savo tempu pereikite glaustus paaiškinimus, pavyzdžius ir praktinę medžiagą."},
    "step_3_title": {"en": "Check your understanding", "et": "Kontrolli arusaamist", "lt": "Pasitikrinkite supratimą"},
    "step_3_body": {"en": "Use translated quizzes and immediate feedback to turn reading into durable knowledge.", "et": "Kasuta tõlgitud teste ja kohest tagasisidet, et muuta loetu püsivaks teadmiseks.", "lt": "Naudokite išverstus testus ir greitą grįžtamąjį ryšį, kad skaitymas taptų tvirtomis žiniomis."},
    "step_4_title": {"en": "Ask your AI tutor", "et": "Küsi AI-juhendajalt", "lt": "Klauskite DI mokytojo"},
    "step_4_body": {"en": "Get explanations grounded in the current lesson, in the language you selected.", "et": "Saa valitud keeles selgitusi, mis tuginevad parasjagu õpitavale tunnile.", "lt": "Gaukite pasirinkta kalba paaiškinimus, paremtus dabartine pamoka."},
    "subjects_eyebrow": {"en": "Explore subjects", "et": "Avasta aineid", "lt": "Atraskite dalykus"},
    "subjects_title": {"en": "Build skills across disciplines.", "et": "Arenda oskusi eri valdkondades.", "lt": "Ugdykite įgūdžius įvairiose srityse."},
    "subject_technology": {"en": "Technology", "et": "Tehnoloogia", "lt": "Technologijos"},
    "subject_science": {"en": "Science", "et": "Loodusteadused", "lt": "Gamtos mokslai"},
    "subject_language": {"en": "Language", "et": "Keel", "lt": "Kalbos"},
    "subject_creativity": {"en": "Creativity", "et": "Loovus", "lt": "Kūryba"},
    "subject_chess": {"en": "Chess", "et": "Male", "lt": "Šachmatai", "es": "Ajedrez"},
    "subject_technology_body": {"en": "Python, machine learning, and building web applications.", "et": "Python, masinõpe ja veebirakenduste loomine.", "lt": "Python, mašininis mokymasis ir interneto programų kūrimas."},
    "subject_science_body": {"en": "Mathematics, physics, biology, chemistry, and geography.", "et": "Matemaatika, füüsika, bioloogia, keemia ja geograafia.", "lt": "Matematika, fizika, biologija, chemija ir geografija."},
    "chat_mode": {"en": "Chat mode", "et": "Vestlusrežiim", "lt": "Pokalbio režimas", "es": "Modo chat"},
    "classic_mode": {"en": "Classic mode", "et": "Klassikaline režiim", "lt": "Klasikinis režimas", "es": "Modo clásico"},
    "choose_learning_mode": {"en": "Choose how you want to learn", "et": "Vali, kuidas soovid õppida", "lt": "Pasirinkite, kaip norite mokytis", "es": "Elige cómo quieres aprender"},
    "chat_mode_description": {"en": "Ask questions, use guided activities, and receive streamed choices from the tutor.", "et": "Esita küsimusi, kasuta juhendatud tegevusi ja saa juhendajalt voogedastatud valikuid.", "lt": "Užduokite klausimus, naudokite vedamas veiklas ir gaukite tiesiogiai pateikiamus mokytojo pasirinkimus.", "es": "Haz preguntas, usa actividades guiadas y recibe opciones transmitidas por el tutor."},
    "classic_mode_description": {"en": "Read the lesson, study the visuals, and complete a multiple-choice review.", "et": "Loe tundi, uuri visuaale ja lahenda valikvastustega kordamistest.", "lt": "Perskaitykite pamoką, išnagrinėkite vaizdinę medžiagą ir atlikite testą su pasirenkamais atsakymais.", "es": "Lee la lección, estudia los elementos visuales y completa un repaso de opción múltiple."},
    "review_questions": {"en": "Review questions", "et": "Kordamisküsimused", "lt": "Kartojimo klausimai", "es": "Preguntas de repaso"},
    "subject_language_body": {"en": "Practise ten target languages from your native language with high-frequency speech and graduated recall.", "et": "Harjuta kümmet sihtkeelt oma emakeele kaudu, kasutades sagedast kõnet ja astmelist kordamist.", "lt": "Praktikuokite dešimt tikslinių kalbų iš savo gimtosios kalbos naudodami dažnus posakius ir laipsnišką kartojimą."},
    "subject_creativity_body": {"en": "Creative writing, art and music principles, plus art and music history.", "et": "Loovkirjutamine, kunsti ja muusika põhimõtted ning kunsti- ja muusikaajalugu.", "lt": "Kūrybinis rašymas, meno ir muzikos principai bei meno ir muzikos istorija."},
    "subject_chess_body": {"en": "Guided chessboard puzzles for children learning pieces, coordinates, routes, and careful thinking.", "et": "Juhendatud malelauaülesanded lastele, kes õpivad malendeid, koordinaate, teekondi ja hoolikat mõtlemist.", "lt": "Vadovaujamos lentos užduotys vaikams, besimokantiems figūrų, koordinačių, kelių ir atidaus mąstymo.", "es": "Ejercicios guiados en el tablero para aprender piezas, coordenadas, rutas y pensamiento cuidadoso."},
    "cta_eyebrow": {"en": "Ready when you are", "et": "Alusta, kui oled valmis", "lt": "Pradėkite, kai būsite pasirengę"},
    "cta_title": {"en": "Make your next lesson the one that clicks.", "et": "Tee järgmisest tunnist see, kus kõik paika loksub.", "lt": "Tegul kita pamoka tampa ta, kurioje viskas tampa aišku."},
    "cta_body": {"en": "Create your account, choose a subject, and keep every step of your progress visible.", "et": "Loo konto, vali aine ja hoia iga edusamm nähtaval.", "lt": "Susikurkite paskyrą, pasirinkite dalyką ir matykite kiekvieną savo pažangos žingsnį."},

    # Learning application.
    "dashboard": {"en": "Dashboard", "et": "Töölaud", "lt": "Pagrindinis skydelis"},
    "new_chat": {"en": "New Chat", "et": "Uus vestlus", "lt": "Naujas pokalbis", "es": "Nuevo chat"},
    "chat_history": {"en": "Chat history", "et": "Vestluste ajalugu", "lt": "Pokalbių istorija", "es": "Historial de chats"},
    "more_chats": {"en": "More chats", "et": "Veel vestlusi", "lt": "Daugiau pokalbių", "es": "Más chats"},
    "start_voice": {"en": "Start voice tutor", "et": "Käivita hääljuhendaja", "lt": "Pradėti balso mokytoją", "es": "Iniciar tutor de voz"},
    "stop_voice": {"en": "End voice", "et": "Lõpeta häälvestlus", "lt": "Baigti balso pokalbį", "es": "Finalizar voz"},
    "voice_connecting": {"en": "Connecting…", "et": "Ühendamine…", "lt": "Jungiamasi…", "es": "Conectando…"},
    "voice_microphone": {"en": "Requesting microphone…", "et": "Mikrofoni loa küsimine…", "lt": "Prašoma mikrofono leidimo…", "es": "Solicitando micrófono…"},
    "voice_listening": {"en": "Listening…", "et": "Kuulan…", "lt": "Klausomasi…", "es": "Escuchando…"},
    "voice_thinking": {"en": "Thinking…", "et": "Mõtlen…", "lt": "Galvojama…", "es": "Pensando…"},
    "voice_speaking": {"en": "Speaking…", "et": "Räägin…", "lt": "Kalbama…", "es": "Hablando…"},
    "voice_blocked": {"en": "Microphone blocked — allow access and try again.", "et": "Mikrofon on blokeeritud — luba juurdepääs ja proovi uuesti.", "lt": "Mikrofonas užblokuotas — suteikite leidimą ir bandykite dar kartą.", "es": "Micrófono bloqueado; permite el acceso e inténtalo de nuevo."},
    "voice_unavailable": {"en": "Voice is temporarily unavailable.", "et": "Häälvestlus pole ajutiselt saadaval.", "lt": "Balso funkcija laikinai nepasiekiama.", "es": "La voz no está disponible temporalmente."},
    "voice_tap_to_start": {"en": "Tap the microphone to start talking with your tutor.", "et": "Puuduta mikrofoni, et juhendajaga rääkima hakata.", "lt": "Palieskite mikrofoną ir pradėkite kalbėtis su mokytoju.", "es": "Toca el micrófono para hablar con tu tutor."},
    "courses": {"en": "Courses", "et": "Kursused", "lt": "Kursai"},
    "leaderboard": {"en": "Leaderboard", "et": "Edetabel", "lt": "Lyderių lentelė"},
    "manage_courses": {"en": "Manage courses", "et": "Halda kursusi", "lt": "Valdyti kursus"},
    "course_config": {"en": "Course setup", "et": "Kursuse seadistus", "lt": "Kurso nustatymai"},
    "ai_tutor": {"en": "AI Tutor", "et": "AI-juhendaja", "lt": "DI mokytojas"},
    "canvas": {"en": "Canvas", "et": "Tööala", "lt": "Darbo sritis"},
    "welcome_back": {"en": "Welcome back, {name}", "et": "Tere tulemast tagasi, {name}", "lt": "Sveiki sugrįžę, {name}"},
    "learning_dashboard": {"en": "Your learning dashboard", "et": "Sinu õppimise töölaud", "lt": "Jūsų mokymosi skydelis"},
    "total_xp": {"en": "Total XP", "et": "XP kokku", "lt": "Iš viso XP"},
    "level": {"en": "Level", "et": "Tase", "lt": "Lygis"},
    "streak": {"en": "Streak", "et": "Järjestikused päevad", "lt": "Dienų serija"},
    "staff_students": {"en": "Students", "et": "Õpilased", "lt": "Mokiniai", "es": "Estudiantes"},
    "staff_users": {"en": "Users", "et": "Kasutajad", "lt": "Naudotojai", "es": "Usuarios"},
    "staff_courses": {"en": "Active courses", "et": "Aktiivsed kursused", "lt": "Aktyvūs kursai", "es": "Cursos activos"},
    "staff_published": {"en": "Published", "et": "Avaldatud", "lt": "Paskelbta", "es": "Publicados"},
    "staff_approvals": {"en": "Approvals", "et": "Kinnitused", "lt": "Patvirtinimai", "es": "Aprobaciones"},
    "teacher_dashboard": {"en": "Teacher dashboard", "et": "Õpetaja töölaud", "lt": "Mokytojo skydelis", "es": "Panel docente"},
    "admin_dashboard": {"en": "Administration dashboard", "et": "Administraatori töölaud", "lt": "Administravimo skydelis", "es": "Panel de administración"},
    "staff_dashboard_help": {"en": "Manage learning without student XP or streak metrics.", "et": "Halda õpet ilma õpilaste XP- ja jadamõõdikuteta.", "lt": "Valdykite mokymą be mokinių XP ar serijų rodiklių.", "es": "Gestiona el aprendizaje sin métricas de XP ni rachas de estudiantes."},
    "complete_catalogue": {"en": "Complete catalogue", "et": "Kogu kataloog", "lt": "Visas katalogas", "es": "Catálogo completo"},
    "create_course_action": {"en": "Create a course", "et": "Loo kursus", "lt": "Sukurti kursą", "es": "Crear un curso"},
    "assign_manage_action": {"en": "Assign courses and manage students", "et": "Määra kursusi ja halda õpilasi", "lt": "Priskirti kursus ir valdyti mokinius", "es": "Asignar cursos y gestionar estudiantes"},
    "review_drafts_action": {"en": "Review adaptive-learning drafts", "et": "Vaata üle kohanduva õppe mustandid", "lt": "Peržiūrėti adaptyvaus mokymosi juodraščius", "es": "Revisar borradores de aprendizaje adaptativo"},
    "reports_action": {"en": "Student progress and learning time", "et": "Õpilaste edenemine ja õppeaeg", "lt": "Mokinių pažanga ir mokymosi laikas", "es": "Progreso y tiempo de aprendizaje"},
    "preview_student_action": {"en": "Preview the student experience", "et": "Eelvaade õpilase vaatest", "lt": "Peržiūrėti mokinio patirtį", "es": "Previsualizar la experiencia del estudiante"},
    "open_action": {"en": "Open →", "et": "Ava →", "lt": "Atverti →", "es": "Abrir →"},
    "staff_profile_help": {"en": "Teaching accounts use learner, course and approval metrics instead of XP, levels or streaks.", "et": "Õpetajakontod kasutavad XP, tasemete ja jadade asemel õppijate, kursuste ja kinnituste mõõdikuid.", "lt": "Mokytojų paskyrose vietoje XP, lygių ir serijų rodomi mokinių, kursų ir patvirtinimų rodikliai.", "es": "Las cuentas docentes muestran estudiantes, cursos y aprobaciones en lugar de XP, niveles o rachas."},
    "lessons_done": {"en": "Lessons done", "et": "Tunde tehtud", "lt": "Baigtos pamokos"},
    "my_courses": {"en": "My courses", "et": "Minu kursused", "lt": "Mano kursai"},
    "my_badges": {"en": "My badges", "et": "Minu märgid", "lt": "Mano ženkleliai"},
    "browse_all_courses": {"en": "Browse all available courses", "et": "Sirvi kõiki saadaolevaid kursusi", "lt": "Naršykite visus galimus kursus"},
    "no_courses": {"en": "No courses yet", "et": "Kursusi veel pole", "lt": "Kursų dar nėra"},
    "difficulty": {"en": "Difficulty", "et": "Raskusaste", "lt": "Sudėtingumas"},
    "progress": {"en": "Progress", "et": "Edenemine", "lt": "Pažanga"},
    "beginner": {"en": "Beginner", "et": "Algaja", "lt": "Pradedantiesiems"},
    "intermediate": {"en": "Intermediate", "et": "Kesktase", "lt": "Vidutinis"},
    "advanced": {"en": "Advanced", "et": "Edasijõudnud", "lt": "Pažengusiems"},
    "enrol": {"en": "Enrol", "et": "Registreeru", "lt": "Registruotis"},
    "lessons": {"en": "lessons", "et": "tundi", "lt": "pamokos"},
    "select_lesson": {"en": "Select a lesson from the sidebar to begin.", "et": "Alustamiseks vali külgribalt tund.", "lt": "Norėdami pradėti, pasirinkite pamoką šoninėje juostoje."},
    "mark_complete": {"en": "Mark complete", "et": "Märgi lõpetatuks", "lt": "Pažymėti baigta"},
    "completed": {"en": "Completed", "et": "Lõpetatud", "lt": "Baigta"},
    "take_quiz": {"en": "Take quiz", "et": "Tee test", "lt": "Atlikti testą"},
    "next_lesson": {"en": "Next lesson", "et": "Järgmine tund", "lt": "Kita pamoka"},
    "question": {"en": "Question {number}", "et": "Küsimus {number}", "lt": "Klausimas {number}"},
    "back_to_lesson": {"en": "← Back to lesson", "et": "← Tagasi tundi", "lt": "← Grįžti į pamoką"},
    "pass_threshold": {"en": "Pass threshold: {threshold}% • +{xp} XP on pass", "et": "Lävend: {threshold}% • edukal sooritusel +{xp} XP", "lt": "Išlaikymo riba: {threshold}% • išlaikius +{xp} XP"},
    "submit_quiz": {"en": "Submit quiz", "et": "Esita test", "lt": "Pateikti testą"},
    "your_answer": {"en": "Your answer: {answer}", "et": "Sinu vastus: {answer}", "lt": "Jūsų atsakymas: {answer}"},
    "correct_answer": {"en": "Correct answer: {answer}", "et": "Õige vastus: {answer}", "lt": "Teisingas atsakymas: {answer}"},
    "passed": {"en": "Passed!", "et": "Sooritatud!", "lt": "Išlaikyta!"},
    "not_passed": {"en": "Not passed", "et": "Ei sooritanud", "lt": "Neišlaikyta"},
    "retry": {"en": "Retry", "et": "Proovi uuesti", "lt": "Bandyti dar kartą"},
    "ask_placeholder": {"en": "Ask anything about the lesson…", "et": "Küsi tunni kohta…", "lt": "Klauskite apie pamoką…"},
    "teacher_chat_placeholder": {"en": "Ask about courses, students, assignments or reports…", "et": "Küsi kursuste, õpilaste, määramiste või aruannete kohta…", "lt": "Klausk apie kursus, mokinius, priskyrimus ar ataskaitas…", "es": "Pregunta sobre cursos, estudiantes, asignaciones o informes…"},
    "admin_chat_placeholder": {"en": "Ask about the catalogue, users, approvals or reports…", "et": "Küsi kataloogi, kasutajate, kinnituste või aruannete kohta…", "lt": "Klausk apie katalogą, naudotojus, patvirtinimus ar ataskaitas…", "es": "Pregunta sobre el catálogo, usuarios, aprobaciones o informes…"},
    "send": {"en": "Send", "et": "Saada", "lt": "Siųsti"},
    "thinking": {"en": "Thinking…", "et": "Mõtlen…", "lt": "Galvoju…"},
    "connection_error": {"en": "Connection error. Please try again.", "et": "Ühenduse viga. Proovi uuesti.", "lt": "Ryšio klaida. Bandykite dar kartą."},
    "prompt_explain": {"en": "Explain the key idea in simpler terms", "et": "Selgita põhiideed lihtsamalt", "lt": "Paaiškink pagrindinę mintį paprasčiau"},
    "prompt_example": {"en": "Give me a practical example", "et": "Too praktiline näide", "lt": "Pateik praktinį pavyzdį"},
    "prompt_quiz": {"en": "Quiz me on this lesson", "et": "Küsi minult selle tunni kohta", "lt": "Patikrink mane iš šios pamokos"},
    "top_learners": {"en": "Top learners ranked by XP", "et": "Parimad õppijad XP järgi", "lt": "Geriausi besimokantieji pagal XP"},
    "assigned": {"en": "Assigned", "et": "Määratud", "lt": "Priskirta"},
    "team": {"en": "Team", "et": "Meeskond", "lt": "Komanda"},
    "reports": {"en": "Reports", "et": "Aruanded", "lt": "Ataskaitos"},
    "team_title": {"en": "Team and learners", "et": "Meeskond ja õppijad", "lt": "Komanda ir besimokantieji"},
    "team_subtitle": {"en": "Invite people, manage roles, and assign courses.", "et": "Kutsu inimesi, halda rolle ja määra kursusi.", "lt": "Kvieskite žmones, valdykite vaidmenis ir priskirkite kursus."},
    "invite_person": {"en": "Invite a person", "et": "Kutsu inimene", "lt": "Pakviesti asmenį"},
    "invite": {"en": "Send invitation", "et": "Saada kutse", "lt": "Siųsti kvietimą"},
    "role": {"en": "Role", "et": "Roll", "lt": "Vaidmuo"},
    "student": {"en": "Student", "et": "Õppija", "lt": "Studentas"},
    "teacher": {"en": "Teacher", "et": "Õpetaja", "lt": "Mokytojas"},
    "admin": {"en": "Administrator", "et": "Administraator", "lt": "Administratorius"},
    "signup_as": {"en": "I am signing up as", "et": "Registreerun rolliga", "lt": "Registruojuosi kaip", "es": "Me registro como"},
    "signup_role_help": {"en": "Choose how you plan to use FastLearn.", "et": "Vali, kuidas soovid FastLearni kasutada.", "lt": "Pasirinkite, kaip naudosite „FastLearn“.", "es": "Elige cómo quieres utilizar FastLearn."},
    "signin_as": {"en": "Sign in as", "et": "Logi sisse rolliga", "lt": "Prisijungti kaip", "es": "Iniciar sesión como"},
    "signin_role_help": {"en": "Choose your account type. Your saved role will not be changed.", "et": "Vali oma konto tüüp. Sinu salvestatud rolli ei muudeta.", "lt": "Pasirinkite paskyros tipą. Jūsų išsaugotas vaidmuo nebus pakeistas.", "es": "Elige el tipo de cuenta. Tu rol guardado no cambiará."},
    "signup_student_help": {"en": "Learn and explore courses", "et": "Õpi ja avasta kursusi", "lt": "Mokykitės ir tyrinėkite kursus", "es": "Aprende y explora cursos"},
    "signup_teacher_help": {"en": "Teach and manage learners", "et": "Õpeta ja halda õppijaid", "lt": "Mokykite ir valdykite mokinius", "es": "Enseña y gestiona estudiantes"},
    "people": {"en": "People", "et": "Inimesed", "lt": "Žmonės"},
    "course_assignments": {"en": "Course assignments", "et": "Kursuste määramised", "lt": "Kursų priskyrimai"},
    "assign_course": {"en": "Assign course", "et": "Määra kursus", "lt": "Priskirti kursą"},
    "clone_course": {"en": "Clone editable copy", "et": "Klooni muudetav koopia", "lt": "Klonuoti redaguojamą kopiją", "es": "Clonar una copia editable"},
    "edit_course": {"en": "Edit course", "et": "Muuda kursust", "lt": "Redaguoti kursą", "es": "Editar curso"},
    "export_scorm": {"en": "Export SCORM 1.2", "et": "Ekspordi SCORM 1.2", "lt": "Eksportuoti SCORM 1.2", "es": "Exportar SCORM 1.2"},
    "export_xapi": {"en": "Export xAPI", "et": "Ekspordi xAPI", "lt": "Eksportuoti xAPI", "es": "Exportar xAPI"},
    "export_web": {"en": "Download course (ZIP)", "et": "Laadi kursus alla (ZIP)", "lt": "Atsisiųsti kursą (ZIP)", "es": "Descargar curso (ZIP)"},
    "password_policy": {
        "en": "Passwords must be at least 12 characters.",
        "et": "Parool peab olema vähemalt 12 tähemärki.",
        "lt": "Slaptažodį turi sudaryti bent 12 simbolių.",
        "es": "La contraseña debe tener al menos 12 caracteres.",
    },
    "change_password": {"en": "Change password", "et": "Muuda parooli", "lt": "Keisti slaptažodį", "es": "Cambiar contraseña"},
    "current_password": {"en": "Current password", "et": "Praegune parool", "lt": "Dabartinis slaptažodis", "es": "Contraseña actual"},
    "new_password": {"en": "New password", "et": "Uus parool", "lt": "Naujas slaptažodis", "es": "Nueva contraseña"},
    "ai_usage_note": {
        "en": "AI usage note: the AI is an assistant only. A human author reviews and approves all content before publication.",
        "et": "Tehisintellekti märkus: tehisintellekt on ainult abiline. Inimautor vaatab kogu sisu üle ja kinnitab selle enne avaldamist.",
        "lt": "DI pastaba: dirbtinis intelektas yra tik pagalbininkas. Žmogus autorius peržiūri ir patvirtina visą turinį prieš paskelbimą.",
        "es": "Nota de uso de la IA: la IA es solo un asistente. Una persona autora revisa y aprueba todo el contenido antes de publicarlo.",
    },
    "ai_switch": {"en": "AI assistant", "et": "Tehisintellekti abiline", "lt": "DI asistentas", "es": "Asistente de IA"},
    "ai_switch_label": {
        "en": "Allow the EU Mistral assistant for this organisation",
        "et": "Luba selle organisatsiooni jaoks ELis majutatud Mistrali abiline",
        "lt": "Leisti šios organizacijos ES talpinamą Mistral asistentą",
        "es": "Permitir el asistente Mistral alojado en la UE para esta organización",
    },
    "coediting": {"en": "Co-editing", "et": "Koosloome", "lt": "Bendras redagavimas", "es": "Coedición"},
    "collab_help": {
        "en": "Share this course with authors in your organisation. An editor locks one lesson at a time. A reviewer can comment and cannot save.",
        "et": "Jaga seda kursust oma organisatsiooni autoritega. Toimetaja lukustab korraga ühe tunni. Retsenseerija saab kommenteerida ega saa salvestada.",
        "lt": "Bendrinkite šį kursą su savo organizacijos autoriais. Redaktorius užrakina vieną pamoką. Recenzentas gali komentuoti ir negali išsaugoti.",
        "es": "Comparte este curso con autores de tu organización. Un editor bloquea una lección cada vez. Un revisor puede comentar y no puede guardar.",
    },
    "collab_roles": {"en": "Roles", "et": "Rollid", "lt": "Vaidmenys", "es": "Roles"},
    "collab_role": {"en": "Role", "et": "Roll", "lt": "Vaidmuo", "es": "Rol"},
    "role_editor": {"en": "Editor", "et": "Toimetaja", "lt": "Redaktorius", "es": "Editor"},
    "role_reviewer": {"en": "Reviewer", "et": "Retsenseerija", "lt": "Recenzentas", "es": "Revisor"},
    "collab_share": {"en": "Share", "et": "Jaga", "lt": "Bendrinti", "es": "Compartir"},
    "collab_lessons": {"en": "Lessons", "et": "Tunnid", "lt": "Pamokos", "es": "Lecciones"},
    "collab_locked_by": {"en": "Locked by", "et": "Lukustaja", "lt": "Užrakino", "es": "Bloqueada por"},
    "collab_back": {"en": "Back to course roles", "et": "Tagasi kursuse rollide juurde", "lt": "Atgal į kurso vaidmenis", "es": "Volver a los roles del curso"},
    "collab_role_line": {"en": "Your role:", "et": "Sinu roll:", "lt": "Jūsų vaidmuo:", "es": "Tu rol:"},
    "collab_you_hold_lock": {"en": "You hold the edit lock for 30 minutes.", "et": "Sul on muutmislukk 30 minutiks.", "lt": "Redagavimo užraktas priklauso jums 30 minučių.", "es": "Tienes el bloqueo de edición durante 30 minutos."},
    "collab_content": {"en": "Lesson text. A blank line starts a new block.", "et": "Tunni tekst. Tühi rida alustab uut plokki.", "lt": "Pamokos tekstas. Tuščia eilutė pradeda naują bloką.", "es": "Texto de la lección. Una línea en blanco empieza un bloque nuevo."},
    "collab_save": {"en": "Save version", "et": "Salvesta versioon", "lt": "Išsaugoti versiją", "es": "Guardar versión"},
    "collab_comments": {"en": "Block comments", "et": "Ploki kommentaarid", "lt": "Blokų komentarai", "es": "Comentarios del bloque"},
    "collab_comment": {"en": "Add comment", "et": "Lisa kommentaar", "lt": "Pridėti komentarą", "es": "Añadir comentario"},
    "collab_history": {"en": "Version history", "et": "Versiooniajalugu", "lt": "Versijų istorija", "es": "Historial de versiones"},
    "collab_restore": {"en": "Restore", "et": "Taasta", "lt": "Atkurti", "es": "Restaurar"},
    "default_course": {"en": "Admin default", "et": "Administraatori vaikekursus", "lt": "Administratoriaus numatytasis", "es": "Predeterminado del administrador"},
    "remove": {"en": "Remove", "et": "Eemalda", "lt": "Pašalinti"},
    "pending_invitations": {"en": "Pending invitations", "et": "Ootel kutsed", "lt": "Laukiantys kvietimai"},
    "revoke": {"en": "Revoke", "et": "Tühista", "lt": "Atšaukti"},
    "learning_reports": {"en": "Learning reports", "et": "Õppimise aruanded", "lt": "Mokymosi ataskaitos"},
    "time_spent": {"en": "Active time", "et": "Aktiivne aeg", "lt": "Aktyvus laikas"},
    "lesson_time": {"en": "Lessons", "et": "Tunnid", "lt": "Pamokos"},
    "quiz_time": {"en": "Quizzes", "et": "Testid", "lt": "Testai"},
    "tutor_time": {"en": "AI Tutor", "et": "AI-juhendaja", "lt": "DI mokytojas"},
    "learning_strategy": {"en": "Learning strategy", "et": "Õppimisstrateegia", "lt": "Mokymosi strategija"},
    "linear": {"en": "Linear", "et": "Lineaarne", "lt": "Linijinė"},
    "adaptive": {"en": "Adaptive", "et": "Kohanduv", "lt": "Adaptyvi"},
    "strategy_help": {"en": "Linear keeps the authored order. Adaptive can reorder support and extension material after assessments.", "et": "Lineaarne säilitab autori järjekorra. Kohanduv võib pärast hindamist tugi- ja süvamaterjali ümber järjestada.", "lt": "Linijinė išlaiko autoriaus tvarką. Adaptyvi po vertinimų gali pertvarkyti pagalbinę ir išplėstinę medžiagą."},
    "question_source": {"en": "Question source", "et": "Küsimuste allikas", "lt": "Klausimų šaltinis", "es": "Fuente de preguntas"},
    "fixed_questions": {"en": "Fixed approved questions", "et": "Fikseeritud kinnitatud küsimused", "lt": "Fiksuoti patvirtinti klausimai", "es": "Preguntas fijas aprobadas"},
    "ai_questions": {"en": "AI-assisted approved questions", "et": "Tehisaru abil loodud kinnitatud küsimused", "lt": "DI padedami patvirtinti klausimai", "es": "Preguntas aprobadas asistidas por IA"},
    "question_source_help": {"en": "AI-assisted mode uses only reviewed AI questions and falls back to the fixed bank until one is approved.", "et": "Tehisaru režiim kasutab ainult üle vaadatud tehisaru küsimusi ja kasutab kuni kinnitamiseni fikseeritud küsimusi.", "lt": "DI režimas naudojami tik peržiūrėti DI klausimai, o iki patvirtinimo naudojamas fiksuotas klausimų bankas.", "es": "El modo asistido por IA usa solo preguntas revisadas y recurre al banco fijo hasta que se apruebe alguna."},
    "teacher_question_guidance": {"en": "Optional guidance for the generated question", "et": "Valikuline juhis loodavale küsimusele", "lt": "Neprivalomos sugeneruoto klausimo gairės", "es": "Orientación opcional para la pregunta generada"},
    "save_settings": {"en": "Save settings", "et": "Salvesta seaded", "lt": "Išsaugoti nustatymus"},
    "content_drafts": {"en": "Generated drafts for approval", "et": "Loodud mustandid kinnitamiseks", "lt": "Sugeneruoti juodraščiai patvirtinimui"},
    "approve": {"en": "Approve and publish", "et": "Kinnita ja avalda", "lt": "Patvirtinti ir paskelbti"},
    "reject": {"en": "Reject", "et": "Lükka tagasi", "lt": "Atmesti"},
    "recommended_review": {"en": "Recommended review", "et": "Soovitatud kordamine", "lt": "Rekomenduojamas kartojimas"},
    "ready_extension": {"en": "You are ready for an extension", "et": "Oled valmis süvaülesandeks", "lt": "Esate pasirengę išplėstinei užduočiai"},
    "optional": {"en": "Optional", "et": "Valikuline", "lt": "Pasirenkama"},
    "remedial": {"en": "Support", "et": "Tugi", "lt": "Pagalba"},
    "core": {"en": "Core", "et": "Põhiosa", "lt": "Pagrindinė"},
    "question_variant": {"en": "Question variant", "et": "Küsimuse variant", "lt": "Klausimo variantas"},
    "visualization": {"en": "Visualization", "et": "Visualiseering", "lt": "Vizualizacija", "es": "Visualización"},

    # Language learning.
    "language_learning": {"en": "Language learning", "et": "Keeleõpe", "lt": "Kalbų mokymasis", "es": "Aprendizaje de idiomas"},
    "language_learning_title": {"en": "Practise a new language", "et": "Harjuta uut keelt", "lt": "Praktikuokite naują kalbą", "es": "Practica un nuevo idioma"},
    "language_learning_subtitle": {"en": "Start from your native language and build useful speech through high-frequency vocabulary and graduated recall.", "et": "Alusta oma emakeelest ning arenda praktilist kõnet sagedaste sõnade ja astmelise kordamisega.", "lt": "Pradėkite nuo gimtosios kalbos ir ugdykite praktinę kalbą naudodami dažnus žodžius bei laipsnišką kartojimą.", "es": "Empieza desde tu idioma nativo y desarrolla el habla útil con vocabulario frecuente y repetición gradual."},
    "native_language": {"en": "I speak", "et": "Ma räägin", "lt": "Aš kalbu", "es": "Hablo"},
    "target_language": {"en": "I want to learn", "et": "Ma tahan õppida", "lt": "Noriu išmokti", "es": "Quiero aprender"},
    "daily_goal": {"en": "Daily goal", "et": "Päeva eesmärk", "lt": "Dienos tikslas", "es": "Objetivo diario"},
    "save_language_pair": {"en": "Save language pair", "et": "Salvesta keelepaar", "lt": "Išsaugoti kalbų porą", "es": "Guardar combinación de idiomas"},
    "practice_prompt": {"en": "Say this in {language}", "et": "Ütle seda {language} keeles", "lt": "Pasakykite tai {language} kalba", "es": "Di esto en {language}"},
    "listen": {"en": "Listen", "et": "Kuula", "lt": "Klausyti", "es": "Escuchar"},
    "reveal_answer": {"en": "Reveal answer", "et": "Näita vastust", "lt": "Rodyti atsakymą", "es": "Mostrar respuesta"},
    "recall_again": {"en": "Again", "et": "Uuesti", "lt": "Dar kartą", "es": "Otra vez"},
    "recall_hard": {"en": "Hard", "et": "Raske", "lt": "Sunku", "es": "Difícil"},
    "recall_good": {"en": "Got it", "et": "Selge", "lt": "Supratau", "es": "Entendido"},
    "frequency_rank": {"en": "Frequency rank {rank}", "et": "Sagedusaste {rank}", "lt": "Dažnio vieta {rank}", "es": "Rango de frecuencia {rank}"},
    "due_now": {"en": "Due now", "et": "Korda nüüd", "lt": "Kartoti dabar", "es": "Repasar ahora"},
    "new_expression": {"en": "New expression", "et": "Uus väljend", "lt": "Naujas posakis", "es": "Expresión nueva"},
    "reviewed_today": {"en": "Reviewed today", "et": "Täna korratud", "lt": "Šiandien pakartota", "es": "Repasado hoy"},
    "learning_streak": {"en": "Recall streak", "et": "Kordamisjada", "lt": "Kartojimo serija", "es": "Racha de recuerdo"},
    "language_method_title": {"en": "How each session works", "et": "Kuidas iga seanss töötab", "lt": "Kaip vyksta kiekviena sesija", "es": "Cómo funciona cada sesión"},
    "language_method_body": {"en": "Read or hear a prompt in your native language, anticipate the target phrase aloud, reveal it, listen, then rate your recall. Correct answers return at expanding intervals; difficult material returns sooner.", "et": "Loe või kuula vihjet emakeeles, ütle sihtkeelne väljend valjusti, vaata vastust, kuula ja hinda meenutamist. Õiged vastused naasevad pikenevate vahedega, raske materjal varem.", "lt": "Perskaitykite arba išgirskite užuominą gimtąja kalba, garsiai numatykite frazę tiksline kalba, atskleiskite ją, išklausykite ir įvertinkite prisiminimą. Teisingi atsakymai grįžta vis ilgesniais intervalais, o sudėtinga medžiaga – greičiau.", "es": "Lee o escucha una indicación en tu idioma nativo, anticipa en voz alta la frase objetivo, descúbrela, escúchala y evalúa tu recuerdo. Las respuestas correctas vuelven en intervalos crecientes; el material difícil regresa antes."},
    "language_pair_error": {"en": "Choose two different supported languages.", "et": "Vali kaks erinevat toetatud keelt.", "lt": "Pasirinkite dvi skirtingas palaikomas kalbas.", "es": "Elige dos idiomas compatibles diferentes."},
    "language_progress": {"en": "Expressions learned", "et": "Õpitud väljendid", "lt": "Išmokti posakiai", "es": "Expresiones aprendidas"},
    "all_caught_up": {"en": "You are caught up. Your next expression will appear when its recall interval is due.", "et": "Kõik on korratud. Järgmine väljend ilmub, kui kordamisvahemik täitub.", "lt": "Viską pakartojote. Kitas posakis pasirodys, kai ateis jo kartojimo laikas.", "es": "Estás al día. La próxima expresión aparecerá cuando llegue su intervalo de repaso."},
    "mastered": {"en": "Mastered", "et": "Omandatud", "lt": "Įsisavinta", "es": "Dominadas"},
}


def _add_spanish_ui() -> None:
    path = Path(__file__).resolve().parents[1] / "data" / "ui_translations_es.json"
    translations = json.loads(path.read_text(encoding="utf-8"))
    for key, value in translations.items():
        if key in TEXT:
            TEXT[key]["es"] = value


_add_spanish_ui()


def _add_russian_ui() -> None:
    """Machine-translated Russian, pending native review. Not a signed translation."""
    path = Path(__file__).resolve().parents[1] / "data" / "ui_translations_ru.json"
    translations = json.loads(path.read_text(encoding="utf-8"))
    for key, value in translations.items():
        if key in TEXT:
            TEXT[key]["ru"] = value


_add_russian_ui()


def t(key: str, lang: str = DEFAULT_LANG, **values) -> str:
    choices = TEXT.get(key)
    value = choices.get(lang, choices[DEFAULT_LANG]) if choices else key
    return value.format(**values) if values else value


def request_host(request) -> str:
    host = request.headers.get("x-forwarded-host") or request.headers.get("host") or ""
    return host.split(",", 1)[0].split(":", 1)[0].lower()


def is_fastlearn_host(request) -> bool:
    return request_host(request) in FASTLEARN_HOSTS


def site_name(request) -> str:
    return "FastLearn" if is_fastlearn_host(request) else "FastLMS"


def _accepted_languages(header: str):
    ranked = []
    for item in (header or "").split(","):
        token, _, quality = item.strip().partition(";q=")
        code = token.split("-", 1)[0].lower()
        try:
            weight = float(quality) if quality else 1.0
        except ValueError:
            weight = 0.0
        ranked.append((weight, code))
    return [code for _, code in sorted(ranked, reverse=True)]


def get_lang(request) -> str:
    try:
        saved = request.session.get("lang")
    except Exception:
        saved = None
    saved = saved or request.cookies.get("language")
    if saved in SUPPORTED_LANGS:
        return saved
    return next((code for code in _accepted_languages(request.headers.get("accept-language", "")) if code in SUPPORTED_LANGS), DEFAULT_LANG)


def safe_return_path(value: str | None) -> str:
    value = value or "/"
    parsed = urlsplit(value)
    if parsed.scheme or parsed.netloc or not value.startswith("/") or value.startswith("//") or "\\" in value:
        return "/"
    return value


@lru_cache(maxsize=1)
def course_catalog() -> dict:
    path = Path(__file__).resolve().parents[1] / "data" / "course_translations.json"
    if not path.exists():
        return {}
    catalog = json.loads(path.read_text(encoding="utf-8"))
    from arts_catalog import ART_TRANSLATIONS
    from chess_course import CHESS_TRANSLATIONS
    for translation_set in (ART_TRANSLATIONS, CHESS_TRANSLATIONS):
        for entity, entries in translation_set.items():
            catalog.setdefault(entity, {}).update(entries)
    return catalog


def localize_record(record: dict | None, entity: str, lang: str) -> dict | None:
    """Overlay checked-in catalogue translations while retaining stable IDs."""
    if not record or lang == DEFAULT_LANG:
        return record
    row = dict(record)
    entries = course_catalog().get(entity, {})
    entry = entries.get(str(row.get("id")), {})
    source = entry.get("source")
    source_field = "question_text" if entity == "quiz_questions" else "title"
    if not source or row.get(source_field) != source:
        entry = next(
            (candidate for candidate in entries.values() if candidate.get("source") == row.get(source_field)),
            {},
        )
        source = entry.get("source")
    if source and row.get(source_field) != source:
        return row
    row.update(entry.get(lang, {}))
    return row


def prompt_language_directive(lang: str) -> str:
    return {
        "en": "Respond in English unless the learner explicitly asks for another language.",
        "et": "Vasta eesti keeles, kui õppija ei palu selgelt kasutada teist keelt.",
        "lt": "Atsakyk lietuvių kalba, nebent besimokantysis aiškiai paprašo kitos kalbos.",
        "es": "Responde en español, salvo que el estudiante pida explícitamente otro idioma.",
    }.get(lang, "Respond in English.")
